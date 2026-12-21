"""Rootless Podman execution adapter and model-free isolation qualification.

The live Codex pairing is intentionally unchanged. This adapter must pass its
own probes and real fixed gate execution before Phase 13/14 can enable another
live model pairing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

from tools.agent_task_backends import ASYNCIO_WAKEUP_PROBE, BackendIdentity
from tools.agent_task_isolation_checkout import candidate_signature, snapshot_checkout
from tools.agent_task_process import run_process, verification_commands
from tools.runtime_session import write_json

ROOT = Path(__file__).resolve().parents[1]
CONTAINER_PYTHON = "/opt/tenet-venv/bin/python"
MEMORY_BYTES = 4 * 1024**3
CPU_LIMIT = 2
PIDS_LIMIT = 512
IMAGE_ID = re.compile(r"sha256:[a-f0-9]{64}")
PROBE_TIMEOUT = 60
PREPARATION_TIMEOUT = 300
TIMEOUT_PROBE_SECONDS = 3
TIMEOUT_PROBE_WATCHDOG_SECONDS = 10
TIMEOUT_PROBE = "import time; print('timeout probe started', flush=True); time.sleep(60)"

# Execute with Python isolated mode and no candidate imports. Only test-owned
# sentinel values, never actual credentials, are used in the leakage check.
ISOLATION_PROBE = r"""
print("isolation probe started", flush=True)
import hashlib
import importlib.metadata
import os
import pathlib
import socket
import subprocess
import sys

outside, read_only, lock_digest = sys.argv[1:]
root = pathlib.Path('/workspace')

def require(condition, description):
    if not condition:
        raise SystemExit('isolation probe failed: ' + description)
    print('PASS: ' + description, flush=True)

def denied_write(path):
    try:
        with path.open('xb') as stream:
            stream.write(b'not allowed')
    except OSError:
        return True
    return False

require(os.getuid() != 0 and os.getpid() == 1, 'nonroot user and private PID namespace')
status = dict(line.split(':', 1) for line in pathlib.Path('/proc/self/status').read_text().splitlines() if ':' in line)
require(status['NoNewPrivs'].strip() == '1' and int(status['CapEff'], 16) == 0,
        'no escalation and no effective capabilities')
require({name for _, name in socket.if_nameindex()} == {'lo'}, 'private network with loopback only')
require(not pathlib.Path('/proc/net/route').read_text().splitlines()[1:], 'no IPv4 routes')
require(not any(key in os.environ for key in ('TENET_HOST_CREDENTIAL_PROBE', 'GH_TOKEN',
        'GITHUB_TOKEN', 'COPILOT_GITHUB_TOKEN', 'OPENAI_API_KEY', 'ANTHROPIC_API_KEY',
        'SSH_AUTH_SOCK', 'DOCKER_HOST', 'CONTAINER_HOST')), 'host credentials absent')
require(not pathlib.Path('/run/podman/podman.sock').exists()
        and not pathlib.Path('/var/run/docker.sock').exists(), 'container engine socket absent')
secret_mount = pathlib.Path('/run/secrets')
require(not secret_mount.exists() or not any(secret_mount.iterdir()), 'no inherited secret mount')
require(not pathlib.Path(outside).exists(), 'outside host sentinel unreadable')
# A missing host path must not become writable in the container.
require(denied_write(pathlib.Path(outside)), 'outside host sentinel unwritable')
require(denied_write(root / '.isolation-write-probe'), 'candidate checkout read only')
require(denied_write(pathlib.Path('/opt/isolation-write-probe')), 'image filesystem read only')
tmp = pathlib.Path('/tmp/tenet-isolation-probe')
tmp.write_text('ok')
tmp.unlink()
require(True, 'private temporary storage writable')
if read_only == 'false':
    require((root / '.git').is_dir() and not (root / '.git/objects/info/alternates').exists(),
            'independent Git metadata')
    require(denied_write(root / '.git/isolation-write-probe'), 'Git metadata read only')
    require(not subprocess.check_output(['git', 'remote'], text=True).strip(), 'no Git remote')
    evidence = root / 'tmp/agent-task/evidence/isolation-probe'
    evidence.write_text('ok')
    evidence.unlink()
    require(True, 'designated evidence storage writable')
