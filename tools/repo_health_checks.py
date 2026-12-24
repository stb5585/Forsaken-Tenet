"""Static evidence collectors for the read-only repository maintenance audit."""

from __future__ import annotations

import ast
import hashlib
import re
import tokenize
import tomllib
from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import date
from io import StringIO
from pathlib import Path

from tools.check_agent_context import FENCE, markdown_targets
from tools.check_dependencies import ImportVisitor, Inventory, graph

ROOTED_PATH = re.compile(
    r"(?<!`)`((?:src|tools|tests|docs)/[A-Za-z0-9_./-]+(?:\.py|\.md|\.json|\.ya?ml|/))`(?!`)"
)
MARKER = re.compile(r"\b(TODO|FIXME|HACK|XXX)\b")
PLAN_STATES = ("active", "completed")
FINAL_STATUS = re.compile(r"^(?:complete[d]?|superseded|abandoned)\b", re.IGNORECASE)


@dataclass(frozen=True)
class Finding:
    """One actionable observation with identity independent of line movement."""

    code: str
    severity: str
    path: str
    subject: str
    detail: str
    remediation: str
    lines: tuple[int, ...] = ()

    def to_record(self) -> dict:
        """Create a stable, serializable record for comparison across audit runs."""
        identity = "\0".join((self.code, self.path, self.subject))
        return {
            "id": f"{self.code}:{hashlib.sha256(identity.encode()).hexdigest()[:16]}",
            **asdict(self),
        }


def outside_fences(content: str):
    """Yield lines outside the same Markdown fence syntax as the context checker."""
    fence = None
    for number, line in enumerate(content.splitlines(), 1):
        marker = FENCE.match(line)
        if marker:
            token = marker.group(1)
            if fence is None:
                fence = token
            elif (
                token[0] == fence[0]
                and len(token) >= len(fence)
                and not line[marker.end() :].strip()
            ):
                fence = None
            continue
        if fence is None:
            yield number, line


def _historical(path: str) -> bool:
    return path.startswith(("docs/history/", "docs/exec-plans/completed/")) or path in {
        "CHANGELOG.md",
        "docs/CURSES_UI_RETIREMENT.md",
    }


def documentation(root: Path, files: list[str]) -> tuple[list[Finding], dict]:
    """Check local Markdown links and surface missing literal repository path candidates."""
    findings = []
    count = 0
    links = 0
    # Paths must be present in the checkout inventory, not just someone's ignored local files.
    included = set(files)
    directories = {parent.as_posix() for file in files for parent in Path(file).parents}
    for name in files:
        if not name.endswith(".md"):
            continue
        path = root / name
        if not path.is_file() or path.is_symlink():
            findings.append(
                Finding(
                    "doc.unreadable",
                    "error",
                    name,
                    name,
                    "Markdown document missing or symlinked.",
                    "Restore a regular tracked document.",
                )
            )
            continue
        count += 1
        text = path.read_text(encoding="utf-8")
        missing: dict[str, list[int]] = defaultdict(list)
        for line, target in markdown_targets(text):
            links += 1
            resolved = (path.parent / target).resolve()
            if not resolved.is_relative_to(root):
                missing[target].append(line)
                continue
            relative = resolved.relative_to(root).as_posix()
            if (relative not in included and relative not in directories) or not resolved.exists():
                missing[target].append(line)
        for target, lines in sorted(missing.items()):
            findings.append(
                Finding(
                    "doc.link",
                    "error",
                    name,
                    target,
                    f"Local Markdown link target is missing from the repository or escapes it: {target}",
                    "Restore the tracked target or update the link.",
                    tuple(lines),
                )
            )
        if _historical(name):
            continue
        candidates: dict[str, list[int]] = defaultdict(list)
        for line, content in outside_fences(text):
            for match in ROOTED_PATH.finditer(content):
                target = match[1].rstrip("/")
                if target not in included and target not in directories:
                    candidates[match[1]].append(line)
        for target, lines in sorted(candidates.items()):
            findings.append(
                Finding(
                    "doc.path_candidate",
                    "advisory",
                    name,
                    target,
                    f"Literal path is not in the checkout inventory: {target}",
                    "Check whether it is stale, optional, locally ignored, or historical; clarify only if needed.",
                    tuple(lines),
                )
            )
    return findings, {"markdown_documents": count, "local_markdown_links": links}


