# Execution plan: Combat, progression and companion failure boundaries

Status: Review-ready

## Goal and scope

- Owner-approved technical-debt slice following PR #122: stop remaining broad
  failure suppression at attack/defense, progression and companion reception
  boundaries, including direct class-kit and data-driven ability callers.
- Preserve eligible/neutral outcomes, modifier order, random draws, resource costs,
  event order, save formats and observer failure isolation. Do not tune balance,
  change the agentic driver, or refactor unrelated economy/presentation code.
- Owner: [Combat mechanic failure boundaries](../../COMBAT_BALANCE_DESIGN_GATES.md#combat-mechanic-failure-boundaries).
  Regressions: [failure tests](../../../tests/core/test_combat_mechanic_failures.py).
- Starting remote revision: PR #122 merge `5738132e9615d967dc57ee932e2ee66eb3ece921`;
  branch `fix/combat-progression-companion-boundaries`.

## Milestones

- [x] Identify suppressed combat hooks, direct callers and companion rebuild paths.
- [x] Remove fallback-only catches; preserve eligibility checks; add failure injection.
- [x] Verify candidate, update owner docs and record results.
- [x] Review candidate; submit for human merge review.

## Decisions and blockers

- Existing EventBus observer diagnostics remain intact. An unexpected mechanical
  exception reaches its caller; there is no general transaction, retry or rollback.
- Companion rebuild is staged before publishing roster/familiar together, and a
  failed tame must not resolve the target. Constructor arity is checked before
  invocation; errors inside the constructor are not retried. RNG restoration stays
  in the existing finally block.
- Regression testing exposed three latent failures previously masked: the Death
  contest imported a nonexported boss predicate; Inspect assumed every combatant
  has the enemy inspection API; Slot Machine's Speed pair referenced a nonexistent
  Combat.speed field. Use the authoritative boss predicate, explicitly handle
  non-inspectable targets, and use base Dexterity for Speed in the existing
  stat-scaling formula. No new design or tuning.
- Individual effect internals, remaining class/exploration/economy paths,
  presentation, persistence and normalization policies are not exhaustively audited
  by this bounded change.

## Verification

Python 3.12 project venv, disposable `FORSAKEN_TENET_DATA_DIR`, and dummy SDL
video/audio drivers:

- `./.venv/bin/python -m pytest tests/core tests/integration tests/test_data_driven_abilities.py tests/test_balance_tuning.py tests/test_balance_evidence_tools.py tests/test_development_tools.py -q --tb=short -o addopts=''`:
  2,928 passed. Initial failed runs exposed the three latent contract defects above.
- Final targeted run after separating constructor signature lookup from binding,
  strengthening the XP test to exercise victory settlement, and stabilizing the
  existing Untouchable reroll test:
  `./.venv/bin/python -m pytest tests/core/test_combat_mechanic_failures.py tests/core/test_class_ability_mechanics.py tests/core/test_event_bus.py tests/core/test_ninja_death_mark.py tests/test_data_driven_abilities.py::TestBatch10Inspect tests/test_data_driven_abilities.py::TestBatch14SlotMachine -q --tb=short -o addopts=''`:
  195 passed.
- `./.venv/bin/python tools/check_dependencies.py`: 406 modules, 2,071 edges,
  zero eager cyclic edges, unchanged two all-scope cyclic components; passed.
- `./.venv/bin/python -m tools.check_doc_drift`: 30/30 claims passed.
- `./.venv/bin/python tools/check_agent_context.py`: passed.
- Source-wide Ruff, touched-file Black/isort, CI strict mypy baseline (25 source
  files), and `git diff --check`: passed.
- 139 broad Exception handlers removed from changed source files; additional
  narrow gameplay-suppression catches removed. The broader suite was run before
  the final targeted refinements; full CI remains required.

## Handoff

Review the exact PR against the above scope. Full CI and human merge review
remain required. No visual acceptance claim is made.
