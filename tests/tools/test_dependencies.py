"""Focused regression tests for the runtime dependency gate."""

import json
import tempfile
import unittest
from pathlib import Path

from tools.check_dependencies import (
    boundary_errors,
    cycle_errors,
    cyclic_components,
    cyclic_edges,
    graph,
    load_baseline,
    make_report,
    scan,
)


class TestDependencyGate(unittest.TestCase):
    """Exercise architectural checks using isolated, non-imported fixture trees."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in (
            "src/__init__.py",
            "src/paths.py",
            "src/core/__init__.py",
            "src/core/contracts/__init__.py",
            "src/core/contracts/models.py",
            "src/ui_common/__init__.py",
            "src/ui_common/input.py",
            "src/ui_pygame/__init__.py",
            "src/ui_pygame/game.py",
            "game_pygame.py",
        ):
            self.write(name)

    def write(self, name: str, content: str = "") -> Path:
        """Write a source fixture without executing it."""
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def test_allowed_directions_and_relative_submodule_resolution(self) -> None:
        self.write("src/core/logic.py", "from .contracts import models\nfrom src import paths\n")
        self.write("src/ui_common/input.py", "from src.core.contracts.models import Model\n")
        self.write(
            "src/ui_pygame/game.py",
            "from src.core import logic\nfrom ..ui_common import input\nimport pygame\n",
        )
        self.write("game_pygame.py", "from src.ui_pygame.game import main\n")
        inventory = scan(self.root)
        self.assertEqual(inventory.errors + boundary_errors(inventory), [])
        edges = graph(inventory, eager_only=True)
        self.assertEqual(edges["src.core.logic"], {"src.core.contracts.models", "src.paths"})
        self.assertEqual(edges["src.ui_pygame.game"], {"src.core.logic", "src.ui_common.input"})

    def test_forbidden_edges_include_type_checking_and_local_imports(self) -> None:
        self.write(
            "src/core/logic.py",
            "from typing import TYPE_CHECKING as TC\n"
            "if TC:\n    from src import ui_common\n"
            "def action():\n    from ..ui_pygame import game\n"
            "    import pygame\n",
        )
        self.write("src/ui_common/input.py", "from src.core import logic\n")
        self.write("src/core/contracts/models.py", "import numpy\nfrom .. import logic\n")
        self.write("src/paths.py", "from src.core import logic\n")
        errors = boundary_errors(scan(self.root))
        self.assertEqual(len(errors), 7)
        self.assertTrue(any("type-only import 'src.ui_common'" in error for error in errors))
        self.assertTrue(any("deferred import 'src.ui_pygame.game'" in error for error in errors))
        self.assertTrue(any("display and device" in error for error in errors))

    def test_terminal_is_a_separate_frontend(self) -> None:
        self.write("src/ui_terminal/__init__.py")
        self.write(
            "src/ui_terminal/game.py",
            "import curses\nfrom src.core import logic\nfrom src.ui_common import input\n",
        )
        self.write("src/core/logic.py")
        self.write("game_terminal.py", "from src.ui_terminal.game import main\n")
        inventory = scan(self.root)
        self.assertEqual(inventory.errors + boundary_errors(inventory), [])
        self.write("src/ui_terminal/game.py", "import pygame\nfrom src.ui_pygame import game\n")
        self.write("src/ui_pygame/game.py", "import curses\nfrom src.ui_terminal import game\n")
        self.write("src/core/logic.py", "from src.ui_terminal import game\n")
        errors = boundary_errors(scan(self.root))
        self.assertEqual(len(errors), 5)

    def test_runtime_cannot_import_development_tools(self) -> None:
        self.write("tools/analytics/combat_simulator.py")
        self.write(
            "src/core/logic.py",
            "from typing import TYPE_CHECKING\n"
            "if TYPE_CHECKING:\n    from tools.analytics import CombatSimulator\n"
            "def simulate():\n    import tools.analytics.combat_simulator\n",
        )
        errors = boundary_errors(scan(self.root))
        self.assertEqual(len(errors), 2)
        self.assertTrue(all("tools.analytics" in error for error in errors))

    def test_unknown_and_unqualified_modules_fail(self) -> None:
        self.write("src/new_layer.py", "import src.core.not_here\nimport ui_pygame\n")
        report = make_report(scan(self.root))
        self.assertEqual(report["modules_by_layer"]["unclassified"], 1)
        self.assertTrue(any("unclassified runtime module" in e for e in report["errors"]))
        self.assertTrue(any("unresolved internal module" in e for e in report["errors"]))
        self.assertTrue(any("explicit src.*" in e for e in report["errors"]))

    def test_external_allowlist_is_layer_specific(self) -> None:
        self.write("src/core/logic.py", "import numpy\nimport yaml\nimport PIL\nimport combat\n")
        self.write("src/ui_common/input.py", "import numpy\n")
        self.write("src/ui_pygame/game.py", "import pygame\nimport PIL\nimport numpy\n")
        errors = boundary_errors(scan(self.root))
        self.assertEqual(len(errors), 3)
        self.assertTrue(any("import 'combat'" in error for error in errors))
        self.assertTrue(any("import 'PIL'" in error for error in errors))
        self.assertTrue(any("import 'numpy'" in error for error in errors))

    def test_dynamic_imports_are_not_an_escape_hatch(self) -> None:
        self.write(
            "src/core/logic.py",
            "import importlib as il\n"
            "from importlib import import_module as load\n"
            "from builtins import __import__ as load_builtin\n"
            "def action(name):\n"
            "    il.import_module('src.ui_pygame.game')\n"
            "    load(name)\n"
            "    load_builtin('pygame')\n"
            "    load_builtin('src', fromlist=['ui_pygame'])\n"
            "    load('.contracts', package='src.core')\n",
        )
        inventory = scan(self.root)
        self.assertEqual(len(inventory.unresolved_dynamic), 2)
        errors = boundary_errors(inventory)
        self.assertEqual(len(errors), 5)
        self.assertTrue(any("src.ui_pygame.game" in error for error in errors))
        self.assertTrue(any("import 'src.ui_pygame'" in error for error in errors))

    def test_class_and_conditional_imports_are_eager(self) -> None:
        self.write(
            "src/core/a.py",
            "import typing as t\n"
            "class Example:\n    from . import b\n"
            "if t.TYPE_CHECKING:\n    from . import c\n"
            "if not t.TYPE_CHECKING:\n    from . import d\n"
            "else:\n    from . import e\n"
            "async def action():\n    from . import f\n",
        )
        for name in "bcdef":
            self.write(f"src/core/{name}.py")
        inventory = scan(self.root)
        self.assertEqual(
            graph(inventory, eager_only=True)["src.core.a"],
            {"src.core.b", "src.core.d"},
        )
        self.assertEqual(
            graph(inventory, eager_only=False)["src.core.a"],
            {f"src.core.{name}" for name in "bcdef"},
        )

    def test_deferred_cycle_is_reported_but_not_eager(self) -> None:
        self.write("src/core/a.py", "from . import b\n")
        self.write("src/core/b.py", "def followup():\n    from . import a\n")
        inventory = scan(self.root)
        self.assertEqual(cyclic_components(graph(inventory, eager_only=True)), [])
        cycle = [["src.core.a", "src.core.b"]]
        self.assertEqual(cyclic_components(graph(inventory, eager_only=False)), cycle)
        self.assertEqual(cycle_errors(set(), cycle, cycle), [])
        self.assertTrue(cycle_errors(set(), cycle, []))

    def test_eager_cycle_and_self_loop_are_rejected_even_with_baseline(self) -> None:
        edges = {"a": {"b"}, "b": {"a"}, "c": {"c"}, "d": set()}
        components = cyclic_components(edges)
        self.assertEqual(components, [["a", "b"], ["c"]])
        self.assertEqual(
            cyclic_edges(edges, components),
            {("a", "b"), ("b", "a"), ("c", "c")},
        )
        self.assertEqual(
            len(cycle_errors(cyclic_edges(edges, components), components, components)), 3
        )

    def test_component_growth_merge_and_stale_debt(self) -> None:
        baseline = [["a", "b"], ["c", "d"]]
        for actual in ([["a", "b", "e"], ["c", "d"]], [["a", "b", "c", "d"]]):
            errors = cycle_errors(set(), actual, baseline)
            self.assertTrue(any("New or expanded" in error for error in errors))
        errors = cycle_errors(set(), [["a", "b"]], baseline)
        self.assertEqual(len(errors), 1)
        self.assertIn("Stale component baseline", errors[0])

    def test_baseline_validates_disjoint_members_and_schema(self) -> None:
        path = self.write(
            "baseline.json",
            json.dumps({"schema_version": 1, "all_scope_components": [["b", "a"], ["c"]]}),
        )
        self.assertEqual(load_baseline(path), [["a", "b"], ["c"]])
        for data in (
            {"schema_version": 2, "all_scope_components": []},
            {"schema_version": 1, "all_scope_components": [["a", "a"]]},
            {"schema_version": 1, "all_scope_components": [["a", "b"], ["b", "c"]]},
            {"schema_version": 1, "all_scope_components": [[]]},
        ):
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_baseline(path)

    def test_parse_errors_fail_closed(self) -> None:
        self.write("src/core/broken.py", "def broken(\n")
        self.write("src/core/a.py", "from .... import anything\n")
        errors = scan(self.root).errors
        self.assertTrue(any("cannot parse source" in error for error in errors))
        self.assertTrue(any("invalid relative import" in error for error in errors))
