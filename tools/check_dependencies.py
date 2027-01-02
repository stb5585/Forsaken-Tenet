#!/usr/bin/env python3
"""Inventory runtime imports and enforce directional boundaries and eager-cycle debt."""

from __future__ import annotations

import argparse
import ast
import json
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from importlib.util import resolve_name
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE_PATH = Path("tools/dependency_baseline.json")

# A layer may depend only on the explicitly named project layers below.
ALLOWED_LAYERS = {
    "foundation": {"foundation"},
    "contracts": {"contracts"},
    "core": {"foundation", "contracts", "core"},
    "ui_common": {"foundation", "contracts", "ui_common"},
    "ui_pygame": {"foundation", "contracts", "core", "ui_common", "ui_pygame"},
    "entrypoint": {"foundation", "contracts", "core", "ui_common", "ui_pygame", "entrypoint"},
    "ui_terminal": {"foundation", "contracts", "core", "ui_common", "ui_terminal"},
    "terminal_entrypoint": {"ui_terminal", "terminal_entrypoint"},
}
# Runtime third-party import roots measured from the pinned tree and declared
# in pyproject.toml (distribution names do not always match Python imports).
ALLOWED_EXTERNAL_ROOTS = {
    "foundation": set(),
    "contracts": set(),
    "core": {"numpy", "yaml"},
    "ui_common": set(),
    "ui_pygame": {"PIL", "numpy", "pygame"},
    "entrypoint": set(),
    "ui_terminal": set(),
    "terminal_entrypoint": set(),
}
DISPLAY_IMPORTS = frozenset({"pygame", "pygame_gui", "curses", "_curses", "tkinter", "_tkinter"})
UNQUALIFIED_PROJECT_ROOTS = frozenset({"core", "ui_common", "ui_pygame", "ui_terminal", "paths"})

Edge = tuple[str, str]


@dataclass(frozen=True, order=True)
class ImportRef:
    """One syntactically observable dependency, including its evaluation context."""

    source: str
    target: str
    line: int
    scope: str


@dataclass
class Inventory:
    """Runtime sources and their parsed, non-executed import references."""

    modules: dict[str, Path]
    imports: list[ImportRef]
    errors: list[str]
    unresolved_dynamic: list[str]


def layer_for(module: str) -> str | None:
    """Resolve a project module to its documented architectural layer."""
    if module in {"src", "src.paths"}:
        return "foundation"
    if module == "game_pygame":
        return "entrypoint"
    if module == "game_terminal":
        return "terminal_entrypoint"
    for prefix, layer in (
        ("src.core.contracts", "contracts"),
        ("src.core", "core"),
        ("src.ui_common", "ui_common"),
        ("src.ui_pygame", "ui_pygame"),
        ("src.ui_terminal", "ui_terminal"),
    ):
        if module == prefix or module.startswith(prefix + "."):
            return layer
    return None


def _module_name(relative: Path) -> str:
    parts = relative.with_suffix("").parts
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


