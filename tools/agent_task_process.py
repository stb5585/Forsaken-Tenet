"""Bounded subprocess adapter and fixed verification profiles for autonomous tasks."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import time
from pathlib import Path

MAX_LOG_BYTES = 8 * 1024 * 1024
MYPY_TARGETS = (
    "src/paths.py",
    "tools/build_distribution.py",
    "src/core/combat/encounter.py",
    "src/core/combat/targeting.py",
    "src/core/combat/battle_engine/models.py",
    "src/core/identity.py",
    "src/core/randomness.py",
    "src/core/character/status_lifecycle.py",
    "src/core/character/status_tick_contract.py",
    "src/core/character/status_tick_damage.py",
    "src/core/character/status_tick_expiry.py",
    "src/core/character/status_tick_recovery.py",
    "src/core/character/status_tick_start.py",
    "src/core/character/status_turn.py",
    "src/core/contracts",
    "src/core/data/ability_schema.py",
    "src/core/data/ability_traits.py",
    "src/core/progression/models.py",
    "src/core/save_system/manager.py",
    "src/ui_common/input.py",
    "src/ui_pygame/screen_runtime.py",
    "src/ui_pygame/gui/shared_flow.py",
    "src/ui_pygame/gui/runtime_state.py",
    "src/core/combat/contact.py",
    "tools/fit_contact_model.py",
    "tools/characterize_foundational_contract.py",
)
SANDBOX_CONFIG = (
    "-c",
    'sandbox_mode="workspace-write"',
    "-c",
    "sandbox_workspace_write.network_access=false",
    "-c",
    "sandbox_workspace_write.writable_roots=[]",
    "-c",
    "sandbox_workspace_write.exclude_tmpdir_env_var=true",
    "-c",
    "sandbox_workspace_write.exclude_slash_tmp=true",
)


def command_environment(workspace: Path, python: Path) -> dict[str, str]:
    """Pass only ordinary execution variables and force disposable game state."""
    temporary = workspace / "tmp" / "agent-task"
    temporary.mkdir(parents=True, exist_ok=True)
    env = {
        key: os.environ[key]
        for key in ("HOME", "LANG", "LC_ALL", "TZ", "TERM")
        if key in os.environ
    }
    env.update(
        PATH=f"{python.parent}{os.pathsep}{os.defpath}",
        PYTHONPATH=str(workspace),
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONUNBUFFERED="1",
        SDL_VIDEODRIVER="dummy",
        SDL_AUDIODRIVER="dummy",
        FORSAKEN_TENET_DATA_DIR=str(temporary / "user-data"),
        TMPDIR=str(temporary),
        XDG_CACHE_HOME=str(temporary / "cache"),
        GIT_OPTIONAL_LOCKS="0",
        GIT_TERMINAL_PROMPT="0",
    )
    return env


def sandbox_command(codex: str, workspace: Path, command: list[str]) -> list[str]:
    """Use the non-model sandbox command for fixed gates, never unsandboxed fallback."""
    return [
        codex,
        "sandbox",
        "--permission-profile",
        ":workspace",
        *SANDBOX_CONFIG,
        "-C",
        str(workspace),
        "--",
        *command,
    ]


def agent_command(
    codex: str, workspace: Path, environment: dict[str, str], model: str | None
) -> list[str]:
    """Construct a noninteractive Codex invocation with no extra writable roots."""
    # The CLI itself may need authentication, but model-generated shell commands
    # receive a separate allowlisted environment with no inherited API/GitHub tokens.
    shell_env = (
        "{"
        + ",".join(f"{key}={json.dumps(value)}" for key, value in sorted(environment.items()))
        + "}"
    )
    args = [
        codex,
        "-a",
        "never",
        "exec",
        "--sandbox",
        "workspace-write",
        "--ignore-user-config",
        "--ephemeral",
        "--json",
        "--color",
        "never",
        *SANDBOX_CONFIG,
        "-c",
        'shell_environment_policy.inherit="none"',
        "-c",
        f"shell_environment_policy.set={shell_env}",
        "-C",
        str(workspace),
    ]
    if model:
        args.extend(("--model", model))
    return args + ["-"]


def run_process(
    command, workspace, environment, log, seconds, *, stdin=None, on_spawn=None
) -> dict:
    """Run one POSIX process group with a wall-clock and approximate log-size limit."""
    started = time.monotonic()
    status = "failed"
    process = None
    error = None
    try:
        with log.open("wb") as stream:
            with stdin.open("rb") if stdin else open(os.devnull, "rb") as input_file:
                process = subprocess.Popen(
                    command,
                    cwd=workspace,
                    env=environment,
                    stdin=input_file,
                    stdout=stream,
                    stderr=subprocess.STDOUT,
                    start_new_session=True,
                )
                try:
                    if on_spawn:
                        on_spawn(process.pid)
                    while process.poll() is None:
                        if time.monotonic() - started >= seconds:
                            status = "timeout"
                            break
                        if log.stat().st_size > MAX_LOG_BYTES:
                            status = "log_limit"
                            break
                        time.sleep(0.1)
                    else:
                        status = "passed" if process.returncode == 0 else "failed"
                        if log.stat().st_size > MAX_LOG_BYTES:
                            status = "log_limit"
                finally:
                    # A child may outlive its CLI leader. Clean up the entire group
                    # even after the leader exits so later attempts cannot race it.
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    process.wait(timeout=10)
                    if on_spawn:
                        on_spawn(None)
    except OSError as exc:
        error = f"{type(exc).__name__}: {exc}"
    return {
        "status": status,
        "returncode": process.returncode if process else None,
        "seconds": round(time.monotonic() - started, 2),
        "log": str(log),
        "error": error,
    }


def verification_commands(task: dict, python: Path, workspace: Path) -> list[tuple[str, list[str]]]:
    """Compose only trusted fixed tools and validated test/scene paths; no manifest shell."""
    executable = str(python)
    evidence = workspace / "tmp" / "agent-task" / "evidence"
    commands = [
        ("context", [executable, "tools/check_agent_context.py"]),
        ("dependencies", [executable, "tools/check_dependencies.py"]),
        (
            "maintenance",
            [executable, "-m", "tools.repo_health", "--output-dir", str(evidence / "maintenance")],
        ),
    ]
    if task["verification"]["profile"] == "docs":
        return commands
    commands += [
        (
            "black",
            [
                executable,
                "-m",
                "black",
                "--workers",
                "1",
                "--check",
                "src",
                "tests",
                "tools",
                "game_pygame.py",
            ],
        ),
        (
            "isort",
            [executable, "-m", "isort", "--check-only", "src", "tests", "tools", "game_pygame.py"],
        ),
        # The isolated checkout is read-only; never create a repository-local Ruff cache.
        ("ruff", [executable, "-m", "ruff", "check", "--no-cache", "src"]),
        ("mypy", [executable, "-m", "mypy", "--strict", "--follow-imports=skip", *MYPY_TARGETS]),
        ("asset_budget", [executable, "tools/check_asset_budget.py"]),
        (
            "ability_taxonomy",
            [executable, "tools/validate_ability_taxonomy.py", "--require-complete"],
        ),
        ("contact_fit", [executable, "tools/fit_contact_model.py", "--check"]),
        (
            "focused_tests",
            [
                executable,
                "-m",
                "pytest",
                "-q",
                *task["verification"]["tests"],
                "-o",
                "faulthandler_timeout=45",
            ],
        ),
    ]
    for scene in task["verification"]["runtime_scenarios"]:
        commands.append(
            (
                f"runtime_{scene}",
                [
                    executable,
                    "-m",
                    "tools.runtime_session",
                    "--scenario",
                    scene,
                    "--output-dir",
                    str(evidence / f"runtime-{scene}"),
                ],
            )
        )
    commands.append(
        (
            "full_tests",
            [
                executable,
                "-m",
                "pytest",
                "tests/",
                "-q",
                "--cov=src",
                "--cov-report=term-missing:skip-covered",
                "--cov-fail-under=80",
                "-o",
                "faulthandler_timeout=45",
            ],
        )
    )
    return commands
