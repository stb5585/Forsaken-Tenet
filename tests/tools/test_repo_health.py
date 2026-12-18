"""Regression coverage for repository health evidence and conservative review boundaries."""

from __future__ import annotations

import json
import subprocess
from datetime import date
from pathlib import Path

import pytest

from tools import repo_health
from tools.check_dependencies import scan
from tools.repo_health_checks import (
    Finding,
    documentation,
    execution_plans,
    release_metadata,
    source_review,
)


def write(root: Path, name: str, text: str = "") -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_documentation_links_paths_history_and_fences(tmp_path):
    write(tmp_path, "src/live.py")
    write(
        tmp_path,
        "docs/owner.md",
        """
[valid](../src/live.py#anchor)
[external](https://example.invalid/not-local)
[missing](gone.md)
[again](gone.md)
[escape](../../outside.md)
[ignored](../hidden.md)
`src/missing.py` `src/live.py`
```md
[not evidence](missing.md)
`src/in-example.py`
```
""",
    )
    write(tmp_path, "hidden.md", "Not in tracked/eligible file inventory")
    write(tmp_path, "docs/history/old.md", "`src/legacy.py`")
    findings, metrics = documentation(
        tmp_path, ["src/live.py", "docs/owner.md", "docs/history/old.md"]
    )
    assert metrics == {"markdown_documents": 2, "local_markdown_links": 5}
    assert {(f.code, f.subject) for f in findings} == {
        ("doc.link", "gone.md"),
        ("doc.link", "../../outside.md"),
        ("doc.link", "../hidden.md"),
        ("doc.path_candidate", "src/missing.py"),
    }
    gone = next(f for f in findings if f.subject == "gone.md")
    assert gone.lines == (4, 5)
    assert gone.severity == "error"


def metadata_fixture(root):
    write(root, "pyproject.toml", '[project]\nversion = "2.2.6"\n')
    write(root, "src/core/save_system/models.py", "SAVE_SCHEMA_VERSION = 2\n")
    write(
        root,
        "README.md",
        "Current package version: **2.2.6**. Current saves retain schema version 2.",
    )
    write(root, "docs/README.md", "Current package baseline: **2.2.6**; saves retain schema 2.")
    write(
        root,
        "docs/DEVELOPMENT_ROADMAP.md",
        "Package baseline: **2.2.6**; save schema remains **2**.",
    )
    write(root, "CHANGELOG.md", "## [Unreleased]\n\n## [2.2.6] - 2026-12-17")


def test_explicit_release_and_schema_metadata(tmp_path):
    metadata_fixture(tmp_path)
    findings, metrics = release_metadata(tmp_path)
    assert not findings
    assert metrics["package_version"] == "2.2.6"
    assert metrics["save_schema"] == 2
    write(tmp_path, "docs/README.md", "Current package baseline: **2.2.5**; saves retain schema 1.")
    write(tmp_path, "CHANGELOG.md", "## [2.2.5] - 2026-12-15")
    findings, _ = release_metadata(tmp_path)
    assert {(f.code, f.subject, f.severity) for f in findings} == {
        ("metadata.drift", "package_version", "error"),
        ("metadata.drift", "save_schema", "error"),
        ("metadata.changelog", "latest_release", "advisory"),
    }


def test_missing_or_duplicate_declaration_is_not_silently_accepted(tmp_path):
    metadata_fixture(tmp_path)
    write(
        tmp_path,
        "README.md",
        "Current package version: **2.2.6**. Current package version: **2.2.6**.",
    )
    findings, _ = release_metadata(tmp_path)
    assert {f.subject for f in findings} == {"package_version", "save_schema"}


def test_plan_age_and_lifecycle_are_advisory(tmp_path):
    files = [
        "docs/exec-plans/active/2026-11-01-review.md",
        "docs/exec-plans/active/2026-12-17-new.md",
        "docs/exec-plans/active/undated.md",
        "docs/exec-plans/completed/2026-12-17-finished.md",
        "docs/exec-plans/active/README.md",
    ]
    for name, status in zip(
        files, ["Completed", "Active", "Blocked", "Review-ready", ""], strict=True
    ):
        write(tmp_path, name, f"Status: {status}\n")
    findings, counts = execution_plans(tmp_path, files, date(2026, 12, 17), 30)
    assert counts == {"active_plans": 3, "completed_plans": 1}
    assert sorted(f.code for f in findings) == [
        "plan.age",
        "plan.lifecycle",
        "plan.lifecycle",
        "plan.undated",
    ]
    assert all(f.severity == "advisory" for f in findings)


def test_source_candidates_keep_tool_consumers_and_ignore_runtime_text(tmp_path):
    write(tmp_path, "src/__init__.py")
    write(tmp_path, "src/core/__init__.py")
    write(
        tmp_path,
        "src/core/live.py",
        '"""TODO check docs."""\n# FIXME check behavior\ntext = "TODO not a code marker"\n',
    )
    write(tmp_path, "src/core/unused.py")
    write(tmp_path, "game_pygame.py")
    write(tmp_path, "tools/consume.py", "from src.core import live\n")
    inv = scan(tmp_path)
    findings, metrics = source_review(tmp_path, ["tools/consume.py"], inv)
    candidates = {
        row["module"]: row["development_consumers"]
        for row in metrics["no_runtime_import_consumers"]
    }
    assert candidates == {"src.core.live": ["tools/consume.py"], "src.core.unused": []}
    assert metrics["review_markers"] == 2
    assert [f.path for f in findings if f.code == "source.consumer_candidate"] == [
        "src/core/unused.py"
    ]
    assert "not a code marker" not in str(findings)