class ImportVisitor(ast.NodeVisitor):
    """Resolve explicit imports without importing or initializing the game."""

    def __init__(self, source: str, package: str, modules: set[str]) -> None:
        self.source = source
        self.package = package
        self.modules = modules
        self.imports: list[ImportRef] = []
        self.errors: list[str] = []
        self.unresolved_dynamic: list[str] = []
        self.scope = "eager"
        self.type_checking_names: set[str] = set()
        self.typing_aliases: set[str] = set()
        self.importlib_aliases = {"importlib"}
        self.import_module_names: set[str] = set()
        self.builtins_aliases = {"builtins"}
        self.builtin_import_names = {"__import__"}

    def _record(self, node: ast.Import | ast.ImportFrom | ast.Call, target: str) -> None:
        self.imports.append(ImportRef(self.source, target, node.lineno, self.scope))

    def _visit_body(self, body: list[ast.stmt], scope: str) -> None:
        previous = self.scope
        self.scope = scope
        for statement in body:
            self.visit(statement)
        self.scope = previous

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            self._record(node, alias.name)
            if alias.name == "typing":
                self.typing_aliases.add(alias.asname or alias.name)
            if alias.name == "importlib":
                self.importlib_aliases.add(alias.asname or alias.name)
            if alias.name == "builtins":
                self.builtins_aliases.add(alias.asname or alias.name)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        base = node.module or ""
        if node.level:
            try:
                base = resolve_name("." * node.level + base, self.package)
            except ImportError as error:
                self.errors.append(f"{self.source}:{node.lineno}: invalid relative import: {error}")
                return
        for alias in node.names:
            # A known submodule is more specific than its package. Otherwise the
            # imported name is a symbol, so its enclosing module owns the edge.
            candidate = f"{base}.{alias.name}"
            self._record(node, candidate if candidate in self.modules else base)
            if base == "typing" and alias.name == "TYPE_CHECKING":
                self.type_checking_names.add(alias.asname or alias.name)
            if base == "importlib" and alias.name == "import_module":
                self.import_module_names.add(alias.asname or alias.name)
            if base == "builtins" and alias.name == "__import__":
                self.builtin_import_names.add(alias.asname or alias.name)

    def _is_type_checking(self, node: ast.expr) -> bool:
        return (
            isinstance(node, ast.Name)
            and node.id in self.type_checking_names
            or isinstance(node, ast.Attribute)
            and node.attr == "TYPE_CHECKING"
            and isinstance(node.value, ast.Name)
            and node.value.id in self.typing_aliases
        )

    def visit_If(self, node: ast.If) -> None:
        self.visit(node.test)
        if self._is_type_checking(node.test):
            self._visit_body(node.body, "type-only")
            self._visit_body(node.orelse, self.scope)
        elif (
            isinstance(node.test, ast.UnaryOp)
            and isinstance(node.test.op, ast.Not)
            and self._is_type_checking(node.test.operand)
        ):
            self._visit_body(node.body, self.scope)
            self._visit_body(node.orelse, "type-only")
        else:
            self._visit_body(node.body, self.scope)
            self._visit_body(node.orelse, self.scope)

    def _visit_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        # Decorators, defaults and annotations are outside the deferred body.
        for field, value in ast.iter_fields(node):
            if field != "body":
                if isinstance(value, ast.AST):
                    self.visit(value)
                elif isinstance(value, list):
                    for item in value:
                        if isinstance(item, ast.AST):
                            self.visit(item)
        self._visit_body(node.body, "type-only" if self.scope == "type-only" else "deferred")

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._visit_function(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._visit_function(node)

    def visit_Lambda(self, node: ast.Lambda) -> None:
        self.visit(node.args)
        previous = self.scope
        self.scope = "type-only" if previous == "type-only" else "deferred"
        self.visit(node.body)
        self.scope = previous

    def visit_Call(self, node: ast.Call) -> None:
        func = node.func
        import_module = (
            isinstance(func, ast.Name)
            and func.id in self.import_module_names
            or isinstance(func, ast.Attribute)
            and func.attr == "import_module"
            and isinstance(func.value, ast.Name)
            and func.value.id in self.importlib_aliases
        )
        builtin_import = (
            isinstance(func, ast.Name)
            and func.id in self.builtin_import_names
            or isinstance(func, ast.Attribute)
            and func.attr == "__import__"
            and isinstance(func.value, ast.Name)
            and func.value.id in self.builtins_aliases
        )
        if import_module or builtin_import:
            name = _call_argument(node, 0, "name")
            level = _call_argument(node, 4, "level") if builtin_import else None
            absolute = level is None or (isinstance(level, ast.Constant) and level.value == 0)
            if (
                isinstance(name, ast.Constant)
                and isinstance(name.value, str)
                and name.value
                and not name.value.startswith(".")
                and absolute
            ):
                self._record(node, name.value)
                if builtin_import:
                    self._record_builtin_fromlist(node, name.value)
            else:
                self.unresolved_dynamic.append(
                    f"{self.source}:{node.lineno}: dynamic import target is not an absolute literal"
                )
        self.generic_visit(node)

    def _record_builtin_fromlist(self, node: ast.Call, base: str) -> None:
        fromlist = _call_argument(node, 3, "fromlist")
        if fromlist is None or (isinstance(fromlist, ast.Constant) and fromlist.value is None):
            return
        if isinstance(fromlist, (ast.Tuple, ast.List)) and all(
            isinstance(value, ast.Constant) and isinstance(value.value, str)
            for value in fromlist.elts
        ):
            for value in fromlist.elts:
                candidate = f"{base}.{value.value}"
                if candidate in self.modules:
                    self._record(node, candidate)
        else:
            self.unresolved_dynamic.append(
                f"{self.source}:{node.lineno}: dynamic import fromlist is not a literal sequence"
            )


def _call_argument(node: ast.Call, position: int, name: str) -> ast.expr | None:
    if len(node.args) > position:
        return node.args[position]
    return next((keyword.value for keyword in node.keywords if keyword.arg == name), None)


def scan(root: Path) -> Inventory:
    """Parse every runtime module and both frontend entry points."""
    files = sorted((root / "src").rglob("*.py"))
    entrypoint = root / "game_pygame.py"
    errors = []
    if not files:
        errors.append("src: no Python runtime modules found; inspect the checkout.")
    if entrypoint.is_file():
        files.append(entrypoint)
    else:
        errors.append("game_pygame.py: desktop entry point missing.")
    terminal_entrypoint = root / "game_terminal.py"
    if terminal_entrypoint.is_file():
        files.append(terminal_entrypoint)
    elif (root / "src/ui_terminal").is_dir():
        errors.append("game_terminal.py: terminal entry point missing.")
    modules = {}
    for path in files:
        name = _module_name(path.relative_to(root))
        if name in modules:
            errors.append(f"{name}: multiple runtime files resolve to the same module.")
        modules[name] = path
    imports = []
    unresolved = []
    known_modules = set(modules)
    for module, path in sorted(modules.items()):
        if layer_for(module) is None:
            errors.append(f"{module}: unclassified runtime module; document its layer in the gate.")
        package = module if path.name == "__init__.py" else module.rpartition(".")[0]
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=path.as_posix())
        except (SyntaxError, UnicodeError) as error:
            errors.append(f"{module}: cannot parse source: {error}")
            continue
        visitor = ImportVisitor(module, package, known_modules)
        visitor.visit(tree)
        imports.extend(visitor.imports)
        errors.extend(visitor.errors)
        unresolved.extend(visitor.unresolved_dynamic)
    return Inventory(modules, sorted(imports), errors, sorted(unresolved))


