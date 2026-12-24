# Large-display playtest layout fixes

Status: Review-ready

## Scope

Correct large-display choice and common popup spacing, shop columns and
pixel-width wrapping, and tavern room background after display changes. Add a settings submenu,
repair dungeon HUD scaling, and investigate fullscreen rendering cost. Preserve
input, transactions and gameplay. Starting revision c8d1a2f on
`fix/high-resolution-ui-layout`; owner contracts are GUI_README, presentation
gates and the playtest queue.

## Milestones

- [x] Trace reported layouts and shared resizing.
- [x] Implement bounded fixes and regression tests at normal and 4K sizes.
- [x] Run focused checks and runtime inspection; record manual acceptance.

## Verification and handoff

- `./.venv/bin/python -m pytest tests/ui_pygame/test_large_display_playtest.py tests/ui_pygame/test_confirmation_popup.py tests/ui_pygame/test_popup_menus.py tests/ui_pygame/test_shop_screen.py tests/ui_pygame/test_shops.py tests/ui_pygame/test_tavern_patrons.py tests/ui_pygame/test_location_menu.py -q --no-cov`: 168 passed.
- Source-wide Ruff, the CI strict mypy baseline, dependency and agent-context
  checks, and isort on changed Python files passed.
- Runtime replay: `/tmp/forsaken-layout-replay.json`, seed 42, title scenario
  resized to 1920×1080; report and inspected PNG in
  `/tmp/forsaken-layout-title-20261220/`. The harness fixture selects Settings
  but does not open it. Separate direct 4K renders of the settings selector,
  shop and tavern are in `/tmp/forsaken-{settings,shop,tavern}-4k.png` and were
  inspected. These do not replace the real fullscreen checks in the playtest queue.
- Specialized popup layouts beyond the identified shared families remain to be
  checked; this change does not claim all modal screens are responsive.


## Dungeon and fullscreen follow-up

- Window Size and Dialogue Speed now use separate settings choices. Dungeon
  character rows, resource bars, compass and map spacing track font scale;
  the minimap contracts to remain below the compass.
- Warm floor-one viewport-only scenery samples, dummy SDL, 20 frames, three
  warmups: 1024×768 median 11.61 ms/p95 14.22 ms; 3840×2160 before vignette
  RLE median 54.42 ms/p95 74.33 ms; after RLE median 42.72 ms/p95 59.40 ms.
  Baseline samples ran concurrently, so these are indicative rather than a
  controlled hardware comparison. A separate single-process 4K comparison
  alternated normal/RLE/RLE/normal/normal/RLE over 30 frames per sample:
  normal medians 36.02/38.08/37.64 ms, RLE 31.49/32.72/32.92 ms.
  Both exclude HUD, combat, display flip, input and mode-switch latency. RLE
  alpha blending can differ by one RGB channel value due to SDL rounding;
  targeted pixel checks cover representative vignette areas.
- Replay `/tmp/forsaken-dungeon-replay.json`, seed 42, resized to 1920×1080,
  passed in `/tmp/forsaken-dungeon-replay-final-20261220/`; inspected that PNG and
  direct 4K render `/tmp/forsaken-dungeon-hud-4k.png`. Manual fullscreen,
  combat, status-density and transition-latency checks remain outstanding.

- Focused regressions: `./.venv/bin/python -m pytest tests/ui_pygame/test_large_display_playtest.py tests/ui_pygame/test_dungeon_hud.py -q --no-cov` (31 passed); `./.venv/bin/python -m pytest tests/ui_pygame/test_large_display_playtest.py tests/ui_pygame/test_game.py tests/ui_pygame/test_manual_playtest_fixes.py -q --no-cov` (64 passed); the dungeon renderer smoke, HUD, settings and display suite passed 225 tests before the final minimap spacing adjustment, subsequently covered by the focused rerun.
