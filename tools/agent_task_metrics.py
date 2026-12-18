"""Collect narrowly scoped, non-secret measurements from the task supervisor."""

from __future__ import annotations

import json
import math
import platform
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from tools.agent_task_process import MAX_LOG_BYTES

METRICS_VERSION = 1
TOKEN_FIELDS = ("input_tokens", "cached_input_tokens", "output_tokens")


def utc_now() -> str:
    """UTC timestamp for ordering observations, not calculating wall time."""
    return datetime.now(UTC).isoformat(timespec="seconds")


def cli_version(codex: str | None) -> str | None:
    """Read the CLI's version without starting an agent or inspecting credentials."""
    if not codex:
        return None
    try:
        result = subprocess.run(
            [codex, "--version"], capture_output=True, text=True, timeout=10, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return None
    version = result.stdout.strip()
    if result.returncode == 0 and version.startswith("codex-cli ") and len(version) <= 120:
        return version
    return None


def host_identity() -> dict:
    """Capture non-identifying host details; do not collect names, env vars or credentials."""
    return {
        "system": platform.system(),
        "machine": platform.machine(),
        "python": platform.python_version(),
    }


def duration(value) -> float | None:
    """A valid observed duration, or unknown; zero is a valid observation."""
    if type(value) not in (int, float) or not 0 <= value <= 1e12 or not math.isfinite(value):
        return None
    return round(value, 3)


def reported_usage(log: Path) -> dict | None:
    """Read one Codex exec turn.completed usage event, never model text or file paths.

    A missing, invalid, truncated or ambiguous usage event is unknown, not zero.
    Counts are CLI-reported tokens, not verified billing or CPU utilization.
    """
    try:
        if log.stat().st_size > MAX_LOG_BYTES:
            return None
        completed = []
        with log.open("rb") as stream:
            for line in stream:
                try:
                    event = json.loads(line)
                except (ValueError, UnicodeError):
                    continue  # stderr may include ordinary CLI diagnostics
                if isinstance(event, dict) and event.get("type") == "turn.completed":
                    completed.append(event.get("usage"))
        if len(completed) != 1 or not isinstance(completed[0], dict):
            return None
        usage = completed[0]
        values = {key: usage.get(key) for key in TOKEN_FIELDS}
        if any(type(values[key]) is not int or values[key] < 0 for key in TOKEN_FIELDS):
            return None
        if values["cached_input_tokens"] > values["input_tokens"]:
            return None
        return values
    except OSError:
        return None
