"""Bounded model transports, independent of the candidate execution boundary."""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from tools.agent_task_backends import BackendIdentity
from tools.agent_task_contract import decode_json
from tools.agent_task_process import run_process
from tools.agent_task_security import CredentialBlocked, require_safe

MAX_PROMPT_BYTES = 192 * 1024
MAX_RESPONSE_BYTES = 128 * 1024
MODEL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,100}")


class ModelBlocked(ValueError):
    """A model transport, budget or response boundary was not satisfied."""

    request_id: str | None = None


class InfrastructureBlocked(ModelBlocked):
    """Provider setup, transport or execution isolation could not be established."""


@dataclass(frozen=True)
class ModelReply:
    text: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    observed_model: str | None = None
    request_id: str | None = None


class TurnProvider(Protocol):
    """A single bounded text exchange; no provider-owned candidate tools."""

    identity: BackendIdentity
    model: str
    metered: bool

    def complete(self, prompt: str, output_tokens: int, seconds: float) -> ModelReply: ...


def model_name(value: str) -> str:
    if not isinstance(value, str) or not MODEL_NAME.fullmatch(value):
        raise ModelBlocked("Select an exact model identifier")
    require_safe(value, "model identifier")
    return value


def _bounded_text(text, limit, label):
    if not isinstance(text, str) or not text.strip() or len(text.encode()) > limit:
        raise ModelBlocked(f"{label} missing or exceeds byte cap")
    return text


def _response(raw: str) -> dict:
    try:
        value = decode_json(_bounded_text(raw, MAX_RESPONSE_BYTES, "Model response"))
    except (ValueError, RecursionError) as exc:
        raise ModelBlocked("Model response is not bounded unique-key JSON") from exc
    if not isinstance(value, dict):
        raise ModelBlocked("Model response must be a JSON object")
    return value


def _token_count(value):
    if type(value) is not int or value < 0:
        raise ModelBlocked("Provider token usage missing or invalid")
    return value


class FixtureProvider:
    """Deterministic scripted responses; never uses credentials or network."""

    identity = BackendIdentity("scripted-fixture", "1")
    model = "fixture"
    metered = True

    def __init__(self, responses):
        self.responses = iter(responses)

    def complete(self, prompt, output_tokens, seconds):
        try:
            value = next(self.responses)
        except StopIteration as exc:
            raise ModelBlocked("Fixture exhausted") from exc
        text = json.dumps(value)
        return ModelReply(text, 1, 1, self.model)


def _provider_environment(home: Path, executable: Path) -> dict:
    """Do not inherit provider credentials, Git identity, proxies or config."""

    return {
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(home / "config"),
        "XDG_DATA_HOME": str(home / "data"),
        "XDG_CACHE_HOME": str(home / "cache"),
        "TMPDIR": str(home),
        "PATH": str(executable.parent) + os.pathsep + os.defpath,
        "LANG": "C.UTF-8",
    }


def _request_id(cwd):
    id_file = cwd / "request-id"
    if id_file.is_file() and id_file.stat().st_size <= 132:
        value = id_file.read_text(encoding="ascii")
        if re.fullmatch(r"req_[A-Za-z0-9_-]{1,128}", value):
            return value
    return None


def _exchange(command, cwd, env, payload, seconds, *, process=run_process, secret=None):
    """Enforce a subprocess wall-clock/log bound; do not retain raw secret-bearing logs."""

    if seconds <= 0:
        raise ModelBlocked("Model wall-clock budget exhausted")
    payload_file = cwd / "request.txt"
    payload_file.write_text(payload, encoding="utf-8")
    payload_file.chmod(0o600)
    log = cwd / "transport.log"
    outcome = process(command, cwd, env, log, seconds, stdin=payload_file)
    if outcome["status"] != "passed" or outcome.get("returncode") != 0:
        # Do not propagate arbitrary CLI/HTTP errors that might expose credentials.
        exc = InfrastructureBlocked(f"Model transport {outcome['status']}; inspect provider setup")
        exc.request_id = _request_id(cwd)
        raise exc
    if log.stat().st_size > MAX_RESPONSE_BYTES:
        raise ModelBlocked("Model transport output exceeds byte cap")
    raw = log.read_text(encoding="utf-8")
    if secret and secret in raw:
        raise CredentialBlocked("Provider output contained the supplied credential")
    require_safe(raw, "provider transport response")
    return raw


