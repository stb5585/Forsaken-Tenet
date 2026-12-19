"""Substitute independent fixture adapters without a Codex executable or model call."""

import json

import pytest
import test_agent_task
from test_agent_review import response
from test_agent_task import manifest, prepare_run

from tools import agent_review, agent_task
from tools.agent_task_backends import BackendIdentity, BackendPair
from tools.agent_task_contract import allowed_edit, task_digest
from tools.agent_task_report import collect

repository = test_agent_task.repository


def result(log, *, success=True):
    log.write_text("fixture diagnostic")
    return {
        "log": str(log),
        "status": "passed" if success else "failed",
        "returncode": 0 if success else 1,
        "seconds": 0.1,
        "error": None,
    }


class FixtureModel:
    """No CLI or shell execution; only a known edit or a bounded response."""

    identity = BackendIdentity("fixture-model", "1")

    def __init__(self, *, scope_violation=False, fail=False):
        self.calls = 0
        self.scope_violation = scope_violation
        self.fail = fail

    def implement(self, workspace, python, prompt, log, seconds, on_spawn):
        self.calls += 1
        assert python.is_file()
        assert seconds == 30
        assert "Approved task" in prompt.read_text()
        (workspace / "docs/owner.md").write_text(f"Fixture edit {self.calls}\n")
        if self.scope_violation:
            (workspace / "docs/unauthorized.md").write_text("Forbidden")
        return result(log, success=not self.fail)

    def review(self, workspace, prompt, log, seconds):
        self.calls += 1
        assert not (workspace / ".git").exists()
        assert seconds == agent_review.REVIEW_SECONDS
        assert "independent reviewer" in prompt.read_text()
        packet = json.loads((workspace / "packet.json").read_text())
        outcome = result(log)
        log.write_text(json.dumps(response(packet)))
        return outcome

    def usage(self, log):
        return {"input_tokens": 12, "cached_input_tokens": 0, "output_tokens": 4}

    def review_response(self, log):
        return json.loads(log.read_text())


class FixtureIsolation:
    """Observe fixed commands without running any candidate code."""

    identity = BackendIdentity("fixture-isolation", "2")

    def __init__(self, *, fail=False, fail_gate=False):
        self.fail = fail
        self.fail_gate = fail_gate
        self.probes = []
        self.commands = []

    def preflight(self, workspace, python, log, sentinel, scratch, *, read_only=False):
        self.probes.append(read_only)
        return result(log, success=not self.fail)

    def run(self, workspace, python, command, log, seconds, scratch, on_spawn):
        assert workspace.name.startswith("verify-")
        assert command[0] == str(python)
        assert (workspace / "docs/owner.md").read_text().startswith("Fixture edit")
        self.commands.append(command)
        return result(log, success=not (self.fail_gate and len(self.commands) == 1))


