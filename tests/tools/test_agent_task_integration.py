"""End-to-end regression of Phase 14 supervisor integration without paid calls."""

import json
from dataclasses import asdict, replace

import pytest
import test_agent_task
import yaml
from test_agent_review import response
from test_agent_task import prepare_run
from test_agent_task_backends import FixtureIsolation

from tools import agent_review, agent_task
from tools.agent_task_backends import BackendPair
from tools.agent_task_controlled import Limits
from tools.agent_task_integration import ControlledModel, ProviderSelection
from tools.agent_task_lease import LeaseBlocked, host_lease
from tools.agent_task_model import FixtureProvider, InfrastructureBlocked, OpenAIProvider
from tools.agent_task_report import collect, summarize

repository = test_agent_task.repository
IMAGE = "sha256:" + "1" * 64


def patch(old, new):
    return {
        "action": "tool",
        "name": "apply_patch",
        "args": {"path": "docs/owner.md", "old": old, "new": new},
    }


FINISH = {"action": "finish", "summary": "Fixture candidate"}


class RecordingFixture(FixtureProvider):
    def __init__(self, responses):
        super().__init__(responses)
        self.prompts = []

    def complete(self, prompt, output_tokens, seconds):
        self.prompts.append(json.loads(prompt))
        return super().complete(prompt, output_tokens, seconds)


def pair(provider, isolation, limits=None):
    limits = limits or Limits(calls=6, tool_calls=6)
    model = ControlledModel(
        provider,
        limits,
        lambda deadline: isolation,
        {"provider": "fixture", "model": provider.model, "limits": asdict(limits)},
    )
    return BackendPair(model, isolation)


def test_controlled_retry_then_independent_review(repository, tmp_path):
    run, prepared = prepare_run(repository, tmp_path)
    provider = RecordingFixture(
        [patch("Original", "Fixture edit one"), FINISH, patch("one", "two"), FINISH]
    )
    isolation = FixtureIsolation(fail_gate=True)
    state = agent_task.execute(repository, run, backends=pair(provider, isolation))
    assert state["status"] == "review_ready", state
    assert state["task_digest"] == prepared["task_digest"]
    assert state["attempts"][0]["outcome"] == "verification_failed"
    assert state["attempts"][1]["outcome"] == "verified"
    assert "Independent context failed" in provider.prompts[2]["prior_verification_feedback"]
    assert all(
        p["execution_authorization"]["implementation_approved"] is True
        and p["execution_authorization"]["task_digest"] == prepared["task_digest"]
        and p["execution_authorization"]["publication_approved"] is False
        for p in provider.prompts
    )
    assert (run / "worktree/docs/owner.md").read_text() == "Fixture edit two\n"
    assert test_agent_task.git(repository, "rev-parse", state["commit"] + "^") == prepared["base"]
    assert (run / "attempt-1/candidate/.git").is_dir()
    assert test_agent_task.git(run / "attempt-1/candidate", "remote") == ""
    assert len(isolation.commands) == 4
    assert all(a["provider_metrics"]["model_calls"] == 2 for a in state["attempts"])
    packet = agent_review.prepare(repository, run)
    assert packet["commit"] == state["commit"]
    assert packet["implementation_backends"]["model"]["name"] == "scripted-fixture"
    reviewer = pair(
        FixtureProvider([response(packet)]), FixtureIsolation(), Limits(calls=1, tool_calls=0)
    )
    review = agent_review.execute(repository, run, backends=reviewer)
    assert review["reviewer_kind"] == "fixture" and review["verdict"] == "no_blocking_findings"
    assert reviewer.isolation.probes == [True] and not reviewer.isolation.commands
    assert review["reviewer_metrics"]["model_calls"] == 1
    row = collect(run)
    assert row["independent_review"]["reviewer_kind"] == "fixture"
    metrics = summarize([row])
    assert metrics["controlled_provider"]["model_calls"]["total"] == 4
    assert metrics["controlled_provider"]["tool_calls"]["total"] == 2
    with pytest.raises(ValueError, match="requires live"):
        agent_review.require_live_review(repository, run)
    with pytest.raises(agent_task.TaskBlocked, match="fixture candidates"):
        agent_task.publish(repository, run)


def test_run_budget_not_reset_on_verification_retry(repository, tmp_path):
    run, _ = prepare_run(repository, tmp_path)
    provider = RecordingFixture([patch("Original", "Fixture edit one"), FINISH])
    state = agent_task.execute(
        repository, run, backends=pair(provider, FixtureIsolation(fail_gate=True), Limits(calls=2))
    )
    assert state["status"] == "blocked" and state["measurement"]["reason"] == "provider_budget"
    assert len(provider.prompts) == 2
    assert state["attempts"][0]["provider_metrics"]["model_calls"] == 2
    assert state["commit"] is None


