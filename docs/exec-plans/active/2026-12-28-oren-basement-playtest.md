# Oren’s basement and opening playtest follow-up

Status: Merged in PR #174. Hands-on basement and presentation acceptance remains in the playtest queue.

Base revision `443571e6` (PR 172).

- Repair the character portraits, loading and level-up dialogs, Patrol Record,
  and combat banner at small windows and native 4K.
- Rebalance the opening quest reward spike against level-zero exploration.
- Add a tavern basement quest after Rat Trap, with a storage room, concealed
  passage, winding tunnels, and an optional Rat King encounter.
- Verify quest settlement, departure and return, save/reload, encounter
  readiness, and the display layouts. Record outstanding manual checks.

## Decisions and evidence

- The first patrol report previously gave 2,100 XP, which is the complete
  level-10 budget. It now gives 1,000 XP. The second report requires level 10
  and carries the remaining 1,100 XP. Pending turn-ins use the current values.
- Matched Human routes used the five base classes, seeds 42 and 1337, the
  continuous contract itinerary, and review preparation. All ten routes
  found their first chest at level 10 with the original payout and at levels
  7–8 with the revised payout. Minotaur victories moved from eight to seven.
  The three revised losses occurred in ordinary fights before Minotaur.
- Player builds won seven of fifteen level-7 rested matches against the
  full-strength Wererat. The younger basement variant was beatable in all fifteen
  level-7 matches. The Rat King was beatable in fourteen of fifteen level-5
  matches and all fifteen at level 7. This is rested evidence across the
  five base classes and seeds 2, 42, and 1337. It does not establish fatigue
  tolerance across the full tunnel route.
- Inspected 800×600, 1366×768, and 3840×2160 headless captures of the repaired
  screens. The production Pygame flow replayed the kitchen briefing,
  basement entry, the breach in both directions, and the stairs back to the
  tavern. The integration tests exercised trophy capture, save/reload,
  persistent defeat, and one-time settlement.
- The new cellar wall, Rat King, and quest trophy artwork use the project's
  existing rendering pipelines. The provenance record describes their
  generation and runtime paths.

## Checks

The full suite passed 5,005 tests with 85.86% source coverage. The focused
regressions passed 163 tests, and the extended matrix passed all 42 cases.
Formatting, lint, strict typing, source compilation, asset budget, taxonomy,
contact fit, documentation context and dependency checks passed.

Run with the project virtual environment. The Pygame and gameplay replays use
`SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy` and isolated user data.

```sh
./.venv/bin/python -m pytest tests/core/test_{enemy_module_exports,quest_access,remaining_module_exports}.py tests/ui_pygame/test_item_render_manager.py tests/integration/test_{early_patrol_reports,tavern_basement}.py -q --tb=short
./.venv/bin/python -m pytest tests/ -q --cov=src --cov-report=term:skip-covered --cov-fail-under=80 -o faulthandler_timeout=45 --tb=short
./.venv/bin/python -m tools.gameplay_verification --profile extended --output-dir /tmp/ft174-extended-final
./.venv/bin/python tools/export_game_spreadsheets.py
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

The strict mypy target list is in Game CI. The session's supplemental
replays can be rerun from the repo with `PYTHONPATH=.`, dummy SDL, and the
virtual environment Python. Opening progression used
`/tmp/ft174-opening-compare.py` and `/tmp/ft174-opening-tune.py`. Rested
encounters used `/tmp/ft174-balance.py` and `/tmp/ft174-variant.py`.
The visual and Pygame route scripts are `/tmp/ft174-render.py`,
`/tmp/ft174-basement-visual.py`, and `/tmp/ft174-runtime.py`.

See the [manual playtest queue](../../playtest/CURRENT.md#thirsty-dog-basement-acceptance)
for physical screen, tuning, and replay acceptance.

The frozen Linux build passed startup from outside the checkout. The bundle
contains the basement map and all three new art assets. The matching
`libpython3.12` package was extracted under `/tmp/ft174-package/python` for
the build on this host.

```sh
LD_LIBRARY_PATH=/tmp/ft174-package/python/usr/lib/x86_64-linux-gnu PYINSTALLER_CONFIG_DIR=/tmp/ft174-package/config ./.venv/bin/python -m PyInstaller --noconfirm --clean --distpath /tmp/ft174-package/dist --workpath /tmp/ft174-package/build packaging/forsaken_tenet.spec
cd /tmp/ft174-package
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy FORSAKEN_TENET_DATA_DIR=/tmp/ft174-package/user-data ./dist/forsaken-tenet/forsaken-tenet --smoke-test
```
