"""Conservative credential screening at agent evidence and egress boundaries.

This is defense in depth, not a general-purpose secret detector or DLP system.
Never return a matched value, pattern excerpt or untrusted filename in an error.
"""

from __future__ import annotations

import argparse
import os
import re
import stat
import subprocess
import sys
from pathlib import Path

from tools.agent_task_contract import decode_json

MAX_EXPORT_BYTES = 2 * 1024 * 1024
_SECRET_NAME = re.compile(r"(?:TOKEN|SECRET|PASSWORD|PASSWD|API_KEY|ACCESS_KEY|PRIVATE_KEY)", re.I)
_PATTERNS = (
    re.compile(r"\bsk-(?:proj-|svcacct-|admin-)?[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b"),
    re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----"),
    re.compile(r"\b(?:xox[baprs]-[A-Za-z0-9-]{15,}|AIza[A-Za-z0-9_-]{35})\b"),
    re.compile(
        r"(?:https?|postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqps?|ftp|sftp)://[^/\s:@]+:[^/\s@]+@",
        re.I,
    ),
    re.compile(r"\b(?:Bearer|Basic)\s+[A-Za-z0-9+/_.=-]{24,}\b", re.I),
)


class CredentialBlocked(ValueError):
    """A known credential signature or loaded secret was detected."""


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from _strings(key)
            yield from _strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _strings(item)


def require_safe(value, boundary: str) -> None:
    """Block recognized credential forms or exact loaded credential values."""
    secrets = tuple(
        secret
        for name, secret in os.environ.items()
        if _SECRET_NAME.search(name) and len(secret) >= 8
    )
    for text in _strings(value):
        if any(secret in text for secret in secrets) or any(p.search(text) for p in _PATTERNS):
            raise CredentialBlocked(f"Credential screening blocked {boundary}; inspect locally")


def diagnostic(value: str) -> str:
    """Do not copy a recognized credential-bearing diagnostic into state or prompts."""
    try:
        require_safe(value, "diagnostic")
    except CredentialBlocked:
        return "[Credential-bearing diagnostic withheld; inspect private local evidence]"
    return value


def require_private(path: Path) -> None:
    """Reject a non-owner-only evidence root; never silently change historical runs."""
    mode = path.lstat()
    if not stat.S_ISDIR(mode.st_mode) or mode.st_uid != os.getuid() or mode.st_mode & 0o077:
        raise ValueError("Evidence directory must be an owner-only directory (chmod 700)")


def git_guarded_args(root: Path, args: tuple[str, ...], env: dict[str, str]) -> list[str]:
    """Disable configured external clean/smudge/process filters for local Git operations.

    Git config itself and explicit remote authentication remain trusted host
    inputs. Query only key names, never persist or expose command values.
    """
    prefix = ["git", "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false"]
    if args[0] in {"diff", "status", "worktree", "checkout", "commit", "update-index"}:
        result = subprocess.run(
            [
                *prefix,
                "-C",
                str(root),
                "config",
                "--null",
                "--name-only",
                "--get-regexp",
                r"^filter\..*\.(clean|smudge|process|required)$",
            ],
            env=env,
            capture_output=True,
            check=False,
            timeout=15,
        )
        if result.returncode not in (0, 1) or result.stderr:
            raise ValueError("Cannot establish Git filter boundary")
        drivers = set()
        for key in result.stdout.decode("utf-8").split("\0"):
            if not key:
                continue
            name = key.rsplit(".", 1)[0]
            if not re.fullmatch(r"filter\.[A-Za-z0-9_.-]+", name):
                raise ValueError("Unsupported configured Git filter name")
            drivers.add(name)
        for name in sorted(drivers):
            for key, value in (
                ("clean", ""),
                ("smudge", ""),
                ("process", ""),
                ("required", "false"),
            ):
                prefix.extend(("-c", f"{name}.{key}={value}"))
    if args[0] == "diff":
        args = ("diff", "--no-ext-diff", "--no-textconv", *args[1:])
    return [*prefix, "-C", str(root), *args]


def export_json(source: Path, destination: Path) -> None:
    """Copy one bounded, screened JSON file verbatim to a new private export directory."""
    # Refuse links and nonregular files. The supervisor owns the source tree.
    if any(path.is_symlink() for path in (source, *source.parents)):
        raise ValueError("Export source must not traverse symlinks")
    info = source.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > MAX_EXPORT_BYTES:
        raise ValueError("Export source must be a bounded regular JSON file")
    with source.open("rb") as stream:
        data = stream.read(MAX_EXPORT_BYTES + 1)
    if len(data) > MAX_EXPORT_BYTES:
        raise ValueError("Export source exceeds byte limit")
    raw = data.decode("utf-8")
    require_safe(raw, "artifact export")
    require_safe(decode_json(raw), "artifact export")
    destination.parent.mkdir(mode=0o700, parents=True, exist_ok=False)
    with destination.open("xb") as stream:
        os.fchmod(stream.fileno(), 0o600)
        stream.write(data)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--destination", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        export_json(args.source, args.destination)
    except (ValueError, OSError, RecursionError):
        print("Evidence export blocked; inspect private evidence locally.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
