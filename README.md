# The Forsaken Tenet

The Forsaken Tenet is a Python 3.12+ visual dungeon-crawl RPG built with
Pygame. Some legacy module names and archived documents still refer to the
earlier Dungeon Crawl working title.

## Current Status

Current package version: **2.2.6**. See [CHANGELOG.md](CHANGELOG.md) for release
history. Current saves use schema version 3. Earlier saves must start a new game.

The current source of truth is
[docs/DEVELOPMENT_ROADMAP.md](docs/DEVELOPMENT_ROADMAP.md). As of the latest
roadmap pass:

- Core gameplay lives under `src/core/`.
- The supported visual frontend lives under `src/ui_pygame/`. Shared selectors
  and dedicated story, town, character, dungeon, and combat states now use
  `ScreenRuntime`; [the GUI contract](src/ui_pygame/gui/GUI_README.md) records
  input, lifecycle, and remaining application callback boundaries.
- Terminal development remains available through tests, simulators, reports,
  and diagnostic tools, plus an isolated [terminal playtest frontend](docs/TERMINAL_PLAYTEST.md).
- The [campaign checkpoint harness](docs/CAMPAIGN_CHECKPOINT_HARNESS.md) connects
  representative quest, promotion, and boss recovery sequences through real
  managers and disk saves, retaining artifacts for regression reproduction.
- Manual-playtest fixes include guarded conjures and Plural Conjuration, synchronized
  combat impacts, town/dungeon Esc menus with direct C access, scrollable quest
  details, recovered Chest Locks, and cohesive painted ability icons. Remaining
  visual and balance acceptance is tracked in [the playtest queue](docs/playtest/CURRENT.md).
- All catalog abilities use typed YAML-backed identities under
  `src/core/data/abilities/`; the completeness validator reports no legacy
  abilities.
- All 49 authored class ability trees and the critical class-kit closure pass
  are complete.
- The foundational gameplay refactor and campaign-wide narrative foundation are
  complete. The opening story, access-based quest offers, and town/interface
  follow-ups are implemented. Manual campaign playtesting and the remaining
  narrative slices follow the roadmap and production packet.
- Completed class-kit scope and deferred deep-kit gates are tracked in
  [docs/CLASS_KIT_DESIGN_GATES.md](docs/CLASS_KIT_DESIGN_GATES.md).
- Combat architecture and balance decisions are specified in
  [docs/COMBAT_BALANCE_DESIGN_GATES.md](docs/COMBAT_BALANCE_DESIGN_GATES.md)
  before gameplay or balance rules change.
- Presentation, dungeon/world/encounter, and equipment/economy work now have
  dedicated design-gate docs linked from the roadmap and docs index.
- Retired phase plans are removed from the active documentation set and remain
  recoverable through Git history.

## Requirements

- Python 3.12+
- Project virtual environment at `./.venv/`
- Runtime packages include `numpy`, `PyYAML`, `pygame`, and `Pillow`

Always prefer the project virtual environment for Python commands:

```bash
./.venv/bin/python -m pytest tests/core -q
./.venv/bin/python tools/dev_tools.py --help
```

## Running The Game

```bash
# Standard Pygame launch
./launch.sh

# Direct Pygame entry point
./.venv/bin/python game_pygame.py

# Character Menu preview
./launch_character_menu.sh
./.venv/bin/python game_pygame.py --character-menu

# Optional Explore Town preview
./.venv/bin/python game_pygame.py --town-navigation --preview-name "Town Preview"

# Debug launch
./launch_debug.sh

# Add on-screen dungeon controls for Moonlight or touch playtesting
./.venv/bin/python game_pygame.py --remote-playtest-controls
```

Installed and frozen builds store saves and other mutable state in the
platform user-data directory. Set `FORSAKEN_TENET_DATA_DIR` to override that
location for development or testing.

## Distribution

Build the supported PyInstaller onedir application and run its headless
resource smoke test:

```bash
./.venv/bin/python tools/build_distribution.py --clean
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy \
  FORSAKEN_TENET_DATA_DIR=/tmp/forsaken-tenet-smoke \
  ./dist/forsaken-tenet/forsaken-tenet --smoke-test
```

