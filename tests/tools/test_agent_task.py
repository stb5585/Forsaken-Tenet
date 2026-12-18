"""Exercise approved autonomous tasks using actual isolated Git worktrees and a fake worker."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from tools import agent_task
from tools.agent_task_contract import maintenance_evidence, validate_task
from tools.agent_task_process import MYPY_TARGETS, agent_command, run_process, verification_commands


def manifest():
    return {
        "version": 1,
        "id": "clarify-doc",
        "title": "Clarify documentation",
        "goal": "Clarify existing documentation, no behavior change.",
        "source": {"kind": "human", "reference": "Approved example"},
        "acceptance": ["Document the existing behavior"],
        "non_goals": ["No gameplay changes"],
        "context": ["docs/owner.md"],
        "allowed_paths": ["docs/owner.md"],
        "verification": {"profile": "docs", "tests": [], "runtime_scenarios": []},
        "limits": {
            "attempts": 2,
            "agent_seconds": 30,
            "verification_seconds": 30,
            "changed_lines": 20,
        },
    }


def write_task(path, task):
    path.write_text(json.dumps(task), encoding="utf-8")
    return path


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


@pytest.fixture
def repository(tmp_path):
    root = tmp_path / "repo"
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--bare", "-q", "-b", "master", str(remote)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "master", str(root)], check=True)
    git(root, "config", "user.name", "Test Agent")
    git(root, "config", "user.email", "agent@example.invalid")
    (root / "docs").mkdir()
    (root / "docs/owner.md").write_text("Original\n")
    (root / ".gitignore").write_text("tmp/\n.venv/\n")
    (root / ".venv/bin").mkdir(parents=True)
    (root / ".venv/bin/python").symlink_to(sys.executable)
    git(root, "add", ".")
    git(root, "commit", "-qm", "baseline")
    git(root, "remote", "add", "origin", str(remote))
    git(root, "push", "-qu", "origin", "master")
    git(root, "switch", "-q", "-c", "human-work")
    return root


@pytest.mark.parametrize(
    "bad_path",
    [
        "../outside.md",
        "docs/*.md",
        "AGENTS.md",
        "docs/ENGINEERING_RULES.md",
        ".github/workflows/main.yml",
        "src/core/save_system/models.py",
        "tools/check_dependencies.py",
        "tests/conftest.py",
        "src/ui_pygame/assets/art.png",
    ],
)
def test_protected_and_inexact_paths_rejected(bad_path):
    task = manifest()
    task["allowed_paths"] = [bad_path]
    with pytest.raises(ValueError):
        validate_task(task)


def test_profiles_require_real_test_paths_and_ui_scenarios():
    task = manifest()
    task["allowed_paths"] = ["src/ui_pygame/gui/example.py"]
    task["verification"] = {
        "profile": "code",
        "tests": ["tests/test_example.py"],
        "runtime_scenarios": [],
    }
    with pytest.raises(ValueError, match="runtime scenario"):
        validate_task(task)
    task["verification"]["runtime_scenarios"] = ["town"]
    assert validate_task(task)
    task["verification"]["tests"] = ["tests/--override.py"]
    with pytest.raises(ValueError, match="test_"):
        validate_task(task)


def test_maintenance_requires_exact_clean_current_finding(tmp_path):
    task = manifest()
    task["source"] = {"kind": "maintenance", "reference": "doc.path_candidate:1"}
    report = tmp_path / "report.json"
    base = "a" * 40
    value = {
        "schema_version": 1,
        "revision": base,
        "working_tree_dirty": False,
        "checks": {"documentation": "advisory"},
        "findings": [{"id": task["source"]["reference"], "severity": "advisory", "detail": "path"}],
    }
    write_task(report, value)
    assert maintenance_evidence(task, report, base)["finding"]["detail"] == "path"
    with pytest.raises(ValueError):
        maintenance_evidence(task, report, "b" * 40)
    value["working_tree_dirty"] = True
    write_task(report, value)
    with pytest.raises(ValueError):
        maintenance_evidence(task, report, base)


class FixtureProcess:
    """Model and gates are simulated; the Git worktrees, scope guard and commit are real."""

    def __init__(
        self, *, out_of_scope=False, retry=False, preflight_failure=False, agent_failure=False
    ):
        self.out_of_scope = out_of_scope
        self.retry = retry
        self.preflight_failure = preflight_failure
        self.agent_failure = agent_failure
        self.agents = 0
        self.checks = []

    def __call__(self, command, workspace, environment, log, seconds, *, stdin=None, on_spawn=None):
        status = "passed"
        message = "simulated gate passed"
        if log.name == "sandbox-preflight.log":
            status = "failed" if self.preflight_failure else "passed"
        elif log.name == "agent.log":
            self.agents += 1
            assert "Approved task" in stdin.read_text()
            assert "--sandbox" in command and "workspace-write" in command
            assert command[-1] == "-"
            if self.agents == 2 and self.retry:
                assert "Independent context failed" in stdin.read_text()
            (workspace / "docs/owner.md").write_text(f"Updated attempt {self.agents}\n")
            (workspace / "tmp").mkdir(exist_ok=True)
            (workspace / "tmp/not-in-candidate.txt").write_text("ignored")
            if self.out_of_scope:
                (workspace / "docs/unapproved.md").write_text("No")
            elif self.agent_failure:
                status = "timeout"
        else:
            assert workspace.name.startswith("verify-")
            assert not (workspace / "tmp/not-in-candidate.txt").exists()
            self.checks.append(log.name)
            assert "sandbox" in command and environment["FORSAKEN_TENET_DATA_DIR"].startswith(
                str(workspace)
            )
            if self.retry and self.agents == 1:
                status = "failed"
                message = "fixture context failure for feedback"
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(message)
        return {
            "status": status,
            "returncode": 0 if status == "passed" else 1,
            "seconds": 0.1,
            "log": str(log),
            "error": None,
        }


def prepare_run(repository, tmp_path, task=None):
    spec = write_task(tmp_path / "task.json", task or manifest())
    run = tmp_path / "run"
    state = agent_task.prepare(repository, spec, run)
    assert state["status"] == "prepared"
    return run, state


def test_real_git_retry_clean_verification_commit_and_parent(repository, tmp_path):
    run, prepared = prepare_run(repository, tmp_path)
    worker = FixtureProcess(retry=True)
    result = agent_task.execute(repository, run, codex="/fake/codex", process=worker)
    assert result["status"] == "review_ready", result
    assert len(result["attempts"]) == 2
    assert worker.agents == 2
    assert git(repository, "branch", "--show-current") == "human-work"
    assert (repository / "docs/owner.md").read_text() == "Original\n"
    assert git(repository, "rev-parse", result["commit"] + "^") == prepared["base"]
    assert git(repository, "show", f"{result['commit']}:docs/owner.md") == "Updated attempt 2"
    assert (
        git(repository, "diff", "--name-only", prepared["base"], result["commit"])
        == "docs/owner.md"
    )
    assert (run / "review.patch").is_file()
    assert "Independent verification" in (run / "review.md").read_text()
    assert not (run / "verify-1").exists() and not (run / "verify-2").exists()


def test_scope_violation_blocks_commit_and_publication(repository, tmp_path):
    run, prepared = prepare_run(repository, tmp_path)
    result = agent_task.execute(
        repository, run, codex="/fake/codex", process=FixtureProcess(out_of_scope=True)
    )
    assert result["status"] == "blocked"
    assert "Out-of-scope" in result["feedback"]
    assert git(repository, "rev-parse", prepared["branch"]) == prepared["base"]
    with pytest.raises(agent_task.TaskBlocked):
        agent_task.publish(repository, run)


def test_failed_sandbox_never_launches_agent(repository, tmp_path):
    run, _ = prepare_run(repository, tmp_path)
    worker = FixtureProcess(preflight_failure=True)
    result = agent_task.execute(repository, run, codex="/fake/codex", process=worker)
    assert result["status"] == "blocked"
    assert worker.agents == 0 and not result["attempts"]


def test_paused_attempt_can_resume_only_within_original_budget(repository, tmp_path):
    run, _ = prepare_run(repository, tmp_path)
    paused = agent_task.execute(
        repository, run, codex="/fake/codex", process=FixtureProcess(agent_failure=True)
    )
    assert paused["status"] == "paused" and len(paused["attempts"]) == 1
    ready = agent_task.execute(repository, run, codex="/fake/codex", process=FixtureProcess())
    assert ready["status"] == "review_ready" and len(ready["attempts"]) == 2
    with pytest.raises(agent_task.TaskBlocked):
        agent_task.execute(repository, run, codex="/fake/codex", process=FixtureProcess())


def test_manifest_tampering_detected_before_model(repository, tmp_path):
    run, _ = prepare_run(repository, tmp_path)
    changed = manifest()
    changed["allowed_paths"].append("docs/extra.md")
    write_task(run / "task.json", changed)
    with pytest.raises(agent_task.TaskBlocked, match="changed"):
        agent_task.execute(repository, run, codex="/fake/codex", process=FixtureProcess())


def test_changed_lines_deletion_and_staged_fail(repository, tmp_path):
    run, state = prepare_run(repository, tmp_path)
    workspace = run / "worktree"
    (workspace / "docs/owner.md").write_text("x\n" * 50)
    with pytest.raises(agent_task.TaskBlocked, match="budget"):
        agent_task._snapshot(workspace, manifest(), state["base"], state["branch"])
    (workspace / "docs/owner.md").unlink()
    with pytest.raises(agent_task.TaskBlocked, match="regular file"):
        agent_task._snapshot(workspace, manifest(), state["base"], state["branch"])
    (workspace / "docs/owner.md").write_text("Staged\n")
    git(workspace, "add", "docs/owner.md")
    with pytest.raises(agent_task.TaskBlocked, match="staged"):
        agent_task._snapshot(workspace, manifest(), state["base"], state["branch"])


def test_publish_verified_branch_to_fixture_remote(repository, tmp_path, monkeypatch):
    run, state = prepare_run(repository, tmp_path)
    ready = agent_task.execute(repository, run, codex="/fake/codex", process=FixtureProcess())
    fake = tmp_path / "gh"
    fake.write_text(
        '#!/bin/sh\nif [ "$2" = view ]; then exit 1; fi\n'
        'printf "%s\\n" "https://github.com/example/example/pull/7"\n'
    )
    fake.chmod(0o755)
    monkeypatch.setattr(agent_task.shutil, "which", lambda name: str(fake))
    monkeypatch.setattr(agent_task, "_github_repository", lambda repo: "example/example")
    published = agent_task.publish(repository, run)
    assert published["status"] == "published"
    assert published["publication"]["pr_url"].endswith("/pull/7")
    assert (
        git(repository, "ls-remote", "origin", f"refs/heads/{state['branch']}").split()[0]
        == ready["commit"]
    )
    assert git(repository, "ls-remote", "origin", "refs/heads/master").split()[0] == state["base"]
    assert agent_task.publish(repository, run)["status"] == "published"


def test_supervised_real_subprocess_times_out(tmp_path):
    result = run_process(
        [sys.executable, "-c", "import time; time.sleep(20)"],
        tmp_path,
        os.environ.copy(),
        tmp_path / "timeout.log",
        0.2,
    )
    assert result["status"] == "timeout"


def test_fixed_verification_and_cli_approval_policy(tmp_path):
    task = manifest()
    task["allowed_paths"] = ["src/core/example.py"]
    task["verification"] = {
        "profile": "code",
        "tests": ["tests/test_example.py"],
        "runtime_scenarios": [],
    }
    commands = dict(verification_commands(validate_task(task), Path(sys.executable), tmp_path))
    assert "tests/test_example.py" in commands["focused_tests"]
    assert "--cov-fail-under=80" in commands["full_tests"]
    workflow = yaml.safe_load((agent_task.ROOT / ".github/workflows/main.yml").read_text())
    typing = next(
        s["run"]
        for s in workflow["jobs"]["validation"]["steps"]
        if s["name"] == "Run strict typing baseline"
    )
    assert all(path in typing for path in MYPY_TARGETS)
    args = agent_command("/fake/codex", tmp_path, {"PATH": "/bin"}, None)
    assert args[:4] == ["/fake/codex", "-a", "never", "exec"]
    assert "--dangerously-bypass-approvals-and-sandbox" not in args
    assert "sandbox_workspace_write.network_access=false" in args
