# Execution plan: runtime dependency enforcement

Status: Completed; [PR #96](https://github.com/stb5585/Forsaken-Tenet/pull/96) merged into master at `9367c8d`.

## Goal and scope

Starting master: `91a6a70`; branch: `chore/dependency-enforcement`.
Build upon merged [PR #95](https://github.com/stb5585/Forsaken-Tenet/pull/95)
with actual measured dependency edges, a reproducible graph report and a CI
policy that prevents dependency regressions.

Acceptance criteria:

- Parse all runtime Python modules and the desktop entry point without loading
  the game. Resolve absolute, relative and known literal dynamic imports.
- Enforce documented layer directions and measured external import roots in CI.
- Keep the eager import graph acyclic, and prevent new or growing all-scope cycle
  groups without breaking existing lazy/type-only relationships.
- Capture measured evidence and exact membership of existing cyclic groups.
- Correct only the two stale unqualified type imports identified in this audit.
  No gameplay, save schema, asset, balance or public API changes.

## Milestones

- [x] Retrieve and hash-verify all 406 runtime source blobs at the pinned revision.
- [x] Inventory internal edges, import scopes and cycles; document layer policy.
- [x] Repair two stale type imports; enforce boundaries and cycle ratchet.
- [x] Add focused regression tests, report command, documentation and CI integration.
- [x] Confirm remote CI and human acceptance; move this plan to completed.

## Decisions

- Enforce zero explicit eager cyclic edges because that baseline is already clean.
- Inventory all scopes, but ratchet SCC memberships rather than prohibit every
  new edge within an existing component; this preserves intentional local and
  type-only patterns while stopping growth and requiring debt reductions to be
  reflected in the baseline. No architecture exceptions are auto-generated.
- Maintain one architecture authority and an evidence snapshot, not a parallel
  roadmap. Keep Phase 1 context checking and all existing quality gates.
- Use documented external import roots already declared by runtime dependencies;
  new roots or layers require deliberate review. Recognized dynamic imports
  whose targets cannot be statically resolved fail with actionable diagnostics.

## Verification and handoff

See [measured inventory](../../DEPENDENCY_INVENTORY.md), [architecture](../../ARCHITECTURE.md),
[checker](../../../tools/check_dependencies.py), [baseline](../../../tools/dependency_baseline.json)
and [focused tests](../../../tests/tools/test_dependencies.py).

- `./.venv/bin/python tools/check_dependencies.py --report /tmp/ft-dependency-inventory.json`:
  passed on all exact source blobs plus the two import repairs (406 modules,
  2,071 internal edges, 0 eager cycles, 2 existing all-scope components).
- `./.venv/bin/python -m unittest discover -s tests/tools -p test_dependencies.py -v`:
  eleven focused fixture tests passed.
- `./.venv/bin/python tools/check_agent_context.py`: passed using exact context
  documents and the pinned tree path inventory.
- `./.venv/bin/python -m unittest discover -s tests/tools -p test_agent_context.py -v`:
  eight focused tests passed. Syntax compilation passed for all changed Python files.
- A separate Python 3.12 virtual environment with available NumPy/PyYAML packages
  executed the new runtime annotation regression successfully.
- The first remote run passed both architectural gates and stopped on Black
  formatting of the new checker. Formatted using the pinned Black version;
  pinned Black and isort checks for all changed Python files passed locally.
- `./.venv/bin/python -m pytest tests/tools/test_dependencies.py tests/tools/test_agent_context.py tests/core/test_runtime_type_hints.py -q`:
  21 passed with pinned pytest, NumPy and PyYAML. Final [Game CI run](https://github.com/stb5585/Forsaken-Tenet/actions/runs/50207359218) completed successfully before merge.

The graph is deliberately explicit AST evidence, not a proof of all runtime
initialization paths. Do not opportunistically untangle the 189-module core
component. Choose a narrowly scoped architectural seam and regressions for
future coupling reduction. Scripted game-runtime inspection remains the next
proposed independent harness phase.
