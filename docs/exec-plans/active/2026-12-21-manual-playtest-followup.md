# Manual playtest follow-up

Status: Active

## Scope

Address character, loot and outcome layouts at large sizes; audit related
screens; remove redundant town exit; expose quest givers; review ability icon
semantics; investigate Mara's lock. Preserve prior uncommitted high-resolution
work, quest progress and save compatibility. Starting revision c8d1a2f,
branch fix/high-resolution-ui-layout. Contracts: GUI_README, presentation
and quest integration gates, asset provenance and playtest queue.

## Milestones

- [x] Trace reported screens, icon recipes, quest and inventory behavior.
- [x] Implement and verify bounded fixes and inspect a headless 4K chest render.
- [x] Update contracts and outstanding manual checks; hand off for review.

## Decisions

Mara's Loose Ends requires recovering an initial Chest Lock before its offer.
Preserved that existing save and quest contract; changed the discovery message
so it does not imply the player has already accepted Mara's request. A change
to quest eligibility remains a separate design decision.

## Evidence

- Focused 313-test run passed across game, loot, town, journal, icons, large
  display, character and quest access. Follow-up icon and layout checks were
  rerun after the final atlas recipe change.
- Inspected `/tmp/forsaken-chest-4k.png`, a direct headless 3840×2160 render
  with placeholder item art. Fullscreen hardware, all icon semantics and
  combat/input responsiveness still require the manual checks in the queue.
- Combined confirmation, shop, tavern, HUD and prior playtest regressions: 94
  passed. Three locked-chest unlock routes also passed with neutral discovery
  wording. Two HUD fallback tests now explicitly disable cached status artwork,
  making their intended fallback behavior independent of test order.
- Source Ruff, source-wide isort, strict mypy baseline, dependency inventory,
  agent-context checks, ability taxonomy, asset budget and contact-model gate
  passed. Black checks passed for changed Python files; source-wide Black and
  the full coverage suite were not rerun for this follow-up.

Commands (all test commands used `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy`):

```sh
./.venv/bin/python -m pytest tests/ui_pygame/test_game.py tests/ui_pygame/test_loot_popup.py tests/ui_pygame/test_town_menu.py tests/ui_pygame/test_popup_menus.py tests/ui_pygame/test_ability_icon_manager.py tests/ui_pygame/test_large_display_playtest.py tests/ui_pygame/test_modern_character_screen.py tests/core/test_quest_access.py -q --no-cov -x
./.venv/bin/python -m pytest tests/ui_pygame/test_ability_icon_manager.py tests/ui_pygame/test_large_display_playtest.py tests/ui_pygame/test_town_menu.py tests/ui_pygame/test_loot_popup.py tests/ui_pygame/test_popup_menus.py -q --no-cov -x
./.venv/bin/python -m pytest tests/ui_pygame/test_confirmation_popup.py tests/ui_pygame/test_shop_screen.py tests/ui_pygame/test_tavern_patrons.py tests/ui_pygame/test_dungeon_hud.py tests/ui_pygame/test_manual_playtest_fixes.py -q --no-cov -x
./.venv/bin/python -m pytest tests/ui_pygame/test_dungeon_manager.py -q --no-cov -k locked_chest_recovers_one_lock
./.venv/bin/python -m ruff check src
./.venv/bin/python -m isort --check-only src tests tools game_pygame.py
./.venv/bin/python tools/check_dependencies.py
./.venv/bin/python tools/check_agent_context.py
./.venv/bin/python tools/check_asset_budget.py
./.venv/bin/python tools/validate_ability_taxonomy.py --require-complete
./.venv/bin/python tools/fit_contact_model.py --check
```

The strict mypy command is the `Run strict typing baseline` command in
`.github/workflows/main.yml`. Black was run with `--check` separately on each
changed Python file to avoid a hanging multiprocessing invocation locally.

## December 23 audit integration

Applied the playtest stash on `a5a527e`, after the technical-debt audit.
Preserved the application `ScreenRuntime` composition and its `GameMenuState`
handoff while restoring the settings submenu and removing the redundant town
exit. Preserved the audit's bounded asset caches and their eviction test along
with the portrait-semantic test. The two older transfer stashes were compared
against the merged responsive-layout commits `b81f2c5` and `dbb6674`; their
non-import Python syntax trees match those merged implementations. Remaining
differences are formatting and redundant test imports.

