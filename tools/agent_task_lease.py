"""Serialize approved controlled sessions per host/account and retain crash evidence."""

from __future__ import annotations

import fcntl
import json
import os
from contextlib import contextmanager
from pathlib import Path

from tools.runtime_session import write_json


class LeaseBlocked(ValueError):
    """The host cannot establish or recover exclusive controlled execution."""


def _directory():
    # Stable across shells and run directories, not a candidate-controlled path.
    root = Path.home() / ".local/state/forsaken-tenet/agent-supervisor"
    root.mkdir(parents=True, mode=0o700, exist_ok=True)
    if root.is_symlink() or root.stat().st_uid != os.getuid() or root.stat().st_mode & 0o077:
        raise LeaseBlocked(
            "Supervisor lease directory must be private and owned by the current user"
        )
    return root


class HostLease:
    """One persisted supervisor/worker claim, protected by an account-wide flock."""

    def __init__(self, path, run, role):
        self.path = path
        self.record = {
            "version": 1,
            "run": str(run.resolve()),
            "role": role,
            "supervisor_pid": os.getpid(),
            "worker_pid": None,
        }

    def on_spawn(self, pid):
        self.record["worker_pid"] = pid
        write_json(self.path, self.record)


def _alive(pid):
    if pid is None:
        return False
    if type(pid) is not int or pid <= 0:
        raise LeaseBlocked("Invalid recorded worker PID; inspect manually")
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


@contextmanager
def host_lease(run, role, *, enabled=True, recover=False):
    """Fail closed on an unfinished prior live session, even in another run.

    Recovery requires the same run and an explicit human inspection/approval;
    callers must clear any recorded container before the marker is removed.
    """
    if not enabled:
        yield None
        return
    root = _directory()
    marker = root / "active.json"
    lock = root / "session.lock"
    with os.fdopen(os.open(lock, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600), "a+") as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise LeaseBlocked("Another approved controlled session owns the host lease") from exc
        pending = marker.exists() or marker.is_symlink()
        if pending:
            if marker.is_symlink() or not marker.is_file() or marker.stat().st_size > 8192:
                raise LeaseBlocked("Invalid host lease; inspect manually")
            previous = json.loads(marker.read_text())
            if (
                not isinstance(previous, dict)
                or set(previous) != {"version", "run", "role", "supervisor_pid", "worker_pid"}
                or previous["version"] != 1
                or type(previous["supervisor_pid"]) is not int
                or previous["supervisor_pid"] <= 0
            ):
                raise LeaseBlocked("Invalid host lease; inspect manually")
            if not recover:
                raise LeaseBlocked(
                    "An interrupted controlled session owns the host lease; recover its run first"
                )
            if previous["run"] != str(run.resolve()):
                raise LeaseBlocked("Recover the exact run recorded in the host lease")
            if _alive(previous.get("supervisor_pid")) or _alive(previous.get("worker_pid")):
                raise LeaseBlocked(
                    "A previous supervisor or worker may still be alive; do not recover yet"
                )
        elif recover:
            # A per-run container lease can outlive an account marker (e.g. old
            # tooling). The same exclusive lock still prevents new sessions.
            if not (run / "isolation-lease.json").is_file():
                raise LeaseBlocked("No pending host or isolation lease for this run")
        lease = HostLease(marker, run, role)
        write_json(marker, lease.record)
        completed = False
        try:
            yield lease
            completed = True
        finally:
            # A recovery error, interrupted process, or unconfirmed container
            # cleanup retains the durable claim. Ordinary handled errors leave
            # no worker and may release the host for another approved run.
            container = run / "isolation-lease.json"
            if (
                (completed or not recover)
                and lease.record["worker_pid"] is None
                and not (container.exists() or container.is_symlink())
            ):
                marker.unlink()
