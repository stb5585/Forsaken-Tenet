"""Turn repository-health evidence into a read-only, human-reviewed intake snapshot."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

from tools import repo_health
from tools.agent_task_contract import (
    allowed_edit,
    maintenance_evidence,
    read_json,
    task_digest,
    validate_task,
)
from tools.repo_health_checks import Finding

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_VERSION = 1
MAX_REPORT_BYTES = 10 * 1024 * 1024
SCOPES = ("master", "review", "local")
CHECK_STATES = ("passed", "advisory", "failed", "incomplete")
FINDING_FIELDS = ("id", "code", "severity", "path", "subject", "detail", "remediation", "lines")
CHANGE_ORDER = {"escalated": 0, "new": 1, "uncompared": 2, "deescalated": 3, "persistent": 4}
DRAFT_CODES = {"doc.link", "doc.path_candidate"}


def validate_report(report: dict) -> dict:
    """Validate the evidence envelope and verify stable finding identities, not its authenticity."""
    if (
        not isinstance(report, dict)
        or type(report.get("schema_version")) is not int
        or report["schema_version"] != repo_health.SCHEMA_VERSION
        or not isinstance(report.get("revision"), str)
        or not re.fullmatch(r"[0-9a-f]{40}", report["revision"])
        or type(report.get("working_tree_dirty")) is not bool
        or not isinstance(report.get("as_of_utc"), str)
        or not isinstance(report.get("checks"), dict)
        or not report["checks"]
        or any(
            not isinstance(key, str) or not key or value not in CHECK_STATES
            for key, value in report["checks"].items()
        )
        or not isinstance(report.get("metrics"), dict)
        or not isinstance(report.get("findings"), list)
    ):
        raise ValueError(
            "expected a repository-health v1 report with revision, checks and findings"
        )
    if date.fromisoformat(report["as_of_utc"]).isoformat() != report["as_of_utc"]:
        raise ValueError("audit date must be YYYY-MM-DD")

    ids = set()
    errors = 0
    for item in report["findings"]:
        if (
            not isinstance(item, dict)
            or any(key not in item for key in FINDING_FIELDS)
            or any(not isinstance(item[key], str) or not item[key] for key in FINDING_FIELDS[:-1])
            or item["severity"] not in ("error", "advisory")
            or not isinstance(item["lines"], list)
            or any(type(line) is not int or line <= 0 for line in item["lines"])
        ):
            raise ValueError("malformed repository-health finding")
        expected = Finding(
            item["code"],
            item["severity"],
            item["path"],
            item["subject"],
            item["detail"],
            item["remediation"],
            tuple(item["lines"]),
        ).to_record()["id"]
        if item["id"] != expected or expected in ids:
            raise ValueError("invalid or duplicate stable finding identity")
        ids.add(expected)
        errors += item["severity"] == "error"
    advisories = len(ids) - errors
    counts = report.get("counts")
    if (
        not isinstance(counts, dict)
        or type(counts.get("errors")) is not int
        or type(counts.get("advisories")) is not int
        or counts != {"errors": errors, "advisories": advisories}
        or report.get("status") != ("failed" if errors else "attention" if advisories else "clean")
        or (
            ("failed" in report["checks"].values() or "incomplete" in report["checks"].values())
            and not errors
        )
    ):
        raise ValueError("audit status, check outcomes or finding counts are inconsistent")
    return report


def load_report(path: Path) -> dict:
    """Load bounded JSON using the same duplicate-key guard as task preparation."""
    return validate_report(read_json(path, MAX_REPORT_BYTES))


def complete_clean(report: dict) -> bool:
    """Clean means an unchanged checkout, not necessarily a passing audit."""
    return (
        not report["working_tree_dirty"]
        and set(report["checks"]) == set(repo_health.CHECK_NAMES)
        and "incomplete" not in report["checks"].values()
    )


def _draft_path(item: dict) -> str | None:
    """Draft only an exact, ordinary owner Markdown path; never broaden scope."""
    if item["code"] not in DRAFT_CODES or not item["path"].startswith("docs/"):
        return None
    if not item["path"].endswith(".md"):
        return None
    try:
        return allowed_edit(item["path"])
    except ValueError:
        return None


def route(item: dict) -> tuple[str, str]:
    """Route known observation families; unknown findings require human review."""
    code = item["code"]
    if code in {"audit.incomplete", "doc.unreadable", "doc.semantic_authority", "source.dev_parse"}:
        return (
            "repair_evidence",
            "Repair the audit input and rerun; do not infer a repair from partial evidence.",
        )
    if code == "doc.link" and _draft_path(item):
        return (
            "documentation",
            "Verify the intended link target before drafting a one-document repair.",
        )
    if code == "doc.path_candidate":
        return (
            "investigate_path",
            "Establish whether the reference is stale, optional, local or historical.",
        )
    if code == "doc.semantic_drift":
        return (
            "reconcile_contract",
            "Compare the source authority and owner contract; do not change behavior to pass.",
        )
    if code.startswith("plan."):
        return (
            "plan_review",
            "Ask the owner to verify status, acceptance or supersession; age is not inactivity.",
        )
    if code in {"source.marker", "source.consumer_candidate"}:
        return (
            "investigate_source",
            "Trace behavior and consumers with tests; do not delete code or implement a TODO on inference.",
        )
    if code.startswith("assets."):
        return (
            "asset_review",
            "Inspect the measured budget and provenance; no asset or budget change is authorized.",
        )
    if code.startswith("metadata."):
        return (
            "release_review",
            "Reconcile release/save declarations with their authority; no release or migration is authorized.",
        )
    if code == "architecture.gate":
        return (
            "architecture_review",
            "Inspect the dependency diagnostic and owner contract; do not relax architecture policy.",
        )
    if code == "context.gate":
        return (
            "context_review",
            "Inspect the required navigation or import contract; governance edits need separate review.",
        )
    return (
        "owner_review",
        "Review the exact observation and obtain any necessary domain approval before proposing a task.",
    )


def compare_evidence(current: dict, previous: dict | None, prior_error: str | None = None) -> dict:
    """Never claim disappearance or novelty from incomplete, dirty or incompatible snapshots."""
    if not complete_clean(current):
        return {
            "status": "unavailable",
            "reason": "Current evidence is dirty, incomplete or has an unsupported check inventory.",
        }
    if prior_error:
        return {"status": "unavailable", "reason": prior_error}
    if previous is None:
        return {
            "status": "unavailable",
            "reason": "No previous report supplied; novelty is unknown.",
        }
    if not complete_clean(previous):
        return {
            "status": "unavailable",
            "reason": "Previous evidence is dirty, incomplete or has an unsupported check inventory.",
        }
    if previous["as_of_utc"] > current["as_of_utc"]:
        return {
            "status": "unavailable",
            "reason": "Previous report is dated after current evidence.",
        }
    try:
        result = repo_health.compare(current, previous)
    except ValueError as error:
        return {"status": "unavailable", "reason": str(error)}
    if result["status"] != "compared":
        return {"status": "unavailable", "reason": result["reason"]}
    return {
        "status": "compared",
        "previous_revision": previous["revision"],
        "absent_from_current": result["resolved"],
    }


def _draft_blocker(item: dict, report: dict, scope: str) -> str | None:
    if scope == "review":
        return "PR or non-master review evidence is not eligible for an autonomous-task draft."
    if not complete_clean(report):
        return "A complete audit from a clean current master checkout is required."
    if _draft_path(item) is None:
        return "Only individually verified, unprotected documentation link/path findings support drafts."
    if any(f["severity"] == "error" and f["id"] != item["id"] for f in report["findings"]):
        return "Other blocking findings would prevent the existing full maintenance verification gate from passing."
    return None


def intake(
    current: dict,
    previous: dict | None = None,
    *,
    scope: str = "local",
    prior_error: str | None = None,
) -> dict:
    """Rank and deduplicate a snapshot by stable finding identity, without selecting work."""
    validate_report(current)
    if previous is not None:
        validate_report(previous)
    if scope not in SCOPES:
        raise ValueError("invalid intake scope")
    comparison = compare_evidence(current, previous, prior_error)
    old = (
        {f["id"]: f for f in previous["findings"]}
        if comparison["status"] == "compared" and previous is not None
        else {}
    )
    candidates = []
    for item in current["findings"]:
        if comparison["status"] != "compared":
            change = "uncompared"
        elif item["id"] not in old:
            change = "new"
        elif old[item["id"]]["severity"] == item["severity"]:
            change = "persistent"
        else:
            change = "escalated" if item["severity"] == "error" else "deescalated"
        priority = (
            "blocking"
            if item["severity"] == "error"
            else "watch" if change == "persistent" else "review"
        )
        lane, reason = route(item)
        blocker = _draft_blocker(item, current, scope)
        candidates.append(
            {
                "id": item["id"],
                "priority": priority,
                "change": change,
                "route": lane,
                "review_action": reason,
                "draft": {
                    "status": "requires_human_confirmation" if blocker is None else "not_eligible",
                    "reason": blocker
                    or "Confirm a real documentation defect and recheck clean current master.",
                },
                "finding": item,
            }
        )
    candidates.sort(
        key=lambda c: (
            ("blocking", "review", "watch").index(c["priority"]),
            CHANGE_ORDER[c["change"]],
            c["id"],
        )
    )
    return {
        "schema_version": SCHEMA_VERSION,
        "scope": scope,
        "revision": current["revision"],
        "as_of_utc": current["as_of_utc"],
        "report_digest": task_digest(current),
        "previous_report_digest": task_digest(previous) if previous is not None else None,
        "complete_clean_evidence": complete_clean(current),
        "audit_status": current["status"],
        "comparison": comparison,
        "counts": {
            key: sum(c["priority"] == key for c in candidates)
            for key in ("blocking", "review", "watch")
        },
        "candidates": candidates,
    }


def summary(snapshot: dict) -> str:
    """Render bounded, non-executable review guidance; findings are untrusted data."""
    escape = repo_health._escape
    counts = snapshot["counts"]
    comparison = snapshot["comparison"]
    lines = [
        "# Maintenance intake and triage",
        "",
        f"Scope: **{snapshot['scope']}** · revision: `{snapshot['revision']}` · UTC: {snapshot['as_of_utc']}",
        f"Complete clean-checkout evidence: **{snapshot['complete_clean_evidence']}** · audit status: **{snapshot['audit_status']}**",
        "",
        f"**{counts['blocking']} blocking · {counts['review']} review · {counts['watch']} watch.**",
        "",
        "Review order is not roadmap priority or approval. No task has been selected, executed, or published.",
        "",
    ]
    if comparison["status"] == "compared":
        lines.append(
            f"Compared with `{comparison['previous_revision']}`: "
            f"{len(comparison['absent_from_current'])} prior observations absent from this snapshot. "
            "Absence is not proof of a fix or authorization to close work."
        )
    else:
        lines.append(f"Comparison unavailable: {escape(comparison['reason'])}")
    lines.extend(
        [
            "",
            "| Priority / change | Finding / location | Review route and next step | Draft |",
            "| --- | --- | --- | --- |",
        ]
    )
    for candidate in snapshot["candidates"][:50]:
        item = candidate["finding"]
        location = item["path"] + (":" + ",".join(map(str, item["lines"])) if item["lines"] else "")
        lines.append(
            f"| {candidate['priority']} / {candidate['change']} | {escape(candidate['id'])} — "
            f"{escape(location)} | {escape(candidate['route'])}: {escape(candidate['review_action'])} | "
            f"{escape(candidate['draft']['reason'])} |"
        )
    if not snapshot["candidates"]:
        lines.append("| — | — | No current observations. | — |")
    elif len(snapshot["candidates"]) > 50:
        lines.append(
            f"\nShowing 50 of {len(snapshot['candidates'])} candidates; see intake.json for all findings."
        )
    lines.extend(
        [
            "",
            "Read the original report.json for evidence. Only a confirmed documentation defect may be drafted; "
            "all changes require owner approval. This snapshot is not an issue tracker or executable task manifest.",
            "",
        ]
    )
    return "\n".join(lines)


def draft_task(root: Path, report_path: Path, finding_id: str) -> dict:
    """Draft a selected documentation defect after rechecking the actual clean master evidence."""
    report = load_report(report_path)
    selected = next((item for item in report["findings"] if item["id"] == finding_id), None)
    if selected is None:
        raise ValueError("selected finding is absent from the supplied report")
    blocker = _draft_blocker(selected, report, "local")
    if blocker:
        raise ValueError(blocker)
    root = root.resolve()
    upstream = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "refs/remotes/origin/master"],
        check=True,
        capture_output=True,
        text=True,
        timeout=15,
    ).stdout.strip()
    actual, _ = repo_health.audit(root, date.fromisoformat(report["as_of_utc"]))
    if (
        upstream != report["revision"]
        or actual["revision"] != report["revision"]
        or not complete_clean(actual)
        or actual["checks"] != report["checks"]
        or task_digest(sorted(actual["findings"], key=lambda f: f["id"]))
        != task_digest(sorted(report["findings"], key=lambda f: f["id"]))
    ):
        raise ValueError(
            "report does not match a freshly audited clean checkout at local origin/master; refresh master and rerun"
        )
    path = _draft_path(selected)
    if path is None or not (root / path).is_file() or (root / path).is_symlink():
        raise ValueError("draft path must be an existing regular unprotected owner document")
    mode = subprocess.run(
        ["git", "-C", str(root), "ls-tree", upstream, "--", path],
        check=True,
        capture_output=True,
        text=True,
        timeout=15,
    ).stdout.split()
    if not mode or mode[0] != "100644":
        raise ValueError("draft path must be a tracked nonexecutable Markdown file")
    goal = (
        "Verify and repair the selected broken local documentation link."
        if selected["code"] == "doc.link"
        else "Verify and clarify the selected confirmed stale documentation path reference."
    )
    task = {
        "version": 1,
        "id": "maint-" + finding_id.rsplit(":", 1)[1],
        "title": "Reconcile selected documentation reference",
        "goal": goal,
        "source": {"kind": "maintenance", "reference": finding_id},
        "acceptance": [
            "Confirm the selected observation against the current repository and identify the intended reference.",
            "Reconcile only the confirmed stale or broken reference in the allowed document; preserve its intended guidance.",
            "Rerun the repository maintenance audit and verify the selected finding is absent without relaxing any gate.",
        ],
        "non_goals": [
            "No gameplay, runtime, save, asset, release, architecture, budget or verification policy changes.",
            "Do not remove correct optional, local or historical guidance merely to silence an advisory; stop if the premise is false.",
            "No changes outside the exact allowed Markdown file.",
        ],
        "context": [path, "docs/REPOSITORY_MAINTENANCE.md"],
        "allowed_paths": [path],
        "verification": {"profile": "docs", "tests": [], "runtime_scenarios": []},
        "limits": {
            "attempts": 2,
            "agent_seconds": 300,
            "verification_seconds": 600,
            "changed_lines": 50,
        },
    }
    validate_task(task)
    maintenance_evidence(task, report_path, upstream)
    return task


def main(argv=None) -> int:
    """Write new intake artifacts, or a specifically requested unapproved task draft."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    triage = commands.add_parser("triage", help="Create a sorted review snapshot from an audit")
    triage.add_argument("--report", required=True, type=Path)
    triage.add_argument("--previous", type=Path)
    triage.add_argument("--scope", choices=SCOPES, default="local")
    triage.add_argument("--output-dir", required=True, type=Path)
    draft = commands.add_parser("draft", help="Draft a single confirmed doc finding; never execute")
    draft.add_argument("--report", required=True, type=Path)
    draft.add_argument("--finding", required=True)
    draft.add_argument(
        "--confirm-doc-drift",
        action="store_true",
        required=True,
        help="Human has verified the reference is genuinely broken or stale",
    )
    draft.add_argument(
        "--output", required=True, type=Path, help="New JSON file outside the checkout"
    )
    args = parser.parse_args(argv)
    try:
        if args.command == "triage":
            current = load_report(args.report)
            previous = None
            prior_error = None
            if args.previous:
                try:
                    previous = load_report(args.previous)
                except (OSError, ValueError) as error:
                    prior_error = f"Previous report unavailable: {error}"
            snapshot = intake(current, previous, scope=args.scope, prior_error=prior_error)
            args.output_dir.mkdir(parents=True, exist_ok=False)
            (args.output_dir / "intake.json").write_text(
                json.dumps(snapshot, indent=2) + "\n", encoding="utf-8"
            )
            (args.output_dir / "triage.md").write_text(summary(snapshot), encoding="utf-8")
            print(f"Maintenance intake: {snapshot['counts']}; review artifacts: {args.output_dir}")
        else:
            if args.output.resolve().is_relative_to(ROOT.resolve()):
                raise ValueError("task draft must be outside the checkout")
            task = draft_task(ROOT, args.report, args.finding)
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(json.dumps(task, indent=2) + "\n")
            print(
                f"Unapproved task draft: {args.output}. Review scope and use the existing approval workflow."
            )
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"Maintenance intake could not produce evidence: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
