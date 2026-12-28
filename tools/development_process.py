"""POSIX process-group supervision for development commands."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from contextlib import contextmanager, suppress
from pathlib import Path


def stop_group(pid: int) -> None:
    """Terminate a process group and bound the grace period."""
    try:
        os.killpg(pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    time.sleep(0.25)
    with suppress(ProcessLookupError):
        os.killpg(pid, signal.SIGKILL)


@contextmanager
def interrupt_on_term():
    """Let terminal signals unwind managed Python supervisors."""

    def interrupt(signum, frame):
        raise KeyboardInterrupt

    previous = signal.signal(signal.SIGTERM, interrupt)
    try:
        yield
    finally:
        signal.signal(signal.SIGTERM, previous)


def run_group(command, *, timeout, pass_to_watchdog=(), **options):
    """Run a child group with a watchdog that survives loss of the caller."""
    with interrupt_on_term():
        process = subprocess.Popen(command, start_new_session=True, **options)
        read_end, write_end = os.pipe()
        watchdog = None
        try:
            try:
                watchdog = subprocess.Popen(
                    [
                        sys.executable,
                        str(Path(__file__).resolve()),
                        str(read_end),
                        str(process.pid),
                    ],
                    pass_fds=(read_end, *pass_to_watchdog),
                    start_new_session=True,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            finally:
                os.close(read_end)
            return process.wait(timeout=timeout)
        finally:
            # EOF also reaches the watchdog when this supervisor is killed.
            os.close(write_end)
            if watchdog is None:
                stop_group(process.pid)
            else:
                try:
                    result = watchdog.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    watchdog.kill()
                    watchdog.wait(timeout=2)
                    result = 1
                if result:
                    stop_group(process.pid)
            process.wait(timeout=3)


if __name__ == "__main__":
    with os.fdopen(int(sys.argv[1]), "rb") as channel:
        channel.read(1)
    stop_group(int(sys.argv[2]))
