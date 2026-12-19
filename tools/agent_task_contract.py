"""Validate a bounded human-approved agent task before creating an execution workspace."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path, PurePosixPath

from tools.runtime_session import SCENARIOS

MAX_TASK_BYTES = 32768
PROTECTED_FILES = {
    "AGENTS.md",
    "README.md",
    "CHANGELOG.md",
    "docs/README.md",
    "docs/AGENT_WORKFLOW.md",
    "docs/ENGINEERING_RULES.md",
    "docs/ARCHITECTURE.md",
    "docs/DEVELOPMENT_ROADMAP.md",
    "docs/QUALITY_SCORE.md",
    "docs/DEPENDENCY_INVENTORY.md",
    "docs/REPOSITORY_MAINTENANCE.md",
    "docs/RUNTIME_INSPECTION_HARNESS.md",
    "docs/CAMPAIGN_CHECKPOINT_HARNESS.md",
    "docs/GAMEPLAY_VERIFICATION.md",
    "docs/AUTONOMOUS_TASK_EXECUTION.md",
    "docs/AGENT_EXECUTION_ISOLATION.md",
    "docs/AGENT_MODEL_ADAPTERS.md",
    "docs/AGENT_PROVIDER_INTEGRATION.md",
    "docs/AGENT_OPERATIONAL_VALIDATION.md",
    "docs/INDEPENDENT_AGENT_REVIEW.md",
    "tools/README.md",
    "tests/README.md",
    "tools/check_agent_context.py",
    "tools/check_dependencies.py",
    "tools/dependency_baseline.json",
    "tools/check_asset_budget.py",
    "tools/asset_budget.json",
    "tools/validate_ability_taxonomy.py",
    "tools/fit_contact_model.py",
    "tools/repo_health.py",
    "tools/repo_health_checks.py",
    "tools/maintenance_intake.py",
    "tools/runtime_session.py",
    "tools/runtime_session_worker.py",
    "tools/campaign_checkpoints.py",
    "tools/gameplay_verification.py",
    "tools/build_distribution.py",
    "src/paths.py",
}
PROTECTED_PREFIXES = (
    "docs/exec-plans/",
    "docs/agent-pilot/",
    "docs/history/",
    "docs/playtest/",
    "src/core/contracts/",
    "src/core/save_system/",
    "src/core/data/",
    "src/ui_pygame/assets/",
    "tests/tools/",
    "tools/agent_task",
    "tools/agent_review",
    "tools/check_",
    "tools/artwork/",
)
PATH_RX = re.compile(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*")


def _object(value, keys, label):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError(f"{label}: expected exactly {', '.join(keys)}")
    return value


def _string(value, label, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or "\0" in value:
        raise ValueError(f"{label}: expected nonempty string up to {limit} characters")
    return value


def _list(value, label, minimum, maximum):
    if not isinstance(value, list) or not minimum <= len(value) <= maximum:
        raise ValueError(f"{label}: expected {minimum}–{maximum} entries")
    return value


def _integer(value, label, minimum, maximum):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"{label}: expected integer within {minimum}–{maximum}")
    return value


def safe_path(value) -> str:
    """Accept only exact portable repository-relative paths, never patterns or traversal."""
    if not isinstance(value, str) or len(value) > 240 or not PATH_RX.fullmatch(value):
        raise ValueError(f"Invalid exact repository path: {value!r}")
    if any(part in (".", "..") or part.startswith(".") for part in value.split("/")):
        raise ValueError(f"Hidden or traversing path is not allowed: {value}")
    return value


def allowed_edit(value) -> str:
    """Enforce the first automation tier's protected governance and data boundaries."""
    path = safe_path(value)
    if not path.startswith(("src/", "tests/", "tools/", "docs/")):
        raise ValueError(f"Autonomous edits must be under src/, tests/, tools/, or docs/: {path}")
    if (
        path in PROTECTED_FILES
        or path.startswith(PROTECTED_PREFIXES)
        or path.startswith("tests/")
        and PurePosixPath(path).name == "conftest.py"
    ):
        raise ValueError(f"Protected path requires separately reviewed work: {path}")
    if PurePosixPath(path).suffix not in (".py", ".md"):
        raise ValueError(f"First-tier autonomous edits are limited to Python and Markdown: {path}")
    if path.startswith("docs/") and not path.endswith(".md"):
        raise ValueError(f"Documentation edits must be Markdown: {path}")
    return path


def _paths(value, name, low, high, validator=safe_path):
    paths = [validator(item) for item in _list(value, name, low, high)]
    if len({path.casefold() for path in paths}) != len(paths):
        raise ValueError(f"{name}: duplicate or case-colliding paths")
    return paths


