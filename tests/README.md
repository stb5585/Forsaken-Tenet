# Test Suite Summary

## Overview

This directory contains the automated regression suite for The Forsaken Tenet.

Current snapshot:
- The authoritative test count and pass/fail status come from the latest CI
  run rather than a copied total in this document.
- Coverage is measured on demand rather than copied here as a stale percentage
- The suite covers core combat/content systems, integration and persistence
  flows, pygame-facing UI helpers, dungeon rendering/math, and
  balance/simulator workflows.
- Most day-to-day focused work should use targeted pytest runs inside the project venv

## Run Tests

Run the serial full coverage gate inside a capped Linux systemd user service:

```bash
./.venv/bin/python -m tools.development_tests --output-dir /tmp/tenet-full-test-01
```

Use a new output directory. The default cap is 3,072 MiB with a 900-second
deadline. The run shares the heavy-workload slot and records aggregate
resource peaks, the slowest test durations, JUnit XML, and coverage XML.
See [development workload limits](../tools/README.md#development-workload-limits).

Run pytest directly:

```bash
./.venv/bin/python -m pytest tests/ -q
```

Manual-playtest regressions include duplicate/capacity conjures, independent allied
targets and version-2 save state, damage/effect ordering, shared Menu children and
display changes, tavern presence/flavor, confirmation label geometry, live title backgrounds, town
Esc access, and readable victory/defeat holds:

```bash
./.venv/bin/python -m pytest tests/core/test_conjured_allies.py tests/core/test_mage_tree.py tests/ui_pygame/test_manual_playtest_fixes.py tests/ui_pygame/test_confirmation_popup.py tests/ui_pygame/test_inn.py -q
```

Run a module/domain slice:

```bash
./.venv/bin/python -m pytest tests/core -q
./.venv/bin/python -m pytest tests/integration -q
./.venv/bin/python -m pytest tests/ui_pygame -q
```

Run a specific file:

```bash
./.venv/bin/python -m pytest tests/core/test_character.py -q
./.venv/bin/python -m pytest tests/ui_pygame/test_pygame_sound_manager.py -q
```

Run a specific test:

```bash
./.venv/bin/python -m pytest tests/integration/test_battle.py::TestBattleLogger::test_export_payload_includes_metadata_events_and_summary -q
```

## Campaign Checkpoints

```bash
./.venv/bin/python -m pytest tests/integration/test_campaign_checkpoints.py -q
```

The [campaign harness](../docs/CAMPAIGN_CHECKPOINT_HARNESS.md) connects early
objectives, turn-ins, repeated giver visits, two promotions, and boss loss/retry
through real managers and full-world save/reload boundaries. Tests replay every
scenario and inject persistence/reward failures to verify actionable diagnostics.
They run in normal pytest discovery and CI. Broad manual playtesting remains open.

## Load And Confirmation Runtime

```bash
./.venv/bin/python -m pytest tests/ui_pygame/test_screen_runtime.py tests/ui_pygame/test_load_game.py tests/ui_pygame/test_confirmation_popup.py tests/ui_pygame/test_main_menu.py tests/ui_pygame/test_load_confirmation_runtime.py -q
```

These tests cover the shared event pump and screen lifecycle, real-file deletion
and cancellation, invalid-save and failed-delete notices, normalized touch and
controller events, held-input barriers, and display replacement with a child open.
They exercise native event translation headlessly; hardware and visual evidence
remains in [the playtest queue](../docs/playtest/CURRENT.md#load-and-confirmation-runtime-follow-up).

## Coverage Areas

High-coverage areas:
- `test_data_driven_abilities.py`: migrated abilities and effect behaviors
- `core/test_character.py` / `integration/test_battle.py`: character logic, battle
  engine flow, gameplay statistics, current-save round trips, and battle logging
- `integration/test_save_system_manager.py`: current-save round trips, atomic
  persistence behavior, metadata, and invalid-file handling
- `test_distribution.py`: runtime path and frozen-build configuration contracts
- Dungeon renderer/math tests:
  - `tests/ui_pygame/test_dungeon_renderer_smoke.py`
  - `tests/ui_pygame/test_dungeon_geometry.py`
  - `tests/ui_pygame/test_dungeon_projector.py`
  - `tests/ui_pygame/test_dungeon_scene.py`
  - `tests/ui_pygame/test_perspective.py`
  - `tests/ui_pygame/test_tileset.py`
- Balance and analytics:
  - `tests/test_balance_tuning.py`
  - `tests/core/test_combat_simulator.py`

Supporting coverage:
- Equipment and weapon effects
- Enemy AI / specialty enemies
- Shop, presenter, and shared menu smoke tests
- Integration and harness-based combat checks

Current layout:
- `tests/core/`: focused tests for `src/core/*`
  - currently includes character/player, equipment, items, enemies, companions, race/special-effect, town, combat-simulator, and map/realm focused tests
- `tests/integration/`: broader flow and cross-module tests
  - currently includes battle-system API/flow coverage, combat integration smoke tests, and save-system round-trip coverage
- `tests/ui_pygame/`: focused tests for `src/ui_pygame/*`
  - currently includes presenter, sound, shop, popup, town, dungeon, combat-manager/view, and menu/helper coverage
- top-level `tests/` still holds a smaller set of legacy or cross-cutting files such as `test_data_driven_abilities.py`, `test_core.py`, `test_balance_tuning.py`, and framework helpers
- bucket directories now include `__init__.py` markers so duplicate basenames like `test_battle.py` can coexist without pytest import collisions

## Recent Improvements

Recent test-debt cleanup completed:
- replaced stale skipped tests in the character and battle coverage files with real assertions
- added gameplay-statistics persistence coverage
- added save/load round-trip coverage for inventory, quest, storage, and tile state
- upgraded battle logger tests to cover structured export behavior
- replaced placeholder assertions in the pygame smoke tests and weapon-effect helpers
- tightened `ConsumeItem` fallback coverage in `test_data_driven_abilities.py`
- reorganized the suite into import-safe package buckets so duplicate basenames like `test_battle.py` and `test_town.py` no longer collide during pytest collection

## Notes

- Use the project venv for all pytest runs: `./.venv/bin/python -m pytest ...`
- Some tests exercise pygame/PIL asset paths but are written to complete without interactive loops
- The most active regression surfaces are the shared core systems, the Pygame
  helper/presenter layer, and headless combat and balance tooling.

## Quality Gates

CI enforces an 80% source coverage floor for `src`, checks formatting and import order, applies the
focused Ruff baseline configured in `pyproject.toml`, and runs `compileall` for
`src`. The incremental strict mypy baseline is:

```bash
./.venv/bin/python -m mypy --strict --follow-imports=skip \
  src/paths.py \
  tools/build_distribution.py \
  src/core/combat/encounter.py \
  src/core/combat/targeting.py \
  src/core/combat/battle_engine/models.py \
  src/core/identity.py \
  src/core/randomness.py \
  src/core/character/status_lifecycle.py \
  src/core/character/status_tick_contract.py \
  src/core/character/status_tick_damage.py \
  src/core/character/status_tick_expiry.py \
  src/core/character/status_tick_recovery.py \
  src/core/character/status_tick_start.py \
  src/core/character/status_turn.py \
  src/core/contracts \
  src/core/data/ability_schema.py \
  src/core/data/ability_traits.py \
  src/core/progression/models.py \
  src/core/save_system/manager.py \
  src/ui_common/input.py \
  src/ui_pygame/screen_runtime.py \
  src/ui_pygame/gui/shared_flow.py \
  src/ui_pygame/gui/runtime_state.py \
  src/core/combat/contact.py \
  tools/fit_contact_model.py \
  tools/characterize_foundational_contract.py
```

`--follow-imports=skip` keeps unrelated legacy annotation debt from entering
the strict set through imports. Expand Ruff and strict mypy coverage one
package at a time after that package passes; do not disable useful rules
globally to absorb the existing backlog. Frozen artifact builds are
intentionally limited to manual dispatches and releases.

Shared selector/modal regressions run through the real runtime in
`tests/ui_pygame/test_shared_flow_runtime.py`: reward decline/accept and parent
resize, inventory drop cancellation/confirmation and one-time charged use, queued
quit before mutation, Unicode/IME editing across child confirmation, keypad/code
entry, empty shop lists, storage row identity, illustrated notice scaling/fallback,
and runtime annotation resolution. Domain unit tests use scripted child states;
these integration tests reject nested runtime calls. Run the focused coverage with:

```bash
./.venv/bin/python -m pytest tests/ui_pygame/test_shared_flow_runtime.py tests/ui_pygame/test_load_confirmation_runtime.py -q
```

Dedicated-state regressions in `tests/ui_pygame/test_dedicated_screen_runtime.py`
exercise story/history, spatial town, progression drafts, character children,
shortcut editing, dungeon lifecycle, and real combat decisions on the runtime.
Domain unit tests drive yielded scripted children; runtime integration tests cover
actual input, stack, display, quit, and one-time mutation behavior. Run:

```bash
./.venv/bin/python -m pytest tests/ui_pygame/test_dedicated_screen_runtime.py -q
```

Dedicated ability portraits have coverage for every concrete/YAML/progression
ability, distinct pixels and rectangles, tier badges for identical display names,
cache behavior, absence of abbreviated nameplates, matching painted category art,
and reproducible vector sources:

```bash
./.venv/bin/python -m pytest tests/ui_pygame/test_ability_icon_manager.py tests/ui_pygame/test_combat_pacing.py -q
```

Continued playtest regressions cover chest-lock collection/recovery/save state,
legacy quest refresh and turn-in, the town C shortcut, independently scrolling
quest rewards with clipped rendering, and painterly icon-atlas regeneration:

```bash
./.venv/bin/python -m pytest tests/core/test_chest_locks.py tests/ui_pygame/test_quest_manager.py tests/ui_pygame/test_manual_playtest_fixes.py tests/ui_pygame/test_town_menu.py tests/ui_pygame/test_ability_icon_manager.py -q
```

Release 2.2.6 validation: the full 4,042-test run passed 4,040 tests and identified
two stale 197-ability inventory assertions. The corrected 198-ability YAML module
passed all 841 tests on rerun; the characterization/action-interface slice passed
14 tests, including a new fresh-process Character import regression. Source-wide
Ruff, strict mypy (25 modules), taxonomy completeness, contact-fit verification, and
the unchanged runtime asset budget passed. Manual visual acceptance and additional
helper balance evidence remain in `docs/playtest/CURRENT.md`.