def test_fixture_backend_substitution_preserves_task_and_gates(repository, tmp_path, monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("Codex was discovered or invoked despite trusted fixture injection")

    monkeypatch.setattr(agent_task, "codex_backends", unexpected)
    monkeypatch.setattr(agent_review, "codex_backends", unexpected)
    run, prepared = prepare_run(repository, tmp_path)
    worker, sandbox = FixtureModel(), FixtureIsolation(fail_gate=True)
    pair = BackendPair(worker, sandbox)
    state = agent_task.execute(repository, run, backends=pair)
    assert state["status"] == "review_ready"
    assert state["task_digest"] == prepared["task_digest"] == task_digest(manifest())
    assert worker.calls == 2 and sandbox.probes == [False]
    assert len(sandbox.commands) == 4
    assert [x["name"] for x in state["attempts"][-1]["checks"]] == [
        "context",
        "dependencies",
        "maintenance",
    ]
    assert state["attempts"][0]["outcome"] == "verification_failed"
    session = state["measurement"]["sessions"][0]
    assert session["evidence_kind"] == "fixture"
    assert session["backends"] == pair.provenance()
    assert collect(run)["cohort"]["backends"] == pair.provenance()
    packet = agent_review.prepare(repository, run)
    assert packet["implementation_backends"] == pair.provenance()
    assert packet["commit"] == state["commit"]
    reviewer, read_only = FixtureModel(), FixtureIsolation()
    review_pair = BackendPair(reviewer, read_only)
    report = agent_review.execute(repository, run, backends=review_pair)
    assert reviewer.calls == 1 and read_only.probes == [True] and not read_only.commands
    assert report["reviewer_kind"] == "fixture"
    assert report["reviewer_backends"] == review_pair.provenance()
    assert report["packet_digest"] == packet["digest"]
    with pytest.raises(ValueError, match="requires live"):
        agent_review.require_live_review(repository, run)


@pytest.mark.parametrize("scope_violation, preflight_failed", [(True, False), (False, True)])
def test_fixture_substitution_preserves_scope_and_preflight(
    repository, tmp_path, scope_violation, preflight_failed
):
    run, _ = prepare_run(repository, tmp_path)
    worker = FixtureModel(scope_violation=scope_violation)
    sandbox = FixtureIsolation(fail=preflight_failed)
    state = agent_task.execute(repository, run, backends=BackendPair(worker, sandbox))
    assert state["status"] == "blocked"
    assert state["measurement"]["reason"] == (
        "scope_violation" if scope_violation else "sandbox_preflight"
    )
    assert worker.calls == int(not preflight_failed)
    assert not sandbox.commands and state["commit"] is None


def test_backend_resume_changes_cohort(repository, tmp_path):
    run, _ = prepare_run(repository, tmp_path)
    worker, sandbox = FixtureModel(fail=True), FixtureIsolation()
    state = agent_task.execute(repository, run, backends=BackendPair(worker, sandbox))
    assert state["status"] == "paused"
    worker.fail = False
    sandbox.identity = BackendIdentity("another-fixture-isolation", "2")
    state = agent_task.execute(repository, run, backends=BackendPair(worker, sandbox))
    assert state["status"] == "review_ready"
    assert collect(run)["cohort"]["evidence_kind"] == "mixed"


def test_backend_unavailable_does_not_start_models_or_gates(repository, tmp_path):
    run, _ = prepare_run(repository, tmp_path)
    worker, sandbox = FixtureModel(), FixtureIsolation()
    pair = BackendPair(worker, sandbox, unavailable_reason="backend_unavailable")
    with pytest.raises(ValueError, match="not both"):
        agent_task.execute(repository, run, backends=pair, codex="ignored")
    state = agent_task.execute(repository, run, backends=pair)
    assert state["status"] == "paused" and state["measurement"]["reason"] == "backend_unavailable"
    assert not worker.calls and not sandbox.probes


@pytest.mark.parametrize("path", ["tools/agent_task_backends.py", "tools/agent_task_codex.py"])
def test_backend_infrastructure_is_protected(path):
    with pytest.raises(ValueError, match="Protected"):
        allowed_edit(path)


@pytest.mark.parametrize("read_only", [False, True])
def test_codex_preflight_rejects_changed_outside_sentinel(tmp_path, read_only):
    from tools.agent_task_codex import CodexIsolation

    workspace = tmp_path / "workspace"
    workspace.mkdir()
    sentinel = tmp_path / "sentinel"

    def process(command, workspace, environment, log, seconds):
        probe = command[-2]
        assert "from pathlib import Path; import sys" in probe
        compile(probe, "<sandbox probe>", "exec")
        assert command[-1] == str(sentinel)
        assert seconds == 30
        sentinel.write_text("unexpected")
        return result(log)

    adapter = CodexIsolation("/fake/codex", None, process)
    observation = adapter.preflight(
        workspace,
        tmp_path / "python",
        tmp_path / "log",
        sentinel,
        tmp_path / "sandbox-config",
        read_only=read_only,
    )
    assert observation["status"] == "failed"


def test_live_codex_adapter_cannot_use_injected_fixture_isolation(repository, tmp_path):
    from tools.agent_task_codex import codex_backends

    run, _ = prepare_run(repository, tmp_path)
    live_pair = codex_backends("/fake/codex")  # Version probe only; no model invocation.
    sandbox = FixtureIsolation()
    with pytest.raises(ValueError, match="built-in paired"):
        agent_task.execute(repository, run, backends=BackendPair(live_pair.model, sandbox))
    assert not sandbox.probes
    assert not agent_task._load(repository, run)[1]["attempts"]


def test_review_preflight_and_legacy_provenance(repository, tmp_path):
    run, _ = prepare_run(repository, tmp_path)
    pair = BackendPair(FixtureModel(), FixtureIsolation())
    state = agent_task.execute(repository, run, backends=pair)
    # Simulate a v1 saved implementation session predating backend fields.
    del state["measurement"]["sessions"][0]["backends"]
    agent_task._save(run, state)
    packet = agent_review.prepare(repository, run)
    assert "implementation_backends" not in packet
    assert "backends" not in collect(run)["cohort"]
    assert packet["digest"] == agent_task._digest_json(
        {k: v for k, v in packet.items() if k != "digest"}
    )
    worker, isolation = FixtureModel(), FixtureIsolation(fail=True)
    with pytest.raises(ValueError, match="preflight failed"):
        agent_review.execute(repository, run, backends=BackendPair(worker, isolation))
    assert worker.calls == 0 and isolation.probes == [True]
    result = agent_review.execute(repository, run, backends=pair)
    assert result["packet_digest"] == packet["digest"]