Source runs and the desktop build share display-sized PNGs for item artwork,
enemy combat sprites and player dialogue cutouts. The packaging exporter keeps
the same aspect-fit bounds as a defensive fallback. Source-quality originals
are recoverable from the immutable revision and hashes in the
[asset provenance inventory](docs/ASSET_PROVENANCE.md#runtime-png-export).
Optional dungeon atlas inputs live in the ignored `unused_assets/` workspace
outside the shipped resources. Runtime bounds and first-use measurements are
recorded in the [mobile roadmap](docs/MOBILE_PLATFORM_ROADMAP.md#runtime-art-in-the-desktop-build).

Manual dispatches and published GitHub releases build and upload the Linux
artifact. Pull requests that touch packaging or game resources also build and
smoke-test it. Ordinary pushes run source validation.

## Terminal Development

The checkout-only curses frontend is a development and remote playtesting
interface, not a second supported campaign release. Run it from a Linux terminal,
SSH session or tmux pane:

```bash
./.venv/bin/python game_terminal.py --seed 1337
./.venv/bin/python game_terminal.py --load /path/to/current.save
```

It can create a character, explore ordinary terrain, doors, chests, stairs,
ladders, traps and gathering nodes on the six dungeon floors, interact with
relics and other supported special tiles, traverse five optional expeditions
and fight their local guards. It uses the real combat engine, including
specialized class selectors, companion and summon support, and gated
promotion/class choices, character inventory/equipment and companion
management, and town shops, locker, recovery and gated class services. It can
inspect a copied current save (including a basement route). No campaign saves are written; the working copy and
temporary data are discarded at exit. See the
[terminal playtest contract](docs/TERMINAL_PLAYTEST.md) for controls, supported
mechanics and remaining gaps.

Headless development commands remain available:

```bash
./.venv/bin/python -m pytest tests/core -q
./.venv/bin/python -m pytest tests/integration -q
./.venv/bin/python tools/dev_tools.py effects
./.venv/bin/python tools/dev_tools.py events
```

## Testing

Run focused tests for the area you changed:

```bash
./.venv/bin/python -m pytest tests/core -q
./.venv/bin/python -m pytest tests/ui_pygame -q
./.venv/bin/python -m pytest tests/integration -q
```

Run the full suite when broader validation is needed:

```bash
./.venv/bin/python -m pytest tests/ -q
```

See [tests/README.md](tests/README.md) for current coverage notes and test
layout.

## Repository Layout

```text
src/
  core/          Shared game logic, combat, data, classes, items, saves
    data/maps/   Packaged dungeon maps and tileset images
  ui_pygame/     Pygame UI, assets, renderer, menus, combat view
  ui_terminal/   Isolated curses playtest frontend

docs/            Roadmap, durable design references, implementation notes, archive
tools/           Development, asset, audio, and balance utilities
tests/           Regression suite

game_pygame.py   Pygame entry point
```

## Documentation

Start with [docs/README.md](docs/README.md). Development agents should start
with [AGENTS.md](AGENTS.md) for task-specific context and the verification workflow.
The most useful current docs are:

- [docs/DEVELOPMENT_ROADMAP.md](docs/DEVELOPMENT_ROADMAP.md)
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- [docs/FOUNDATIONAL_REFACTOR_PLAN.md](docs/FOUNDATIONAL_REFACTOR_PLAN.md)
- [docs/CLASS_KIT_DESIGN_GATES.md](docs/CLASS_KIT_DESIGN_GATES.md)
- [docs/COMBAT_BALANCE_DESIGN_GATES.md](docs/COMBAT_BALANCE_DESIGN_GATES.md)
- [docs/CLASS_RING_SYSTEM.md](docs/CLASS_RING_SYSTEM.md)
- [docs/PRESENTATION_ASSET_DESIGN_GATES.md](docs/PRESENTATION_ASSET_DESIGN_GATES.md)
- [docs/DUNGEON_WORLD_ENCOUNTER_DESIGN_GATES.md](docs/DUNGEON_WORLD_ENCOUNTER_DESIGN_GATES.md)
- [docs/EQUIPMENT_ITEMS_ECONOMY_DESIGN_GATES.md](docs/EQUIPMENT_ITEMS_ECONOMY_DESIGN_GATES.md)
- [docs/NARRATIVE_FOUNDATION.md](docs/NARRATIVE_FOUNDATION.md)
- [docs/MAIN_STORY_OUTLINE.md](docs/MAIN_STORY_OUTLINE.md)
- [docs/PROLOGUE_TRIANGULUS_PRODUCTION_PACKET.md](docs/PROLOGUE_TRIANGULUS_PRODUCTION_PACKET.md)
- [docs/STORY_AND_ENDGAME_DESIGN.md](docs/STORY_AND_ENDGAME_DESIGN.md)
- [Current playtest queue](docs/playtest/CURRENT.md)
- [docs/ENEMY_VISUAL_SYSTEM.md](docs/ENEMY_VISUAL_SYSTEM.md)
- [docs/DUNGEON_TILE_ART.md](docs/DUNGEON_TILE_ART.md)
- [docs/ASSET_PROVENANCE.md](docs/ASSET_PROVENANCE.md)

## Development Tools

```bash
./.venv/bin/python tools/dev_tools.py effects
./.venv/bin/python tools/dev_tools.py queue
./.venv/bin/python tools/dev_tools.py events
./.venv/bin/python tools/dev_tools.py abilities --directory src/core/data/abilities
./.venv/bin/python tools/run_balance_suite.py --help
./.venv/bin/python -m tools.profile_dungeon_rendering --help
```

See [tools/README.md](tools/README.md) for more.
