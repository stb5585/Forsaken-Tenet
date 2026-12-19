"""Exercise review against actual verified Git commits with no model invocation."""

import json

import pytest
import test_agent_task
from test_agent_task import FixtureProcess, prepare_run

from tools import agent_review, agent_task
from tools.agent_task_backends import ASYNCIO_WAKEUP_PROBE
from tools.agent_task_codex import response_from_log
from tools.agent_task_contract import allowed_edit

repository = test_agent_task.repository


@pytest.fixture
def candidate(repository, tmp_path):
    run, _ = prepare_run(repository, tmp_path)
    state = agent_task.execute(repository, run, codex="/fake/codex", process=FixtureProcess())
    assert state["status"] == "review_ready"
    return run, state


def response(packet, assessment="satisfied", findings=None):
    return {
        "version": 1,
        "packet_digest": packet["digest"],
        "summary": "Independent assessment",
        "criteria": [
            {"id": identifier, "assessment": assessment, "rationale": "Reviewed supplied evidence"}
            for identifier in agent_review.criterion_ids(packet)
        ],
        "findings": findings or [],
    }


def save(tmp_path, value):
    path = tmp_path / "response.json"
    path.write_text(json.dumps(value))
    return path


def test_packet_external_review_and_no_mutation(repository, candidate, tmp_path):
    run, before = candidate
    packet = agent_review.prepare(repository, run)
    assert packet["commit"] == before["commit"]
    assert packet["implementation_evidence_kind"] == "fixture"
    assert "Updated attempt 1" in packet["files"]["docs/owner.md"]
    assert len(packet["gates"]) == 3
    workspace = run / agent_review.DIRECTORY / "workspace"
    assert sorted(p.name for p in workspace.iterdir()) == ["packet.json", "prompt.txt"]
    result = agent_review.record(repository, run, save(tmp_path, response(packet)))
    assert result["verdict"] == "no_blocking_findings"
    assert result["reviewer_kind"] == "external"
    assert agent_task._load(repository, run)[1] == before
    assert not (workspace.parent / "correction.json").exists()
    with pytest.raises(ValueError, match="already recorded"):
        agent_review.record(repository, run, save(tmp_path, response(packet)))


def test_correction_handoff_and_human_scope(repository, candidate, tmp_path):
    run, before = candidate
    packet = agent_review.prepare(repository, run)
    finding = {
        "severity": "major",
        "path": "docs/owner.md",
        "line": 1,
        "detail": "Inaccurate behavior",
        "correction": "Reconcile with code",
    }
    result = agent_review.record(
        repository, run, save(tmp_path, response(packet, findings=[finding]))
    )
    assert result["verdict"] == "changes_requested"
    correction = json.loads((run / agent_review.DIRECTORY / "correction.json").read_text())
    assert correction["status"] == "human_approval_required"
    assert correction["original_task"]["allowed_paths"] == ["docs/owner.md"]
    assert correction["commit"] == before["commit"]
    assert agent_task._load(repository, run)[1] == before


@pytest.mark.parametrize(
    "assessment, expected",
    [
        ("not_assessed", "needs_human_review"),
        ("not_satisfied", "changes_requested"),
    ],
)
def test_incomplete_criteria(repository, candidate, tmp_path, assessment, expected):
    run, _ = candidate
    packet = agent_review.prepare(repository, run)
    result = agent_review.record(repository, run, save(tmp_path, response(packet, assessment)))
    assert result["verdict"] == expected


@pytest.mark.parametrize(
    "mutation",
    [
        "wrong_digest",
        "missing_criterion",
        "duplicate_criterion",
        "invalid_location",
        "model_verdict",
    ],
)
def test_invalid_response_and_bounded_retries(repository, candidate, tmp_path, mutation):
    run, _ = candidate
    packet = agent_review.prepare(repository, run)
    value = response(packet)
    if mutation == "wrong_digest":
        value["packet_digest"] = "0" * 64
    elif mutation == "missing_criterion":
        value["criteria"].pop()
    elif mutation == "duplicate_criterion":
        value["criteria"][1]["id"] = value["criteria"][0]["id"]
    elif mutation == "invalid_location":
        value["findings"] = [
            {
                "severity": "major",
                "path": "../secret",
                "line": 1,
                "detail": "bad",
                "correction": "bad",
            }
        ]
    else:
        value["verdict"] = "approved"
    path = save(tmp_path, value)
    for _ in range(agent_review.MAX_ATTEMPTS):
        with pytest.raises(ValueError):
            agent_review.record(repository, run, path)
    with pytest.raises(ValueError, match="attempt limit"):
        agent_review.record(repository, run, save(tmp_path, response(packet)))


@pytest.mark.parametrize("tamper", ["patch", "gate", "packet", "branch", "artifact"])
def test_stale_evidence_rejected(repository, candidate, tmp_path, tamper):
    run, state = candidate
    artifact = run / "attempt-1/evidence/report.json"
    artifact.parent.mkdir(exist_ok=True)
    artifact.write_text('{"status": "passed"}')
    packet = agent_review.prepare(repository, run)
    assert packet["artifacts"][0]["path"].endswith("report.json")
    if tamper == "patch":
        (run / "review.patch").write_text("tampered")
    elif tamper == "gate":
        (run / "attempt-1/check-context.log").write_text("changed")
    elif tamper == "artifact":
        artifact.write_text("changed")
    elif tamper == "packet":
        (run / agent_review.DIRECTORY / "workspace/packet.json").write_text("{}")
    else:
        agent_task.git(repository, "update-ref", "refs/heads/" + state["branch"], state["base"])
    with pytest.raises(ValueError):
        agent_review.record(repository, run, save(tmp_path, response(packet)))