def report(findings, checks=None, count=10):
    return {
        "schema_version": 1,
        "revision": "abc",
        "checks": checks or {"documentation": "passed"},
        "metrics": {"markdown_documents": count},
        "findings": [f.to_record() for f in findings],
    }


def test_stable_comparison_and_numeric_deltas():
    first = Finding("doc.link", "error", "docs/a.md", "target", "missing", "fix", (1,))
    moved = Finding("doc.link", "error", "docs/a.md", "target", "missing", "fix", (99,))
    resolved = Finding("doc.path_candidate", "advisory", "docs/b.md", "gone", "missing", "check")
    added = Finding("plan.age", "advisory", "docs/plan.md", "date", "older", "review")
    assert first.to_record()["id"] == moved.to_record()["id"]
    delta = repo_health.compare(report([moved, added], count=12), report([first, resolved]))
    assert delta["persistent"] == [first.to_record()["id"]]
    assert delta["new"] == [added.to_record()["id"]]
    assert delta["resolved"] == [resolved.to_record()["id"]]
    assert delta["metric_deltas"] == {"markdown_documents": 2}


def test_incomplete_comparison_never_infers_resolution():
    previous = report([], {"documentation": "incomplete"})
    current = report([], {"documentation": "passed"})
    assert repo_health.compare(current, previous)["status"] == "unavailable"
    with pytest.raises(ValueError):
        repo_health.compare(current, {"schema_version": 999})


def test_checkout_inventory_ignores_local_archive_and_reports_dirty(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    write(tmp_path, ".gitignore", "hidden/\n")
    write(tmp_path, "README.md", "baseline")
    subprocess.run(["git", "-C", str(tmp_path), "add", "."], check=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(tmp_path),
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-qm",
            "baseline",
        ],
        check=True,
    )
    write(tmp_path, "hidden/local.md")
    write(tmp_path, "new.md")
    identity, paths = repo_health.checkout_inventory(tmp_path)
    assert identity["working_tree_dirty"]
    assert "new.md" in paths
    assert "hidden/local.md" not in paths


def test_real_report_and_previous_comparison(tmp_path):
    # Run against the actual checkout, but keep all artifacts outside it.
    first, second = tmp_path / "first", tmp_path / "second"
    args = ["--as-of", "2026-12-17", "--output-dir", str(first)]
    # The checkout is expected to be mechanically clean on master/this branch.
    assert repo_health.main(args) == 0
    actual = json.loads((first / "report.json").read_text())
    assert actual["counts"]["errors"] == 0
    assert actual["metrics"]["runtime_modules"] > 0
    assert (first / "dependencies.json").is_file()
    assert (first / "summary.md").is_file()
    assert (
        repo_health.main(
            [
                "--as-of",
                "2026-12-17",
                "--output-dir",
                str(second),
                "--previous",
                str(first / "report.json"),
            ]
        )
        == 0
    )
    compared = json.loads((second / "report.json").read_text())["comparison"]
    assert not compared["new"] and not compared["resolved"]
    assert all(value == 0 for value in compared["metric_deltas"].values())
    before = (first / "report.json").read_bytes()
    assert repo_health.main(args) == 2
    assert (first / "report.json").read_bytes() == before


def test_mechanical_failure_retains_evidence_and_invalid_prior_does_not_hide_it(
    tmp_path, monkeypatch
):
    finding = Finding(
        "doc.link", "error", "docs/owner.md", "gone.md", "Missing link", "Restore or update"
    )
    failing = report([finding], {"documentation": "failed"})
    failing.update(
        as_of_utc="2026-12-17",
        working_tree_dirty=False,
        status="failed",
        counts={"errors": 1, "advisories": 0},
        comparison=None,
    )
    monkeypatch.setattr(repo_health, "audit", lambda root, as_of: (failing, None))
    prior = tmp_path / "bad.json"
    prior.write_text("not JSON")
    target = tmp_path / "audit"
    assert repo_health.main(["--output-dir", str(target), "--previous", str(prior)]) == 1
    actual = json.loads((target / "report.json").read_text())
    assert actual["comparison"]["status"] == "unavailable"
    assert actual["findings"][0]["code"] == "doc.link"
    assert "Missing link" in (target / "summary.md").read_text()


def test_asset_headroom_and_violation_use_committed_limits(tmp_path):
    write(tmp_path, "src/ui_pygame/assets/tile.png", "12345")
    write(
        tmp_path,
        "tools/asset_budget.json",
        json.dumps(
            {
                "asset_root": "src/ui_pygame/assets",
                "baseline_bytes": 5,
                "total_allowance_bytes": 1,
                "per_file_limit_bytes": 5,
            }
        ),
    )
    findings, metrics = repo_health._assets(tmp_path)
    assert metrics["asset_headroom_bytes"] == 1
    assert [(f.code, f.severity) for f in findings] == [("assets.headroom", "advisory")]
    write(tmp_path, "src/ui_pygame/assets/tile.png", "1234567")
    findings, metrics = repo_health._assets(tmp_path)
    assert metrics["asset_headroom_bytes"] == -1
    assert {(f.code, f.severity) for f in findings} == {
        ("assets.total", "error"),
        ("assets.per_file", "error"),
    }


def test_source_parse_failure_never_classifies_no_consumer_as_unused(tmp_path):
    write(tmp_path, "src/__init__.py")
    write(tmp_path, "src/core/__init__.py")
    write(tmp_path, "src/core/maybe_used.py")
    write(tmp_path, "game_pygame.py")
    write(tmp_path, "tools/broken.py", "from src.core import (")
    findings, metrics = source_review(tmp_path, ["tools/broken.py"], scan(tmp_path))
    assert metrics["development_import_scan_incomplete"]
    assert "source.dev_parse" in {f.code for f in findings}
    assert "source.consumer_candidate" not in {f.code for f in findings}
