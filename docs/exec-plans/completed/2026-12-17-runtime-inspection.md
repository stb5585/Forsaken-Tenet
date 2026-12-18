# Execution plan: agent-accessible runtime inspection

Status: Completed; [PR #97](https://github.com/stb5585/Forsaken-Tenet/pull/97) merged into master at `77d0455`.

## Goal and scope

Based on master `9367c8d`, following merged [PR #96](https://github.com/stb5585/Forsaken-Tenet/pull/96).
Enable an agent without a desktop to reproduce and inspect real game screens,
submit bounded input, assert observed state, and retain visual and diagnostic
evidence. Preserve all game rules, dependencies, content and save contracts.

## Milestones

- [x] Inspect ScreenRuntime, existing profiling and campaign tooling.
- [x] Implement supervisor, isolated worker, versioned script and state contract.
- [x] Exercise title, naming, town, character, story, dungeon and combat boundaries.
- [x] Add invalid-input, isolation, timeout and failure-evidence regression tests.
- [x] Wire CI smoke scenarios, upload artifacts, and route from agent context.
- [x] Confirm remote Game CI and human acceptance; archive plan.

## Decisions and handoff

The actual production render, input queue and screen stack are reused; the only
fixture additions are initialization in the tools layer. The bounded process
is deliberately not a network service, full-campaign bot, or arbitrary live-game
mutation API. The story fixture is synthetic and the combat fixture uses a
normal low-level Giant Rat on an authored cave tile. No runtime source files
are changed. See [runtime inspection contract](../../RUNTIME_INSPECTION_HARNESS.md),
[tool guide](../../../tools/README.md), and [GUI contract](../../../src/ui_pygame/gui/GUI_README.md).

## Verification

- Default seed 42: all seven built-in scenarios executed against real Pygame
  assets, events and runtime states; title/town selections, text entry, tab
  change, dialogue history and resize, dungeon turn/map, and combat health
  change were observed.
- Inspected combat and resized dialogue-history PNGs manually in the headless
  output. This establishes useful visual evidence, not hardware acceptance.
- Existing full suite: `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ./.venv/bin/python -m pytest tests/ -q --cov=src --cov-report=term:skip-covered --cov-fail-under=80 -o faulthandler_timeout=45`:
  4,063 passed, 84.80% source coverage (before adding the new harness tests).
- Final focused run: `./.venv/bin/python -m pytest tests/tools/test_runtime_session.py tests/tools/test_agent_context.py tests/tools/test_dependencies.py -q`:
  39 passed (20 new harness tests), including actual SDL events, path protection,
  timeout and failure evidence.
- All seven final built-in replays passed, producing 16 PNG/state capture pairs.
- Repository-wide Black, isort, Ruff, strict mypy baseline (25 source files),
  context/dependency checks, asset budget, taxonomy, deterministic contact fit,
  syntax compilation and diff whitespace checks passed locally. Final
  [Game CI run](https://github.com/stb5585/Forsaken-Tenet/actions/runs/50210771417) completed successfully before merge.

Broader scenario coverage (e.g. end-to-end campaign flows and hardware) remains
outside this initial tooling slice.