- `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy FORSAKEN_TENET_DATA_DIR=/tmp/forsaken-stash-integration ./.venv/bin/python -m pytest tests/ui_pygame/test_game.py tests/ui_pygame/test_application_runtime.py tests/ui_pygame/test_ability_icon_manager.py tests/ui_pygame/test_large_display_playtest.py tests/ui_pygame/test_loot_popup.py tests/ui_pygame/test_town_menu.py tests/ui_pygame/test_popup_menus.py tests/ui_pygame/test_modern_character_screen.py tests/core/test_quest_access.py -q --no-cov -x`: 320 passed.
- `./.venv/bin/python -m tools.runtime_session --scenario application --output-dir /tmp/forsaken-stash-application-20261223` and the equivalent `application-load` scenario under `/tmp/forsaken-stash-application-load-20261223` passed with seed 42. Inspected the resized settings and loaded town PNGs. This is headless evidence; real-monitor acceptance remains open.
- Source Ruff, source-wide isort, dependency, agent-context and asset-budget checks passed.
- `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy FORSAKEN_TENET_DATA_DIR=/tmp/forsaken-stash-integration ./.venv/bin/python -m pytest tests/ui_pygame/test_confirmation_popup.py tests/ui_pygame/test_shop_screen.py tests/ui_pygame/test_tavern_patrons.py tests/ui_pygame/test_dungeon_hud.py tests/ui_pygame/test_manual_playtest_fixes.py tests/ui_pygame/test_dungeon_renderer_smoke.py tests/ui_pygame/test_dungeon_manager.py tests/ui_pygame/test_item_render_manager.py -q --no-cov -x`: 335 passed.

## December 24 master integration

Fast-forwarded the feature branch to `61bf9505`, preserving the local work in
an additional stash. Kept both the upstream campaign playtest checks and the
large-display checks, then rebuilt the 729-entry ability atlas from the merged
catalog and the playtest icon recipe. No gameplay or campaign balance rules
were changed to resolve the conflicts.

All tests below used dummy SDL drivers and separate `/tmp` user-data paths:

```sh
./.venv/bin/python -m pytest tests/ui_pygame/test_game.py tests/ui_pygame/test_application_runtime.py tests/ui_pygame/test_ability_icon_manager.py tests/ui_pygame/test_large_display_playtest.py tests/ui_pygame/test_loot_popup.py tests/ui_pygame/test_town_menu.py tests/ui_pygame/test_popup_menus.py tests/ui_pygame/test_modern_character_screen.py tests/core/test_quest_access.py -q --no-cov -x
./.venv/bin/python -m pytest tests/ui_pygame/test_confirmation_popup.py tests/ui_pygame/test_shop_screen.py tests/ui_pygame/test_tavern_patrons.py tests/ui_pygame/test_dungeon_hud.py tests/ui_pygame/test_manual_playtest_fixes.py tests/ui_pygame/test_dungeon_renderer_smoke.py tests/ui_pygame/test_dungeon_manager.py tests/ui_pygame/test_item_render_manager.py -q --no-cov -x
./.venv/bin/python -m pytest tests/integration/test_middle_floor_instances.py tests/integration/test_watchpost.py tests/integration/test_floor_three_progression.py tests/integration/test_save_system_manager.py tests/ui_pygame/test_quest_manager.py -q --no-cov -x
```

Results were 333, 338 and 109 passed respectively. Source Ruff, source-wide
isort, the CI strict mypy baseline, dependency and agent-context checks, the
asset-budget gate and Black checks on changed Python files passed. Full CI and
the real-monitor acceptance checks have not been run.

Runtime replays `application` and `application-load` passed with seed 42; see
`/tmp/forsaken-master-sync-app-20261224` and
`/tmp/forsaken-master-sync-load-20261224`. The resized settings and loaded town
captures were inspected. Dummy SDL does not establish fullscreen hardware
performance or display-mode-switch latency.