def test_budget_checkpoint_survives_pause_and_rejects_changed_configuration(repository, tmp_path):
    run, _ = prepare_run(repository, tmp_path)
    limits = Limits(calls=3)
    blocker = {"action": "tool", "name": "report_blocker", "args": {"reason": "Need owner"}}
    paused = agent_task.execute(
        repository, run, backends=pair(RecordingFixture([blocker]), FixtureIsolation(), limits)
    )
    assert paused["status"] == "paused"
    with pytest.raises(agent_task.TaskBlocked, match="Provider/budget changed"):
        agent_task.execute(
            repository,
            run,
            backends=pair(RecordingFixture([]), FixtureIsolation(), replace(limits, calls=4)),
        )
    resumed = agent_task.execute(
        repository,
        run,
        backends=pair(
            RecordingFixture([patch("Original", "Fixture edit"), FINISH]),
            FixtureIsolation(),
            limits,
        ),
    )
    assert resumed["status"] == "review_ready"
    assert sum(a["provider_metrics"]["model_calls"] for a in resumed["attempts"]) == 3


def test_tampered_reservation_blocks_resume(repository, tmp_path):
    run, _ = prepare_run(repository, tmp_path)
    limits = Limits(calls=3)
    blocker = {"action": "tool", "name": "report_blocker", "args": {"reason": "Need owner"}}
    paused = agent_task.execute(
        repository, run, backends=pair(RecordingFixture([blocker]), FixtureIsolation(), limits)
    )
    assert paused["status"] == "paused"
    path = run / "attempt-1/model-session.json"
    report = json.loads(path.read_text())
    report["reserved_input_tokens"] = 0
    path.write_text(json.dumps(report))
    provider = RecordingFixture([])
    blocked = agent_task.execute(
        repository, run, backends=pair(provider, FixtureIsolation(), limits)
    )
    assert (
        blocked["status"] == "blocked"
        and blocked["measurement"]["reason"] == "infrastructure_blocked"
    )
    assert not provider.prompts


def test_builtin_api_pairing_preflight_never_calls_provider(repository, tmp_path, monkeypatch):
    from tools import agent_task_lease
    from tools.agent_task_isolation import PodmanIsolation

    lease_root = tmp_path / "leases"
    lease_root.mkdir()
    monkeypatch.setattr(agent_task_lease, "_directory", lambda: lease_root)

    def unavailable(self):
        raise ValueError("Rootless engine unavailable")

    monkeypatch.setattr(PodmanIsolation, "_inspect", unavailable)
    monkeypatch.setattr(
        OpenAIProvider, "complete", lambda *args: pytest.fail("Preflight must block API request")
    )
    run, _ = prepare_run(repository, tmp_path)
    selected = ProviderSelection(
        "openai",
        "model",
        IMAGE,
        Limits(input_price=1, output_price=1, cost_micros=100),
        approved=True,
        provider_budget_confirmed=True,
    )
    result = agent_task.execute(repository, run, selection=selected)
    assert result["status"] == "blocked" and not result["attempts"]
    session = result["measurement"]["sessions"][0]
    assert session["backends"]["model"]["name"] == "openai-chat-completions"
    assert session["backends"]["isolation"]["name"] == "rootless-podman"
    assert collect(run)["infrastructure_blocked"]


def test_preflight_blocks_provider_before_first_model_turn(repository, tmp_path):
    run, _ = prepare_run(repository, tmp_path)
    provider = RecordingFixture([])
    state = agent_task.execute(
        repository, run, backends=pair(provider, FixtureIsolation(fail=True))
    )
    assert state["status"] == "blocked" and not provider.prompts and not state["attempts"]
    assert collect(run)["infrastructure_blocked"]


def test_provider_transport_block_is_not_model_failure(repository, tmp_path):
    class Blocked(FixtureProvider):
        def complete(self, *args):
            raise InfrastructureBlocked("provider unavailable")

    run, _ = prepare_run(repository, tmp_path)
    state = agent_task.execute(repository, run, backends=pair(Blocked([]), FixtureIsolation()))
    assert (
        state["status"] == "blocked" and state["measurement"]["reason"] == "infrastructure_blocked"
    )
    metrics = summarize([collect(run)])
    assert metrics["infrastructure_blocked_runs"] == 1
    assert metrics["terminal_attempted_runs"] == 0
    assert metrics["controlled_provider"]["model_calls"]["total"] == 1


def test_fixture_cannot_inject_real_provider(repository, tmp_path):
    run, _ = prepare_run(repository, tmp_path)
    with pytest.raises(ValueError, match="offline fixtures"):
        agent_task.execute(
            repository,
            run,
            backends=pair(OpenAIProvider("model", approved=True), FixtureIsolation()),
        )


