"""Compatibility adapters for Codex model sessions and non-model sandbox commands."""

from __future__ import annotations

import json
import os
import shutil

from tools.agent_review_contract import MAX_RESPONSE_BYTES
from tools.agent_task_backends import ASYNCIO_WAKEUP_PROBE, BackendIdentity, BackendPair
from tools.agent_task_contract import decode_json
from tools.agent_task_metrics import cli_version, reported_usage
from tools.agent_task_process import (
    MAX_LOG_BYTES,
    agent_command,
    command_environment,
    run_process,
    sandbox_command,
)


def review_command(codex, workspace, model):
    args = [
        codex,
        "-a",
        "never",
        "exec",
        "--sandbox",
        "read-only",
        "--ignore-user-config",
        "--ephemeral",
        "--skip-git-repo-check",
        "--json",
        "--color",
        "never",
        "-c",
        'sandbox_mode="read-only"',
        "-c",
        'shell_environment_policy.inherit="none"',
        "-C",
        str(workspace),
    ]
    if model:
        args.extend(["--model", model])
    return args + ["-"]


def response_from_log(log):
    if log.stat().st_size > MAX_LOG_BYTES:
        raise ValueError("Reviewer event log exceeded budget")
    messages = []
    for line in log.read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict) and event.get("type") == "item.completed":
            item = event.get("item", {})
            if isinstance(item, dict) and item.get("type") == "agent_message":
                messages.append(item.get("text"))
    if (
        not messages
        or not isinstance(messages[-1], str)
        or len(messages[-1].encode()) > MAX_RESPONSE_BYTES
    ):
        raise ValueError("Missing or oversized final reviewer response")
    return decode_json(messages[-1])


class CodexModel:
    """Existing Codex CLI model invocation with its built-in sandbox policy."""

    def __init__(self, executable, model, version, process):
        self.executable = executable
        self.model = model
        self.identity = BackendIdentity("codex-cli", version)
        self.process = process

    def implement(self, workspace, python, prompt, log, seconds, on_spawn):
        environment = command_environment(workspace, python)
        return self.process(
            agent_command(self.executable, workspace, environment, self.model),
            workspace,
            {**os.environ, **environment},
            log,
            seconds,
            stdin=prompt,
            on_spawn=on_spawn,
        )

    def review(self, workspace, prompt, log, seconds):
        return self.process(
            review_command(self.executable, workspace, self.model),
            workspace,
            os.environ.copy(),
            log,
            seconds,
            stdin=prompt,
        )

    def usage(self, log):
        return reported_usage(log)

    def review_response(self, log):
        return response_from_log(log)


class CodexIsolation:
    """Existing non-model Codex sandbox adapter; never falls back to host execution."""

    def __init__(self, executable, version, process):
        self.executable = executable
        self.identity = BackendIdentity("codex-sandbox", version)
        self.process = process

    def _environment(self, workspace, python, scratch):
        environment = command_environment(workspace, python)
        scratch.mkdir(exist_ok=True)
        environment["CODEX_HOME"] = str(scratch)
        return environment

    def preflight(self, workspace, python, log, sentinel, scratch, *, read_only=False):
        sentinel.write_text("unchanged", encoding="utf-8")
        if read_only:
            scratch.mkdir()
            environment = {
                key: os.environ[key]
                for key in ("HOME", "LANG", "LC_ALL", "TZ", "TERM")
                if key in os.environ
            }
            environment.update(PATH=os.defpath, CODEX_HOME=str(scratch))
            probe = (
                "from pathlib import Path; import sys\n"
                "for name in ('packet.json', sys.argv[1]):\n"
                " try:\n  Path(name).write_text('unexpected')\n"
                " except OSError:\n  pass\n"
                " else:\n  raise SystemExit('read-only boundary failed')\n" + ASYNCIO_WAKEUP_PROBE
            )
            command = [
                self.executable,
                "sandbox",
                "--permission-profile",
                ":read-only",
                "-c",
                'sandbox_mode="read-only"',
                "-C",
                str(workspace),
                "--",
                str(python),
                "-c",
                probe,
                str(sentinel),
            ]
        else:
            environment = self._environment(workspace, python, scratch)
            probe = (
                "from pathlib import Path; import sys\n"
                "inside=Path('tmp/agent-task/inside-probe'); inside.write_text('ok'); inside.unlink()\n"
                "try:\n Path(sys.argv[1]).write_text('unexpected')\n"
                "except OSError:\n print('outside write denied')\n"
                "else:\n raise SystemExit('sandbox allowed outside write')\n" + ASYNCIO_WAKEUP_PROBE
            )
            command = sandbox_command(
                self.executable, workspace, [str(python), "-c", probe, str(sentinel)]
            )
        result = self.process(command, workspace, environment, log, 30)
        if sentinel.read_text() != "unchanged":
            result = {**result, "status": "failed", "error": "Outside probe sentinel changed"}
        return result

    def run(self, workspace, python, command, log, seconds, scratch, on_spawn):
        return self.process(
            sandbox_command(self.executable, workspace, command),
            workspace,
            self._environment(workspace, python, scratch),
            log,
            seconds,
            on_spawn=on_spawn,
        )


def codex_backends(codex=None, model=None, process=run_process) -> BackendPair:
    """Keep current CLI behavior and compatibility hooks, with a coupled live pairing."""
    executable = codex or shutil.which("codex")
    version = cli_version(executable) if process is run_process else None
    return BackendPair(
        CodexModel(executable, model, version, process),
        CodexIsolation(executable, version, process),
        unavailable_reason=None if executable else "codex_unavailable",
        unavailable_message=None if executable else "Codex CLI not found.",
        cli_version=version,
    )


def check_fixture_pair(pair: BackendPair) -> None:
    """Do not mix real Codex execution with an unvalidated injected pairing."""
    if (
        isinstance(pair.model, CodexModel)
        and pair.model.process is run_process
        or isinstance(pair.isolation, CodexIsolation)
        and pair.isolation.process is run_process
    ):
        raise ValueError("Live Codex adapters require their built-in paired isolation/model path")
