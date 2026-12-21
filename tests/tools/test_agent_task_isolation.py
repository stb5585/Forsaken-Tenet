"""Rootless OCI policy, exact candidate snapshots and fail-closed adapter fixtures."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from tools import agent_task_isolation as isolation
from tools.agent_task_contract import allowed_edit
from tools.agent_task_isolation_checkout import candidate_signature, snapshot_checkout

IMAGE = "sha256:" + "1" * 64


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


@pytest.fixture
def source(tmp_path):
    root = tmp_path / "source"
    root.mkdir()
    git(root, "init", "-q")
    git(root, "config", "user.name", "Fixture")
    git(root, "config", "user.email", "fixture@example.invalid")
    (root / ".gitignore").write_text("tmp/\nsecret.txt\n")
    (root / "docs").mkdir()
    (root / "docs/owner.md").write_text("Original\n")
    git(root, "add", ".")
    git(root, "commit", "-qm", "baseline")
    git(root, "remote", "add", "origin", "https://example.invalid/repo.git")
    return root


def test_snapshot_linked_worktree_candidate(source, tmp_path):
    linked = tmp_path / "linked"
    git(source, "worktree", "add", "--detach", str(linked), "HEAD")
    (linked / "docs/owner.md").write_text("Changed candidate\n")
    (linked / "docs/new.md").write_text("New candidate\n")
    (linked / "secret.txt").write_text("fixture secret, do not copy")
    dest = tmp_path / "standalone"
    base = snapshot_checkout(linked, dest)
    assert candidate_signature(linked) == candidate_signature(dest)
    assert base == git(source, "rev-parse", "HEAD")
    assert (dest / ".git").is_dir()
    assert not (dest / ".git/objects/info/alternates").exists()
    assert git(dest, "remote") == ""
    assert git(dest, "config", "core.hooksPath") == "/dev/null"
    assert not (dest / "secret.txt").exists()
    assert (dest / "docs/new.md").read_text() == "New candidate\n"
    assert (source / "docs/owner.md").read_text() == "Original\n"


@pytest.mark.parametrize("kind", ["staged", "symlink", "deleted", "executable"])
def test_snapshot_rejects_unsupported_candidate(source, tmp_path, kind):
    path = source / "docs/owner.md"
    if kind == "staged":
        path.write_text("Staged")
        git(source, "add", "docs/owner.md")
    elif kind == "symlink":
        path.unlink()
        path.symlink_to(tmp_path / "outside")
    elif kind == "executable":
        path.chmod(0o755)
    else:
        path.unlink()
    with pytest.raises((ValueError, OSError)):
        snapshot_checkout(source, tmp_path / "standalone")


def test_rootless_container_policy(source, tmp_path, monkeypatch):
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    monkeypatch.setenv("OPENAI_API_KEY", "fake-credential")
    monkeypatch.setenv("GH_TOKEN", "fake-git-token")
    args = isolation._container_args(
        "/usr/bin/podman",
        IMAGE,
        source,
        evidence,
        "fixture",
        12.1,
        ["-m", "pytest"],
        uid=1000,
        gid=1000,
    )
    assert "--pull=never" in args and "--network=none" in args and "--rm" in args
    assert "--timeout=13" in args
    assert "--read-only" in args and "--read-only-tmpfs=false" in args
    assert "--cap-drop=ALL" in args and "--security-opt=no-new-privileges" in args
    assert "--userns=keep-id" in args and "--user=1000:1000" in args
    assert "--cgroupns=private" in args and "--pid=private" in args
    assert "--memory=4294967296" in args and "--pids-limit=512" in args and "--cpus=2" in args
    assert "--http-proxy=false" in args
    assert [a for a in args if a.startswith("--volume=")] == [
        f"--volume={source}:/workspace:ro",
        f"--volume={evidence}:/workspace/tmp/agent-task/evidence:rw",
    ]
    assert args[-3:] == [IMAGE, "-m", "pytest"]
    assert all("fake-credential" not in arg and "fake-git-token" not in arg for arg in args)
    env = isolation._engine_environment()
    assert "OPENAI_API_KEY" not in env and "GH_TOKEN" not in env
    with pytest.raises(ValueError):
        isolation._container_args(
            "podman", "latest", source, None, "fixture", 10, [], uid=1000, gid=1000
        )
    with pytest.raises(ValueError):
        isolation._container_args("podman", IMAGE, source, None, "fixture", 10, [], uid=0, gid=0)


@pytest.mark.parametrize("content, expected", [("value = 1\n", 0), ("import os\n", 1)])
def test_fixed_ruff_checks_unwritable_checkout_without_cache(
    tmp_path, monkeypatch, content, expected
):
    checkout = tmp_path / "checkout"
    src = checkout / "src"
    src.mkdir(parents=True)
    code = src / "example.py"
    code.write_text(content)
    task = {"verification": {"profile": "code", "tests": [], "runtime_scenarios": []}}
    command = dict(isolation.verification_commands(task, Path(sys.executable), checkout))["ruff"]
    assert command[1:] == ["-m", "ruff", "check", "--no-cache", "src"]
    # A cache directory within the checkout must not be needed even if configured.
    monkeypatch.setenv("RUFF_CACHE_DIR", str(checkout / ".ruff_cache"))
    code.chmod(0o444)
    src.chmod(0o555)
    checkout.chmod(0o555)
    try:
        result = subprocess.run(command, cwd=checkout, capture_output=True, text=True, timeout=20)
        assert result.returncode == expected, result.stdout + result.stderr
        assert not (checkout / ".ruff_cache").exists()
        if expected:
            assert "F401" in result.stdout
        assert code.read_text() == content
    finally:
        checkout.chmod(0o755)
        src.chmod(0o755)
        code.chmod(0o644)


@pytest.mark.parametrize(
    "rootless, version, controllers",
    [
        (False, "v2", ["cpu", "memory", "pids"]),
        (True, "v1", ["cpu", "memory", "pids"]),
        (True, "v2", ["cpu", "pids"]),
    ],
)
def test_engine_rejects_unenforceable_limits(rootless, version, controllers):
    with pytest.raises(ValueError, match="rootless"):
        isolation._checked_engine_info(
            {
                "host": {
                    "security": {"rootless": rootless},
                    "cgroupVersion": version,
                    "cgroupControllers": controllers,
                }
            }
        )


def test_translate_only_fixed_python_command(source):
    python = Path("/host/venv/bin/python")
    assert (
        isolation._command_args(
            [
                str(python),
                "-m",
                "tools.runtime_session",
                "--output-dir",
                str(source / "tmp/evidence"),
            ],
            python,
            source,
        )[-1]
        == "/workspace/tmp/evidence"
    )
    with pytest.raises(ValueError, match="escapes"):
        isolation._command_args([str(python), "/outside"], python, source)
    with pytest.raises(ValueError, match="fixed"):
        isolation._command_args(["bash", "-c", "true"], python, source)


def test_no_execution_without_actual_preflight(source, tmp_path, monkeypatch):
    adapter = isolation.PodmanIsolation(IMAGE, executable="/fake/podman")
    monkeypatch.setattr(adapter, "_inspect", lambda: (_ for _ in ()).throw(ValueError("blocked")))

    def unexpected(*args, **kwargs):
        pytest.fail("No candidate process may run without successful preflight")

    monkeypatch.setattr(isolation, "run_process", unexpected)
    assert (
        adapter.preflight(
            source,
            Path("/host/python"),
            tmp_path / "preflight.log",
            tmp_path / "sentinel",
            tmp_path / "scratch",
        )["status"]
        == "failed"
    )
    assert (
        adapter.run(
            source,
            Path("/host/python"),
            ["/host/python", "-m", "pytest"],
            tmp_path / "gate.log",
            10,
            tmp_path / "scratch",
            None,
        )["status"]
        == "failed"
    )


@pytest.mark.parametrize("cleanup_ok, marker", [(True, True), (False, True), (True, False)])
def test_preflight_requires_probe_marker_and_cleanup(
    source, tmp_path, monkeypatch, cleanup_ok, marker
):
    adapter = isolation.PodmanIsolation(IMAGE, executable="/fake/podman")
    monkeypatch.setattr(adapter, "_inspect", lambda: None)
    calls = []

    def fake_run(command, cwd, env, log, seconds, **kwargs):
        calls.append(command)
        log.write_text(
            "isolation probe started\nasyncio cross-thread wakeup passed"
            if marker
            else "unexpected"
        )
        return {"status": "passed", "returncode": 0, "log": str(log)}

    def fake_engine(*args):
        calls.append(args)
        return subprocess.CompletedProcess(
            args, 1 if args[:2] == ("container", "exists") and cleanup_ok else 0, "", ""
        )

    monkeypatch.setattr(isolation, "run_process", fake_run)
    monkeypatch.setattr(adapter, "_engine", fake_engine)
    observation = adapter.preflight(
        source,
        Path("/host/python"),
        tmp_path / "preflight.log",
        tmp_path / "sentinel",
        tmp_path / "scratch",
    )
    assert adapter._qualified is (cleanup_ok and marker)
    assert observation["status"] == ("passed" if cleanup_ok and marker else "failed")
    assert calls[0][3] == "create"
    assert calls[1][3] == "init"
    assert calls[2][2:4] == ["start", "--attach"]
    assert calls[3][0] == "rm"
    assert calls[4][:2] == ("container", "exists")
    assert set(observation["stages"]) == {"create", "initialize", "execute", "cleanup"}
    assert observation["execution_timeout"] == isolation.PROBE_TIMEOUT
    assert observation["phase"] == ("execute" if cleanup_ok else "cleanup")
    assert observation["stages"]["cleanup"]["status"] == ("passed" if cleanup_ok else "failed")


def test_unconfirmed_cleanup_persists_lease_and_recovery_is_exact(source, tmp_path, monkeypatch):
    lease = tmp_path / "isolation-lease.json"
    adapter = isolation.PodmanIsolation(IMAGE, executable="/fake/podman", lease=lease)
    monkeypatch.setattr(adapter, "_inspect", lambda: None)
    observed = []

    def fake_run(command, cwd, env, log, seconds, **kwargs):
        marker = json.loads(lease.read_text())
        assert marker["container"].startswith("tenet-isolation-")
        observed.append(marker["container"])
        log.write_text("isolation probe started\nasyncio cross-thread wakeup passed")
        return {"status": "passed", "returncode": 0, "log": str(log)}

    monkeypatch.setattr(isolation, "run_process", fake_run)
    monkeypatch.setattr(
        adapter, "_engine", lambda *args: subprocess.CompletedProcess(args, 0, "", "")
    )
    result = adapter.preflight(
        source,
        Path("/host/python"),
        tmp_path / "probe.log",
        tmp_path / "sentinel",
        tmp_path / "scratch",
    )
    assert result["phase"] == "cleanup" and result["status"] == "failed" and lease.exists()
    recovered = isolation.PodmanIsolation(IMAGE, executable="/fake/podman", lease=lease)
    monkeypatch.setattr(recovered, "_inspect", lambda: None)
    assert (
        recovered.preflight(
            source,
            Path("/host/python"),
            tmp_path / "probe2.log",
            tmp_path / "sentinel",
            tmp_path / "scratch",
        )["status"]
        == "failed"
    )
    assert len(observed) == 3
    operations = []

    def engine(*args):
        operations.append(args)
        return subprocess.CompletedProcess(args, 1 if args[0] == "container" else 0, "", "")

    monkeypatch.setattr(recovered, "_engine", engine)
    recovered.recover()
    assert not lease.exists()
    assert all(args[-1] == observed[0] for args in operations)


@pytest.mark.parametrize("blocked_phase", ["create", "initialize", "execute", None])
def test_isolation_lifecycle_has_separate_bounded_stages(
    source, tmp_path, monkeypatch, blocked_phase
):
    adapter = isolation.PodmanIsolation(IMAGE, executable="/fake/podman")
    monkeypatch.setattr(adapter, "_inspect", lambda: None)
    clock = [100.0]
    monkeypatch.setattr(isolation.time, "monotonic", lambda: clock[0])
    calls = []

    def fake_run(command, cwd, env, log, seconds, **kwargs):
        phase = (
            "create" if "create" in command else "initialize" if "init" in command else "execute"
        )
        calls.append((phase, command, seconds, log.name))
        log.write_text(
            "isolation probe started\nasyncio cross-thread wakeup passed"
            if phase == "execute"
            else phase
        )
        status = "timeout" if phase == blocked_phase else "passed"
        clock[0] += 75.0 if phase == "create" else 10.0
        return {
            "status": status,
            "returncode": -9 if status == "timeout" else 0,
            "seconds": 75.0 if phase == "create" else 10.0,
            "log": str(log),
        }

    cleanup_calls = []

    def engine(*args):
        cleanup_calls.append(args)
        return subprocess.CompletedProcess(args, 1 if args[0] == "container" else 0, "", "")

    monkeypatch.setattr(isolation, "run_process", fake_run)
    monkeypatch.setattr(adapter, "_engine", engine)
    result = adapter.preflight(
        source,
        Path("/host/python"),
        tmp_path / "preflight.log",
        tmp_path / "sentinel",
        tmp_path / "scratch",
    )
    assert result["phase"] == (blocked_phase or "execute")
    assert result["status"] == ("timeout" if blocked_phase else "passed")
    assert adapter._qualified is (blocked_phase is None)
    assert result["probe_started"] is (blocked_phase not in ("create", "initialize"))
    assert calls[0][2] == isolation.PREPARATION_TIMEOUT
    assert calls[0][3] == "preflight.create.log"
    assert "--timeout=60" in calls[0][1]
    assert "--network=none" in calls[0][1]
    if blocked_phase != "create":
        assert calls[1][2] == isolation.PREPARATION_TIMEOUT - 75
        assert calls[1][3] == "preflight.initialize.log"
    if blocked_phase not in ("create", "initialize"):
        assert calls[2][2] == isolation.PROBE_TIMEOUT
        assert calls[2][3] == "preflight.log"
    else:
        assert not any(call[0] == "execute" for call in calls)
        assert blocked_phase in (tmp_path / "preflight.log").read_text()
    assert [args[0] for args in cleanup_calls] == ["rm", "container"]
    assert result["stages"]["cleanup"]["status"] == "passed"


def test_preparation_budget_exhaustion_cannot_start_candidate(source, tmp_path, monkeypatch):
    adapter = isolation.PodmanIsolation(IMAGE, executable="/fake/podman")
    monkeypatch.setattr(adapter, "_inspect", lambda: None)
    clock = [100.0]
    monkeypatch.setattr(isolation.time, "monotonic", lambda: clock[0])

    def fake_run(command, cwd, env, log, seconds, **kwargs):
        assert "create" in command
        clock[0] += isolation.PREPARATION_TIMEOUT
        log.write_text("created after deadline")
        return {"status": "passed", "returncode": 0, "log": str(log)}

    monkeypatch.setattr(isolation, "run_process", fake_run)
    monkeypatch.setattr(
        adapter,
        "_engine",
        lambda *args: subprocess.CompletedProcess(args, 1 if args[0] == "container" else 0),
    )
    result = adapter.preflight(
        source,
        Path("/host/python"),
        tmp_path / "preflight.log",
        tmp_path / "sentinel",
        tmp_path / "scratch",
    )
    assert result["phase"] == "create"
    assert result["status"] == "timeout"
    assert result["stages"]["create"]["status"] == "timeout"
    assert "execute" not in result["stages"] and not adapter._qualified


def test_cached_snapshot_rejects_mutated_candidate(source, tmp_path):
    adapter = isolation.PodmanIsolation(IMAGE, executable="/fake/podman")
    adapter._checkout(source, tmp_path / "scratch")
    (source / "docs/owner.md").write_text("New content")
    with pytest.raises(ValueError, match="changed"):
        adapter._checkout(source, tmp_path / "scratch")


def test_qualification_missing_engine_is_infrastructure_block(source, tmp_path, monkeypatch):
    monkeypatch.setattr(isolation.shutil, "which", lambda name: None)
    out = tmp_path / "output"
    report = isolation.qualify(source, out, IMAGE)
    assert report["status"] == "infrastructure_blocked"
    assert report["evidence_kind"] == "infrastructure"
    assert not report["checks"]
    assert json.loads((out / "report.json").read_text()) == report


@pytest.mark.parametrize(
    "path",
    [
        "tools/agent_task_isolation.py",
        "tools/agent_task_isolation_checkout.py",
        "docs/AGENT_EXECUTION_ISOLATION.md",
    ],
)
def test_isolation_boundary_protected(path):
    with pytest.raises(ValueError, match="Protected"):
        allowed_edit(path)


@pytest.mark.parametrize(
    "timeout_mode, gate_preparation_failure, full",
    [
        ("valid", False, False),
        ("valid", False, True),
        ("missing_marker", False, False),
        ("valid", True, False),
        ("exit255", False, False),
        ("signal_exit", False, False),
        ("cleanup_failed", False, False),
        ("early_success", False, False),
        ("preparation_timeout", False, False),
    ],
)
def test_model_free_qualification_orchestration(
    source, tmp_path, monkeypatch, timeout_mode, gate_preparation_failure, full
):
    tests = source / "tests"
    tests.mkdir()
    (tests / "test_baseline.py").write_text("def test_example(): pass\n")
    git(source, "add", ".")
    git(source, "commit", "-qm", "trusted fixture test")
    calls = []

    def probe(self, workspace, python, log, sentinel, scratch, *, read_only=False):
        calls.append(("preflight", read_only))
        log.write_text("fixture probe")
        return {"status": "passed", "returncode": 0}

    def run(self, workspace, python, command, log, seconds, scratch, on_spawn):
        assert (workspace / "tests/test_agent_isolation_canary.py").is_file()
        calls.append(command)
        log.write_text("fixture gate")
        if gate_preparation_failure:
            return {"status": "timeout", "returncode": -9, "phase": "initialize"}
        return {"status": "passed", "returncode": 0}

    def timeout_probe(self, workspace, log, scratch):
        calls.append(("timeout-probe",))
        log.write_text(
            "startup failed" if timeout_mode == "missing_marker" else "timeout probe started"
        )
        return {
            "status": (
                "failed"
                if timeout_mode in ("exit255", "signal_exit", "cleanup_failed")
                else "passed" if timeout_mode == "early_success" else "timeout"
            ),
            "returncode": {"exit255": 255, "signal_exit": 137, "early_success": 0}.get(
                timeout_mode, -9
            ),
            "phase": (
                "initialize"
                if timeout_mode == "preparation_timeout"
                else "cleanup" if timeout_mode == "cleanup_failed" else "execute"
            ),
            "stages": {
                "cleanup": {"status": "failed" if timeout_mode == "cleanup_failed" else "passed"}
            },
        }

    monkeypatch.setattr(isolation.PodmanIsolation, "_inspect", lambda self: None)
    monkeypatch.setattr(isolation.PodmanIsolation, "preflight", probe)
    monkeypatch.setattr(isolation.PodmanIsolation, "_timeout_cleanup_probe", timeout_probe)
    monkeypatch.setattr(isolation.PodmanIsolation, "run", run)
    output = tmp_path / "qualification"
    report = isolation.qualify(source, output, IMAGE, full=full)
    assert report["evidence_kind"] == "infrastructure"
    assert report["profile"] == ("full" if full else "smoke")
    assert calls[:2] == [("preflight", False), ("preflight", True)]
    assert calls[2] == ("timeout-probe",)
    accepted = timeout_mode == "valid" and not gate_preparation_failure
    assert report["status"] == ("passed" if accepted else "infrastructure_blocked")
    expected = [
        "context",
        "dependencies",
        "maintenance",
        "black",
        "isort",
        "ruff",
        "mypy",
        "asset_budget",
        "ability_taxonomy",
        "contact_fit",
        "focused_tests",
        "runtime_keyed-door",
    ]
    if full:
        expected.append("full_tests")
    assert [x["name"] for x in report["checks"]] == (
        expected if accepted else ["context"] if gate_preparation_failure else []
    )
    assert not (tests / "test_agent_isolation_canary.py").exists()


def test_qualification_rejects_dirty_owner_checkout(source, tmp_path, monkeypatch):
    monkeypatch.setattr(isolation.PodmanIsolation, "_inspect", lambda self: None)
    (source / "docs/owner.md").write_text("unapproved local change")
    report = isolation.qualify(source, tmp_path / "qualification", IMAGE)
    assert report["status"] == "infrastructure_blocked"
    assert "clean trusted checkout" in report["error"]
    assert not report["checks"]


def test_session_deadline_clamps_preparation_and_execution(source, tmp_path, monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(isolation.time, "monotonic", lambda: clock[0])
    adapter = isolation.PodmanIsolation(IMAGE, executable="/fake/podman", deadline=125.0)
    monkeypatch.setattr(adapter, "_inspect", lambda: None)
    budgets = []

    def process(command, cwd, env, log, seconds, **kwargs):
        budgets.append(seconds)
        clock[0] += 10.0
        log.write_text("isolation probe started\nasyncio cross-thread wakeup passed")
        return {"status": "passed", "returncode": 0, "log": str(log)}

    monkeypatch.setattr(isolation, "run_process", process)
    monkeypatch.setattr(
        adapter,
        "_engine",
        lambda *args: subprocess.CompletedProcess(args, 1 if args[0] == "container" else 0),
    )
    result = adapter.preflight(
        source,
        Path("/host/python"),
        tmp_path / "probe.log",
        tmp_path / "sentinel",
        tmp_path / "scratch",
    )
    assert budgets == [25.0, 15.0, 5.0]
    assert result["status"] == "timeout" and not adapter._qualified


def test_timeout_probe_separates_only_synthetic_watchdogs(source, tmp_path, monkeypatch):
    adapter = isolation.PodmanIsolation(IMAGE, executable="/fake/podman")
    adapter._qualified = True
    calls = []

    def process(command, cwd, env, log, seconds, **kwargs):
        calls.append((command, seconds))
        log.write_text("timeout probe started")
        return {
            "status": "timeout" if "start" in command else "passed",
            "returncode": -9 if "start" in command else 0,
            "log": str(log),
        }

    monkeypatch.setattr(isolation, "run_process", process)
    monkeypatch.setattr(
        adapter,
        "_engine",
        lambda *args: subprocess.CompletedProcess(args, 1 if args[0] == "container" else 0),
    )
    log = tmp_path / "timeout.log"
    scratch = tmp_path / "scratch"
    probe = adapter._timeout_cleanup_probe(source, log, scratch)
    assert "--timeout=10" in calls[0][0]
    assert calls[2][1] == 3
    assert probe["execution_timeout"] == 3 and probe["container_watchdog_seconds"] == 10
    assert probe["stages"]["cleanup"]["status"] == "passed"
    calls.clear()
    normal = adapter.run(
        source,
        Path("/host/python"),
        ["/host/python", "-m", "pytest"],
        tmp_path / "gate.log",
        3,
        scratch,
        None,
    )
    assert "--timeout=3" in calls[0][0] and calls[2][1] == 3
    assert normal["container_watchdog_seconds"] == normal["execution_timeout"] == 3
    with pytest.raises(ValueError, match="fixed synthetic cleanup probe"):
        adapter._invoke(source, None, ["-m", "pytest"], log, 3, cleanup_probe=True)


def test_timeout_probe_cannot_run_before_preflight(source, tmp_path):
    adapter = isolation.PodmanIsolation(IMAGE, executable="/fake/podman")
    result = adapter._timeout_cleanup_probe(source, tmp_path / "probe.log", tmp_path / "scratch")
    assert result["status"] == "failed"
    assert not (tmp_path / "scratch").exists()


def test_qualification_cli_reports_failed_stage_without_printing_logs(
    tmp_path, monkeypatch, capsys
):
    report = {
        "status": "infrastructure_blocked",
        "checks": [],
        "preflight": {"status": "passed", "returncode": 0},
        "review_preflight": {"status": "passed", "returncode": 0},
        "timeout_cleanup": {
            "status": "failed",
            "phase": "execute",
            "returncode": 255,
            "error": "synthetic-sensitive-log-content",
        },
    }
    monkeypatch.setattr(isolation, "qualify", lambda *args, **kwargs: report)
    assert isolation.main(["--image", IMAGE, "--output-dir", str(tmp_path / "out")]) == 1
    stdout = capsys.readouterr().out
    assert "Last stage: timeout_cleanup; phase=execute; status=failed; returncode=255" in stdout
    assert "synthetic-sensitive-log-content" not in stdout