def _constant_int(source: str, name: str) -> int:
    """Read a literal top-level integer constant without importing the runtime."""
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == name for target in node.targets
        ):
            if isinstance(node.value, ast.Constant) and type(node.value.value) is int:
                return node.value.value
    raise ValueError(f"{name} must be a literal top-level integer")


def release_metadata(root: Path) -> tuple[list[Finding], dict]:
    """Compare explicit package and save-schema declarations with their code authorities."""
    findings = []
    package = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"][
        "version"
    ]
    schema = _constant_int(
        (root / "src/core/save_system/models.py").read_text(encoding="utf-8"), "SAVE_SCHEMA_VERSION"
    )
    if not isinstance(package, str) or not package:
        raise ValueError("project.version must be a nonempty static string")
    declarations = {
        "README.md": (
            r"Current package version:\s*\*\*([^*]+)\*\*",
            r"Current saves (?:retain|use) schema version\s+(\d+)",
        ),
        "docs/README.md": (
            r"Current package baseline:\s*\*\*([^*]+)\*\*",
            r"saves (?:retain|use) schema\s+(\d+)",
        ),
        "docs/DEVELOPMENT_ROADMAP.md": (
            r"Package baseline:\s*\*\*([^*]+)\*\*",
            r"save schema remains\s*\*\*(\d+)\*\*",
        ),
    }
    for name, patterns in declarations.items():
        content = (root / name).read_text(encoding="utf-8")
        for key, pattern, expected, authority in (
            ("package_version", patterns[0], package, "pyproject.toml"),
            ("save_schema", patterns[1], str(schema), "src/core/save_system/models.py"),
        ):
            matches = list(re.finditer(pattern, content))
            actual = matches[0][1] if len(matches) == 1 else None
            if actual != expected:
                lines = tuple(content.count("\n", 0, match.start()) + 1 for match in matches)
                findings.append(
                    Finding(
                        "metadata.drift",
                        "error",
                        name,
                        key,
                        f"{key}: expected {expected!r} from {authority}; observed {actual!r} ({len(matches)} declarations).",
                        "Reconcile this explicit declaration with its authority; do not change save compatibility here.",
                        lines,
                    )
                )
    changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    heading = re.search(r"^## \[(\d+\.\d+\.\d+(?:[^\]\s]*))\]", changelog, re.MULTILINE)
    released = heading[1] if heading else None
    if released != package:
        findings.append(
            Finding(
                "metadata.changelog",
                "advisory",
                "CHANGELOG.md",
                "latest_release",
                f"Latest version heading is {released!r}; package version is {package!r}.",
                "Verify release staging/history; do not create a release automatically.",
            )
        )
    return findings, {
        "package_version": package,
        "save_schema": schema,
        "latest_changelog_version": released,
    }


def execution_plans(
    root: Path, files: list[str], as_of: date, max_age: int
) -> tuple[list[Finding], dict]:
    """Review dated active plans and consistency between final status and plan location."""
    findings = []
    counts = dict.fromkeys(PLAN_STATES, 0)
    for name in files:
        path = Path(name)
        if path.suffix != ".md" or path.name == "README.md":
            continue
        state = next(
            (state for state in PLAN_STATES if path.parent == Path("docs/exec-plans") / state), None
        )
        if state is None:
            continue
        counts[state] += 1
        text = (root / name).read_text(encoding="utf-8")
        statuses = re.findall(r"^Status:\s*(.+)$", text, re.MULTILINE)
        if len(statuses) != 1:
            findings.append(
                Finding(
                    "plan.status",
                    "advisory",
                    name,
                    "status",
                    f"Expected one explicit Status: line; found {len(statuses)}.",
                    "Record the actual plan status using the execution-plan template.",
                )
            )
        else:
            final = bool(FINAL_STATUS.match(statuses[0]))
            if final != (state == "completed"):
                findings.append(
                    Finding(
                        "plan.lifecycle",
                        "advisory",
                        name,
                        "location",
                        f"{state} plan has status {statuses[0]!r}.",
                        "Verify acceptance or supersession, then update the plan and both indexes.",
                    )
                )
        if state != "active":
            continue
        try:
            started = date.fromisoformat(path.name[:10])
        except ValueError:
            findings.append(
                Finding(
                    "plan.undated",
                    "advisory",
                    name,
                    "date",
                    "Active plan filename does not begin with an ISO date.",
                    "Record the planning date to support age review.",
                )
            )
            continue
        age = (as_of - started).days
        if age < 0 or age >= max_age:
            findings.append(
                Finding(
                    "plan.age",
                    "advisory",
                    name,
                    "date",
                    f"Plan filename date is {started.isoformat()} ({age} days before audit date).",
                    "Review progress, blockers, and human acceptance; age alone is not evidence of inactivity.",
                )
            )
    return findings, {"active_plans": counts["active"], "completed_plans": counts["completed"]}


