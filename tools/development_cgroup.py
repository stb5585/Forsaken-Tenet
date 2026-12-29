"""Run a command inside a memory-limited systemd user service on Linux."""

from __future__ import annotations

import argparse
import os
import select
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

from tools.development_pool import atomic_json
from tools.development_process import interrupt_on_term, stop_group
from tools.development_resources import MIB, setting

CGROUP_ROOT = Path("/sys/fs/cgroup")
ENVIRONMENT = (
    "XDG_STATE_HOME",
    "PYTHONHASHSEED",
    "SDL_VIDEODRIVER",
    "SDL_AUDIODRIVER",
    "FORSAKEN_TENET_DATA_DIR",
    "FORSAKEN_TENET_MAX_WORKERS",
    "FORSAKEN_TENET_MEMORY_BUDGET_MIB",
    "FORSAKEN_TENET_MEMORY_RESERVE_MIB",
    "FORSAKEN_TENET_PARENT_MEMORY_MIB",
    "FORSAKEN_TENET_WORKER_MEMORY_MIB",
    "FORSAKEN_TENET_RUN_TIMEOUT_SECONDS",
)


def counters(path: Path) -> dict[str, int]:
    """Read a cgroup key/value counter file."""
    return {
        key: int(value) for key, value in (line.split() for line in path.read_text().splitlines())
    }


def peak(path: Path) -> int | None:
    """Return a kernel peak counter, if supported."""
    try:
        return int(path.read_text())
    except FileNotFoundError:
        return None


def own_cgroup(unit: str) -> Path:
    """Resolve the dedicated service cgroup before executing a workload."""
    for line in Path("/proc/self/cgroup").read_text().splitlines():
        if line.startswith("0::"):
            path = CGROUP_ROOT / line[3:].lstrip("/")
            if path.name == unit:
                return path
    raise ValueError("Expected a dedicated cgroup v2 systemd service")


def systemd_command(unit, metrics, memory_mib, tasks, seconds, command):
    """Build the transient unit command without shell expansion."""
    properties = (
        f"MemoryMax={memory_mib * MIB}",
        "MemorySwapMax=0",
        f"TasksMax={tasks}",
        f"RuntimeMaxSec={seconds + 5}",
        "TimeoutStopSec=5s",
        "KillMode=control-group",
        "OOMPolicy=continue",
    )
    environment = {key: os.environ[key] for key in ENVIRONMENT if key in os.environ}
    environment.update(
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        MKL_NUM_THREADS="1",
        RAYON_NUM_THREADS="1",
        PYTHONUNBUFFERED="1",
    )
    return [
        "systemd-run",
        "--user",
        "--wait",
        "--pipe",
        "--quiet",
        "--collect",
        "--expand-environment=no",
        "--service-type=exec",
        f"--unit={unit}",
        f"--working-directory={Path.cwd()}",
        *(f"--property={setting}" for setting in properties),
        *(f"--setenv={key}={value}" for key, value in environment.items()),
        "--",
        sys.executable,
        "-m",
        "tools.development_cgroup",
        "--inside",
        unit,
        str(metrics),
        str(memory_mib * MIB),
        str(tasks),
        str(seconds),
        *command,
    ]


def supervise(unit, metrics, memory_bytes, tasks, seconds, command):
    """Verify enforcement, then observe workload exit and journal cgroup peaks."""
    path = own_cgroup(unit)
    expected = {"memory.max": memory_bytes, "memory.swap.max": 0, "pids.max": tasks}
    for name, limit in expected.items():
        if (path / name).read_text().strip() != str(limit):
            raise ValueError(f"systemd did not apply {name}={limit}")

    started = time.monotonic()
    code = None
    status = "failed"
    before = counters(path / "memory.events")
    try:
        with interrupt_on_term():
            process = subprocess.Popen(command, stdin=subprocess.DEVNULL, start_new_session=True)
            try:
                while process.poll() is None:
                    remaining = started + seconds - time.monotonic()
                    if remaining <= 0:
                        status = "timeout"
                        break
                    readable, _, _ = select.select([sys.stdin], [], [], min(0.1, remaining))
                    if readable and not os.read(sys.stdin.fileno(), 1):
                        raise KeyboardInterrupt
                else:
                    code = process.returncode
                    status = "passed" if code == 0 else "failed"
            finally:
                stop_group(process.pid)
                process.wait(timeout=3)
    except KeyboardInterrupt:
        status = "cancelled"
    finally:
        events = counters(path / "memory.events")
        events = {key: value - before.get(key, 0) for key, value in events.items()}
        if events.get("oom_kill", 0) or events.get("oom_group_kill", 0):
            status = "oom"
        atomic_json(
            metrics,
            {
                "unit": unit,
                "invocation_id": os.environ.get("INVOCATION_ID"),
                "status": status,
                "returncode": code,
                "elapsed_seconds": round(time.monotonic() - started, 3),
                "memory_limit_bytes": memory_bytes,
                "tasks_limit": tasks,
                "memory_peak_bytes": peak(path / "memory.peak"),
                "tasks_peak": peak(path / "pids.peak"),
                "memory_events": events,
            },
        )
    if status == "oom":
        return 137
    if status == "cancelled":
        return 130
    if status == "timeout":
        return 124
    return code if code >= 0 else 128 - code


def launch(metrics, memory_mib, tasks, seconds, command):
    """Own the service's liveness pipe and preserve failure evidence."""
    unit = f"tenet-dev-{uuid4().hex}.service"
    metrics = metrics.resolve()
    with metrics.open("x", encoding="utf-8") as stream:
        stream.write('{"status":"starting"}\n')
    code = 2
    status = "launcher_failed"
    try:
        with interrupt_on_term():
            process = subprocess.Popen(
                systemd_command(unit, metrics, memory_mib, tasks, seconds, command),
                stdin=subprocess.PIPE,
                start_new_session=True,
            )
            try:
                code = process.wait(timeout=seconds + 15)
            except KeyboardInterrupt:
                code, status = 130, "cancelled"
            except subprocess.TimeoutExpired:
                code, status = 124, "timeout"
            finally:
                process.stdin.close()
                try:
                    process.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    try:
                        subprocess.run(
                            ["systemctl", "--user", "stop", unit], timeout=8, check=False
                        )
                    finally:
                        process.kill()
                        process.wait(timeout=3)
    finally:
        if metrics.read_text() == '{"status":"starting"}\n':
            atomic_json(metrics, {"unit": unit, "status": status, "returncode": code})
            if code == 0:
                code = 2
    return code if code >= 0 else 128 - code


def main(argv=None):
    """Launch an opt-in, noninteractive, resource-limited command."""
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        if argv and argv[0] == "--inside":
            _, unit, metrics, memory, tasks, seconds, *command = argv
            return supervise(unit, Path(metrics), int(memory), int(tasks), int(seconds), command)
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--metrics", type=Path, required=True)
        parser.add_argument("--memory-mib", type=int, default=4096)
        parser.add_argument("--tasks", type=int, default=64)
        parser.add_argument("--timeout", type=int, default=setting("RUN_TIMEOUT_SECONDS", 14400))
        parser.add_argument("command", nargs=argparse.REMAINDER)
        args = parser.parse_args(argv)
        command = args.command[1:] if args.command[:1] == ["--"] else args.command
        if not command or min(args.memory_mib, args.tasks, args.timeout) < 1:
            parser.error("Provide a command and positive limits")
        return launch(args.metrics, args.memory_mib, args.tasks, args.timeout, command)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"development cgroup: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
