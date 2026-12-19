"""Exercise deterministic intake and the explicitly selected, unapproved draft boundary."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest
import yaml

from tools import agent_task
from tools import maintenance_intake as intake
from tools import repo_health
from tools.agent_task_contract import allowed_edit, maintenance_evidence, task_digest, validate_task
from tools.repo_health_checks import Finding

REVISION = "a" * 40
OLD_REVISION = "b" * 40
OWNER = "docs/owner.md"


def finding(code="doc.link", severity="error", path=OWNER, subject="gone.md", lines=(10,)):
    return json.loads(
        json.dumps(
            Finding(
                code, severity, path, subject, "Observed evidence", "Inspect the authority", lines
            ).to_record()
        )
    )


def report(*items, revision=REVISION, dirty=False, incomplete=False, as_of="2026-12-19"):
    errors = sum(item["severity"] == "error" for item in items)
    advisories = len(items) - errors
    checks = dict.fromkeys(repo_health.CHECK_NAMES, "passed")
    if errors:
        checks["documentation"] = "failed"
    elif advisories:
        checks["documentation"] = "advisory"
    if incomplete:
        checks["source_review"] = "incomplete"
    return {
        "schema_version": 1,
        "revision": revision,
        "working_tree_dirty": dirty,
        "as_of_utc": as_of,
        "status": "failed" if errors else "attention" if advisories else "clean",
        "checks": checks,
        "counts": {"errors": errors, "advisories": advisories},
        "metrics": {},
        "findings": list(items),
        "comparison": None,
    }


def write(path: Path, value):
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


def test_review_order_stable_identity_escalation_and_absence():
    old_error = finding(subject="persistent.md")
    persistent = finding("source.marker", "advisory", "src/module.py", "TODO", (20,))
    old_advisory = finding("doc.path_candidate", "advisory", OWNER, "escalation")
    escalated = {**old_advisory, "severity": "error", "lines": [25]}
    old_blocker = finding("doc.link", "error", OWNER, "deescalation")
    deescalated = {**old_blocker, "severity": "advisory"}
    removed = finding("doc.path_candidate", "advisory", OWNER, "absent")
    new_error = finding(subject="new.md")
    current = report({**persistent, "lines": [42]}, old_error, escalated, new_error, deescalated)
    previous = report(
        old_error, persistent, old_advisory, old_blocker, removed, revision=OLD_REVISION
    )
    snapshot = intake.intake(current, previous, scope="master")
    assert snapshot["counts"] == {"blocking": 3, "review": 1, "watch": 1}
    assert [c["change"] for c in snapshot["candidates"]] == [
        "escalated",
        "new",
        "persistent",
        "deescalated",
        "persistent",
    ]
    assert snapshot["candidates"][-1]["id"] == persistent["id"]
    assert snapshot["comparison"]["absent_from_current"] == [removed["id"]]
    assert snapshot["report_digest"] == task_digest(current)
    assert snapshot["previous_report_digest"] == task_digest(previous)
    assert all(c["draft"]["status"] == "not_eligible" for c in snapshot["candidates"])
    # Deterministic order independent of report inventory order; no duplicate candidates.
    reversed_current = {**current, "findings": list(reversed(current["findings"]))}
    assert (
        intake.intake(reversed_current, previous)["candidates"]
        == intake.intake(current, previous)["candidates"]
    )


def test_no_baseline_means_unknown_novelty_and_clean_means_no_findings():
    candidate = finding("source.marker", "advisory", "src/x.py", "TODO")
    snapshot = intake.intake(report(candidate))
    assert snapshot["comparison"]["status"] == "unavailable"
    assert snapshot["candidates"][0]["change"] == "uncompared"
    assert snapshot["counts"] == {"blocking": 0, "review": 1, "watch": 0}
    empty = intake.intake(report(), report(candidate))
    assert empty["candidates"] == []
    assert empty["comparison"]["absent_from_current"] == [candidate["id"]]
    assert "No current observations" in intake.summary(empty)


@pytest.mark.parametrize(
    "side,reason",
    [
        ("current", "dirty"),
        ("prior", "dirty"),
        ("current", "incomplete"),
        ("prior", "incomplete"),
        ("current", "inventory"),
        ("prior", "inventory"),
        ("prior", "future_date"),
    ],
)
def test_unreliable_comparisons_never_infer_novelty_or_disappearance(side, reason):
    observation = finding("source.marker", "advisory", "src/x.py", "TODO")
    current, prior = report(observation), report(finding(), revision=OLD_REVISION)
    edited = current if side == "current" else prior
    if reason == "dirty":
        edited["working_tree_dirty"] = True
    elif reason == "incomplete":
        incomplete = report(
            finding("audit.incomplete", "error", "source_review", "source_review"), incomplete=True
        )
        edited.update(incomplete)
    elif reason == "inventory":
        edited["checks"].pop("semantic_documentation")
    else:
        edited["as_of_utc"] = "2026-12-20"
    snapshot = intake.intake(current, prior)
    assert snapshot["comparison"]["status"] == "unavailable"
    assert "absent_from_current" not in snapshot["comparison"]
    assert all(c["change"] == "uncompared" for c in snapshot["candidates"])
    if side == "current":
        assert not snapshot["complete_clean_evidence"]
        assert all(c["draft"]["status"] == "not_eligible" for c in snapshot["candidates"])


@pytest.mark.parametrize(
    "mutation",
    [
        lambda r: r.update(schema_version=True),
        lambda r: r.update(revision="not-a-commit"),
        lambda r: r.update(working_tree_dirty=0),
        lambda r: r.update(as_of_utc="20261219"),
        lambda r: r.update(checks={}),
        lambda r: r["checks"].update(documentation="unknown"),
        lambda r: r["findings"][0].update(id="bad"),
        lambda r: r["findings"][0].update(lines=[False]),
        lambda r: r["findings"][0].update(severity="critical"),
        lambda r: r["findings"].append(r["findings"][0]),
        lambda r: r.update(status="clean"),
        lambda r: r["counts"].update(errors=True),
    ],
)
def test_malformed_or_duplicate_evidence_is_rejected(mutation):
    data = report(finding())
    mutation(data)
    with pytest.raises(ValueError):
        intake.validate_report(data)


@pytest.mark.parametrize(
    "code,path,expected_route,eligible",
    [
        ("doc.link", OWNER, "documentation", True),
        ("doc.path_candidate", OWNER, "investigate_path", True),
        ("doc.path_candidate", "docs/history/old.md", "investigate_path", False),
        ("doc.link", "docs/README.md", "owner_review", False),
        ("doc.link", "README.md", "owner_review", False),
        ("doc.link", "docs/../outside.md", "owner_review", False),
        ("doc.semantic_drift", OWNER, "reconcile_contract", False),
        ("doc.semantic_authority", "tools/check_doc_drift.py", "repair_evidence", False),
        ("audit.incomplete", "source_review", "repair_evidence", False),
        ("source.dev_parse", "tools/x.py", "repair_evidence", False),
        ("source.marker", "src/x.py", "investigate_source", False),
        ("source.consumer_candidate", "src/x.py", "investigate_source", False),
        ("plan.age", "docs/exec-plans/active/old.md", "plan_review", False),
        ("assets.total", "tools/asset_budget.json", "asset_review", False),
        ("metadata.drift", OWNER, "release_review", False),
        ("architecture.gate", "docs/ARCHITECTURE.md", "architecture_review", False),
        ("context.gate", "AGENTS.md", "context_review", False),
        ("future.code", OWNER, "owner_review", False),
    ],
)
def test_conservative_routes_never_authorize_changes(code, path, expected_route, eligible):
    item = finding(code=code, path=path)
    candidate = intake.intake(report(item), scope="master")["candidates"][0]
    assert candidate["route"] == expected_route
    assert (candidate["draft"]["status"] == "requires_human_confirmation") is eligible
    assert "allowed_paths" not in candidate
    review = intake.intake(report(item), scope="review")["candidates"][0]
    assert review["draft"]["status"] == "not_eligible"


def test_cli_artifact_and_prior_validation_do_not_overwrite(tmp_path):
    current = write(tmp_path / "report.json", report(finding()))
    prior = tmp_path / "prior.json"
    prior.write_text('{"schema_version": 1, "schema_version": 1}')
    output = tmp_path / "intake"
    args = [
        "triage",
        "--report",
        str(current),
        "--previous",
        str(prior),
        "--output-dir",
        str(output),
    ]
    before = current.read_bytes()
    assert intake.main(args) == 0
    assert current.read_bytes() == before
    result = json.loads((output / "intake.json").read_text())
    assert result["comparison"]["status"] == "unavailable"
    assert result["candidates"][0]["change"] == "uncompared"
    assert sorted(path.name for path in output.iterdir()) == ["intake.json", "triage.md"]
    assert intake.main(args) == 2
    prior.write_text("{")
    assert (
        intake.main(["triage", "--report", str(prior), "--output-dir", str(tmp_path / "invalid")])
        == 2
    )
    assert not (tmp_path / "invalid").exists()


def test_summary_escapes_evidence_and_limits_rows():
    malicious = finding("aaa", "error", "<img src=x>|[x](bad)")
    items = [malicious] + [finding(subject=str(n)) for n in range(60)]
    snapshot = intake.intake(report(*items))
    text = intake.summary(snapshot)
    assert "&lt;img" in text and "<img" not in text and "[x](bad)" not in text
    assert "Showing 50 of 61 candidates" in text
    assert len(snapshot["candidates"]) == 61


@pytest.fixture
def clean_master(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    root.mkdir()
    (root / "docs").mkdir()
    (root / OWNER).write_text("[broken](gone.md)\n")
    (root / "docs/REPOSITORY_MAINTENANCE.md").write_text("owner contract\n")
    (root / ".gitignore").write_text(".venv/\n")
    (root / ".venv/bin").mkdir(parents=True)
    (root / ".venv/bin/python").symlink_to(sys.executable)

    def git(*args):
        return subprocess.run(
            ["git", "-C", str(root), *args], check=True, capture_output=True, text=True
        ).stdout.strip()

    git("init", "-q")
    git("add", ".")
    git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "fixture")
    sha = git("rev-parse", "HEAD")
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--bare", "-q", str(remote)], check=True)
    git("remote", "add", "origin", str(remote))
    git("push", "origin", "HEAD:refs/heads/master")
    git("fetch", "origin", "refs/heads/master:refs/remotes/origin/master")
    item = finding()
    data = report(item, revision=sha)
    path = write(tmp_path / "report.json", data)

    def audit(checkout, as_of):
        assert checkout == root and as_of == date(2026, 12, 19)
        identity, _ = repo_health.checkout_inventory(root)
        return {**data, **identity}, None

    monkeypatch.setattr(repo_health, "audit", audit)
    monkeypatch.setattr(intake, "ROOT", root)
    return root, path, data, item, git


def test_explicit_draft_matches_existing_runner_contract(clean_master, tmp_path):
    root, path, data, item, _ = clean_master
    out = tmp_path / "task.json"
    args = ["draft", "--report", str(path), "--finding", item["id"], "--output", str(out)]
    with pytest.raises(SystemExit):
        intake.main(args)
    assert not out.exists()
    assert intake.main(args + ["--confirm-doc-drift"]) == 0
    task = validate_task(json.loads(out.read_text()))
    assert task["allowed_paths"] == [OWNER]
    assert task["verification"] == {"profile": "docs", "tests": [], "runtime_scenarios": []}
    assert task["source"] == {"kind": "maintenance", "reference": item["id"]}
    assert maintenance_evidence(task, path, data["revision"])["finding"]["id"] == item["id"]
    assert intake.main(args + ["--confirm-doc-drift"]) == 2
    assert not repo_health.checkout_inventory(root)[0]["working_tree_dirty"]
    with pytest.raises(ValueError, match="Protected"):
        allowed_edit("tools/maintenance_intake.py")


def test_draft_can_be_prepared_without_invoking_agent(clean_master, tmp_path):
    root, report_path, data, item, _ = clean_master
    draft_path = write(tmp_path / "draft.json", intake.draft_task(root, report_path, item["id"]))
    run_dir = tmp_path / "run"
    state = agent_task.prepare(root, draft_path, run_dir, report_path)
    assert state["status"] == "prepared"
    assert state["base"] == data["revision"]
    assert state["maintenance_evidence"]["finding"]["id"] == item["id"]
    assert state["attempts"] == [] and state["publication"] is None
    assert (run_dir / "worktree" / OWNER).read_text() == (root / OWNER).read_text()


@pytest.mark.parametrize(
    "defect", ["dirty", "stale", "tampered", "missing", "other_blocker", "incomplete", "protected"]
)
def test_draft_requires_current_clean_actual_evidence_and_narrow_scope(clean_master, defect):
    root, path, data, item, git = clean_master
    selected = item["id"]
    if defect == "dirty":
        (root / OWNER).write_text("uncommitted edit")
    elif defect == "stale":
        git("update-ref", "-d", "refs/remotes/origin/master")
    elif defect == "tampered":
        forged = json.loads(json.dumps(data))
        forged["findings"][0]["detail"] = "Forged details"
        write(path, forged)
    elif defect == "missing":
        selected = finding(subject="missing")["id"]
    elif defect == "other_blocker":
        write(path, report(item, finding(subject="second blocker"), revision=data["revision"]))
    elif defect == "incomplete":
        write(path, report(item, incomplete=True, revision=data["revision"]))
    else:
        protected = finding(path="docs/README.md")
        selected = protected["id"]
        write(path, report(protected, revision=data["revision"]))
    with pytest.raises((ValueError, subprocess.CalledProcessError)):
        intake.draft_task(root, path, selected)


def test_draft_cannot_write_into_checkout(clean_master):
    root, path, _, item, _ = clean_master
    assert (
        intake.main(
            [
                "draft",
                "--report",
                str(path),
                "--finding",
                item["id"],
                "--confirm-doc-drift",
                "--output",
                str(root / "task.json"),
            ]
        )
        == 2
    )
    assert not (root / "task.json").exists()


@pytest.mark.parametrize(
    "event,ref,scope",
    [
        ("pull_request", "refs/pull/1/merge", "review"),
        ("workflow_dispatch", "refs/heads/feature", "review"),
        ("push", "refs/heads/master", "master"),
        ("schedule", "refs/heads/master", "master"),
    ],
)
def test_actual_workflow_step_produces_read_only_artifact(tmp_path, event, ref, scope):
    root = intake.ROOT
    workflow = yaml.safe_load((root / ".github/workflows/repository-maintenance.yml").read_text())
    assert workflow["permissions"] == {"contents": "read", "actions": "read"}
    step = next(
        s for s in workflow["jobs"]["audit"]["steps"] if s["name"] == "Triage maintenance findings"
    )
    assert step["if"] == "always()"
    current_dir = tmp_path / "repository-health"
    current_dir.mkdir()
    item = finding()
    write(current_dir / "report.json", report(item))
    prior_dir = tmp_path / "repository-health-previous"
    prior_dir.mkdir()
    write(prior_dir / "report.json", report(item, revision=OLD_REVISION))
    env = {
        **os.environ,
        "PATH": str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"],
        "RUNNER_TEMP": str(tmp_path),
        "GITHUB_EVENT_NAME": event,
        "GITHUB_REF": ref,
    }
    result = subprocess.run(
        ["bash", "-c", step["run"]], cwd=root, env=env, capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
    snapshot = json.loads((current_dir / "intake/intake.json").read_text())
    assert snapshot["scope"] == scope
    assert snapshot["candidates"][0]["change"] == "persistent"
    assert (current_dir / "intake/triage.md").is_file()


def test_workflow_has_no_intake_when_audit_did_not_write_report(tmp_path):
    root = intake.ROOT
    workflow = yaml.safe_load((root / ".github/workflows/repository-maintenance.yml").read_text())
    step = next(
        s for s in workflow["jobs"]["audit"]["steps"] if s["name"] == "Triage maintenance findings"
    )
    result = subprocess.run(
        ["bash", "-c", step["run"]],
        cwd=root,
        env={**os.environ, "RUNNER_TEMP": str(tmp_path)},
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "No audit report" in result.stdout
    assert not (tmp_path / "repository-health").exists()
