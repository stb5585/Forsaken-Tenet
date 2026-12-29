"""Test the transient service contract without depending on a user bus."""

import json
import sys

import pytest

from tools import development_cgroup as cgroup


def test_transient_service_limits_and_literal_arguments(tmp_path, monkeypatch):
    monkeypatch.setenv("FORSAKEN_TENET_MAX_WORKERS", "2")
    command = cgroup.systemd_command(
        "test.service", tmp_path / "metrics.json", 256, 32, 10, ["echo", "$literal"]
    )
    assert "--user" in command
    assert "--expand-environment=no" in command
    assert "--property=MemoryMax=268435456" in command
    assert "--property=MemorySwapMax=0" in command
    assert "--property=TasksMax=32" in command
    assert "--property=RuntimeMaxSec=15" in command
    assert "--setenv=FORSAKEN_TENET_MAX_WORKERS=2" in command
    assert command[-2:] == ["echo", "$literal"]


def test_refuses_missing_enforcement_before_spawning(tmp_path, monkeypatch):
    (tmp_path / "memory.max").write_text("max\n")
    monkeypatch.setattr(cgroup, "own_cgroup", lambda unit: tmp_path)
    with pytest.raises(ValueError, match="did not apply memory.max"):
        cgroup.supervise("test.service", tmp_path / "metrics.json", 64 << 20, 16, 5, ["unused"])
    assert not (tmp_path / "metrics.json").exists()


def test_records_memory_and_task_peaks(tmp_path, monkeypatch):
    for name, value in {
        "memory.max": 64 << 20,
        "memory.swap.max": 0,
        "pids.max": 16,
        "memory.events": "oom 0\noom_kill 0",
        "memory.peak": 10 << 20,
        "pids.peak": 2,
    }.items():
        (tmp_path / name).write_text(str(value) + "\n")
    monkeypatch.setattr(cgroup, "own_cgroup", lambda unit: tmp_path)
    monkeypatch.setattr(cgroup.select, "select", lambda *args: ([], [], []))
    metrics = tmp_path / "metrics.json"
    assert (
        cgroup.supervise("test.service", metrics, 64 << 20, 16, 5, [sys.executable, "-c", "pass"])
        == 0
    )
    row = json.loads(metrics.read_text())
    assert row["memory_peak_bytes"] == 10 << 20
    assert row["tasks_peak"] == 2
    assert row["status"] == "passed"
