# Manual playtest display and return flow

Status: Ready for review

Base revision: `443571e6` (PR 172). Branch: `fix/manual-playtest-display-flow`.

- [x] Trace the display mode, scaled screens, and Timmy’s return through the application runtime.
- [x] Implement the display shortcut, title styling, creation layouts, story backing, Bestiary header, and town-return backdrop.
- [x] Document the ability icon review and add monitor acceptance checks.
- [x] Run focused regressions, inspect the affected screens at multiple sizes, and record the review handoff.

Ownership and manual checks are in the [GUI contract](../../../src/ui_pygame/gui/GUI_README.md),
[presentation gates](../../PRESENTATION_ASSET_DESIGN_GATES.md#ability-icon-semantic-review),
and [playtest queue](../../playtest/CURRENT.md#title-creation-and-story-follow-up).

## Findings and verification

- Creation text used fixed offsets with display-scaled fonts. The revised
  layout wraps by pixel width and places text with measured font heights.
  The portrait and controls size from the current viewport.
- The Bestiary summary used a fixed offset from the top of the popup. Its
  layout now reserves a row below the title and above both content panels.
- The town-return confirmation obtained a background from the dungeon provider
  after the player had moved. It now captures the currently visible frame.
  Timmy’s recovery uses the story artwork for that capture. Exploration
  skips rendering as the town loading screen finishes.
- Inspected SDL dummy-driver renders at 800×600, 1366×768, and 3840×2160.
  Tested fullscreen startup and an F11 round trip with the dummy driver.
  A scripted Pygame run exercised Timmy’s cave tile, discovery, return notice,
  loading, reunion, and quest settlement in order.
- The runtime scenario harness explicitly starts windowed to keep scripted
  viewport dimensions independent of the host desktop.

The focused run passed 234 tests. The full suite passed 5,007 tests with
85.91% coverage against the 80% threshold. Extended gameplay verification
passed all 42 cases. The formatting, lint, context, dependency, asset budget,
taxonomy, contact fit, syntax, and strict typing checks passed.

Root-level checks use `./.venv/bin/python`. Pygame tests and replays ran with
`SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy` and isolated user data.

```sh
./.venv/bin/python -m pytest tests/ui_pygame/test_{character_naming,class_selection,race_selection,main_menu,game,manual_playtest_fixes,large_display_playtest,pygame_presenter,popup_menus,dungeon_manager}.py -q --tb=short
./.venv/bin/python -m pytest tests/ -q --cov=src --cov-report=term:skip-covered --cov-fail-under=80 -o faulthandler_timeout=45 --tb=short
./.venv/bin/python -m tools.gameplay_verification --profile extended --output-dir /tmp/ft172-gameplay-final
./.venv/bin/python -m black --check src tests tools game_pygame.py
./.venv/bin/python -m isort --check-only src tests tools game_pygame.py
./.venv/bin/python -m ruff check src
./.venv/bin/python tools/check_agent_context.py
./.venv/bin/python tools/check_dependencies.py
./.venv/bin/python tools/check_asset_budget.py
./.venv/bin/python tools/validate_ability_taxonomy.py --require-complete
./.venv/bin/python tools/fit_contact_model.py --check
./.venv/bin/python -m compileall -q src
```

Also ran the strict mypy target list from Game CI. The desktop compositor,
monitor mode changes, and readability at physical viewing distance still need
manual acceptance on the reported hardware.
