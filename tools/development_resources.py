"""Admission and run receipts for checkout simulation and verification commands."""

from __future__ import annotations

import fcntl
import json
import os
import resource
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

from tools.development_process import run_group

MIB = 1024**2
ACTIVE = "FORSAKEN_TENET_DEVELOPMENT_RUN"


def setting(name: str, default: int, *, minimum: int = 1) -> int:
    """Read a positive development resource setting."""
    key = f"FORSAKEN_TENET_{name}"
    try:
        value = int(os.environ.get(key, default))
    except ValueError as exc:
        raise ValueError(f"{key} must be an integer") from exc
    if value < minimum:
        raise ValueError(f"{key} must be at least {minimum}")
    return value


def memory_available() -> int | None:
    """Return remaining physical memory in MiB, respecting available cgroup limits."""
    try:
        available = next(
            int(line.split()[1]) // 1024
            for line in Path("/proc/meminfo").read_text().splitlines()
            if line.startswith("MemAvailable:")
        )
    except (OSError, StopIteration, ValueError):
        return None
    available = max(0, available - setting("MEMORY_RESERVE_MIB", 2048, minimum=0))
    root = Path("/sys/fs/cgroup")
    try:
        group = next(
            line.removeprefix("0::").lstrip("/")
            for line in Path("/proc/self/cgroup").read_text().splitlines()
            if line.startswith("0::")
        )
    except (OSError, StopIteration):
        return available
    for path in (root / group, *(root / group).parents):
        if path != root and root not in path.parents:
            break
        try:
            limit = (path / "memory.max").read_text().strip()
            if limit != "max":
                usage = int((path / "memory.current").read_text())
                available = min(available, max(0, (int(limit) - usage) // MIB))
        except (OSError, ValueError):
            continue
    return available


def effective_workers(requested: int, task_count: int) -> int:
    """Resolve an explicit request against CPU, workload size and memory headroom."""
    if requested < 1:
        raise ValueError("--workers must be positive")
    cpu = len(os.sched_getaffinity(0))
    ceiling = min(setting("MAX_WORKERS", 4), cpu, max(task_count, 1))
    available = memory_available()
    if available is None:
        return 1
    budget = min(setting("MEMORY_BUDGET_MIB", 8192), available)
    slots = (budget - setting("PARENT_MEMORY_MIB", 256)) // setting("WORKER_MEMORY_MIB", 1024)
    if slots < 1:
        raise ValueError(f"Insufficient memory headroom for one worker ({budget} MiB available)")
    return min(requested, ceiling, slots)


def state_directory() -> Path:
    """Locate the account's development state."""
    state = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state"))
    return state / "forsaken-tenet" / "development"


def pool_receipt(workers: int, peak: int) -> None:
    """Record a configured pool size and observed outstanding-future peak."""
    label = os.environ.get(ACTIVE)
    if label:
        with (state_directory() / "runs.jsonl").open("a") as receipts:
            print(
                json.dumps(
                    {
                        "suite": label,
                        "pid": os.getpid(),
                        "event": "pool",
                        "invocation_id": os.environ.get("INVOCATION_ID"),
                        "effective_workers": workers,
                        "peak_outstanding": peak,
                    }
                ),
                file=receipts,
            )


@contextmanager
def run_slot(label: str):
    """Serialize heavy CLI runs across checkouts and append resource receipts."""
    state = state_directory()
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (state / "heavy.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError("Another Forsaken Tenet development suite is running") from exc
        started = time.monotonic()
        status = "interrupted"
        os.environ[ACTIVE] = label
        try:
            outcome = {"status": "failed"}
            yield lock.fileno(), outcome
            status = outcome["status"]
        finally:
            os.environ.pop(ACTIVE, None)
            with (state / "runs.jsonl").open("a") as receipts:
                print(
                    json.dumps(
                        {
                            "suite": label,
                            "pid": os.getpid(),
                            "status": status,
                            "seconds": round(time.monotonic() - started, 3),
                            "process_peak_rss_kib": resource.getrusage(
                                resource.RUSAGE_SELF
                            ).ru_maxrss,
                            "child_peak_rss_kib": resource.getrusage(
                                resource.RUSAGE_CHILDREN
                            ).ru_maxrss,
                        }
                    ),
                    file=receipts,
                )


def suite_cli(main):
    """Run a heavy CLI within the current suite or acquire the host slot."""
    if os.environ.get(ACTIVE) or any(arg in ("-h", "--help") for arg in sys.argv[1:]):
        return main()
    label = sys.argv[0].rsplit("/", 1)[-1]
    try:
        with run_slot(label) as (lease_fd, outcome):
            effective_workers(1, 1)
            environment = dict(os.environ)
            for key in (
                "OPENBLAS_NUM_THREADS",
                "OMP_NUM_THREADS",
                "MKL_NUM_THREADS",
                "RAYON_NUM_THREADS",
            ):
                environment[key] = "1"
            try:
                code = run_group(
                    [sys.executable, *sys.orig_argv[1:]],
                    timeout=setting("RUN_TIMEOUT_SECONDS", 14400),
                    pass_to_watchdog=(lease_fd,),
                    env=environment,
                )
            except KeyboardInterrupt:
                outcome["status"] = "cancelled"
                return 130
            except subprocess.TimeoutExpired:
                outcome["status"] = "timeout"
                print(f"{label}: development run deadline exceeded", file=sys.stderr)
                return 124
            outcome["status"] = "passed" if code == 0 else "failed"
            return code if code >= 0 else 128 - code
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"{label}: {exc}", file=sys.stderr)
        return 2
