"""Trusted model and execution-isolation interfaces for bounded agent sessions."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Protocol

# Shared behavioral requirement, independent of the isolation implementation.
ASYNCIO_WAKEUP_PROBE = """import asyncio
import os
import signal
import time

def wakeup_timeout(signum, frame):
    os.write(2, b'asyncio cross-thread wakeup failed or timed out\\n')
    os._exit(1)

def delayed_result():
    time.sleep(0.2)
    return 42

signal.signal(signal.SIGALRM, wakeup_timeout)
signal.alarm(5)
if asyncio.run(asyncio.to_thread(delayed_result)) != 42:
    raise SystemExit('asyncio cross-thread wakeup returned an unexpected result')
signal.alarm(0)
print('asyncio cross-thread wakeup passed')
"""

SpawnCallback = Callable[[int | None], None]


@dataclass(frozen=True)
class BackendIdentity:
    """Non-secret adapter identity and observed version (unknown if unavailable)."""

    name: str
    version: str | None = None

    def record(self) -> dict:
        """Serialize only backend identity, never configuration or credentials."""
        return {"name": self.name, "version": self.version}


class ModelBackend(Protocol):
    """Invoke bounded model sessions; do not own approvals or mechanical gates."""

    identity: BackendIdentity

    def implement(
        self,
        workspace: Path,
        python: Path,
        prompt: Path,
        log: Path,
        seconds: float,
        on_spawn: SpawnCallback,
    ) -> dict:
        """Produce candidate edits within the approved implementation environment."""
        ...

    def review(self, workspace: Path, prompt: Path, log: Path, seconds: float) -> dict:
        """Assess the bounded review packet without executing candidate code."""
        ...

    def usage(self, log: Path) -> dict | None:
        """Return normalized observed token counts, or unknown."""
        ...

    def review_response(self, log: Path) -> dict:
        """Extract the final response for independent supervisor validation."""
        ...


class IsolationBackend(Protocol):
    """Probe isolation and execute fixed supervisor commands without a model."""

    identity: BackendIdentity

    def preflight(
        self,
        workspace: Path,
        python: Path,
        log: Path,
        sentinel: Path,
        scratch: Path,
        *,
        read_only: bool = False,
    ) -> dict:
        """Check required write boundaries and asyncio; fail closed on any violation."""
        ...

    def run(
        self,
        workspace: Path,
        python: Path,
        command: list[str],
        log: Path,
        seconds: float,
        scratch: Path,
        on_spawn: SpawnCallback,
    ) -> dict:
        """Execute exactly one fixed gate in the isolated verification workspace."""
        ...


@dataclass(frozen=True)
class BackendPair:
    """Trusted wiring, never selected by an approved manifest or model response."""

    model: ModelBackend
    isolation: IsolationBackend
    unavailable_reason: str | None = None
    unavailable_message: str | None = None
    # Retained for existing Codex-specific v1 report readers.
    cli_version: str | None = None

    def provenance(self) -> dict:
        """Record model invocation and isolation identities separately."""
        return {
            "model": self.model.identity.record(),
            "isolation": self.isolation.identity.record(),
        }