class OpenAIProvider:
    """Direct JSON-mode Chat Completions transport with server-side output cap."""

    metered = True

    def __init__(self, model, *, approved, process=run_process):
        if not approved:
            raise ModelBlocked("Explicit model usage/cost approval is required")
        self.model = model_name(model)
        self.identity = BackendIdentity("openai-chat-completions", "v1")
        self.process = process

    def complete(self, prompt, output_tokens, seconds):
        _bounded_text(prompt, MAX_PROMPT_BYTES, "Model prompt")
        require_safe(prompt, "provider prompt")
        key = os.environ.get("OPENAI_API_KEY")
        if not key:
            raise InfrastructureBlocked("OPENAI_API_KEY is not configured")
        request = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Return only the requested JSON object. Do not invoke provider-native "
                        "tools. When the task supplies a supervisor-managed JSON action contract, "
                        "request its listed operations using that JSON schema; the supervisor "
                        "will validate and execute the request and return its result in the next "
                        "prompt. Otherwise return only the requested output schema."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "response_format": {"type": "json_object"},
            "max_completion_tokens": output_tokens,
            "store": False,
            "service_tier": "default",
        }
        worker = Path(__file__).with_name("agent_task_model_api.py").resolve()
        with tempfile.TemporaryDirectory(prefix="tenet-model-api-") as temp:
            cwd = Path(temp)
            python = Path(sys.executable).resolve()
            env = _provider_environment(cwd, python)
            env["OPENAI_API_KEY"] = key
            raw = _exchange(
                [str(python), "-I", str(worker)],
                cwd,
                env,
                json.dumps(request),
                seconds,
                process=self.process,
                secret=key,
            )
            request_id = _request_id(cwd)
        response = _response(raw)
        require_safe(response, "decoded provider response")
        choices = response.get("choices")
        if not isinstance(choices, list) or len(choices) != 1:
            raise ModelBlocked("Expected exactly one provider choice")
        choice = choices[0]
        if not isinstance(choice, dict) or choice.get("finish_reason") != "stop":
            raise ModelBlocked("Provider response incomplete or refused")
        message = choice.get("message")
        if not isinstance(message, dict) or message.get("refusal") or message.get("tool_calls"):
            raise ModelBlocked("Provider message refused or attempted a native tool")
        usage = response.get("usage")
        if not isinstance(usage, dict):
            raise ModelBlocked("Provider usage missing")
        observed = model_name(response.get("model"))
        return ModelReply(
            _bounded_text(message.get("content"), MAX_RESPONSE_BYTES, "Provider content"),
            _token_count(usage.get("prompt_tokens")),
            _token_count(usage.get("completion_tokens")),
            observed,
            request_id,
        )


COPILOT_FLAGS = (
    "--silent",
    "--output-format=text",
    "--no-ask-user",
    "--no-auto-update",
    "--no-custom-instructions",
    "--no-experimental",
    "--no-bash-env",
    "--disable-builtin-mcps",
    "--disable-client-telemetry",
    "--disallow-temp-dir",
    "--sync-session=off",
    "--no-color",
    # A known singleton allowlist minus itself is an empty available-tool set.
    "--available-tools=ask_user",
    "--excluded-tools=ask_user",
    "--deny-tool=shell,read,write,url,github",
    "--stream=off",
    "--max-autopilot-continues=0",
)


class CopilotCLIProvider:
    """Fresh prompt-mode CLI transport with every native tool excluded.

    Copilot's AI-credit limit is soft and prompt-mode text exposes no reliable
    token usage; only an explicitly approved, one-shot external review is
    enabled in this phase. Never present it as a hard-metered API backend.
    """

    metered = False

    def __init__(self, model, credits, version, *, approved, process=run_process, executable=None):
        if not approved:
            raise ModelBlocked("Explicit Copilot credit/billing approval is required")
        if type(credits) is not int or not 1 <= credits <= 100:
            raise ModelBlocked("Copilot soft credit limit must be an integer from 1 to 100")
        if not isinstance(version, str) or not re.fullmatch(
            r"\d+\.\d+\.\d+(?:[-.][A-Za-z0-9.]+)?", version
        ):
            raise ModelBlocked("Pin an exact Copilot CLI version")
        installed = executable or shutil.which("copilot")
        if not installed:
            raise InfrastructureBlocked("Copilot CLI is not installed")
        self.executable = Path(installed).absolute()
        self.model = model_name(model)
        self.credits = credits
        self.version = version
        self.identity = BackendIdentity("copilot-cli", version)
        self.process = process

    def complete(self, prompt, output_tokens, seconds):
        _bounded_text(prompt, MAX_PROMPT_BYTES, "Model prompt")
        require_safe(prompt, "provider prompt")
        token_name = (
            "COPILOT_GITHUB_TOKEN" if os.environ.get("COPILOT_GITHUB_TOKEN") else "GITHUB_TOKEN"
        )
        token = os.environ.get(token_name)
        if not token:
            raise InfrastructureBlocked("Explicit Copilot or Actions token is not configured")
        with tempfile.TemporaryDirectory(prefix="tenet-copilot-") as temp:
            cwd = Path(temp)
            env = _provider_environment(cwd, self.executable)
            env.update(COPILOT_HOME=str(cwd / "copilot-home"), COPILOT_AUTO_UPDATE="false")
            # Check the installed binary without credentials before sending any data.
            started = time.monotonic()
            observed = _exchange(
                [str(self.executable), "--version"],
                cwd,
                env,
                "",
                min(seconds, 10),
                process=self.process,
            )
            if self.version not in re.findall(r"\d+\.\d+\.\d+(?:[-.][A-Za-z0-9.]+)?", observed):
                raise InfrastructureBlocked("Installed Copilot CLI version does not match pin")
            env[token_name] = token
            # Prevent CLI @file expansion in untrusted packet text. Entire data
            # payload is JSON encoded, with literal at signs escaped.
            data = json.dumps({"request": prompt}, ensure_ascii=True).replace("@", r"\u0040")
            text = (
                "Return only the JSON requested in this JSON-encoded input. No native tools.\n"
                + data
            )
            _bounded_text(text, MAX_PROMPT_BYTES, "Encoded Copilot prompt")
            raw = _exchange(
                [
                    str(self.executable),
                    *COPILOT_FLAGS,
                    f"--model={self.model}",
                    f"--max-ai-credits={self.credits}",
                ],
                cwd,
                env,
                text,
                seconds - (time.monotonic() - started),
                process=self.process,
                secret=token,
            )
        # No fabricated token/cost metrics; the supervisor handles unmetered status.
        return ModelReply(_bounded_text(raw, MAX_RESPONSE_BYTES, "Copilot content"))