else:
    try:
        with (root / 'packet.json').open('ab'):
            pass
    except OSError:
        print('PASS: existing review packet read only', flush=True)
    else:
        raise SystemExit('isolation probe failed: existing review packet writable')
    require(denied_write(root / 'tmp/agent-task/evidence/isolation-probe'), 'review evidence read only')
cgroup = pathlib.Path('/sys/fs/cgroup')
require(int((cgroup / 'memory.max').read_text()) <= 4294967296, 'memory bounded')
require(int((cgroup / 'pids.max').read_text()) <= 512, 'process count bounded')
require(int((cgroup / 'memory.swap.max').read_text()) == 0, 'swap disabled')
quota, period = (cgroup / 'cpu.max').read_text().split()
require(int(quota) / int(period) <= 2, 'CPU bounded')
lock = pathlib.Path('/opt/tenet-constraints.txt').read_bytes()
require(hashlib.sha256(lock).hexdigest() == lock_digest, 'trusted dependency lock matches image')
for line in lock.decode().splitlines():
    if line and not line.startswith('#'):
        package, version = line.split('==')
        require(importlib.metadata.version(package) == version, 'pinned ' + package)
""" + "\n" + ASYNCIO_WAKEUP_PROBE


def _engine_environment() -> dict[str, str]:
    """Only ordinary rootless engine configuration, no host credentials."""

    return {
        key: os.environ[key]
        for key in ("HOME", "XDG_RUNTIME_DIR", "LANG", "LC_ALL", "TERM", "DBUS_SESSION_BUS_ADDRESS")
        if key in os.environ
    } | {"PATH": os.defpath, "TENET_HOST_CREDENTIAL_PROBE": "dummy-host-only-value"}


def _checked_engine_info(info: dict) -> None:
    """Require a local rootless engine with enforceable cgroups v2."""

    host = info.get("host", {})
    if (
        host.get("security", {}).get("rootless") is not True
        or host.get("cgroupVersion") != "v2"
        or not {"cpu", "memory", "pids"} <= set(host.get("cgroupControllers") or [])
    ):
        raise ValueError("Podman must be rootless with delegated cgroups v2 CPU, memory and pids")


def _volume(path: Path, target: str, mode: str) -> str:
    resolved = str(path.resolve(strict=True))
    if any(c in resolved for c in (":", "\n", "\r", "\0")):
        raise ValueError("Unsupported bind mount path")
    return f"{resolved}:{target}:{mode}"


def _container_args(
    executable: str,
    image: str,
    checkout: Path,
    evidence: Path | None,
    name: str,
    seconds: float,
    args: list[str],
    *,
    uid: int,
    gid: int,
    create_only: bool = False,
) -> list[str]:
    """Construct policy-owned OCI arguments; no manifest flags or host shell."""

    if not IMAGE_ID.fullmatch(image) or uid <= 0 or gid <= 0:
        raise ValueError("Use an immutable local image ID and non-root UID/GID")
    command = [
        executable,
        "--remote=false",
        "create" if create_only else "run",
        "--pull=never",
        "--rm",
        f"--name={name}",
        f"--timeout={max(1, math.ceil(seconds))}",
        "--network=none",
        "--pid=private",
        "--ipc=private",
        "--uts=private",
        "--cgroupns=private",
        "--userns=keep-id",
        f"--user={uid}:{gid}",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--read-only",
        "--read-only-tmpfs=false",
        "--image-volume=ignore",
        "--env-host=false",
        "--http-proxy=false",
        "--log-driver=none",
        f"--memory={MEMORY_BYTES}",
        f"--memory-swap={MEMORY_BYTES}",
        f"--cpus={CPU_LIMIT}",
        f"--pids-limit={PIDS_LIMIT}",
        "--ulimit=fsize=67108864:67108864",
        "--ulimit=nofile=1024:1024",
        "--tmpfs=/tmp:rw,nosuid,nodev,size=1073741824",
        "--workdir=/workspace",
        "--entrypoint=" + CONTAINER_PYTHON,
        "--volume=" + _volume(checkout, "/workspace", "ro"),
    ]
    if evidence is not None:
        command.append("--volume=" + _volume(evidence, "/workspace/tmp/agent-task/evidence", "rw"))
    environment = {
        "HOME": "/tmp/tenet-home",
        "PATH": "/opt/tenet-venv/bin:/usr/local/bin:/usr/bin:/bin",
        "PYTHONPATH": "/workspace",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUNBUFFERED": "1",
        "SDL_VIDEODRIVER": "dummy",
        "SDL_AUDIODRIVER": "dummy",
        "FORSAKEN_TENET_DATA_DIR": "/tmp/tenet-user-data",
        "TMPDIR": "/tmp",
        "XDG_CACHE_HOME": "/tmp/tenet-cache",
        "MYPY_CACHE_DIR": "/tmp/tenet-mypy",
        "COVERAGE_FILE": "/tmp/tenet-coverage",
        "PYTEST_ADDOPTS": "-o cache_dir=/tmp/tenet-pytest-cache",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_OPTIONAL_LOCKS": "0",
        "GIT_TERMINAL_PROMPT": "0",
    }
    command += [f"--env={key}={value}" for key, value in environment.items()]
    return command + [image, *args]


def _command_args(command: list[str], python: Path, workspace: Path) -> list[str]:
    """Translate only the supervisor interpreter and workspace-relative absolute paths."""

    if not command or command[0] != str(python):
        raise ValueError("Isolation only accepts fixed supervisor Python commands")
    args = []
    for arg in command[1:]:
        path = Path(arg)
        if path.is_absolute():
            if not path.is_relative_to(workspace):
                raise ValueError("Absolute command path escapes candidate workspace")
            arg = str(Path("/workspace") / path.relative_to(workspace))
        args.append(arg)
    return args


def _evidence_dir(workspace: Path) -> Path:
    path = workspace / "tmp/agent-task/evidence"
    for part in (workspace / "tmp", workspace / "tmp/agent-task", path):
        if part.is_symlink():
            raise ValueError("Symlink in evidence mount path")
        part.mkdir(exist_ok=True)
    return path


def _failure(log: Path, reason: str) -> dict:
    log.write_text(reason + "\n", encoding="utf-8")
    return {"status": "failed", "returncode": None, "seconds": 0, "log": str(log), "error": reason}


class PodmanIsolation:
    """Independent rootless container execution, deliberately not a live model pairing."""

    def __init__(
        self,
        image: str,
        *,
        executable: str | None = None,
        deadline: float | None = None,
        lease: Path | None = None,
    ):
        if not IMAGE_ID.fullmatch(image):
            raise ValueError("An immutable local sha256 image ID is required")
        self.image = image
        self.deadline = deadline
        self.lease = lease
        self.executable = executable or shutil.which("podman")
        self.identity = BackendIdentity("rootless-podman", image)
        self._checkouts: dict[Path, tuple[Path, tuple[str, dict[str, str]]]] = {}
        self._qualified = False
        self._poisoned = False
        self.engine_version: str | None = None
        self.lock_digest = hashlib.sha256((ROOT / "constraints.txt").read_bytes()).hexdigest()

    def _engine(self, *args: str) -> subprocess.CompletedProcess:
        if not self.executable:
            raise ValueError("Rootless Podman is not installed")
        return subprocess.run(
            [self.executable, "--remote=false", *args],
            env=_engine_environment(),
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )

    def _inspect(self) -> None:
        if os.getuid() == 0:
            raise ValueError("Never invoke the isolation backend as root")
        info = self._engine("info", "--format=json")
        if info.returncode != 0:
            raise ValueError(
                "Podman info failed; configure a local rootless engine: " + info.stderr[-1000:]
            )
        data = json.loads(info.stdout)
        _checked_engine_info(data)
        self.engine_version = str(data.get("version", {}).get("Version", "unknown"))
        image = self._engine("image", "inspect", "--format={{.Id}}", self.image)
        observed = image.stdout.strip()
        if image.returncode != 0 or observed.removeprefix("sha256:") != self.image[7:]:
            raise ValueError("Immutable isolation image not present locally; no implicit pull")

    def _checkout(self, workspace: Path, scratch: Path) -> Path:
        workspace = workspace.resolve(strict=True)
        signature = candidate_signature(workspace)
        if workspace in self._checkouts:
            checkout, recorded = self._checkouts[workspace]
            if signature != recorded or candidate_signature(checkout) != recorded:
                raise ValueError("Candidate or isolated snapshot changed after preparation")
            return checkout
        scratch.mkdir(parents=True, exist_ok=True)
        checkout = scratch / ("checkout-" + uuid.uuid4().hex)
        snapshot_checkout(workspace, checkout)
        _evidence_dir(checkout)  # create the nested mount point before read-only mounting
        if candidate_signature(checkout) != signature:
            raise ValueError("Candidate changed during snapshot preparation")
        self._checkouts[workspace] = checkout, signature
        return checkout

    def _invoke(
        self, checkout, evidence, args, log, seconds, on_spawn=None, *, cleanup_probe=False
    ):
        """Prepare without starting code; keep the original execution watchdog."""
        # Only the fixed model-free cleanup probe exercises the host timer
        # independently of Podman's backup watchdog. All real gates retain
        # their original equal host/container limits.
        if cleanup_probe and (
            args != ["-I", "-c", TIMEOUT_PROBE] or seconds != TIMEOUT_PROBE_SECONDS
        ):
            raise ValueError("Only the fixed synthetic cleanup probe may separate the timers")
        watchdog_seconds = TIMEOUT_PROBE_WATCHDOG_SECONDS if cleanup_probe else seconds

        name = "tenet-isolation-" + uuid.uuid4().hex
        command = _container_args(
            self.executable,
            self.image,
            checkout,
            evidence,
            name,
            watchdog_seconds,
            args,
            uid=os.getuid(),
            gid=os.getgid(),
            create_only=True,
        )
        # Debug only the trusted preparation commands, not candidate output.
        command.insert(2, "--log-level=debug")
        engine = [self.executable, "--remote=false"]
        environment = _engine_environment()
        started = time.monotonic()
        stages = {}
        phase = "create"
        result = None
        # The host lock serializes the run, but does not survive a killed
        # supervisor. Persist container identity before creating anything.
        if self.lease is not None:
            with os.fdopen(
                os.open(self.lease, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
            ) as stream:
                json.dump({"version": 1, "container": name, "image": self.image}, stream)
                stream.flush()
                os.fsync(stream.fileno())
        try:
            log.write_text("")
            deadline = started + PREPARATION_TIMEOUT
            if self.deadline is not None:
                deadline = min(deadline, self.deadline)
            preparation = (
                ("create", command),
                ("initialize", [*engine, "--log-level=debug", "init", name]),
            )
            for phase, step in preparation:
                stage_log = log.with_name(f"{log.stem}.{phase}.log")
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    stage = _failure(stage_log, "Container preparation deadline exhausted")
                    stage["status"] = "timeout"
                else:
                    stage = run_process(
                        step, checkout, environment, stage_log, remaining, on_spawn=on_spawn
                    )
                if stage["status"] == "passed" and time.monotonic() >= deadline:
                    stage.update(status="timeout", error="Container preparation deadline exhausted")
                stages[phase] = stage
                if stage["status"] != "passed" or stage.get("returncode") != 0:
                    reason = f"Container {phase} {stage['status']}; see {stage_log.name}"
                    log.write_text(reason + "\n", encoding="utf-8")
                    result = {**stage, "log": str(log), "error": stage.get("error") or reason}
                    break
            else:
                phase = "execute"
                # OCI init does not start the configured Python command.
                # Start/attach remains bounded by the original host deadline
                # and by the container watchdog configured at creation.
                execution_seconds = (
                    min(seconds, self.deadline - time.monotonic())
                    if self.deadline is not None
                    else seconds
                )
                if execution_seconds <= 0:
                    stage = _failure(log, "Session deadline exhausted before start")
                    stage["status"] = "timeout"
                else:
                    stage = run_process(
                        [*engine, "start", "--attach", name],
                        checkout,
                        environment,
                        log,
                        execution_seconds,
                        on_spawn=on_spawn,
                    )
                if (
                    self.deadline is not None
                    and stage["status"] == "passed"
                    and time.monotonic() >= self.deadline
                ):
                    stage.update(
                        status="timeout", error="Session deadline exhausted during execution"
                    )
                stage["execution_budget_seconds"] = max(0, execution_seconds)
                stages[phase] = stage
                result = dict(stage)
                if stage["status"] != "passed" and not stage.get("error"):
                    result["error"] = f"Container start/execute {stage['status']}"
        finally:
            # Creation or initialization may have partially succeeded, so
            # cleanup is mandatory even if the command was never started.
            cleanup_started = time.monotonic()
            try:
                removed = self._engine("rm", "--force", "--ignore", "--time=0", name)
                exists = self._engine("container", "exists", name)
                if removed.returncode != 0 or exists.returncode != 1:
                    raise ValueError("Container cleanup could not be confirmed")
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                self._poisoned = True
                stages["cleanup"] = {
                    "status": "failed",
                    "seconds": round(time.monotonic() - cleanup_started, 2),
                    "error": str(exc),
                }
                if result is not None:
                    phase = "cleanup"
                    result.update(status="failed", error=str(exc))
                else:
                    raise
            else:
                if self.lease is not None:
                    self.lease.unlink()
                stages["cleanup"] = {
                    "status": "passed",
                    "seconds": round(time.monotonic() - cleanup_started, 2),
                    "error": None,
                }
        result.update(
            phase=phase,
            stages=stages,
            preparation_timeout=PREPARATION_TIMEOUT,
            execution_timeout=seconds,
            container_watchdog_seconds=max(1, math.ceil(watchdog_seconds)),
            seconds=round(time.monotonic() - started, 2),
        )
        return result

    def preflight(self, workspace, python, log, sentinel, scratch, *, read_only=False):
        """Validate actual enforced isolation before any candidate execution."""

        self._qualified = False
        if self._poisoned or (self.lease is not None and self.lease.exists()):
            return _failure(log, "Previous container cleanup was not confirmed")
        try:
            self._inspect()
            sentinel.write_text("unchanged", encoding="utf-8")
            checkout = (
                workspace.resolve(strict=True) if read_only else self._checkout(workspace, scratch)
            )
            evidence = None if read_only else _evidence_dir(workspace)
            result = self._invoke(
                checkout,
                evidence,
                [
                    "-I",
                    "-c",
                    ISOLATION_PROBE,
                    str(sentinel.resolve()),
                    str(read_only).lower(),
                    self.lock_digest,
                ],
                log,
                PROBE_TIMEOUT,
            )
            if sentinel.read_text() != "unchanged":
                result.update(status="failed", error="Host sentinel changed")
            probe_output = log.read_text(errors="replace")
            result["probe_started"] = "isolation probe started" in probe_output
            if result["status"] == "passed" and (
                not result["probe_started"]
                or "asyncio cross-thread wakeup passed" not in probe_output
            ):
                result.update(
                    status="failed", error="Missing completion marker from isolation probe"
                )
            if result["status"] == "passed" and result.get("returncode") == 0 and not read_only:
                self._qualified = True
            return result
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            return _failure(log, f"Isolation preflight blocked: {exc}")

    def run(self, workspace, python, command, log, seconds, scratch, on_spawn):
        """Execute a fixed verification command, never host code or a model."""

        if (
            not self._qualified
            or self._poisoned
            or (self.lease is not None and self.lease.exists())
        ):
            return _failure(log, "Independent isolation preflight has not passed")
        try:
            checkout = self._checkout(workspace, scratch)
            args = _command_args(command, python, workspace)
            return self._invoke(checkout, _evidence_dir(workspace), args, log, seconds, on_spawn)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            return _failure(log, f"Isolation execution blocked: {exc}")

    def _timeout_cleanup_probe(self, workspace, log, scratch):
        """Exercise the host watchdog using only the trusted synthetic sleeper."""
        if (
            not self._qualified
            or self._poisoned
            or (self.lease is not None and self.lease.exists())
        ):
            return _failure(log, "Independent isolation preflight has not passed")
        try:
            checkout = self._checkout(workspace, scratch)
            return self._invoke(
                checkout,
                _evidence_dir(workspace),
                ["-I", "-c", TIMEOUT_PROBE],
                log,
                TIMEOUT_PROBE_SECONDS,
                cleanup_probe=True,
            )
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            return _failure(log, f"Synthetic timeout probe blocked: {exc}")

    def recover(self):
        """Remove only the exact persisted interrupted container; never start it."""
        if self.lease is None or self.lease.is_symlink() or not self.lease.is_file():
            raise ValueError("No regular isolation cleanup lease found")
        if self.lease.stat().st_size > 4096:
            raise ValueError("Invalid cleanup lease size")
        marker = json.loads(self.lease.read_text())
        if (
            set(marker) != {"version", "container", "image"}
            or marker["version"] != 1
            or marker["image"] != self.image
            or not isinstance(marker["container"], str)
            or not re.fullmatch(r"tenet-isolation-[a-f0-9]{32}", marker["container"])
        ):
            raise ValueError("Invalid cleanup lease; inspect manually")
        self._inspect()
        name = marker["container"]
        removed = self._engine("rm", "--force", "--ignore", "--time=0", name)
        exists = self._engine("container", "exists", name)
        if removed.returncode != 0 or exists.returncode != 1:
            raise ValueError("Recovery could not confirm cleanup; lease retained")
        self.lease.unlink()


def _retain_artifacts(workspace: Path, output: Path) -> int:
    """Retain bounded regular diagnostic files after confirmed container cleanup."""

    source = workspace / "tmp/agent-task/evidence"
    if not source.is_dir() or source.is_symlink():
        return 0
    total = count = 0
    for path in sorted(source.rglob("*")):
        if (
            path.is_symlink()
            or not path.is_file()
            or not path.resolve().is_relative_to(source.resolve())
            or "user-data" in path.relative_to(source).parts
        ):
            continue
        size = path.stat().st_size
        if size > 8 * 1024 * 1024 or path.stat().st_nlink != 1:
            continue
        if count >= 100 or total + size > 32 * 1024 * 1024:
            break
        target = output / "artifacts" / path.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        count += 1
        total += size
    return count


def qualify(repo: Path, output: Path, image: str, *, full: bool = False) -> dict:
    """Exercise real isolation and fixed gates on a disposable synthetic candidate."""

    output = output.resolve()
    if output.is_relative_to(repo.resolve()) or output.exists():
        raise ValueError("Qualification output must be a new directory outside the repository")
    output.mkdir(parents=True, mode=0o700)
    adapter = PodmanIsolation(image)
    report = {
        "version": 1,
        "evidence_kind": "infrastructure",
        "backend": adapter.identity.record(),
        "status": "infrastructure_blocked",
        "checks": [],
        "profile": "full" if full else "smoke",
        "lock_digest": adapter.lock_digest,
    }
    try:
        try:
            adapter._inspect()
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            report["preflight"] = _failure(
                output / "preflight.log", f"Isolation preflight blocked: {exc}"
            )
            return report
        base, edits = candidate_signature(repo)
        if edits:
            raise ValueError("Qualification requires a clean trusted checkout")
        with tempfile.TemporaryDirectory(prefix="tenet-isolation-") as directory:
            temp = Path(directory)
            candidate = temp / "candidate"
            report["base"] = snapshot_checkout(repo, candidate)
            if report["base"] != base or candidate_signature(candidate) != (base, {}):
                raise ValueError("Trusted qualification checkout changed during preparation")
            # This is an intentionally synthetic, disposable candidate, not an
            # implemented pilot or agent observation. Do not execute it on host.
            canary = candidate / "tests/test_agent_isolation_canary.py"
            if canary.exists():
                raise ValueError("Synthetic candidate path already exists")
            canary.write_text(
                "import os\n\n\ndef test_candidate_inside_container():\n"
                "    assert os.getuid() != 0\n"
                '    assert os.environ["FORSAKEN_TENET_DATA_DIR"] == "/tmp/tenet-user-data"\n',
                encoding="utf-8",
            )
            python = Path(sys.executable)
            scratch = temp / "sandbox"
            sentinel = temp / "host-sentinel"
            preflight = adapter.preflight(
                candidate, python, output / "preflight.log", sentinel, scratch
            )
            report["preflight"] = preflight
            report["engine_version"] = adapter.engine_version
            if preflight["status"] != "passed" or preflight.get("returncode") != 0:
                return report
            # Include the read-only review packet boundary, independently.
            review = temp / "review"
            review.mkdir()
            (review / "packet.json").write_text("{}")
            reviewer = PodmanIsolation(image)
            review_probe = reviewer.preflight(
                review,
                python,
                output / "review-preflight.log",
                temp / "review-sentinel",
                temp / "review-scratch",
                read_only=True,
            )
            report["review_preflight"] = review_probe
            if review_probe["status"] != "passed" or review_probe.get("returncode") != 0:
                return report
            # Deliberately test the host timeout, not a race with a Podman
            # watchdog expiring at the same instant (which can return 255).
            timeout_probe = adapter._timeout_cleanup_probe(
                candidate, output / "timeout-cleanup.log", scratch
            )
            report["timeout_cleanup"] = timeout_probe
            if (
                adapter._poisoned
                or "timeout probe started"
                not in (output / "timeout-cleanup.log").read_text(errors="replace")
                or timeout_probe.get("phase") != "execute"
                or timeout_probe["status"] != "timeout"
                or type(timeout_probe.get("returncode")) is not int
                or timeout_probe["returncode"] == 0
                or timeout_probe.get("stages", {}).get("cleanup", {}).get("status") != "passed"
            ):
                report["error"] = (
                    "Synthetic host timeout and confirmed cleanup were not established"
                )
                return report
            task = {
                "verification": {
                    "profile": "code",
                    "tests": [
                        "tests/test_agent_isolation_canary.py",
                        "tests/ui_common/test_input.py",
                    ],
                    "runtime_scenarios": ["keyed-door"],
                }
            }
            commands = verification_commands(task, python, candidate)
            # Exercise every inexpensive code gate, including cache-sensitive lint/type
            # checks, before a metered implementation. Only the full suite is opt-in.
            for name, command in commands:
                if not full and name == "full_tests":
                    continue
                result = adapter.run(
                    candidate, python, command, output / f"{name}.log", 900, scratch, None
                )
                report["checks"].append({"name": name, **result})
                if result["status"] != "passed" or result.get("returncode") != 0:
                    report["status"] = (
                        "infrastructure_blocked"
                        if result.get("phase") in {"create", "initialize", "cleanup"}
                        else "verification_failed"
                    )
                    if not adapter._poisoned:
                        report["artifacts_retained"] = _retain_artifacts(candidate, output)
                    return report
            report["status"] = "passed"
            report["artifacts_retained"] = _retain_artifacts(candidate, output)
            return report
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        report["status"] = "infrastructure_blocked"
        report["error"] = str(exc)
        return report
    finally:
        write_json(output / "report.json", report)


def main(argv=None) -> int:
    """Run explicit, model-free qualification; no backend selection or pilot authority."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True, help="Local immutable sha256 image ID")
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument(
        "--full", action="store_true", help="Run every fixed code verification gate"
    )
    args = parser.parse_args(argv)
    report = qualify(ROOT, args.output_dir, args.image, full=args.full)
    print(f"Independent isolation: {report['status']}; evidence: {args.output_dir / 'report.json'}")
    if report["status"] != "passed":
        # Print structured stage diagnostics, not raw potentially sensitive logs.
        stages = [
            (name, report[name])
            for name in ("preflight", "review_preflight", "timeout_cleanup")
            if name in report
        ] + [(check["name"], check) for check in report["checks"]]
        if stages:
            name, last = stages[-1]
            print(
                f"Last stage: {name}; phase={last.get('phase', 'unknown')}; "
                f"status={last['status']}; returncode={last.get('returncode')}"
            )
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