@pytest.mark.parametrize("preflight_ok", [True, False])
def test_read_only_reviewer_adapter(repository, candidate, preflight_ok):
    run, before = candidate
    packet = agent_review.prepare(repository, run)
    invocations = []

    def process(command, workspace, environment, log, seconds, *, stdin=None):
        invocations.append(command)
        status = "passed"
        if log.name.startswith("preflight"):
            assert ":read-only" in command
            assert any(ASYNCIO_WAKEUP_PROBE in part for part in command)
            status = "passed" if preflight_ok else "failed"
            log.write_text("probe")
        else:
            assert "--sandbox" in command and "read-only" in command
            assert "--ignore-user-config" in command and "--ephemeral" in command
            assert not (workspace / ".git").exists()
            assert "independent reviewer" in stdin.read_text()
            event = {
                "type": "item.completed",
                "item": {"type": "agent_message", "text": json.dumps(response(packet))},
            }
            log.write_text(json.dumps(event))
        return {"status": status, "returncode": 0 if status == "passed" else 1}

    if preflight_ok:
        result = agent_review.execute(repository, run, codex="/fake/codex", process=process)
        assert result["reviewer_kind"] == "fixture"
        assert len(invocations) == 2
    else:
        with pytest.raises(ValueError, match="preflight failed"):
            agent_review.execute(repository, run, codex="/fake/codex", process=process)
        assert len(invocations) == 1
    assert agent_task._load(repository, run)[1] == before


@pytest.mark.parametrize(
    "path",
    ["tools/agent_review.py", "tools/agent_review_contract.py", "docs/INDEPENDENT_AGENT_REVIEW.md"],
)
def test_review_infrastructure_protected(path):
    with pytest.raises(ValueError, match="Protected"):
        allowed_edit(path)


def test_optional_publish_guard_rejects_external_before_remote(repository, candidate, tmp_path):
    run, before = candidate
    with pytest.raises((ValueError, agent_task.TaskBlocked)):
        agent_task.publish(repository, run, require_independent_review=True)
    packet = agent_review.prepare(repository, run)
    agent_review.record(repository, run, save(tmp_path, response(packet)))
    with pytest.raises(ValueError, match="requires live"):
        agent_task.publish(repository, run, require_independent_review=True)
    assert (
        agent_task.git(repository, "ls-remote", "origin", "refs/heads/" + before["branch"]) == b""
    )


def test_report_tampering_rejected(repository, candidate, tmp_path):
    run, _ = candidate
    packet = agent_review.prepare(repository, run)
    result = agent_review.record(repository, run, save(tmp_path, response(packet)))
    result["response"]["summary"] = "Tampered"
    path = run / agent_review.DIRECTORY / "review.json"
    path.write_text(json.dumps(result))
    with pytest.raises(ValueError, match="inconsistent"):
        agent_review.require_live_review(repository, run)


def test_guarded_publication_wires_validated_review(repository, candidate, tmp_path, monkeypatch):
    run, _ = candidate
    # Simulate the successful gate at the publication boundary, not live model evidence.
    review = {
        "packet_digest": "a" * 64,
        "report_digest": "b" * 64,
        "verdict": "no_blocking_findings",
    }
    monkeypatch.setattr(agent_review, "require_live_review", lambda repo, run: review)
    fake = tmp_path / "gh"
    fake.write_text(
        '#!/bin/sh\nif [ "$2" = view ]; then exit 1; fi\nprintf "%s\\n" "https://github.com/example/example/pull/7"\n'
    )
    fake.chmod(0o755)
    monkeypatch.setattr(agent_task.shutil, "which", lambda name: str(fake))
    monkeypatch.setattr(agent_task, "_github_repository", lambda repo: "example/example")
    state = agent_task.publish(repository, run, require_independent_review=True)
    assert state["publication"]["independent_review"] == review
    assert "Independent agent review" in (run / "review.md").read_text()
    assert agent_task.publish(repository, run, require_independent_review=True) == state


def test_duplicate_json_keys_in_live_response_rejected(tmp_path):
    log = tmp_path / "reviewer.log"
    log.write_text(
        json.dumps(
            {
                "type": "item.completed",
                "item": {"type": "agent_message", "text": '{"version": 1, "version": 2}'},
            }
        )
    )
    with pytest.raises(ValueError, match="duplicate JSON"):
        response_from_log(log)


@pytest.mark.parametrize("tamper", ["gate", "fingerprint", "status"])
def test_ineligible_candidate_rejected_before_packet(repository, candidate, tamper):
    run, state = candidate
    if tamper == "gate":
        state["attempts"][-1]["checks"].pop()
    elif tamper == "fingerprint":
        state["verified_files"]["docs/owner.md"] = "0" * 64
    else:
        state["status"] = "blocked"
    agent_task._save(run, state)
    with pytest.raises(ValueError):
        agent_review.prepare(repository, run)
    assert not (run / agent_review.DIRECTORY).exists()
