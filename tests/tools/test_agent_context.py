"""Regression coverage for the context and foundational dependency gate."""

import tempfile
import unittest
from os.path import relpath
from pathlib import Path

from tools.check_agent_context import (
    REQUIRED_LINKS,
    check_contract_imports,
    check_navigation,
    markdown_targets,
)


class TestAgentContext(unittest.TestCase):
    """Exercise the gate against isolated repository trees."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def write(self, name: str, content: str = "") -> None:
        """Create or replace a file in the fixture checkout."""
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def test_link_targets_and_fenced_examples(self) -> None:
        content = (
            "[owner](docs/owner.md#contract)\n"
            "[external](https://example.invalid/path)\n"
            "[heading](#local)\n"
            "```markdown\n[example](not-a-file.md)\n```\n"
            "~~~\n[other example](not-a-file.md)\n~~~\n"
        )
        self.assertEqual(markdown_targets(content), [(1, "docs/owner.md")])
        self.write("docs/owner.md")
        self.write("AGENTS.md", content)
        requirements = {"AGENTS.md": ("docs/owner.md",)}
        self.assertEqual(check_navigation(self.root, requirements), [])

    def test_missing_link_and_document(self) -> None:
        self.write("AGENTS.md", "[broken](docs/nonexistent.md)\n")
        errors = check_navigation(self.root, {"AGENTS.md": ("docs/owner.md",), "docs/owner.md": ()})
        self.assertTrue(any("missing link target" in message for message in errors))
        self.assertTrue(any("missing required link" in message for message in errors))
        self.assertTrue(any("missing context document" in message for message in errors))

    def test_guide_budget_and_path_escape(self) -> None:
        self.write("AGENTS.md", "[outside](../other.md)\n" + "line\n" * 100)
        errors = check_navigation(self.root, {"AGENTS.md": ()})
        self.assertTrue(any("exceeds 100 lines" in message for message in errors))
        self.assertTrue(any("link escapes repository" in message for message in errors))

    def test_relative_plan_links(self) -> None:
        self.write("docs/owner.md")
        self.write("docs/exec-plans/active/task.md", "[owner](../../owner.md)\n")
        self.assertEqual(
            check_navigation(self.root, {"docs/exec-plans/active/task.md": ("docs/owner.md",)}),
            [],
        )

    def test_active_plan_requires_index_entry(self) -> None:
        for targets in REQUIRED_LINKS.values():
            for target in targets:
                self.write(target)
        for name, targets in REQUIRED_LINKS.items():
            content = "".join(
                f"[owner]({relpath(target, start=Path(name).parent)})\n" for target in targets
            )
            self.write(name, content)

        self.write("docs/exec-plans/active/example.md", "# Plan\n")
        errors = check_navigation(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("missing required link to docs/exec-plans/active/example.md", errors[0])

        self.write("docs/exec-plans/active/README.md", "[Task](example.md)\n")
        self.assertEqual(check_navigation(self.root), [])

    def test_contract_imports_allow_stdlib_and_siblings(self) -> None:
        self.write(
            "src/core/contracts/models.py",
            "from __future__ import annotations\n"
            "from dataclasses import dataclass\n"
            "from . import targeting\n"
            "from .targeting import TargetScope\n"
            "import src.core.contracts.targeting\n",
        )
        self.write(
            "src/core/contracts/nested/models.py",
            "from ..targeting import TargetScope\n",
        )
        self.assertEqual(check_contract_imports(self.root), [])

    def test_contract_imports_reject_runtime_and_third_party_edges(self) -> None:
        self.write(
            "src/core/contracts/models.py",
            "import pygame\n"
            "from src.core.character import Character\n"
            "from ..combat import BattleEngine\n"
            "from ...ui_pygame import game\n"
            "if False:\n    import numpy\n",
        )
        errors = check_contract_imports(self.root)
        self.assertEqual(len(errors), 5)
        for module in ("pygame", "src.core.character", "src.core.combat", "src.ui_pygame", "numpy"):
            self.assertTrue(any(module in message for message in errors))

    def test_invalid_or_missing_contract_source_fails(self) -> None:
        self.assertTrue(
            any("no Python modules" in error for error in check_contract_imports(self.root))
        )
        self.write("src/core/contracts/models.py", "def broken(\n")
        self.assertTrue(
            any("invalid Python" in error for error in check_contract_imports(self.root))
        )
