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
from tools.agent_task_backends import ASYNCIO_WAKEUP_PROBE
from tools.agent_task_contract import allowed_edit, maintenance_evidence, read_json, validate_task
from tools.agent_task_metrics import reported_usage
from tools.agent_task_process import MYPY_TARGETS, agent_command, run_process, verification_commands
from tools.agent_task_report import collect
from tools.agent_task_report import main as report_main
from tools.agent_task_report import make_report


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
            assert any(ASYNCIO_WAKEUP_PROBE in part for part in command)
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
    assert result["measurement"]["reason"] == "sandbox_preflight"


@pytest.mark.parametrize("broken", [False, True])
def test_asyncio_wakeup_preflight_detects_missing_cross_thread_wakeup(broken):
    prefix = "import asyncio.selector_events\n"
    if broken:
        prefix += (
            "asyncio.selector_events.BaseSelectorEventLoop._write_to_self = lambda self: None\n"
        )
    else:
        prefix += (
            "import os\n"
            "asyncio.selector_events.BaseSelectorEventLoop._write_to_self = "
            "lambda self: os.write(self._csock.fileno(), b'\\0')\n"
        )
    result = subprocess.run(
        [sys.executable, "-c", prefix + ASYNCIO_WAKEUP_PROBE],
        capture_output=True,
        text=True,
        timeout=8,
        check=False,
    )
    if broken:
        assert result.returncode != 0
        assert "asyncio cross-thread wakeup failed or timed out" in result.stderr
    else:
        assert result.returncode == 0, result.stderr
        assert "asyncio cross-thread wakeup passed" in result.stdout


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
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-provider-canary")
    monkeypatch.setenv("GH_TOKEN", "synthetic-github-auth")
    fake = tmp_path / "gh"
    fake.write_text(
        '#!/bin/sh\n[ -z "${OPENAI_API_KEY+x}" ] || exit 81\n'
        '[ "$GH_TOKEN" = synthetic-github-auth ] || exit 82\n'
        'if [ "$2" = view ]; then exit 1; fi\n'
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


def test_report_cohort_denominators_retry_scope_block_review_and_usage(repository, tmp_path):
    class UsageWorker(FixtureProcess):
        def __call__(self, *args, **kwargs):
            result = super().__call__(*args, **kwargs)
            log = args[3]
            if log.name == "agent.log":
                event = {
                    "type": "turn.completed",
                    "usage": {"input_tokens": 20, "cached_input_tokens": 5, "output_tokens": 4},
                }
                log.write_text(json.dumps(event) + "\n")
            return result

    runs = []
    for name, worker in (
        ("first", UsageWorker()),
        ("retry", UsageWorker(retry=True)),
        ("scope", UsageWorker(out_of_scope=True)),
        ("blocked", UsageWorker(preflight_failure=True)),
        ("paused", UsageWorker(agent_failure=True)),
        ("prepared", None),
    ):
        root = tmp_path / name
        root.mkdir()
        run, _ = prepare_run(repository, root)
        runs.append(run)
        if worker:
            result = agent_task.execute(
                repository, run, codex="/fake/codex", model="pilot", process=worker
            )
            if name == "first":
                write_task(
                    run / "human-review.json",
                    {
                        "version": 1,
                        "task_digest": result["task_digest"],
                        "branch": result["branch"],
                        "commit": result["commit"],
                        "decision": "accept",
                        "review_seconds": 60,
                        "correction_seconds": 0,
                    },
                )

    report = make_report(runs)
    assert len(report["cohorts"]) == 2
    cohort = next(c for c in report["cohorts"] if c["identity"]["evidence_kind"] == "fixture")
    m = cohort["metrics"]
    assert m["runs"] == 5 and m["terminal_attempted_runs"] == 3
    assert cohort["by_task"][0]["metrics"] == m
    assert m["first_attempt_success"] == {"numerator": 1, "denominator": 3, "rate": 0.3333}
    assert m["eventual_success"]["numerator"] == 2
    assert m["retry_recovery"]["rate"] == 1
    assert m["gate_failure_recovery"]["rate"] == 1
    assert m["scope_violation"]["numerator"] == 1
    assert m["preflight_blocked_before_attempt"] == 1
    assert m["tokens"]["attempts_observed"] == 5
    assert m["tokens"]["reported_totals"]["input_tokens"] == 100
    assert m["human_review"]["reviewed"] == 1
    assert m["human_review"]["review_ready"] == 2
    assert m["human_review"]["correction_seconds"]["median"] == 0
    assert (
        next(c for c in report["cohorts"] if c["identity"]["evidence_kind"] == "not_executed")[
            "metrics"
        ]
        is None
    )
    with pytest.raises(ValueError, match="duplicate"):
        make_report([runs[0], runs[0]])


def test_model_change_on_resume_is_not_comparable(repository, tmp_path):
    run, _ = prepare_run(repository, tmp_path)
    agent_task.execute(
        repository,
        run,
        codex="/fake/codex",
        model="one",
        process=FixtureProcess(agent_failure=True),
    )
    agent_task.execute(repository, run, codex="/fake/codex", model="two", process=FixtureProcess())
    report = make_report([run])
    assert report["runs"][0]["session_count"] == 2
    assert report["cohorts"][0]["identity"]["evidence_kind"] == "mixed"
    assert report["cohorts"][0]["metrics"] is None


def test_report_rejects_unbound_review_and_legacy_run(repository, tmp_path):
    run, _ = prepare_run(repository, tmp_path)
    result = agent_task.execute(repository, run, codex="/fake/codex", process=FixtureProcess())
    write_task(
        run / "human-review.json",
        {
            "version": 1,
            "task_digest": result["task_digest"],
            "branch": result["branch"],
            "commit": "a" * 40,
            "decision": "accept",
            "review_seconds": 0,
            "correction_seconds": None,
        },
    )
    with pytest.raises(ValueError, match="verified commit"):
        collect(run)
    (run / "human-review.json").unlink()
    result.pop("measurement")
    write_task(run / "state.json", result)
    with pytest.raises(ValueError, match="legacy"):
        collect(run)


def test_environment_block_has_no_model_rate(repository, tmp_path):
    run, _ = prepare_run(repository, tmp_path)
    agent_task.execute(
        repository, run, codex="/fake/codex", process=FixtureProcess(preflight_failure=True)
    )
    metrics = make_report([run])["cohorts"][0]["metrics"]
    assert metrics["attempted_runs"] == 0
    assert metrics["first_attempt_success"] == {"numerator": 0, "denominator": 0, "rate": None}
    assert metrics["tokens"]["reported_totals"] is None
    assert metrics["elapsed_seconds"]["observed"] == 0


def test_report_cli_writes_only_to_separate_new_directory(repository, tmp_path):
    run, _ = prepare_run(repository, tmp_path)
    assert report_main(["--run-dir", str(run), "--output-dir", str(run / "report")]) == 2
    output = tmp_path / "report"
    assert report_main(["--run-dir", str(run), "--output-dir", str(output)]) == 0
    assert (output / "report.json").is_file()
    assert (output / "report.md").is_file()
    assert report_main(["--run-dir", str(run), "--output-dir", str(output)]) == 2


@pytest.mark.parametrize(
    "usage",
    [
        None,
        {"input_tokens": 1, "cached_input_tokens": 2, "output_tokens": 1},
        {"input_tokens": 1, "cached_input_tokens": 0, "output_tokens": -1},
        {"input_tokens": True, "cached_input_tokens": 0, "output_tokens": 1},
    ],
)
def test_invalid_token_events_are_unknown(tmp_path, usage):
    log = tmp_path / "agent.log"
    log.write_text("diagnostic\n" + json.dumps({"type": "turn.completed", "usage": usage}) + "\n")
    assert reported_usage(log) is None


def test_pilot_manifests_are_valid_and_protected():
    manifests = sorted((agent_task.ROOT / "docs/agent-pilot").glob("*.json"))
    assert len(manifests) == 3
    for path in manifests:
        task = validate_task(read_json(path, 32768))
        assert all((agent_task.ROOT / name).is_file() for name in task["context"])
        assert all((agent_task.ROOT / name).is_file() for name in task["allowed_paths"])
        with pytest.raises(ValueError, match="Protected"):
            allowed_edit(path.relative_to(agent_task.ROOT).as_posix())
    for path in (
        "tools/agent_task_metrics.py",
        "tools/agent_task_report.py",
        "docs/AGENT_OPERATIONAL_VALIDATION.md",
    ):
        with pytest.raises(ValueError, match="Protected"):
            allowed_edit(path)


def test_real_subprocess_preflight_block_never_pools_with_fixture(repository, tmp_path):
    """A real failing non-model process is live supervisor evidence, not model evidence."""
    live, _ = prepare_run(repository, tmp_path)
    # Python accepts --version but cannot run a Codex sandbox command. The
    # actual subprocess supervisor should fail closed with no model invocation.
    state = agent_task.execute(repository, live, codex=sys.executable, model="pilot")
    assert state["status"] == "blocked"
    assert state["measurement"]["reason"] == "sandbox_preflight"
    assert not state["attempts"]
    folder = tmp_path / "fixture"
    folder.mkdir()
    fixture, _ = prepare_run(repository, folder)
    agent_task.execute(
        repository, fixture, codex="/fake/codex", model="pilot", process=FixtureProcess()
    )
    cohorts = make_report([live, fixture])["cohorts"]
    assert {c["identity"]["evidence_kind"] for c in cohorts} == {"live", "fixture"}
    live_metrics = next(c["metrics"] for c in cohorts if c["identity"]["evidence_kind"] == "live")
    assert live_metrics["terminal_attempted_runs"] == 0
    assert live_metrics["preflight_blocked_before_attempt"] == 1


def test_git_and_publication_environment_allowlists(tmp_path, monkeypatch):
    """Probe a real subprocess with synthetic secrets only, without any network."""
    fake_git = tmp_path / "git"
    fake_git.write_text(
        "#!/bin/sh\n"
        '[ -z "${OPENAI_API_KEY+x}" ] || exit 81\n'
        '[ -z "${UNRELATED_SECRET+x}" ] || exit 82\n'
        '[ -z "${GIT_CONFIG_COUNT+x}" ] || exit 83\n'
        'case " $* " in *" config "*) [ -z "${GH_TOKEN+x}" ] || exit 84; exit 1;; esac\n'
        'printf "%s" "${GH_TOKEN-unset}"\n'
    )
    fake_git.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-provider-canary")
    monkeypatch.setenv("UNRELATED_SECRET", "synthetic-unrelated-canary")
    monkeypatch.setenv("GIT_CONFIG_COUNT", "9")
    monkeypatch.setenv("GH_TOKEN", "synthetic-github-auth")
    assert agent_task.git(tmp_path, "status") == b"unset"
    assert agent_task.git(tmp_path, "fetch") == b"synthetic-github-auth"
    assert "OPENAI_API_KEY" not in agent_task._git_environment(remote=True)
    assert "UNRELATED_SECRET" not in agent_task._git_environment(remote=True)


def test_supervisor_disables_git_hooks_and_new_runs_are_private(repository, tmp_path):
    marker = tmp_path / "hook-ran"
    for name in ("post-checkout", "post-commit"):
        hook = repository / ".git/hooks" / name
        hook.write_text(f'#!/bin/sh\ntouch "{marker}"\n')
        hook.chmod(0o755)
    run, _ = prepare_run(repository, tmp_path)
    assert run.stat().st_mode & 0o077 == 0
    assert (
        agent_task.execute(repository, run, codex="/fake/codex", process=FixtureProcess())["status"]
        == "review_ready"
    )
    assert not marker.exists()


def test_index_staging_uses_verified_bytes_not_clean_filter(repository, tmp_path):
    """A configured clean filter cannot rewrite the bytes committed by the supervisor."""
    run, _ = prepare_run(repository, tmp_path)
    (repository / ".git/info/attributes").write_text("docs/owner.md filter=fixture\n")
    git(repository, "config", "filter.fixture.clean", "sed s/Updated/Filtered/g")
    result = agent_task.execute(repository, run, codex="/fake/codex", process=FixtureProcess())
    assert result["status"] == "review_ready", result
    assert git(repository, "show", f"{result['commit']}:docs/owner.md") == "Updated attempt 1"


def test_checkout_and_inspection_do_not_invoke_external_filters(repository, tmp_path):
    """Configured filters cannot execute during supervisor checkout or diff."""
    marker = tmp_path / "filter-invoked"
    (repository / ".git/info/attributes").write_text("docs/owner.md filter=canary\n")
    for operation in ("clean", "smudge"):
        git(repository, "config", f"filter.canary.{operation}", f"touch {marker}; cat")
    git(repository, "config", "filter.canary.required", "true")
    run, _ = prepare_run(repository, tmp_path)
    (run / "worktree/docs/owner.md").write_text("Updated\n")
    assert agent_task._snapshot(
        run / "worktree",
        manifest(),
        agent_task.git_text(run / "worktree", "rev-parse", "HEAD"),
        None,
    )
    assert not marker.exists()


def test_historical_candidate_credential_blocks_publication(repository, tmp_path, monkeypatch):
    from tools.agent_task_security import CredentialBlocked

    run, state = prepare_run(repository, tmp_path)
    ready = agent_task.execute(repository, run, codex="/fake/codex", process=FixtureProcess())
    assert ready["status"] == "review_ready"
    # A secret may be recognized only at a later stage of an older run.
    monkeypatch.setenv("SYNTHETIC_API_KEY", "Updated attempt 1")
    with pytest.raises(CredentialBlocked):
        agent_task.publish(repository, run)
    assert not git(repository, "ls-remote", "origin", f"refs/heads/{state['branch']}")