def _review_markers(text: str, tree: ast.AST) -> dict[tuple[str, str], set[int]]:
    """Collect explicit review markers from comments and real docstrings only."""
    markers: dict[tuple[str, str], set[int]] = defaultdict(set)

    def record(line: int, content: str) -> None:
        match = MARKER.search(content)
        if match:
            markers[(match[1], content.strip())].add(line)

    for token in tokenize.generate_tokens(StringIO(text).readline):
        if token.type == tokenize.COMMENT:
            record(token.start[0], token.string)
    lines = text.splitlines()
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if not ast.get_docstring(node, clean=False):
            continue
        literal = node.body[0]
        for index in range(literal.lineno - 1, literal.end_lineno):
            record(index + 1, lines[index])
    return markers


def source_review(root: Path, files: list[str], inventory: Inventory) -> tuple[list[Finding], dict]:
    """Inventory source review markers, hotspots and modules with no explicit consumers."""
    findings = []
    edges = graph(inventory, eager_only=False)
    incoming: dict[str, set[str]] = defaultdict(set)
    for source, targets in edges.items():
        for target in targets:
            if target != source:
                incoming[target].add(source)
    candidates = {
        module
        for module, path in inventory.modules.items()
        if not incoming[module] and path.name != "__init__.py" and module != "game_pygame"
    }
    dev_consumers: dict[str, set[str]] = defaultdict(set)
    dev_errors = []
    for name in files:
        path = Path(name)
        if not name.startswith(("tests/", "tools/")) or path.suffix != ".py":
            continue
        try:
            tree = ast.parse((root / name).read_text(encoding="utf-8"), filename=name)
        except (OSError, SyntaxError, UnicodeError) as error:
            dev_errors.append(name)
            findings.append(
                Finding(
                    "source.dev_parse",
                    "error",
                    name,
                    name,
                    f"Cannot inspect development imports: {error}",
                    "Verify syntax and rerun the audit.",
                )
            )
            continue
        module = ".".join(path.with_suffix("").parts)
        visitor = ImportVisitor(module, module.rpartition(".")[0], set(inventory.modules))
        visitor.visit(tree)
        for ref in visitor.imports:
            if ref.target in candidates:
                dev_consumers[ref.target].add(name)
    hotspots = []
    review_count = 0
    for module, path in sorted(inventory.modules.items()):
        name = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        hotspots.append(
            {
                "module": module,
                "path": name,
                "lines": len(text.splitlines()),
                "incoming": len(incoming[module]),
                "outgoing": len(edges[module]),
            }
        )
        try:
            tree = ast.parse(text, filename=name)
        except SyntaxError:
            # The authoritative dependency scan already records the parse failure.
            continue
        for (marker, subject), lines in sorted(_review_markers(text, tree).items()):
            review_count += 1
            findings.append(
                Finding(
                    "source.marker",
                    "advisory",
                    name,
                    subject,
                    f"Explicit {marker} review marker: {subject}",
                    "Trace the owning behavior and tests before deciding whether to remove or resolve it.",
                    tuple(sorted(lines)),
                )
            )
    unreferenced = []
    for module in sorted(candidates):
        name = inventory.modules[module].relative_to(root).as_posix()
        consumers = sorted(dev_consumers[module])
        unreferenced.append({"path": name, "module": module, "development_consumers": consumers})
        if not consumers and not dev_errors:
            findings.append(
                Finding(
                    "source.consumer_candidate",
                    "advisory",
                    name,
                    module,
                    "No explicit inbound runtime, test, or tool import was found.",
                    "Check dynamic imports, public APIs, data-driven discovery and external consumers before any removal.",
                )
            )
    return findings, {
        "review_markers": review_count,
        "no_runtime_import_consumers": unreferenced,
        "development_import_scan_incomplete": bool(dev_errors),
        "largest_modules": sorted(hotspots, key=lambda x: (-x["lines"], x["path"]))[:10],
        "highest_fan_in": sorted(hotspots, key=lambda x: (-x["incoming"], x["path"]))[:10],
        "highest_fan_out": sorted(hotspots, key=lambda x: (-x["outgoing"], x["path"]))[:10],
    }
