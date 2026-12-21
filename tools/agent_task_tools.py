"""Narrow manifest-bound operations; models never receive host paths or a shell."""

from __future__ import annotations

import difflib
import hashlib
import os
import stat
import tempfile
from pathlib import Path
from typing import Callable

from tools import agent_task
from tools.agent_task_contract import allowed_edit, safe_path, validate_task
from tools.agent_task_security import require_safe

READ_LIMIT = 24 * 1024
TOOL_RESULT_LIMIT = 32 * 1024
REQUIRED_CONTEXT = ("AGENTS.md", "docs/AGENT_WORKFLOW.md", "docs/ENGINEERING_RULES.md")

TOOL_CONTRACT = {
    "list_files": {},
    "read_file": {"path": "exact path", "start": "1-based line", "count": "1-200 lines"},
    "search_code": {"query": "literal text, 1-120 characters"},
    "apply_patch": {
        "path": "exact editable path",
        "old": "unique exact text",
        "new": "replacement text",
    },
    "inspect_diff": {},
    "run_tests": {},
    "run_gameplay_scenario": {"scenario": "approved scenario name"},
    "report_blocker": {"reason": "nonempty explanation, up to 1000 characters"},
}


class ToolRejected(ValueError):
    """Malformed or unauthorized model tool request."""