def boundary_errors(inventory: Inventory) -> list[str]:
    """Return forbidden import directions across all scopes, even TYPE_CHECKING."""
    errors = [
        f"{location}; use an explicit import or an absolute literal " "(docs/ARCHITECTURE.md)."
        for location in inventory.unresolved_dynamic
    ]
    for ref in inventory.imports:
        source_layer = layer_for(ref.source)
        target_layer = layer_for(ref.target)
        top_level = ref.target.split(".")[0]
        if top_level in UNQUALIFIED_PROJECT_ROOTS:
            reason = "use an explicit src.* or package-relative project import"
        elif top_level == "src" or ref.target in {"game_pygame", "game_terminal"}:
            if ref.target not in inventory.modules:
                reason = "unresolved internal module; use an existing canonical import"
            elif target_layer not in ALLOWED_LAYERS.get(source_layer, set()):
                reason = "move the dependency to an allowed owner or pass a contract/protocol"
            else:
                continue
        elif source_layer in {"foundation", "contracts", "core", "ui_common"} and (
            top_level in DISPLAY_IMPORTS
        ):
            reason = "keep display and device dependencies inside the frontend"
        elif source_layer in {"ui_terminal", "terminal_entrypoint"} and (
            top_level in DISPLAY_IMPORTS - {"curses", "_curses"}
        ):
            reason = "terminal frontend must not import graphical or other display devices"
        elif source_layer in {"ui_pygame", "entrypoint"} and top_level in {"curses", "_curses"}:
            reason = "curses belongs only to the terminal frontend"
        elif (
            top_level not in sys.stdlib_module_names
            and top_level not in ALLOWED_EXTERNAL_ROOTS.get(source_layer, set())
        ):
            reason = (
                "undeclared external import for this layer or unqualified project import; "
                "use a canonical owner or obtain dependency approval"
            )
        else:
            continue
        errors.append(
            f"{ref.source}:{ref.line}: {ref.scope} import {ref.target!r}: {reason} "
            "(docs/ARCHITECTURE.md)."
        )
    return errors


def graph(inventory: Inventory, *, eager_only: bool) -> dict[str, set[str]]:
    """Build the explicit internal module graph, with or without deferred edges."""
    result: dict[str, set[str]] = {name: set() for name in inventory.modules}
    for ref in inventory.imports:
        if ref.target in result and (not eager_only or ref.scope == "eager"):
            result[ref.source].add(ref.target)
    return result


def cyclic_components(edges: dict[str, set[str]]) -> list[list[str]]:
    """Find cyclic strongly connected components using iterative Kosaraju traversal."""
    reverse: dict[str, set[str]] = {node: set() for node in edges}
    for source, targets in edges.items():
        for target in targets:
            reverse[target].add(source)

    visited: set[str] = set()
    finish: list[str] = []
    for start in sorted(edges):
        if start in visited:
            continue
        stack = [(start, iter(sorted(edges[start])))]
        visited.add(start)
        while stack:
            node, targets = stack[-1]
            target = next(targets, None)
            if target is None:
                finish.append(node)
                stack.pop()
            elif target not in visited:
                visited.add(target)
                stack.append((target, iter(sorted(edges[target]))))

    visited.clear()
    components = []
    for start in reversed(finish):
        if start in visited:
            continue
        stack_nodes = [start]
        visited.add(start)
        component = []
        while stack_nodes:
            node = stack_nodes.pop()
            component.append(node)
            for target in sorted(reverse[node]):
                if target not in visited:
                    visited.add(target)
                    stack_nodes.append(target)
        if len(component) > 1 or start in edges[start]:
            components.append(sorted(component))
    return sorted(components)


def cyclic_edges(edges: dict[str, set[str]], components: list[list[str]]) -> set[Edge]:
    """Return every direct edge participating in a cyclic component."""
    result = set()
    for component in components:
        members = set(component)
        result.update((source, target) for source in members for target in edges[source] & members)
    return result


