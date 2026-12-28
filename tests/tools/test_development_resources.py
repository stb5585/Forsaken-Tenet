"""Regression checks for development workload admission."""

import pytest

from tools import development_resources as resources


def test_worker_count_respects_task_cpu_and_memory_limits(monkeypatch):
    monkeypatch.setattr(resources.os, "sched_getaffinity", lambda pid: set(range(12)))
    monkeypatch.setattr(resources, "memory_available", lambda: 2500)
    assert resources.effective_workers(12, 20) == 2
    assert resources.effective_workers(12, 1) == 1
    monkeypatch.setattr(resources, "memory_available", lambda: 1000)
    with pytest.raises(ValueError, match="Insufficient memory"):
        resources.effective_workers(1, 1)


def test_heavy_slot_rejects_overlap(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    with resources.run_slot("first"):
        with pytest.raises(ValueError, match="Another"):
            with resources.run_slot("second"):
                pytest.fail("A second heavy suite acquired the host slot")
    with resources.run_slot("next"):
        pass