def validate_task(task: dict) -> dict:
    """Validate a versioned task, immutable scope, verification profile and total attempt budgets."""
    _object(
        task,
        (
            "version",
            "id",
            "title",
            "goal",
            "source",
            "acceptance",
            "non_goals",
            "context",
            "allowed_paths",
            "verification",
            "limits",
        ),
        "task",
    )
    if type(task["version"]) is not int or task["version"] != 1:
        raise ValueError("task.version must be 1")
    if not isinstance(task["id"], str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,47}", task["id"]):
        raise ValueError("id must be a lower-case slug up to 48 characters")
    _string(task["title"], "title", 120)
    if any(c in task["title"] for c in "\r\n"):
        raise ValueError("title must be on one line")
    _string(task["goal"], "goal", 3000)
    source = _object(task["source"], ("kind", "reference"), "source")
    if source["kind"] not in ("human", "roadmap", "maintenance"):
        raise ValueError("source.kind must be human, roadmap, or maintenance")
    _string(source["reference"], "source.reference", 500)
    for name in ("acceptance", "non_goals"):
        for item in _list(task[name], name, 1, 10):
            _string(item, name, 1000)
    context = _paths(task["context"], "context", 1, 15)
    allowed = _paths(task["allowed_paths"], "allowed_paths", 1, 20, allowed_edit)
    if source["kind"] == "roadmap" and "docs/DEVELOPMENT_ROADMAP.md" not in context:
        raise ValueError("roadmap tasks must provide the roadmap in context")
    verify = _object(
        task["verification"], ("profile", "tests", "runtime_scenarios"), "verification"
    )
    if verify["profile"] not in ("docs", "code"):
        raise ValueError("verification.profile must be docs or code")
    tests = _paths(verify["tests"], "verification.tests", 0, 15)
    if any(
        not path.startswith("tests/")
        or not PurePosixPath(path).name.startswith("test_")
        or not path.endswith(".py")
        for path in tests
    ):
        raise ValueError("verification.tests must be exact test_*.py files in tests/")
    scenes = _list(verify["runtime_scenarios"], "verification.runtime_scenarios", 0, len(SCENARIOS))
    if any(not isinstance(s, str) or s not in SCENARIOS for s in scenes) or len(set(scenes)) != len(
        scenes
    ):
        raise ValueError("runtime_scenarios must be distinct existing built-in scenarios")
    if verify["profile"] == "docs":
        if any(not path.endswith(".md") for path in allowed) or tests or scenes:
            raise ValueError("docs profile allows only Markdown edits and no test/scene overrides")
    elif not tests:
        raise ValueError(
            "code profile requires focused test files in addition to the full CI-style test run"
        )
    if (
        any(path.startswith("src/ui_pygame/") and path.endswith(".py") for path in allowed)
        and not scenes
    ):
        raise ValueError("Pygame code changes require at least one runtime scenario")
    limits = _object(
        task["limits"],
        ("attempts", "agent_seconds", "verification_seconds", "changed_lines"),
        "limits",
    )
    for key, low, high in (
        ("attempts", 1, 3),
        ("agent_seconds", 30, 900),
        ("verification_seconds", 30, 900),
        ("changed_lines", 1, 1000),
    ):
        _integer(limits[key], f"limits.{key}", low, high)
    return task


def decode_json(raw: str | bytes):
    """Decode JSON without silently accepting duplicate fields."""

    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON field: {key}")
            result[key] = value
        return result

    return json.loads(raw, object_pairs_hook=unique)


def read_json(path: Path, max_bytes: int) -> dict:
    """Read bounded JSON, rejecting duplicate fields."""
    with path.open("rb") as stream:
        raw = stream.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise ValueError(f"JSON exceeds {max_bytes} bytes: {path.name}")
    return decode_json(raw)


def task_digest(task: dict) -> str:
    """Bind the approved manifest to the durable run state."""
    return hashlib.sha256(
        json.dumps(task, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def maintenance_evidence(task: dict, report_path: Path | None, base: str) -> dict | None:
    """Bind a maintenance task to one actual finding on a complete, clean base audit."""
    if task["source"]["kind"] != "maintenance":
        if report_path is not None:
            raise ValueError("--report is only valid for maintenance tasks")
        return None
    if report_path is None:
        raise ValueError("maintenance tasks require --report with an audit for current master")
    report = read_json(report_path, 10 * 1024 * 1024)
    if (
        not isinstance(report, dict)
        or report.get("schema_version") != 1
        or report.get("revision") != base
        or report.get("working_tree_dirty") is not False
        or not isinstance(report.get("checks"), dict)
        or not report["checks"]
        or "incomplete" in report["checks"].values()
        or not isinstance(report.get("findings"), list)
    ):
        raise ValueError("require a complete repository-health v1 report from clean current master")
    selected = [
        f
        for f in report["findings"]
        if isinstance(f, dict) and f.get("id") == task["source"]["reference"]
    ]
    if len(selected) != 1:
        raise ValueError("selected finding ID must occur exactly once in the report")
    finding = selected[0]
    if finding.get("severity") not in ("error", "advisory"):
        raise ValueError("selected finding does not have a valid severity")
    # Evidence is data, not instructions or automatically authorized scope.
    return {
        "revision": base,
        "finding": {
            key: finding.get(key)
            for key in ("id", "severity", "code", "path", "detail", "remediation", "lines")
        },
    }