def load_baseline(path: Path) -> list[list[str]]:
    """Load reviewed all-scope component memberships, rejecting malformed debt."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ValueError("dependency baseline must use schema_version 1")
    entries = data.get("all_scope_components")
    if not isinstance(entries, list):
        raise ValueError("all_scope_components must be a list")

    seen: set[str] = set()
    components = []
    for entry in entries:
        if (
            not isinstance(entry, list)
            or not entry
            or not all(isinstance(module, str) and module for module in entry)
        ):
            raise ValueError("each all_scope_components entry must be a nonempty module list")
        members = set(entry)
        if len(members) != len(entry) or members & seen:
            raise ValueError("baseline components must have unique, disjoint memberships")
        seen.update(members)
        components.append(sorted(members))
    return sorted(components)


def cycle_errors(
    eager_edges: set[Edge], actual: list[list[str]], baseline: list[list[str]]
) -> list[str]:
    """Reject eager cycles, new/expanded components and stale baseline memberships."""
    errors = [
        f"{source} -> {target}: eager cyclic edge; separate the dependency "
        "or use a lower-layer contract (docs/ARCHITECTURE.md)."
        for source, target in sorted(eager_edges)
    ]
    approved_sets = [set(component) for component in baseline]
    for component in actual:
        actual_set = set(component)
        if not any(actual_set <= approved for approved in approved_sets):
            # Include the full new component in the optional JSON report;
            # keep the diagnostic itself actionable even for very large groups.
            new_members = sorted(actual_set - set().union(*approved_sets))
            detail = f"new members: {', '.join(new_members)}" if new_members else "merged groups"
            errors.append(
                f"New or expanded all-scope cycle ({len(component)} modules, {detail}); "
                "separate the dependency and inspect --report output (docs/ARCHITECTURE.md)."
            )
    observed = {tuple(component) for component in actual}
    for component in baseline:
        if tuple(component) not in observed:
            errors.append(
                f"Stale component baseline ({len(component)} modules, first: {component[0]}); "
                f"if this group shrank or split, update {BASELINE_PATH} to the measured subsets. "
                "Do not add new members to clear a failure."
            )
    return errors


def make_report(inventory: Inventory) -> dict:
    """Produce a deterministic, machine-readable inventory and cycle evidence."""
    eager = graph(inventory, eager_only=True)
    all_imports = graph(inventory, eager_only=False)
    eager_components = cyclic_components(eager)
    all_components = cyclic_components(all_imports)
    layer_counts = Counter(
        f"{layer_for(source)} -> {layer_for(target)}"
        for source, targets in all_imports.items()
        for target in targets
    )
    return {
        "module_count": len(inventory.modules),
        "modules_by_layer": dict(
            sorted(Counter(layer_for(m) or "unclassified" for m in inventory.modules).items())
        ),
        "import_references_by_scope": dict(
            sorted(Counter(r.scope for r in inventory.imports).items())
        ),
        "internal_edge_count": sum(map(len, all_imports.values())),
        "eager_internal_edge_count": sum(map(len, eager.values())),
        "internal_layer_edges": dict(sorted(layer_counts.items())),
        "eager_components": eager_components,
        "eager_cycle_edges": sorted(cyclic_edges(eager, eager_components)),
        "all_scope_components": all_components,
        "all_scope_cycle_edges": sorted(cyclic_edges(all_imports, all_components)),
        "unresolved_dynamic_imports": inventory.unresolved_dynamic,
        "errors": inventory.errors + boundary_errors(inventory),
        "imports": [asdict(ref) for ref in inventory.imports],
    }


def main() -> int:
    """Report dependency evidence and fail on boundary or eager-cycle regressions."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--report", type=Path, help="Write the full import and cycle inventory as JSON."
    )
    args = parser.parse_args()
    inventory = scan(ROOT)
    report = make_report(inventory)
    if args.report:
        args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    errors = list(report["errors"])
    try:
        baseline = load_baseline(ROOT / BASELINE_PATH)
    except (OSError, ValueError) as error:
        errors.append(f"{BASELINE_PATH}: {error}")
    else:
        errors.extend(
            cycle_errors(set(report["eager_cycle_edges"]), report["all_scope_components"], baseline)
        )
    print(
        f"Runtime dependency inventory: {report['module_count']} modules, "
        f"{report['internal_edge_count']} internal edges, "
        f"{len(report['eager_cycle_edges'])} eager cyclic edges; "
        f"{len(report['all_scope_components'])} all-scope cyclic components."
    )
    for error in errors:
        print(error)
    if errors:
        print(f"Dependency check failed: {len(errors)} issue(s).")
        return 1
    print("Dependency directions, eager acyclicity and all-scope cycle baseline passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
