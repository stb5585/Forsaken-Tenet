"""Materialize exact candidate text changes without sharing supervisor Git metadata."""

from __future__ import annotations

import hashlib
import os
import shutil
import stat
import subprocess
from pathlib import Path

from tools.agent_task_contract import safe_path
from tools.agent_task_security import git_guarded_args


def _git(root: Path, *args: str) -> bytes:
    """Use the host's local Git only; never inherit Git auth/configuration."""
    env = {
        "PATH": os.defpath,
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_OPTIONAL_LOCKS": "0",
    }
    return subprocess.run(
        git_guarded_args(root, args, env),
        env=env,
        check=True,
        capture_output=True,
        timeout=180,
    ).stdout


def _names(data: bytes) -> set[str]:
    return set(data.decode("utf-8").split("\0")) - {""}


def _regular_edit(root: Path, name: str) -> Path:
    safe_path(name)
    path = root / name
    if (
        not path.resolve().is_relative_to(root)
        or any(p.is_symlink() for p in (path, *path.parents) if p.is_relative_to(root))
        or not stat.S_ISREG(path.lstat().st_mode)
        or path.stat().st_mode & 0o111
    ):
        raise ValueError(f"Not an ordinary non-executable candidate file: {name}")
    return path


def candidate_signature(source: Path) -> tuple[str, dict[str, str]]:
    """Identify a trusted candidate's HEAD and exact ordinary changed bytes."""

    source = source.resolve(strict=True)
    base = _git(source, "rev-parse", "HEAD").decode().strip()
    if _git(source, "diff", "--cached", "--name-only", "-z"):
        raise ValueError("Cannot snapshot staged changes")
    changed = _names(_git(source, "diff", "--name-only", "--no-renames", "-z", base))
    changed |= _names(_git(source, "ls-files", "--others", "--exclude-standard", "-z"))
    files = {
        name: hashlib.sha256(_regular_edit(source, name).read_bytes()).hexdigest()
        for name in changed
    }
    return base, files


def snapshot_checkout(source: Path, destination: Path) -> str:
    """Copy shallow baseline Git objects and only ordinary changed files.

    This is called by trusted orchestration after scope validation, not by a
    model. No linked worktree metadata, ignored files, remotes, hooks, host
    credentials, or original Git object store are mounted into a container.
    """

    source = source.resolve(strict=True)
    if destination.exists() or destination.resolve().is_relative_to(source):
        raise ValueError("Snapshot destination must be new and external to the source")
    base, fingerprints = candidate_signature(source)
    # Never reproduce symlink/submodule entries, which could introduce
    # unexpected paths or require network checkout.
    for entry in _git(source, "ls-tree", "-r", "-z", base).split(b"\0"):
        if entry and entry.split(b" ", 1)[0] not in (b"100644", b"100755"):
            raise ValueError("Unsupported baseline Git entry type")
    edits = {name: _regular_edit(source, name) for name in fingerprints}
    destination.parent.mkdir(parents=True, exist_ok=True)
    _git(
        source,
        "clone",
        "--quiet",
        "--no-local",
        "--no-hardlinks",
        "--depth=1",
        "--no-tags",
        "--no-checkout",
        "--",
        source.as_uri(),
        str(destination),
    )
    try:
        _git(destination, "config", "core.hooksPath", os.devnull)
        _git(destination, "checkout", "--quiet", "--detach", base)
        _git(destination, "remote", "remove", "origin")
        shutil.rmtree(destination / ".git/logs", ignore_errors=True)
        for name in ("FETCH_HEAD", "ORIG_HEAD"):
            (destination / ".git" / name).unlink(missing_ok=True)
        if (
            not (destination / ".git").is_dir()
            or (destination / ".git/objects/info/alternates").exists()
        ):
            raise ValueError("Snapshot Git metadata must be standalone")
        for name, path in edits.items():
            target = destination / name
            if not target.resolve().is_relative_to(destination.resolve()):
                raise ValueError("Snapshot destination escapes checkout")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
        if candidate_signature(destination) != (base, fingerprints) or candidate_signature(
            source
        ) != (base, fingerprints):
            raise ValueError("Snapshot differs from candidate file content or changed paths")
    except (OSError, ValueError, subprocess.SubprocessError):
        shutil.rmtree(destination)
        raise
    return base
