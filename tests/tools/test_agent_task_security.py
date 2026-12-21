"""Credential and artifact boundaries use synthetic, never real, credentials."""

import json
import stat

import pytest

from tools.agent_task_controlled import Limits, Session
from tools.agent_task_model import FixtureProvider, ModelReply
from tools.agent_task_security import (
    CredentialBlocked,
    diagnostic,
    export_json,
    require_private,
    require_safe,
)


@pytest.mark.parametrize(
    "secret",
    [
        "sk-" + "proj-" + "a" * 40,
        "gh" + "p_" + "a" * 36,
        "github_" + "pat_" + "a" * 60,
        "AK" + "IA" + "A" * 16,
        "-----BEGIN " + "OPENSSH PRIVATE KEY-----",
        "https://user:" + "sensitive" + "@example.invalid",
    ],
)
def test_signature_blocks_without_exposing_value(secret):
    with pytest.raises(CredentialBlocked) as exc:
        require_safe({"nested": [secret]}, "test")
    assert secret not in str(exc.value)
    assert secret not in diagnostic(secret)


def test_loaded_secret_and_ordinary_hash(monkeypatch):
    monkeypatch.setenv("SYNTHETIC_API_KEY", "local canary 123")
    with pytest.raises(CredentialBlocked):
        require_safe({"nested": ["local canary 123"]}, "test")
    require_safe({"digest": "a" * 64, "request_id": "req_abc123"}, "test")


def test_model_request_and_response_screening(monkeypatch, tmp_path):
    secret = "local canary 123"
    monkeypatch.setenv("SYNTHETIC_API_KEY", secret)
    provider = FixtureProvider([{"summary": secret}])
    session = Session(provider, Limits(), tmp_path)
    with pytest.raises(CredentialBlocked):
        session.ask(secret)
    assert session.report["turns"] == []
    with pytest.raises(CredentialBlocked):
        session.ask("safe prompt")
    report = (tmp_path / "model-session.json").read_text()
    assert secret not in report
    assert session.report["turns"][0]["status"] == "failed"
    assert "response" not in session.report["turns"][0]


def test_request_id_is_optional_and_recorded(tmp_path):
    class Provider(FixtureProvider):
        def complete(self, prompt, output_tokens, seconds):
            return ModelReply('{"action":"finish"}', 1, 1, self.model, "req_test123")

    session = Session(Provider([]), Limits(), tmp_path)
    session.ask("safe prompt")
    assert session.report["turns"][0]["request_id"] == "req_test123"


def test_exact_export_and_private_mode(tmp_path):
    data = b'{ "digest": "abc", "text": "safe" }\n'
    source = tmp_path / "source.json"
    source.write_bytes(data)
    dest = tmp_path / "export" / "packet.json"
    export_json(source, dest)
    assert dest.read_bytes() == data
    require_private(dest.parent)
    assert stat.S_IMODE(dest.stat().st_mode) == 0o600
    with pytest.raises(FileExistsError):
        export_json(source, dest)


def test_escaped_secret_and_symlink_rejected(tmp_path, monkeypatch):
    secret = "local canary 123"
    monkeypatch.setenv("SYNTHETIC_API_KEY", secret)
    source = tmp_path / "source.json"
    source.write_text(json.dumps({"x": secret}).replace("local", r"\u006cocal"))
    destination = tmp_path / "export" / "packet.json"
    with pytest.raises(CredentialBlocked):
        export_json(source, destination)
    assert not destination.parent.exists()
    link = tmp_path / "link.json"
    link.symlink_to(source)
    with pytest.raises(ValueError):
        export_json(link, destination)
    assert not destination.parent.exists()


def test_insecure_legacy_directory_is_not_modified(tmp_path):
    directory = tmp_path / "legacy"
    directory.mkdir(mode=0o755)
    with pytest.raises(ValueError, match="chmod 700"):
        require_private(directory)
    assert directory.stat().st_mode & 0o077


def test_transport_failure_retains_validated_request_id(tmp_path, monkeypatch):
    from tools.agent_task_model import InfrastructureBlocked, OpenAIProvider

    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-transport-canary")

    def process(command, cwd, env, log, seconds, *, stdin):
        (cwd / "request-id").write_text("req_fixture_error")
        log.write_text("transport error")
        return {"status": "failed", "returncode": 1}

    session = Session(
        OpenAIProvider("fixture-model", approved=True, process=process),
        Limits(input_price=1, output_price=1, cost_micros=100),
        tmp_path,
    )
    with pytest.raises(InfrastructureBlocked):
        session.ask("safe prompt")
    entry = session.report["turns"][0]
    assert entry["request_id"] == "req_fixture_error" and entry["status"] == "failed"
