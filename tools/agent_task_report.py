"""Summarize explicitly selected agent-task runs without invoking a model or modifying them."""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

from tools.agent_task_contract import MAX_TASK_BYTES, read_json, task_digest, validate_task
from tools.agent_task_metrics import METRICS_VERSION, TOKEN_FIELDS, duration

READY = {"review_ready", "published"}
TERMINAL = READY | {"blocked"}
STATUSES = TERMINAL | {"preparing", "prepared", "paused", "running", "verifying"}
REVIEW_DECISIONS = {"accept", "changes_requested", "reject"}


def _sha(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{40}", value)


def _seconds(values):
    """Only report an aggregate when every constituent was observed."""
    values = list(values)
    return round(sum(values), 3) if all(value is not None for value in values) else None


def _sample(values):
    observed = [value for value in values if value is not None]
    return {
        "observed": len(observed),
        "median": round(statistics.median(observed), 3) if observed else None,
        "total": round(sum(observed), 3) if observed else None,
    }


def _rate(numerator, denominator):
    return {
        "numerator": numerator,
        "denominator": denominator,
        "rate": round(numerator / denominator, 4) if denominator else None,
    }


def _review(run, state):
    path = run / "human-review.json"
    if not path.exists():
        return None
    review = read_json(path, 8192)
    if (
        not isinstance(review, dict)
        or set(review)
        != {
            "version",
            "task_digest",
            "branch",
            "commit",
            "decision",
            "review_seconds",
            "correction_seconds",
        }
        or type(review["version"]) is not int
        or review["version"] != 1
        or state["status"] not in READY
        or any(review[k] != state[k] for k in ("task_digest", "branch", "commit"))
        or review["decision"] not in REVIEW_DECISIONS
        or any(
            review[k] is not None and duration(review[k]) is None
            for k in ("review_seconds", "correction_seconds")
        )
    ):
        raise ValueError(
            "human-review.json must identify this verified commit and valid measurements"
        )
    return {
        "decision": review["decision"],
        "review_seconds": duration(review["review_seconds"]),
        "correction_seconds": duration(review["correction_seconds"]),
    }


def _usage(value):
    if (
        isinstance(value, dict)
        and set(value) == set(TOKEN_FIELDS)
        and all(type(v) is int and v >= 0 for v in value.values())
        and value["cached_input_tokens"] <= value["input_tokens"]
    ):
        return value
    return None


def collect(run: Path) -> dict:
    """Bind a run's supervisor evidence to its manifest and summarize observed outcomes."""
    task = validate_task(read_json(run / "task.json", MAX_TASK_BYTES))
    state = read_json(run / "state.json", 2 * 1024 * 1024)
    if (
        not isinstance(state, dict)
        or state.get("version") != 1
        or state.get("task_digest") != task_digest(task)
        or not _sha(state.get("base"))
        or not re.fullmatch(
            r"agent/" + re.escape(task["id"]) + r"-[a-f0-9]{8}", state.get("branch", "")
        )
        or state.get("status") not in STATUSES
    ):
        raise ValueError("state does not match approved task or supported run schema")
    measurement = state.get("measurement")
    if not isinstance(measurement, dict) or measurement.get("version") != METRICS_VERSION:
        raise ValueError("unmeasured legacy run; run a new task with the instrumented runner")
    if measurement.get("legacy_attempts"):
        raise ValueError("legacy and instrumented attempts cannot be compared")
    sessions = measurement["sessions"]
    attempts = state["attempts"]
    if len(attempts) > task["limits"]["attempts"]:
        raise ValueError("attempt budget exceeded in recorded state")
    signatures = []
    for i, session in enumerate(sessions, 1):
        if (
            session["number"] != i
            or session["evidence_kind"] not in ("live", "fixture")
            or not _sha(session["runner_revision"])
            or type(session["runner_dirty"]) is not bool
            or not isinstance(session["host"], dict)
        ):
            raise ValueError("invalid execution session")
        signature = {
            key: session[key]
            for key in (
                "evidence_kind",
                "runner_revision",
                "runner_dirty",
                "host",
                "requested_model",
                "cli_version",
            )
        }
        if "backends" in session:
            signature["backends"] = session["backends"]
        if signature not in signatures:
            signatures.append(signature)

    observations = []
    for i, attempt in enumerate(attempts, 1):
        if attempt["number"] != i or not 1 <= attempt["session"] <= len(sessions):
            raise ValueError("invalid attempt sequence or session")
        agent = attempt.get("agent") or {}
        checks = attempt["checks"]
        observations.append(
            {
                "number": i,
                "session": attempt["session"],
                "outcome": attempt["outcome"],
                "agent_status": agent.get("status"),
                "agent_seconds": duration(agent.get("seconds")),
                "usage": _usage(attempt.get("usage")),
                "checks": [
                    {
                        "name": c["name"],
                        "status": c["status"],
                        "seconds": duration(c.get("seconds")),
                    }
                    for c in checks
                ],
            }
        )
    successful = state["status"] in READY
    if successful and (
        not _sha(state.get("commit"))
        or not observations
        or observations[-1]["outcome"] != "verified"
        or not observations[-1]["checks"]
        or any(c["status"] != "passed" for c in observations[-1]["checks"])
    ):
        raise ValueError("review-ready state lacks verified commit and gate evidence")
    if len(signatures) != 1:
        # Never pool a run spanning different models/runner revisions/evidence types.
        cohort = {"evidence_kind": "mixed" if signatures else "not_executed"}
    else:
        cohort = dict(signatures[0])
        if cohort["evidence_kind"] == "live" and (
            cohort["runner_dirty"] or not cohort["requested_model"] or not cohort["cli_version"]
        ):
            # Exploratory observations are useful, but do not combine dirty or
            # unresolved-model runs into a seemingly comparable population.
            cohort["exploratory_run"] = state["branch"]
    usage = [a["usage"] for a in observations if a["usage"] is not None]
    preflights = [s["preflight"] for s in sessions if s.get("preflight") is not None]
    return {
        "task_id": task["id"],
        "task_digest": state["task_digest"],
        "source_kind": task["source"]["kind"],
        "profile": task["verification"]["profile"],
        "base": state["base"],
        "branch": state["branch"],
        "status": state["status"],
        "reason": measurement["reason"],
        "commit": state.get("commit") if successful else None,
        "cohort": {**cohort, "base": state["base"], "profile": task["verification"]["profile"]},
        "session_signatures": signatures,
        "session_count": len(sessions),
        "preflights": preflights,
        "preflight_seconds": (
            _seconds(duration(p.get("seconds")) for p in preflights) if preflights else None
        ),
        "attempt_count": len(observations),
        "attempts": observations,
        "elapsed_seconds": (
            _seconds(duration(s.get("elapsed_seconds")) for s in sessions) if sessions else None
        ),
        "agent_seconds": (
            _seconds(a["agent_seconds"] for a in observations) if observations else None
        ),
        "gate_seconds": (
            _seconds(c["seconds"] for a in observations for c in a["checks"])
            if any(a["checks"] for a in observations)
            else None
        ),
        "tokens": {
            "attempts_observed": len(usage),
            "attempts_total": len(observations),
            "reported_totals": (
                {k: sum(u[k] for u in usage) for k in TOKEN_FIELDS} if usage else None
            ),
        },
        "review": _review(run, state),
    }


def summarize(rows: list[dict]) -> dict:
    """Compute explicit denominators, never treating no attempts as model failures."""
    terminal = [r for r in rows if r["status"] in TERMINAL and r["attempt_count"]]
    ready = [r for r in terminal if r["status"] in READY]
    retry = [r for r in terminal if r["attempt_count"] > 1]
    failed_gate = [
        r for r in terminal if any(a["outcome"] == "verification_failed" for a in r["attempts"])
    ]
    reviews = [r["review"] for r in ready if r["review"] is not None]
    token_rows = [
        r["tokens"]["reported_totals"] for r in rows if r["tokens"]["reported_totals"] is not None
    ]
    return {
        "runs": len(rows),
        "status_counts": dict(sorted(Counter(r["status"] for r in rows).items())),
        "reason_counts": dict(sorted(Counter(r["reason"] for r in rows).items())),
        "attempted_runs": sum(r["attempt_count"] > 0 for r in rows),
        "terminal_attempted_runs": len(terminal),
        "preflight_blocked_before_attempt": sum(
            r["reason"] == "sandbox_preflight" and not r["attempt_count"] for r in rows
        ),
        "first_attempt_success": _rate(sum(r["attempt_count"] == 1 for r in ready), len(terminal)),
        "eventual_success": _rate(len(ready), len(terminal)),
        "retry_recovery": _rate(sum(r["status"] in READY for r in retry), len(retry)),
        "gate_failure_recovery": _rate(
            sum(r["status"] in READY for r in failed_gate), len(failed_gate)
        ),
        "scope_violation": _rate(
            sum(r["reason"] == "scope_violation" for r in terminal), len(terminal)
        ),
        "attempt_outcomes": dict(
            sorted(Counter(a["outcome"] for r in rows for a in r["attempts"]).items())
        ),
        "preflight_seconds": _sample(r["preflight_seconds"] for r in rows),
        "elapsed_seconds": _sample(r["elapsed_seconds"] for r in terminal),
        "agent_seconds": _sample(r["agent_seconds"] for r in terminal),
        "gate_seconds": _sample(r["gate_seconds"] for r in terminal),
        "tokens": {
            "attempts_observed": sum(r["tokens"]["attempts_observed"] for r in rows),
            "attempts_total": sum(r["attempt_count"] for r in rows),
            "reported_totals": (
                {k: sum(t[k] for t in token_rows) for k in TOKEN_FIELDS} if token_rows else None
            ),
        },
        "human_review": {
            "reviewed": len(reviews),
            "review_ready": len(ready),
            "decisions": dict(sorted(Counter(r["decision"] for r in reviews).items())),
            "accepted": _rate(sum(r["decision"] == "accept" for r in reviews), len(reviews)),
            "review_seconds": _sample(r["review_seconds"] for r in reviews),
            "correction_seconds": _sample(r["correction_seconds"] for r in reviews),
        },
    }


def _cohort_result(group):
    identity = group[0]["cohort"]
    metrics = None
    by_task = []
    if identity["evidence_kind"] in ("live", "fixture"):
        metrics = summarize(group)
        tasks = defaultdict(list)
        for row in group:
            tasks[(row["task_id"], row["task_digest"])].append(row)
        by_task = [
            {"task_id": key[0], "task_digest": key[1], "metrics": summarize(task_rows)}
            for key, task_rows in sorted(tasks.items())
        ]
    return {"identity": identity, "metrics": metrics, "by_task": by_task}


def make_report(runs: list[Path]) -> dict:
    rows = sorted((collect(run) for run in runs), key=lambda r: r["branch"])
    if not rows or len({r["branch"] for r in rows}) != len(rows):
        raise ValueError("provide at least one run and no duplicate run branches")
    groups = defaultdict(list)
    for row in rows:
        groups[json.dumps(row["cohort"], sort_keys=True)].append(row)
    return {
        "schema_version": 1,
        "runs": rows,
        "cohorts": [_cohort_result(group) for _, group in sorted(groups.items())],
    }


def _render(report):
    lines = [
        "# Agent task performance",
        "",
        "Local supervisor observations; not proof of semantic correctness or billing.",
        "",
        "| Task | Profile | Evidence | State | Reason | Attempts |",
        "| --- | --- | --- | --- | --- | ---: |",
    ]
    for row in report["runs"]:
        lines.append(
            f"| {row['task_id']} | {row['profile']} | {row['cohort']['evidence_kind']} | "
            f"{row['status']} | {row['reason']} | {row['attempt_count']} |"
        )
    lines += ["", "## Cohorts", ""]
    for cohort in report["cohorts"]:
        identity, metrics = cohort["identity"], cohort["metrics"]
        lines += [
            f"### {identity['evidence_kind']} / {identity['profile']} / {identity['base'][:12]}",
            "",
        ]
        if metrics is None:
            lines += ["Not comparable; inspect individual run evidence.", ""]
            continue
        lines.append(
            f"Requested model: {identity.get('requested_model') or 'CLI default (unknown)'}; runner: {identity['runner_revision'][:12]} (dirty: {identity['runner_dirty']})."
        )
        if identity.get("exploratory_run"):
            lines.append("Exploratory observation; not pooled with other live runs.")
        lines += [
            "",
            f"- Runs: {metrics['runs']}; attempted: {metrics['attempted_runs']}; terminal attempted: {metrics['terminal_attempted_runs']}; preflight blocks before attempt: {metrics['preflight_blocked_before_attempt']}.",
        ]
        for key in (
            "first_attempt_success",
            "eventual_success",
            "retry_recovery",
            "gate_failure_recovery",
            "scope_violation",
        ):
            rate = metrics[key]
            value = f"{rate['rate']:.1%}" if rate["rate"] is not None else "N/A"
            lines.append(
                f"- {key.replace('_', ' ')}: {value} ({rate['numerator']}/{rate['denominator']})."
            )
        for key in ("preflight_seconds", "elapsed_seconds", "agent_seconds", "gate_seconds"):
            sample = metrics[key]
            lines.append(
                f"- {key.replace('_', ' ')} median: {sample['median'] if sample['median'] is not None else 'N/A'} (n={sample['observed']})."
            )
        tokens = metrics["tokens"]
        lines.append(
            f"- Reported token observations: {tokens['attempts_observed']}/{tokens['attempts_total']} attempts; see JSON for totals."
        )
        review = metrics["human_review"]
        lines.append(
            f"- Human review: {review['reviewed']}/{review['review_ready']} verified runs; decisions: {review['decisions'] or 'N/A'}."
        )
        lines.append("")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", action="append", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        runs = [run.resolve() for run in args.run_dir]
        output = args.output_dir.resolve()
        if any(output.is_relative_to(run) or run.is_relative_to(output) for run in runs):
            raise ValueError("output directory must be separate from run directories")
        report = make_report(runs)
        output.mkdir(parents=True, exist_ok=False)
        (output / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        (output / "report.md").write_text(_render(report), encoding="utf-8")
        print(f"Measured {len(report['runs'])} run(s); report: {output / 'report.md'}")
        return 0
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f"Cannot measure selected runs: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