def test_provider_selections_are_role_specific():
    limits = Limits(calls=1, tool_calls=0, input_price=1, output_price=1, cost_micros=100)
    selected = ProviderSelection(
        "openai", "model", IMAGE, limits, approved=True, provider_budget_confirmed=True
    )
    assert selected.validate("implementation") is selected
    assert selected.validate("review") is selected
    with pytest.raises(ValueError, match="paid model"):
        replace(selected, approved=False).validate("implementation")
    with pytest.raises(ValueError, match="billing budget"):
        replace(selected, provider_budget_confirmed=False).validate("implementation")
    copilot = ProviderSelection(
        "copilot",
        "model",
        IMAGE,
        Limits(calls=1, tool_calls=0),
        approved=True,
        copilot_version="1.2.3",
        copilot_credits=1,
        provider_budget_confirmed=True,
    )
    assert copilot.validate("review") is copilot
    with pytest.raises(ValueError, match="review-only"):
        copilot.validate("implementation")


def test_review_requires_exact_packet_approval(repository, tmp_path, monkeypatch):
    from tools import agent_task_lease

    lease_root = tmp_path / "leases"
    lease_root.mkdir()
    monkeypatch.setattr(agent_task_lease, "_directory", lambda: lease_root)
    run, _ = prepare_run(repository, tmp_path)
    state = agent_task.execute(
        repository,
        run,
        backends=pair(
            FixtureProvider([patch("Original", "Fixture edit"), FINISH]), FixtureIsolation()
        ),
    )
    assert state["status"] == "review_ready"
    agent_review.prepare(repository, run)
    selected = ProviderSelection(
        "openai",
        "model",
        IMAGE,
        Limits(calls=1, tool_calls=0, input_price=1, output_price=1, cost_micros=100),
        approved=True,
        provider_budget_confirmed=True,
    )
    with pytest.raises(ValueError, match="exact review packet digest"):
        agent_review.execute(repository, run, selection=selected, packet_digest="0" * 64)
    review = json.loads((run / "independent-review/state.json").read_text())
    assert not review["attempts"]


def test_host_lease_prevents_concurrent_and_interrupted_sessions(tmp_path, monkeypatch):
    from tools import agent_task_lease

    root = tmp_path / "lease"
    root.mkdir()
    monkeypatch.setattr(agent_task_lease, "_directory", lambda: root)
    run, other = tmp_path / "run", tmp_path / "other"
    run.mkdir()
    other.mkdir()
    with host_lease(run, "implementation") as lease:
        lease.on_spawn(12345)
        assert json.loads((root / "active.json").read_text())["worker_pid"] == 12345
        with pytest.raises(LeaseBlocked, match="owns the host lease"):
            with host_lease(other, "review"):
                pytest.fail("Concurrent review must not start")
        lease.on_spawn(None)
        (run / "isolation-lease.json").write_text("pending")
    assert (root / "active.json").exists()
    with pytest.raises(LeaseBlocked, match="interrupted"):
        with host_lease(other, "review"):
            pytest.fail("Stale lease must block other runs")
    monkeypatch.setattr(agent_task_lease, "_alive", lambda pid: False)
    with pytest.raises(LeaseBlocked, match="exact run"):
        with host_lease(other, "recovery", recover=True):
            pytest.fail("Wrong run recovery")
    with host_lease(run, "recovery", recover=True):
        (run / "isolation-lease.json").unlink()
    assert not (root / "active.json").exists()


def test_hosted_pilot_authority_and_packet_handoff():
    root = agent_task.ROOT / ".github/workflows"
    pilot = yaml.load((root / "agent-provider-pilot.yml").read_text(), Loader=yaml.BaseLoader)
    assert set(pilot["on"]) == {"workflow_dispatch"}
    inputs = pilot["on"]["workflow_dispatch"]["inputs"]
    assert (
        inputs["authorize"]["default"] == inputs["provider_budget_confirmed"]["default"] == "false"
    )
    job = pilot["jobs"]["pilot"]
    assert job["permissions"] == {"contents": "read"}
    assert all(
        flag in job["if"]
        for flag in ("inputs.authorize", "inputs.provider_budget_confirmed", "default_branch")
    )
    secret_steps = [step for step in job["steps"] if "OPENAI_API_KEY" in step.get("env", {})]
    assert len(secret_steps) == 2 and "--approve-cost" in secret_steps[0]["run"]
    assert "tools.agent_task_security" in secret_steps[1]["run"]
    assert "github.event.repository.private == true" in job["if"]
    assert "--publish" not in secret_steps[0]["run"]
    packet = next(
        step for step in job["steps"] if step.get("with", {}).get("name") == "review-packet"
    )
    assert packet["with"]["path"].endswith("/pilot-export/packet.json")
    assert packet["with"]["retention-days"] == "1" and "if" not in packet
    review = (root / "agent-copilot-review.yml").read_text()
    assert "agent-provider-pilot.yml" in review and '.conclusion == "success"' in review


def test_execute_cli_requires_task_approval_before_provider_selection(monkeypatch, tmp_path):
    from tools import agent_task_integration

    monkeypatch.setattr(
        agent_task_integration,
        "selection_from_args",
        lambda *args: pytest.fail("Unapproved execution must not select a provider"),
    )
    with pytest.raises(SystemExit) as exc:
        agent_task.main(["execute", "--run-dir", str(tmp_path), "--provider", "openai"])
    assert exc.value.code == 2
