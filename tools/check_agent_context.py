#!/usr/bin/env python3
"""Check agent navigation and the dependency-free foundational contract layer."""

from __future__ import annotations

import ast
import re
import sys
from importlib.util import resolve_name
from pathlib import Path
from urllib.parse import unquote, urlsplit

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
AGENT_GUIDE_MAX_LINES = 100
CONTRACT_PACKAGE = "src.core.contracts"
# Simple inline Markdown links; heading anchors and external URLs are not checked.
LINK = re.compile(r'(?<!!)\[[^\]\n]+\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")

REQUIRED_LINKS = {
    "AGENTS.md": (
        "docs/README.md",
        "docs/ARCHITECTURE.md",
        "docs/DEPENDENCY_INVENTORY.md",
        "docs/RUNTIME_INSPECTION_HARNESS.md",
        "docs/REPOSITORY_MAINTENANCE.md",
        "docs/AUTONOMOUS_TASK_EXECUTION.md",
        "docs/AGENT_OPERATIONAL_VALIDATION.md",
        "docs/AGENT_WORKFLOW.md",
        "docs/ENGINEERING_RULES.md",
        "docs/DEVELOPMENT_ROADMAP.md",
        "docs/exec-plans/README.md",
        "docs/QUALITY_SCORE.md",
        "docs/playtest/CURRENT.md",
        "tests/README.md",
        "tools/README.md",
        ".github/workflows/main.yml",
    ),
    ".github/copilot-instructions.md": (
        "AGENTS.md",
        "docs/ENGINEERING_RULES.md",
        "docs/AGENT_WORKFLOW.md",
    ),
    "docs/README.md": (
        "AGENTS.md",
        "docs/RUNTIME_INSPECTION_HARNESS.md",
        "docs/REPOSITORY_MAINTENANCE.md",
        "docs/AUTONOMOUS_TASK_EXECUTION.md",
        "docs/AGENT_OPERATIONAL_VALIDATION.md",
        "docs/INDEPENDENT_AGENT_REVIEW.md",
        "docs/ARCHITECTURE.md",
        "docs/AGENT_WORKFLOW.md",
        "docs/ENGINEERING_RULES.md",
        "docs/exec-plans/README.md",
        "docs/QUALITY_SCORE.md",
        "docs/DEVELOPMENT_ROADMAP.md",
    ),
    "docs/exec-plans/README.md": (
        "docs/exec-plans/TEMPLATE.md",
        "docs/exec-plans/active/README.md",
        "docs/exec-plans/completed/README.md",
        "docs/DEVELOPMENT_ROADMAP.md",
    ),
    "docs/AGENT_WORKFLOW.md": ("docs/ENGINEERING_RULES.md", "docs/README.md"),
    "docs/ENGINEERING_RULES.md": ("AGENTS.md",),
    "docs/QUALITY_SCORE.md": ("docs/DEVELOPMENT_ROADMAP.md",),
    "docs/ARCHITECTURE.md": (
        "docs/README.md",
        "tools/check_agent_context.py",
        "docs/DEPENDENCY_INVENTORY.md",
        "tools/check_dependencies.py",
        "tools/dependency_baseline.json",
    ),
    "docs/DEPENDENCY_INVENTORY.md": (
        "docs/ARCHITECTURE.md",
        "tools/check_dependencies.py",
        "tools/dependency_baseline.json",
    ),
    "docs/RUNTIME_INSPECTION_HARNESS.md": (
        "docs/CAMPAIGN_CHECKPOINT_HARNESS.md",
        "src/ui_pygame/gui/GUI_README.md",
        ".github/workflows/main.yml",
    ),
    "docs/REPOSITORY_MAINTENANCE.md": (
        "AGENTS.md",
        "docs/ARCHITECTURE.md",
        "docs/RUNTIME_INSPECTION_HARNESS.md",
        "docs/QUALITY_SCORE.md",
        "docs/DEVELOPMENT_ROADMAP.md",
        ".github/workflows/repository-maintenance.yml",
    ),
    "docs/AUTONOMOUS_TASK_EXECUTION.md": (
        "docs/AGENT_WORKFLOW.md",
        "docs/REPOSITORY_MAINTENANCE.md",
        "docs/RUNTIME_INSPECTION_HARNESS.md",
        "tools/agent_task.py",
        "tools/agent_task_contract.py",
        "tools/agent_task_process.py",
        "docs/INDEPENDENT_AGENT_REVIEW.md",
    ),
    "docs/INDEPENDENT_AGENT_REVIEW.md": (
        "docs/AUTONOMOUS_TASK_EXECUTION.md",
        "docs/AGENT_WORKFLOW.md",
        "docs/AGENT_OPERATIONAL_VALIDATION.md",
        "tools/agent_review_contract.py",
        "tests/tools/test_agent_review.py",
    ),
    "docs/AGENT_OPERATIONAL_VALIDATION.md": (
        "docs/AUTONOMOUS_TASK_EXECUTION.md",
        "docs/REPOSITORY_MAINTENANCE.md",
        "tools/agent_task_report.py",
        "tools/agent_task_metrics.py",
        "docs/agent-pilot/pilot-atlas-doc.json",
        "docs/agent-pilot/pilot-command-contract.json",
        "docs/agent-pilot/pilot-input-adapter.json",
        "docs/history/AGENT_PILOT_PREFLIGHT_2026_12_18.json",
    ),
    "docs/exec-plans/TEMPLATE.md": (),
}


def markdown_targets(document: str) -> list[tuple[int, str]]:
    """Return simple inline local link paths and their line numbers."""
    targets = []
    fence = None
    for number, line in enumerate(document.splitlines(), 1):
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
        if fence is not None:
            continue
        for match in LINK.finditer(line):
            url = urlsplit(match.group(1))
            if not url.scheme and not url.netloc and url.path:
                targets.append((number, unquote(url.path)))
    return targets


def check_navigation(
    root: Path, required_links: dict[str, tuple[str, ...]] | None = None
) -> list[str]:
    """Verify entry points, mandatory navigation, plan links and guide size."""
    root = root.resolve()
    requirements = REQUIRED_LINKS if required_links is None else required_links
    documents = dict(requirements)
    if required_links is None:
        for path in sorted((root / "docs/exec-plans").rglob("*.md")):
            documents.setdefault(path.relative_to(root).as_posix(), ())
        for state in ("active", "completed"):
            index = f"docs/exec-plans/{state}/README.md"
            plans = tuple(
                path.relative_to(root).as_posix()
                for path in sorted((root / f"docs/exec-plans/{state}").glob("*.md"))
                if path.name != "README.md"
            )
            documents[index] = plans
    errors = []
    for name, required in documents.items():
        path = root / name
        if not path.is_file():
            errors.append(f"{name}: missing context document; restore it or update the map.")
            continue
        content = path.read_text(encoding="utf-8")
        if name == "AGENTS.md" and len(content.splitlines()) > AGENT_GUIDE_MAX_LINES:
            errors.append(
                f"{name}: exceeds {AGENT_GUIDE_MAX_LINES} lines; move detail into owner docs."
            )
        linked = set()
        for number, target in markdown_targets(content):
            resolved = (path.parent / target).resolve()
            if not resolved.is_relative_to(root):
                errors.append(f"{name}:{number}: link escapes repository: {target}")
                continue
            linked.add(resolved.relative_to(root).as_posix())
            if not resolved.exists():
                errors.append(
                    f"{name}:{number}: missing link target {target}; "
                    "restore the target or update the link."
                )
        for target in required:
            if target not in linked:
                errors.append(
                    f"{name}: missing required link to {target}; "
                    "preserve discovery of the owner document."
                )
    return errors


def _allowed_contract_import(module: str) -> bool:
    return (
        module.split(".")[0] in sys.stdlib_module_names
        or module == CONTRACT_PACKAGE
        or module.startswith(f"{CONTRACT_PACKAGE}.")
    )


def check_contract_imports(root: Path) -> list[str]:
    """Reject static dependencies outside stdlib and the contracts package."""
    directory = root / "src/core/contracts"
    files = sorted(directory.rglob("*.py"))
    if not files:
        return ["src/core/contracts: no Python modules found; restore the contract layer."]
    errors = []
    for path in files:
        relative = path.relative_to(root)
        # Relative imports resolve from the containing package, even in nested modules.
        package = ".".join(relative.parent.parts)
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(relative))
        except SyntaxError as error:
            errors.append(f"{relative}:{error.lineno}: invalid Python: {error.msg}")
            continue
        for node in ast.walk(tree):
            modules = []
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                if node.level:
                    try:
                        module = resolve_name("." * node.level + module, package)
                    except ImportError:
                        module = "." * node.level + module
                modules = [module]
            for module in modules:
                if not _allowed_contract_import(module):
                    errors.append(
                        f"{relative}:{node.lineno}: contract import {module!r} crosses "
                        "the dependency-free boundary; move runtime behavior to its owner "
                        "or pass a contract/protocol instead (docs/ARCHITECTURE.md)."
                    )
    return errors


def main(root: Path = REPOSITORY_ROOT) -> int:
    """Print actionable failures and return nonzero if any check fails."""
    errors = check_navigation(root) + check_contract_imports(root)
    for error in errors:
        print(error)
    if errors:
        print(f"Agent context check failed: {len(errors)} issue(s).")
        return 1
    print("Agent context links, guide budget, and foundational contract imports passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
