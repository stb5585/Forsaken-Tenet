"""Summarize explicitly selected agent-task runs without invoking a model or modifying them."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from tools.agent_review_contract import ASSESSMENTS, validate_response, verdict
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


def _digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def _provider(value, path=None):
    if value is None:
        return None
    fields = (
        "model_calls",
        "tool_calls",
        "rejected_tool_calls",
        "reserved_input_tokens",
        "reserved_output_tokens",
    )
    optional = (
        "reserved_cost_micros",
        "observed_input_tokens",
        "observed_output_tokens",
        "soft_ai_credits",
    )
    if (
        not isinstance(value, dict)
        or set(value) != set((*fields, *optional, "usage_complete", "session_digest"))
        or any(type(value[k]) is not int or value[k] < 0 for k in fields)
        or any(
            value[k] is not None and (type(value[k]) is not int or value[k] < 0) for k in optional
        )
        or value["rejected_tool_calls"] > value["tool_calls"]
        or type(value["usage_complete"]) is not bool
        or not re.fullmatch(r"[a-f0-9]{64}", value["session_digest"])
    ):
        raise ValueError("Invalid provider metrics")
    if path is not None:
        from tools.agent_task_integration import provider_metrics

        if path.is_symlink() or provider_metrics(read_json(path, 8 * 1024 * 1024)) != value:
            raise ValueError("Retained provider session differs from recorded metrics")
    return value


def _reviewer_assessment(run, report, report_digest):
    """Human calibration is bound to the exact immutable reviewer response, not a verdict."""
    path = run / "reviewer-assessment.json"
    if not path.exists():
        return None
    record = read_json(path, 32 * 1024)
    fields = {
        "version",
        "commit",
        "packet_digest",
        "report_digest",
        "criteria",
        "findings",
        "missed_material_findings",
    }
    criteria = report["response"]["criteria"]
    findings = report["response"]["findings"]
    missed = record.get("missed_material_findings") if isinstance(record, dict) else None
    if (
        not isinstance(record, dict)
        or set(record) != fields
        or type(record["version"]) is not int
        or record["version"] != 1
        or record["commit"] != report["commit"]
        or record["packet_digest"] != report["packet_digest"]
        or record["report_digest"] != report_digest
        or not isinstance(record["criteria"], dict)
        or set(record["criteria"]) != {c["id"] for c in criteria}
        or any(v not in ASSESSMENTS for v in record["criteria"].values())
        or not isinstance(record["findings"], list)
        or len(record["findings"]) != len(findings)
        or any(v not in ("confirmed", "disputed", "not_assessed") for v in record["findings"])
        or (missed is not None and (type(missed) is not int or missed < 0))
    ):
        raise ValueError("reviewer-assessment.json must match the recorded review and exact commit")
    comparable = [
        (c["assessment"], record["criteria"][c["id"]])
        for c in criteria
        if record["criteria"][c["id"]] != "not_assessed"
    ]
    return {
        "report_digest": report_digest,
        "criterion_agreement": _rate(sum(a == b for a, b in comparable), len(comparable)),
        "reviewer_abstentions": sum(a == "not_assessed" for a, _ in comparable),
        "human_unassessed_criteria": len(criteria) - len(comparable),
        "finding_assessments": dict(sorted(Counter(record["findings"]).items())),
        "missed_material_findings": missed,
    }


def _independent_review(run, state):
    directory = run / "independent-review"
    if not (directory / "state.json").is_file():
        if (run / "reviewer-assessment.json").exists():
            raise ValueError("Reviewer assessment requires a recorded independent review")
        return None
    record = read_json(directory / "state.json", 128 * 1024)
    packet = read_json(directory / "workspace/packet.json", 2 * 1024 * 1024)
    digest = packet["digest"]
    if (
        state["status"] not in READY
        or packet["commit"] != state["commit"]
        or packet["base"] != state["base"]
        or packet["task_digest"] != state["task_digest"]
        or record["packet_digest"] != digest
        or _digest({k: v for k, v in packet.items() if k != "digest"}) != digest
    ):
        raise ValueError("Independent review evidence does not match verified commit")
    attempts = [
        {
            "kind": a["kind"],
            "status": a["status"],
            "failure_kind": a.get("failure_kind"),
            "backends": a.get("backends"),
            "configuration": a.get("provider_configuration"),
            "execution": a.get("execution"),
            "provider_metrics": _provider(
                a.get("provider_metrics"),
                directory / f"reviewer-{index}-evidence/model-session.json",
            ),
            "seconds": duration((a.get("process") or {}).get("seconds")),
        }
        for index, a in enumerate(record["attempts"], 1)
    ]
    result = {
        "status": record["status"],
        "packet_digest": digest,
        "attempts": attempts,
        "verdict": None,
    }
    if record["status"] == "recorded":
        report = read_json(directory / "review.json", 2 * 1024 * 1024)
        validate_response(report["response"], packet)
        if (
            not attempts
            or report["reviewer_kind"] != attempts[-1]["kind"]
            or report["commit"] != state["commit"]
            or report["packet_digest"] != digest
            or report["verdict"] != verdict(report["response"])
            or report.get("reviewer_backends") != attempts[-1]["backends"]
            or report.get("reviewer_configuration") != attempts[-1]["configuration"]
            or report.get("reviewer_metrics") != attempts[-1]["provider_metrics"]
            or report.get("reviewer_execution") != attempts[-1]["execution"]
            or _digest(report) != record["report_digest"]
        ):
            raise ValueError("Independent reviewer report is inconsistent")
        result.update(
            verdict=report["verdict"],
            reviewer_kind=report["reviewer_kind"],
            human_assessment=_reviewer_assessment(run, report, record["report_digest"]),
        )
    elif (run / "reviewer-assessment.json").exists():
        raise ValueError("Reviewer assessment requires a recorded independent review")
    return result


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
        if "provider_configuration" in session:
            signature["provider_configuration"] = session["provider_configuration"]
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
                "provider_metrics": _provider(
                    attempt.get("provider_metrics"), run / f"attempt-{i}/model-session.json"
                ),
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
            cohort["runner_dirty"]
            or not cohort["requested_model"]
            or not (
                cohort["cli_version"]
                or (
                    cohort.get("provider_configuration")
                    and cohort.get("backends", {}).get("model", {}).get("version")
                )
            )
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
        "infrastructure_blocked": measurement["reason"]
        in {
            "sandbox_preflight",
            "codex_unavailable",
            "backend_unavailable",
            "infrastructure_blocked",
        },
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
        "independent_review": _independent_review(run, state),
    }


def summarize(rows: list[dict]) -> dict:
    """Compute explicit denominators, never treating no attempts as model failures."""
    terminal = [
        r
        for r in rows
        if r["status"] in TERMINAL and r["attempt_count"] and not r.get("infrastructure_blocked")
    ]
    ready = [r for r in terminal if r["status"] in READY]
    retry = [r for r in terminal if r["attempt_count"] > 1]
    failed_gate = [
        r for r in terminal if any(a["outcome"] == "verification_failed" for a in r["attempts"])
    ]
    reviews = [r["review"] for r in ready if r["review"] is not None]
    token_rows = [
        r["tokens"]["reported_totals"] for r in rows if r["tokens"]["reported_totals"] is not None
    ]
    provider_rows = [
        a["provider_metrics"]
        for r in rows
        for a in r["attempts"]
        if a.get("provider_metrics") is not None
    ]
    reviewer_rows = [
        a for r in rows if r.get("independent_review") for a in r["independent_review"]["attempts"]
    ]

    def totals(key):
        values = [p[key] for p in provider_rows if p[key] is not None]
        return {"observed": len(values), "total": sum(values) if values else None}

    return {
        "runs": len(rows),
        "status_counts": dict(sorted(Counter(r["status"] for r in rows).items())),
        "reason_counts": dict(sorted(Counter(r["reason"] for r in rows).items())),
        "attempted_runs": sum(r["attempt_count"] > 0 for r in rows),
        "terminal_attempted_runs": len(terminal),
        "infrastructure_blocked_runs": sum(bool(r.get("infrastructure_blocked")) for r in rows),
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
        "controlled_provider": {
            "attempts_observed": len(provider_rows),
            "usage_complete_attempts": sum(p["usage_complete"] for p in provider_rows),
            **{
                key: totals(key)
                for key in (
                    "model_calls",
                    "tool_calls",
                    "rejected_tool_calls",
                    "reserved_cost_micros",
                    "observed_input_tokens",
                    "observed_output_tokens",
                )
            },
        },
        "independent_review": {
            "attempts_by_kind": dict(sorted(Counter(a["kind"] for a in reviewer_rows).items())),
            "infrastructure_blocked": sum(
                a["failure_kind"] == "infrastructure_blocked" for a in reviewer_rows
            ),
            "verdicts": dict(
                sorted(
                    Counter(
                        r["independent_review"]["verdict"]
                        for r in rows
                        if r.get("independent_review")
                        and r["independent_review"]["verdict"] is not None
                    ).items()
                )
            ),
            "by_provider": _reviewer_cohorts(rows),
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


def _reviewer_cohorts(rows):
    """Do not pool an external or fixture assessment with a live reviewer."""
    groups = defaultdict(list)
    for row in rows:
        review = row.get("independent_review")
        if not review:
            continue
        for index, attempt in enumerate(review["attempts"], 1):
            identity = {
                key: attempt[key] for key in ("kind", "backends", "configuration", "execution")
            }
            execution = attempt["execution"] or {}
            if attempt["kind"] == "live" and (
                not execution.get("requested_model") or execution.get("runner_dirty") is not False
            ):
                identity["exploratory_run"] = row["branch"]
            identity.update(
                base=row["base"],
                profile=row["profile"],
                implementation_evidence_kind=row["cohort"]["evidence_kind"],
            )
            result = (
                review["verdict"]
                if index == len(review["attempts"]) and attempt["status"] == "recorded"
                else None
            )
            assessment = review.get("human_assessment") if result is not None else None
            groups[json.dumps(identity, sort_keys=True)].append((attempt, result, assessment))
    output = []
    for key, observations in sorted(groups.items()):
        measured = [
            a["provider_metrics"] for a, _, _ in observations if a["provider_metrics"] is not None
        ]
        totals = {}
        for field in (
            "model_calls",
            "observed_input_tokens",
            "observed_output_tokens",
            "reserved_cost_micros",
            "soft_ai_credits",
        ):
            values = [p[field] for p in measured if p[field] is not None]
            totals[field] = {"observed": len(values), "total": sum(values) if values else None}
        assessed = [a for _, _, a in observations if a is not None]
        findings = Counter()
        for a in assessed:
            findings.update(a["finding_assessments"])
        missed = [
            a["missed_material_findings"]
            for a in assessed
            if a["missed_material_findings"] is not None
        ]
        output.append(
            {
                "human_calibration": {
                    "review_reports_assessed": len(assessed),
                    "criterion_agreement": _rate(
                        sum(a["criterion_agreement"]["numerator"] for a in assessed),
                        sum(a["criterion_agreement"]["denominator"] for a in assessed),
                    ),
                    "reviewer_abstentions": sum(a["reviewer_abstentions"] for a in assessed),
                    "human_unassessed_criteria": sum(
                        a["human_unassessed_criteria"] for a in assessed
                    ),
                    "finding_assessments": dict(sorted(findings.items())),
                    "missed_material_findings": {
                        "reports_observed": len(missed),
                        "total": sum(missed) if missed else None,
                    },
                },
                "identity": json.loads(key),
                "attempts": len(observations),
                "statuses": dict(sorted(Counter(a["status"] for a, _, _ in observations).items())),
                "verdicts": dict(
                    sorted(Counter(v for _, v, _ in observations if v is not None).items())
                ),
                "seconds": _sample(a["seconds"] for a, _, _ in observations),
                "provider_metrics": totals,
            }
        )
    return output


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


def compare_backends(rows):
    """Pair exact cases on the same recorded environment; never impute missing trials."""
    environments = defaultdict(lambda: defaultdict(list))
    excluded = []
    for row in rows:
        identity = row["cohort"]
        if (
            identity["evidence_kind"] not in ("live", "fixture")
            or identity.get("runner_dirty")
            or identity.get("exploratory_run")
            or not identity.get("requested_model")
            or not identity.get("backends")
            or (
                identity["evidence_kind"] == "live"
                and any(
                    not identity["backends"].get(role, {}).get("version")
                    for role in ("model", "isolation")
                )
            )
        ):
            excluded.append(row["branch"])
            continue
        shared = {
            k: identity[k] for k in ("evidence_kind", "base", "profile", "host", "runner_revision")
        }
        backend = {k: v for k, v in identity.items() if k not in shared and k != "runner_dirty"}
        environments[json.dumps(shared, sort_keys=True)][
            json.dumps(backend, sort_keys=True)
        ].append(row)

    comparisons = []
    unmatched = []
    for shared, configs in sorted(environments.items()):
        environment = json.loads(shared)
        if len(configs) == 1:
            unmatched.append(
                {
                    "environment": environment,
                    "configuration": json.loads(next(iter(configs))),
                    "branches": [r["branch"] for r in next(iter(configs.values()))],
                }
            )
        for left, right in combinations(sorted(configs), 2):
            by_case = defaultdict(lambda: [[], []])
            for index, key in enumerate((left, right)):
                for row in configs[key]:
                    by_case[(row["task_id"], row["task_digest"])][index].append(row)
            cases = []
            for (task_id, digest), (a, b) in sorted(by_case.items()):
                metrics = [summarize(group) if group else None for group in (a, b)]
                cases.append(
                    {
                        "task_id": task_id,
                        "task_digest": digest,
                        "matched": bool(a and b),
                        "outcome_comparable": all(
                            m and m["terminal_attempted_runs"] for m in metrics
                        ),
                        "metrics": metrics,
                    }
                )
            comparisons.append(
                {
                    "environment": environment,
                    "configurations": [json.loads(left), json.loads(right)],
                    "cases": cases,
                }
            )
    return {
        "excluded_branches": excluded,
        "unpaired_configurations": unmatched,
        "pairs": comparisons,
    }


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
        "backend_comparison": compare_backends(rows),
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
        controlled = metrics["controlled_provider"]
        lines.append(
            f"- Infrastructure-blocked runs excluded from outcome denominators: {metrics['infrastructure_blocked_runs']}."
        )
        if controlled["attempts_observed"]:
            lines.append(
                f"- Controlled requested turns: {controlled['model_calls']['total']}; tools: {controlled['tool_calls']['total']}; rejected: {controlled['rejected_tool_calls']['total']}; complete usage: {controlled['usage_complete_attempts']}/{controlled['attempts_observed']} attempts."
            )
            lines.append(
                f"- Reserved cost (USD microdollars, not billing): {controlled['reserved_cost_micros']['total']}; see JSON for partial observed token totals."
            )
        independent = metrics["independent_review"]
        if independent["attempts_by_kind"]:
            lines.append(
                f"- Independent reviewer attempts: {independent['attempts_by_kind']}; verdicts: {independent['verdicts'] or 'N/A'}; separate reviewer cohorts in JSON."
            )
        for reviewer in independent["by_provider"]:
            calibration = reviewer["human_calibration"]
            if not calibration["review_reports_assessed"]:
                continue
            agreement = calibration["criterion_agreement"]
            lines.append(
                f"- Human reviewer calibration ({reviewer['identity']['kind']}, "
                f"{calibration['review_reports_assessed']} reports): "
                f"{agreement['numerator']}/{agreement['denominator']} agreeing criteria; "
                f"{calibration['reviewer_abstentions']} reviewer abstentions; "
                f"findings: {calibration['finding_assessments'] or 'none'}; "
                f"missed material findings: {calibration['missed_material_findings']['total']} "
                f"(n={calibration['missed_material_findings']['reports_observed']})."
            )
        review = metrics["human_review"]
        lines.append(
            f"- Human review: {review['reviewed']}/{review['review_ready']} verified runs; decisions: {review['decisions'] or 'N/A'}."
        )
        lines.append("")
    comparison = report["backend_comparison"]
    lines += [
        "## Matched backend cases",
        "",
        "Only exact case digests on the same base, runner revision, recorded host, profile and evidence kind are paired. Infrastructure blocks and incomplete trials do not supply outcome denominators.",
        "",
    ]
    for pair in comparison["pairs"]:
        lines.append(
            f"### {pair['environment']['evidence_kind']} / {pair['environment']['base'][:12]}"
        )
        for label, config in zip(("A", "B"), pair["configurations"]):
            lines.append(
                f"- {label}: {config['requested_model']} / {config['backends']['model']['name']} / {config['backends']['isolation']['name']} (full versions and settings in JSON)."
            )
        lines += [
            "",
            "| Case (digest) | A first / eventual | B first / eventual | Outcome comparable |",
            "| --- | --- | --- | --- |",
        ]
        for case in pair["cases"]:

            def outcomes(metrics):
                if metrics is None:
                    return "missing"
                return " / ".join(
                    f"{r['numerator']}/{r['denominator']}" if r["denominator"] else "N/A"
                    for r in (metrics["first_attempt_success"], metrics["eventual_success"])
                )

            a, b = (outcomes(m) for m in case["metrics"])
            lines.append(
                f"| {case['task_id']} ({case['task_digest'][:8]}) | {a} | {b} | {'yes' if case['outcome_comparable'] else 'no'} |"
            )
        lines.append("")
    if not comparison["pairs"]:
        lines += ["No eligible pair of distinct backend configurations in selected runs.", ""]
    lines.append(
        f"Unpaired configurations: {len(comparison['unpaired_configurations'])}; excluded branches: {len(comparison['excluded_branches'])}. See JSON for case-level metrics and human reviewer calibration."
    )
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", action="append", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        runs = [run.resolve() for run in args.run_dir]
        output = args.output_dir.resolve()
        if output.is_relative_to(Path(__file__).resolve().parents[1]):
            raise ValueError("report output must be outside the repository")
        if any(output.is_relative_to(run) or run.is_relative_to(output) for run in runs):
            raise ValueError("output directory must be separate from run directories")
        report = make_report(runs)
        output.mkdir(parents=True, exist_ok=False, mode=0o700)
        (output / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        (output / "report.md").write_text(_render(report), encoding="utf-8")
        print(f"Measured {len(report['runs'])} run(s); report: {output / 'report.md'}")
        return 0
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f"Cannot measure selected runs: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
