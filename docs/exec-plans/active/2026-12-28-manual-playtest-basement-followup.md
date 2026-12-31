# Manual playtest follow-up after the Thirsty Dog basement

Status: Review-ready

## Scope

- Match the Character Created and Load Game previews, add the starting
  equipment panel, and draw opening story text over the artwork.
- Preserve the combat HUD behind level-up, scale the dungeon loading bar,
  cache critical-HP tint edges, and ground the Rat King in exploration.
- Give the kitchen hand the Uneasy Patron portrait. Suppress live map-boss
  sprites when combatants are drawn separately.
- Randomize the two level-zero patrol records and lower their XP payout.
  Keep existing saves and reward claims intact. Add readable patrol props.

The baseline is `ce35260f`. The [quest design](../../QUEST_STORY_INTEGRATION_DESIGN.md),
[Pygame contract](../../../src/ui_pygame/gui/GUI_README.md), and
[asset provenance](../../ASSET_PROVENANCE.md) record the changes.

## Progression and saves

New characters start with `randomize_opening_patrol` enabled. The layout
uses the existing persisted dungeon seed with a separate random stream.
Each record uses a curated starter branch reachable before Minotaur. A
missing flag in an existing save selects the original map positions and
keeps its tile and quest progress. A Lantern Kept Lit pays 750 XP. The
remaining 250 XP moves to The Broken Patrol Line, still gated at level 10.

The five Human base classes reached the first chest at level 7 across seeds
42 and 1337. Eight of ten cleared Minotaur, compared with seven at 1,000 XP
on the old layout. Four cleared Barghest directly. The other four Minotaur
clears reached the follow-up below level 10 and the scripted itinerary
stopped there. The Mage losses came in ordinary encounters before Minotaur.
See the [campaign evidence](../../history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#opening-floor-progression-and-combat-balance).

## Verification

- Headless Pygame captures at 800×600, 1366×768, and 3840×2160 include
  both portrait screens, the story and loading screens, the patrol props,
  Rat King exploration and combat near the lair, and the level-up overlay.
- A warm 120-frame 4K dummy SDL benchmark reduced critical overlay time
  from 5.48 ms to 1.00 ms in exploration and from 4.82 ms to 2.32 ms in
  combat. These timings measure the overlay alone. Hardware input latency
  remains a manual check.
- A production Pygame replay displayed the kitchen hand with the Uneasy
  Patron portrait, entered the basement, crossed the breach in both
  directions, and returned to the tavern using the cellar stairs.
- Seeded and old-save regression tests exercise reachability, record binding
  and restoration, out-of-order reading, and one-time quest settlement.
- Follow the [manual playtest queue](../../playtest/CURRENT.md#thirsty-dog-basement-acceptance)
  for physical display checks and a complete early exploration run.

The test suite uses the repository virtual environment and disposable SDL,
save and development-state settings.

```sh
XDG_STATE_HOME=/tmp/ft177-final-state SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy FORSAKEN_TENET_DATA_DIR=/tmp/ft177-final-data COVERAGE_FILE=/tmp/ft177-final-coverage ./.venv/bin/python -m pytest tests/ -q --cov=src --cov-report=term:skip-covered --cov-fail-under=80 -o faulthandler_timeout=45 --tb=short
./.venv/bin/python -m ruff check src
./.venv/bin/python tools/check_dependencies.py
./.venv/bin/python tools/check_agent_context.py
./.venv/bin/python tools/check_asset_budget.py
```

Full-size headless captures and contact sheets are under `/tmp/ft177-captures`.
The supplemental render, kitchen and progression scripts are
`/tmp/ft177-render.py`, `/tmp/ft177-kitchen.py`,
`/tmp/ft177-opening.py`, and `/tmp/ft177-tune-b.py`.

### Second manual pass

The follow-up centers grounded props using their projected floor tiles, adds
core attributes to Character Created, centers Character workspace labels, and
gives simple choices one measured, scrollable layout. Progression distinguishes
learned and available nodes by shape as well as color. Public counters open
on arrival and derive stock from the [story checkpoint table](../../EQUIPMENT_ITEMS_ECONOMY_DESIGN_GATES.md#shop-stock-reveal-pacing).
Mara's introduction is offered after the outer paths are reached.
The [manual acceptance checks](../../playtest/CURRENT.md#shop-and-display-follow-up-acceptance)
cover both small and 4K displays and a real storefront visit at each checkpoint.

Headless captures at 800×600, 1366×768 and 3840×2160 show both patrol
props, the Character Created and Character workspace screens, the progression
tree, and the Patrol Ledgers choice. The production Barracks replay chose
all three entries and recorded the ledger review. The focused tests cover overflow navigation,
real buy rows, story-based potion stock, and exploration-based quest offers.
A seeded opening replay across all Human base classes reached the first chest
at level 7 in all ten runs. Seven cleared Minotaur. One Healer and two Mage
runs stopped in ordinary encounters. Physical display and full campaign economy
checks remain in the manual queue.

### Built-in imagegen prompt set

- Supply crate. Create an isolated transparent-background sprite for a
  first-person dark-fantasy dungeon crawler, an ordinary small half-empty
  open rectangular medieval pine supply crate. Show three visible planes:
  broad front with readable wood grain and dark iron nail heads, right end,
  and clearly visible open top with sackcloth, lamp oil flask and a coil of
  rope. A small parchment tally is tacked on the front. No text need be
  legible. Mid-low standing eye level from slightly above, not isometric
  top-down. Flat contact with ground along base; centered and tightly framed
  with comfortable margins, long side facing camera at slight angle.
  Detailed realistic hand-painted aged materials, warm tan timber with pale
  readable highlights and subdued shadows, readable at 100 pixels on a dark
  stone floor. Single presentable object with clean alpha, no floor, no
  environmental background or cast shadow, no border, no lettering or
  watermark. Stylized-concept, game prop.
- Lantern slate. Create an isolated transparent-background sprite for a
  first-person dark-fantasy dungeon crawler: a small broad gray slate writing
  tablet propped up at about 65 degrees against a single dark stone wedge,
  with visibly pale chalk strokes (unreadable) and one small plain empty
  medieval oil lantern of warm aged brass next to it. Two objects read as one
  compact low still life with unmistakable silhouettes, tablet dominant.
  Slightly downward standing-eye view with beveled thickness and visible top
  and right edge, no floor tile or cast shadow, grounded on shared baseline.
  Subdued hand-painted photoreal dark fantasy, clearly readable pale gray /
  warm highlights against a dark stone dungeon when small. Frame entire prop
  in center, no background, clean alpha, no readable lettering, border or
  watermark. Stylized-concept game prop.
