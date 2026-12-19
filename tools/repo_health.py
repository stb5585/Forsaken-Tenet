"""Run a read-only repository maintenance audit and write actionable evidence."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path
from tokenize import TokenError

from tools import check_agent_context, check_asset_budget, check_dependencies, check_doc_drift
from tools.repo_health_checks import (
    Finding,
    documentation,
    execution_plans,
    release_metadata,
    source_review,
)

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_VERSION = 1
CHECK_NAMES = (
    "context",
    "architecture",
    "documentation",
    "release_metadata",
    "semantic_documentation",
    "execution_plans",
    "assets",
    "source_review",
)
PLAN_REVIEW_DAYS = 30
ASSET_HEADROOM_BYTES = 1024 * 1024
# Numeric counters whose differences have a useful meaning across reports.
TREND_METRICS = (
    "markdown_documents",
    "local_markdown_links",
    "semantic_claims_checked",
    "semantic_claims_passed",
    "active_plans",
    "completed_plans",
    "runtime_modules",
    "internal_edges",
    "eager_edges",
    "eager_cyclic_edges",
    "all_scope_components",
    "largest_cycle",
    "review_markers",
    "asset_bytes",
    "asset_headroom_bytes",
)


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, text=True, timeout=15
    ).stdout


def checkout_inventory(root: Path) -> tuple[dict, list[str]]:
    """Get Git identity and tracked plus nonignored new paths, without modifying the worktree."""
    identity = {
        "revision": _git(root, "rev-parse", "HEAD").strip(),
        "working_tree_dirty": bool(_git(root, "status", "--porcelain")),
    }
    files = sorted(
        set(_git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0"))
        - {""}
    )
    return identity, files


def _gate_findings(code: str, authority: str, messages: list[str], root: Path) -> list[Finding]:
    findings = []
    for message in messages:
        message = message.replace(str(root) + "/", "")
        location = re.match(r"^([^:\n]+):(\d+):\s*(.+)$", message)
        path, lines, subject = (
            (location[1], (int(location[2]),), location[3])
            if location
            else (authority, (), message)
        )
        findings.append(
            Finding(
                code,
                "error",
                path,
                subject,
                message,
                f"Address the existing gate diagnostic; see {authority}.",
                lines,
            )
        )
    return findings


def _architecture(
    root: Path, inventory: check_dependencies.Inventory
) -> tuple[list[Finding], dict, dict]:
    report = check_dependencies.make_report(inventory)
    messages = list(report["errors"])
    try:
        baseline = check_dependencies.load_baseline(root / check_dependencies.BASELINE_PATH)
    except (OSError, ValueError) as error:
        messages.append(f"{check_dependencies.BASELINE_PATH}: {error}")
    else:
        messages.extend(
            check_dependencies.cycle_errors(
                set(report["eager_cycle_edges"]), report["all_scope_components"], baseline
            )
        )
    components = report["all_scope_components"]
    metrics = {
        "runtime_modules": report["module_count"],
        "internal_edges": report["internal_edge_count"],
        "eager_edges": report["eager_internal_edge_count"],
        "eager_cyclic_edges": len(report["eager_cycle_edges"]),
        "all_scope_components": len(components),
        "largest_cycle": max(map(len, components), default=0),
        "cycle_sizes": sorted(map(len, components), reverse=True),
        "runtime_layer_counts": report["modules_by_layer"],
    }
    return (
        _gate_findings("architecture.gate", "docs/ARCHITECTURE.md", messages, root),
        metrics,
        report,
    )


def _assets(root: Path) -> tuple[list[Finding], dict]:
    # Reuse the exact asset-budget policy and scan, including its suffix exemptions.
    budget = check_asset_budget.load_budget(root / "tools/asset_budget.json")
    relative = budget.asset_root.relative_to(check_asset_budget.REPOSITORY_ROOT)
    asset_root = (root / relative).resolve()
    if not asset_root.is_relative_to(root):
        raise ValueError("asset budget root escapes checkout")
    budget = replace(budget, asset_root=asset_root)
    result = check_asset_budget.check_budget(budget)
    headroom = budget.total_limit_bytes - result.total_bytes
    findings = []
    for path, size in result.oversized_files:
        name = path.relative_to(root).as_posix()
        findings.append(
            Finding(
                "assets.per_file",
                "error",
                name,
                name,
                f"{size:,} bytes exceeds {budget.per_file_limit_bytes:,} byte file limit.",
                "Reduce the file size or seek an explicit budget decision.",
            )
        )
    if headroom < 0:
        findings.append(
            Finding(
                "assets.total",
                "error",
                "tools/asset_budget.json",
                "total",
                f"Asset budget exceeded by {-headroom:,} bytes.",
                "Reduce asset size or seek an explicit budget decision.",
            )
        )
    elif headroom <= ASSET_HEADROOM_BYTES:
        findings.append(
            Finding(
                "assets.headroom",
                "advisory",
                "tools/asset_budget.json",
                "total",
                f"Only {headroom:,} bytes remain before the existing asset-size gate.",
                "Measure planned asset additions and review source/runtime art separation; do not raise the limit automatically.",
            )
        )
    return findings, {
        "asset_files": result.file_count,
        "asset_bytes": result.total_bytes,
        "asset_limit_bytes": budget.total_limit_bytes,
        "asset_headroom_bytes": headroom,
    }


def audit(root: Path, as_of: date) -> tuple[dict, dict | None]:
    """Collect independent observations, retaining partial evidence on an incomplete check."""
    root = root.resolve()
    identity, files = checkout_inventory(root)
    findings: list[Finding] = []
    metrics: dict = {}
    checks: dict = {}
    dependency_report = None
    inventory = None

    def run(name, collector):
        try:
            observed, values = collector()
        except (OSError, ValueError, SyntaxError, KeyError, TypeError, TokenError) as error:
            findings.append(
                Finding(
                    "audit.incomplete",
                    "error",
                    name,
                    name,
                    f"Check could not complete: {type(error).__name__}: {error}",
                    "Repair the input or checkout and rerun; no pass is implied.",
                )
            )
            checks[name] = "incomplete"
        else:
            findings.extend(observed)
            metrics.update(values)
            checks[name] = (
                "failed"
                if any(f.severity == "error" for f in observed)
                else "advisory" if observed else "passed"
            )

    def context():
        messages = check_agent_context.check_navigation(
            root
        ) + check_agent_context.check_contract_imports(root)
        return _gate_findings("context.gate", "AGENTS.md", messages, root), {}

    def architecture():
        nonlocal inventory, dependency_report
        inventory = check_dependencies.scan(root)
        observed, values, dependency_report = _architecture(root, inventory)
        return observed, values

    def source():
        if inventory is None:
            raise ValueError("dependency inventory unavailable")
        return source_review(root, files, inventory)

    collectors = {
        "context": context,
        "architecture": architecture,
        "documentation": lambda: documentation(root, files),
        "release_metadata": lambda: release_metadata(root),
        "semantic_documentation": lambda: check_doc_drift.collect(root),
        "execution_plans": lambda: execution_plans(root, files, as_of, PLAN_REVIEW_DAYS),
        "assets": lambda: _assets(root),
        "source_review": source,
    }
    if set(collectors) != set(CHECK_NAMES):
        raise ValueError(
            "maintenance collector inventory differs from the declared check inventory"
        )
    for name in CHECK_NAMES:
        run(name, collectors[name])
    # A syntactically incomplete inventory cannot prove a finding disappeared.
    if inventory is not None and inventory.errors:
        checks["architecture"] = "incomplete"
    if metrics.get("development_import_scan_incomplete"):
        checks["source_review"] = "incomplete"
    if any(f.code == "doc.unreadable" for f in findings):
        checks["documentation"] = "incomplete"
    if any(f.code == "doc.semantic_authority" for f in findings):
        checks["semantic_documentation"] = "incomplete"
    # De-duplicate gate diagnostics with the same stable identity, preserving all source lines.
    records = {}
    for finding in findings:
        record = finding.to_record()
        if record["id"] in records:
            record["lines"] = tuple(
                sorted(set(record["lines"]) | set(records[record["id"]]["lines"]))
            )
        records[record["id"]] = record
    ordered = sorted(
        records.values(),
        key=lambda x: (x["severity"] != "error", x["code"], x["path"], x["subject"]),
    )
    errors = sum(f["severity"] == "error" for f in ordered)
    advisories = len(ordered) - errors
    return {
        "schema_version": SCHEMA_VERSION,
        **identity,
        "as_of_utc": as_of.isoformat(),
        "status": "failed" if errors else "attention" if advisories else "clean",
        "checks": checks,
        "counts": {"errors": errors, "advisories": advisories},
        "metrics": metrics,
        "findings": ordered,
        "comparison": None,
    }, dependency_report


def compare(report: dict, previous: dict) -> dict:
    """Compare stable findings and measured counters without treating partial scans as resolution."""
    if (
        not isinstance(previous, dict)
        or type(previous.get("schema_version")) is not int
        or previous["schema_version"] != SCHEMA_VERSION
    ):
        raise ValueError("previous report must have the same schema_version")
    for required in ("revision", "checks", "metrics", "findings"):
        if required not in previous:
            raise ValueError(f"previous report missing {required}")
    if not isinstance(previous["revision"], str) or not previous["revision"]:
        raise ValueError("previous report has invalid revision")
    if not isinstance(previous["checks"], dict) or set(previous["checks"]) != set(report["checks"]):
        raise ValueError("previous report has a different check inventory")
    if not isinstance(previous["metrics"], dict) or not isinstance(previous["findings"], list):
        raise ValueError("previous report has invalid metrics/findings")
    old = {}
    for finding in previous["findings"]:
        if (
            not isinstance(finding, dict)
            or not isinstance(finding.get("id"), str)
            or finding.get("severity") not in {"error", "advisory"}
            or finding["id"] in old
        ):
            raise ValueError("previous report has invalid or duplicate finding identity")
        old[finding["id"]] = finding
    if "incomplete" in (*previous["checks"].values(), *report["checks"].values()):
        return {
            "previous_revision": previous["revision"],
            "status": "unavailable",
            "reason": "An audit check was incomplete; no resolution is inferred.",
        }
    new = {finding["id"]: finding for finding in report["findings"]}
    shared = set(new) & set(old)
    return {
        "previous_revision": previous["revision"],
        "status": "compared",
        "new": sorted(set(new) - set(old)),
        "resolved": sorted(set(old) - set(new)),
        "resolved_findings": [old[i] for i in sorted(set(old) - set(new))],
        "persistent": sorted(i for i in shared if new[i]["severity"] == old[i]["severity"]),
        "severity_changed": sorted(i for i in shared if new[i]["severity"] != old[i]["severity"]),
        "metric_deltas": {
            key: report["metrics"][key] - previous["metrics"][key]
            for key in TREND_METRICS
            if type(report["metrics"].get(key)) is int and type(previous["metrics"].get(key)) is int
        },
    }


def _escape(value) -> str:
    """Keep report content in a bounded Markdown cell; repository strings are not markup."""
    text = str(value)
    if len(text) > 800:
        text = text[:800] + "… (see full report)"
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("|", "&#124;")
        .replace("\n", " ")
        .replace("\r", " ")
        .replace("`", "&#96;")
        .replace("[", "&#91;")
        .replace("]", "&#93;")
    )


def summary(report: dict) -> str:
    """Render a bounded, actionable human-readable view of the full JSON report."""
    counts = report["counts"]
    lines = [
        "# Repository health audit",
        "",
        f"Revision: `{report['revision']}` · UTC date: {report['as_of_utc']}"
        f" · dirty checkout: {report['working_tree_dirty']}",
        "",
        f"**{report['status'].upper()}** — {counts['errors']} errors, {counts['advisories']} advisory findings.",
        "",
        "| Check | Outcome |",
        "| --- | --- |",
    ]
    lines.extend(f"| {_escape(name)} | {state} |" for name, state in report["checks"].items())
    compare_result = report["comparison"]
    if compare_result:
        lines.extend(
            [
                "",
                "## Since previous report",
                "",
                f"Previous revision: `{_escape(compare_result['previous_revision'])}`",
            ]
        )
        if compare_result["status"] == "compared":
            lines.append(
                f"{len(compare_result['new'])} new, {len(compare_result['resolved'])} resolved, "
                f"{len(compare_result['persistent'])} persistent, "
                f"{len(compare_result['severity_changed'])} severity changes."
            )
            lines.extend(["", "| Metric | Delta |", "| --- | ---: |"])
            lines.extend(
                f"| {_escape(key)} | {value:+,} |"
                for key, value in compare_result["metric_deltas"].items()
            )
        else:
            lines.append(_escape(compare_result["reason"]))
    lines.extend(
        [
            "",
            "## Findings",
            "",
            "| Severity / ID | Location | Evidence and recommended action |",
            "| --- | --- | --- |",
        ]
    )
    compared = compare_result if compare_result and compare_result["status"] == "compared" else None

    def change(item):
        if compared is None:
            return ""
        if item["id"] in compared["new"]:
            return " (new)"
        if item["id"] in compared["severity_changed"]:
            return " (severity changed)"
        return " (persistent)"

    for item in sorted(
        report["findings"],
        key=lambda item: (item["severity"] != "error", change(item) == " (persistent)"),
    )[:50]:
        location = item["path"] + (":" + ",".join(map(str, item["lines"])) if item["lines"] else "")
        lines.append(
            f"| {_escape(item['severity'])}{change(item)} / {_escape(item['id'])} | {_escape(location)} "
            f"| {_escape(item['detail'])} — {_escape(item['remediation'])} |"
        )
    if len(report["findings"]) > 50:
        lines.append(
            f"\nShowing 50 of {len(report['findings'])} findings; see report.json for the complete list."
        )
    if not report["findings"]:
        lines.append("| — | — | No findings in the audited surfaces. |")
    if compared and compared["resolved_findings"]:
        lines.extend(["", "## Resolved observations", ""])
        for item in compared["resolved_findings"][:10]:
            lines.append(
                f"- {_escape(item.get('path', item['id']))}: {_escape(item.get('detail', item['id']))}"
            )
        if len(compared["resolved_findings"]) > 10:
            lines.append("\nSee report.json for all resolved observations.")
    metrics = report["metrics"]
    lines.extend(["", "## Metrics", "", "| Measure | Value |", "| --- | --- |"])
    for key, value in metrics.items():
        if isinstance(value, (str, int)) or value is None:
            lines.append(f"| {_escape(key)} | {_escape(value)} |")
    lines.extend(
        [
            "",
            "See report.json for full source hotspots, candidates and cycle counts, and "
            "dependencies.json for the measured graph (when available).",
            "",
            "Advisory findings are candidates for human/agent review, not proof of defects or authorization "
            "to alter gameplay. This audit does not run tests or the game.",
        ]
    )
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    """Run the audit, write new evidence, and fail only for mechanical errors or invalid invocation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir", type=Path, required=True, help="A new directory for reports"
    )
    parser.add_argument("--previous", type=Path, help="A prior schema-compatible report.json")
    parser.add_argument(
        "--as-of",
        type=date.fromisoformat,
        default=datetime.now(UTC).date(),
        help="Override UTC date for reproducible age review (YYYY-MM-DD)",
    )
    args = parser.parse_args(argv)
    try:
        output = args.output_dir.resolve()
        if output.exists():
            raise FileExistsError(f"report output already exists: {output}")
        report, dependencies = audit(ROOT, args.as_of)
        if args.previous:
            try:
                prior = json.loads(args.previous.read_text(encoding="utf-8"))
                report["comparison"] = compare(report, prior)
            except (OSError, ValueError) as error:
                report["comparison"] = {
                    "previous_revision": None,
                    "status": "unavailable",
                    "reason": f"Prior evidence could not be compared: {error}",
                }
        output.mkdir(parents=True, exist_ok=False)
        (output / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        (output / "summary.md").write_text(summary(report), encoding="utf-8")
        if dependencies is not None:
            (output / "dependencies.json").write_text(
                json.dumps(dependencies, indent=2) + "\n", encoding="utf-8"
            )
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"Repository health audit could not produce evidence: {error}", file=sys.stderr)
        return 2
    print(
        f"Repository health: {report['status']}; {report['counts']['errors']} errors, "
        f"{report['counts']['advisories']} advisories. Report: {output / 'report.json'}"
    )
    return 1 if report["counts"]["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