class ControlledTools:
    """Access only declared context and exact allowed edits in a disposable checkout.

    The gate callback is supplied by trusted orchestration; it accepts only
    a fixed verification gate name and never model shell arguments.
    """

    def __init__(self, workspace: Path, task: dict, base: str, run_gate: Callable | None = None):
        self.workspace = workspace.resolve(strict=True)
        self.task = validate_task(task)
        self.base = base
        self.editable = frozenset(task["allowed_paths"])
        self.readable = frozenset(
            (
                *REQUIRED_CONTEXT,
                *task["context"],
                *task["allowed_paths"],
                *task["verification"]["tests"],
            )
        )
        self.run_gate = run_gate
        self._snapshot()

    def _snapshot(self):
        return agent_task._snapshot(self.workspace, self.task, self.base, None)

    def _path(self, name, *, edit=False):
        try:
            name = allowed_edit(name) if edit else safe_path(name)
        except ValueError as exc:
            raise ToolRejected("Invalid or protected path") from exc
        if name not in (self.editable if edit else self.readable):
            raise ToolRejected("Path is outside the approved tool scope")
        path = self.workspace / name
        if not path.resolve().is_relative_to(self.workspace) or any(
            item.is_symlink()
            for item in (path, *path.parents)
            if item.is_relative_to(self.workspace)
        ):
            raise ToolRejected("Symlink or escaped path")
        if path.exists():
            info = path.stat()
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise ToolRejected("Not an independent regular file")
            if info.st_size > agent_task.MAX_FILE_BYTES:
                raise ToolRejected("File exceeds approved read/edit byte limit")
        return path

    def _text(self, path):
        if not path.is_file():
            raise ToolRejected("File is not present")
        raw = path.read_bytes()
        if len(raw) > agent_task.MAX_FILE_BYTES or b"\0" in raw:
            raise ToolRejected("Binary or oversized file")
        try:
            text = raw.decode("utf-8")
            require_safe(text, "approved source file")
            return text
        except UnicodeError as exc:
            raise ToolRejected("Only UTF-8 source is readable") from exc

    @staticmethod
    def _bounded(value, limit):
        raw = value.encode()
        return {"text": raw[:limit].decode("utf-8", errors="ignore"), "truncated": len(raw) > limit}

    def _apply(self, args):
        path = self._path(args["path"], edit=True)
        old, new = args["old"], args["new"]
        if any(not isinstance(x, str) or "\0" in x for x in (old, new)):
            raise ToolRejected("Patch must contain ordinary UTF-8 text")
        if max(len(old.encode()), len(new.encode())) > agent_task.MAX_FILE_BYTES:
            raise ToolRejected("Patch payload too large")
        existed = path.exists()
        before = self._text(path) if existed else ""
        if existed:
            if not old or before.count(old) != 1:
                raise ToolRejected("Old text must match exactly once in the current file")
            after = before.replace(old, new, 1)
        else:
            if old != "" or not path.parent.is_dir():
                raise ToolRejected("New file requires empty old text and an existing parent")
            after = new
        if not after or len(after.encode()) > agent_task.MAX_FILE_BYTES:
            raise ToolRejected("Empty/deleted or oversized files are not permitted")
        require_safe(after, "candidate replacement")
        if after == before:
            raise ToolRejected("Patch would not change the file")
        # Only the host writes approved paths; rollback on any failed scope/diff check.
        mode = stat.S_IMODE(path.stat().st_mode) if existed else 0o644
        if mode & 0o111:
            raise ToolRejected("Executable file edits are forbidden")

        def replace_text(text):
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
                temp = Path(stream.name)
                stream.write(text.encode())
            try:
                temp.chmod(mode)
                os.replace(temp, path)
            finally:
                temp.unlink(missing_ok=True)

        replace_text(after)
        try:
            changed = self._snapshot()
            # Reject ignored new files which Git's scope snapshot cannot see.
            name = args["path"]
            expected = hashlib.sha256(after.encode()).hexdigest()
            if name not in changed:
                if (
                    not existed
                    or agent_task.git(self.workspace, "show", f"{self.base}:{name}")
                    != after.encode()
                ):
                    raise ToolRejected("Patch is outside observable Git diff")
            elif changed[name] != expected:
                raise ToolRejected("Patch fingerprint mismatch")
        except (ValueError, OSError, agent_task.TaskBlocked) as exc:
            if existed:
                replace_text(before)
            else:
                path.unlink(missing_ok=True)
            raise ToolRejected("Patch rejected by manifest scope or diff budget") from exc
        return {"changed_paths": sorted(changed)}

    def _diff(self):
        chunks = []
        for name in self._snapshot():
            path = self._path(name, edit=True)
            before = (
                agent_task.git(self.workspace, "show", f"{self.base}:{name}").decode()
                if agent_task._base_mode(self.workspace, self.base, name)
                else ""
            )
            chunks.extend(
                difflib.unified_diff(
                    before.splitlines(keepends=True),
                    self._text(path).splitlines(keepends=True),
                    fromfile="a/" + name,
                    tofile="b/" + name,
                )
            )
        return "".join(chunks)

    def call(self, name, args):
        """Reject unknown tools/fields before touching a candidate or invoking verification."""
        if not isinstance(name, str) or name not in TOOL_CONTRACT or not isinstance(args, dict):
            raise ToolRejected("Unknown controlled tool or invalid arguments")
        if set(args) != set(TOOL_CONTRACT[name]):
            raise ToolRejected("Unexpected or missing tool arguments")
        self._snapshot()
        if name == "list_files":
            return {
                "files": [
                    {"path": p, "editable": p in self.editable} for p in sorted(self.readable)
                ]
            }
        if name == "read_file":
            start, count = args["start"], args["count"]
            if (
                type(start) is not int
                or start < 1
                or type(count) is not int
                or not 1 <= count <= 200
            ):
                raise ToolRejected("Invalid line range")
            lines = self._text(self._path(args["path"])).splitlines(keepends=True)
            result = self._bounded("".join(lines[start - 1 : start - 1 + count]), READ_LIMIT)
            return {**result, "start": start, "total_lines": len(lines)}
        if name == "search_code":
            term = args["query"]
            if not isinstance(term, str) or not 1 <= len(term) <= 120 or "\0" in term:
                raise ToolRejected("Search must be bounded literal text")
            matches = []
            for path in sorted(self.readable):
                try:
                    lines = self._text(self._path(path)).splitlines()
                except ToolRejected:
                    continue
                for number, line in enumerate(lines, 1):
                    if term in line:
                        if len(matches) == 20:
                            return {"matches": matches, "truncated": True}
                        matches.append({"path": path, "line": number, "text": line[:400]})
            return {"matches": matches, "truncated": False}
        if name == "apply_patch":
            return self._apply(args)
        if name == "inspect_diff":
            return self._bounded(self._diff(), TOOL_RESULT_LIMIT)
        if name == "report_blocker":
            reason = args["reason"]
            if not isinstance(reason, str) or not 1 <= len(reason) <= 1000 or "\0" in reason:
                raise ToolRejected("Invalid blocker explanation")
            return {"blocker": reason}
        if name == "run_tests":
            if self.task["verification"]["profile"] != "code":
                raise ToolRejected("No focused test gate approved")
            gate = "focused_tests"
        else:
            scenario = args["scenario"]
            if (
                not isinstance(scenario, str)
                or scenario not in self.task["verification"]["runtime_scenarios"]
            ):
                raise ToolRejected("Scenario is not explicitly approved")
            gate = "runtime_" + scenario
        if self.run_gate is None:
            raise ToolRejected("No qualified isolation runner available")
        before = self._snapshot()
        result = self.run_gate(gate)
        if self._snapshot() != before:
            raise agent_task.TaskBlocked(
                "Verification mutated the candidate; stop", "scope_violation"
            )
        return result
