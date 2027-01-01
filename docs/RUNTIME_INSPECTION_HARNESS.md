# Agent-accessible game runtime inspection

The runtime session tool provides a **bounded, headless, replayable UI session**
for an agent or developer who cannot operate the desktop game directly. It
complements the [campaign checkpoint harness](CAMPAIGN_CHECKPOINT_HARNESS.md)
(domain/save recovery), [GUI runtime contract](../src/ui_pygame/gui/GUI_README.md)
and existing profiling tools. It is not a new game mode or an alternative engine.

## Run and inspect

From the repository root, after the pinned environment installation:

```bash
./.venv/bin/python -m tools.runtime_session --list-scenarios
./.venv/bin/python -m tools.runtime_session --scenario story \
  --output-dir tmp/runtime-sessions/story-01
./.venv/bin/python -m tools.runtime_session --scenario dungeon \
  --seed 42 --output-dir tmp/runtime-sessions/dungeon-01
```

Each output directory **must be new**. Use a fresh name for a reproduction; the
tool refuses to overwrite previous evidence. The output contains:

- `script.json`: the exact validated version-1 replay.
- `report.json`: checkout revision (when Git is available), dirty-worktree
  flag, scenario, seed, status, timeout, final frame/state and failure message
  when available.
- `trace.jsonl`: an incremental initialization record and each operation's
  start and completion, including the actual state snapshot at completion.
- Each named capture: a PNG of the actual rendered SDL surface and a matching
  JSON state snapshot. A failed operation attempts a `failure-diagnostic`
  capture when the screen still exists.
- `worker.log`: stdout/stderr and tracebacks; `user-data/`: discarded or
  retained **isolated** save, config, temporary and debug data.

Read the report first, then the failing step and preceding state in the trace,
then open the relevant screenshot. Evidence is local until explicitly shared.
[Game CI](../.github/workflows/main.yml) runs all built-in scenarios and uploads
the PNGs, JSON reports/traces and worker logs as `runtime-session-evidence`
(retained seven days). User-data directories are deliberately excluded. The separate
[gameplay verification matrix](GAMEPLAY_VERIFICATION.md) combines these cases
with campaign checkpoints for recurring, model-free verification.

## Starting scenarios

| Scenario | Production entry and built-in verification |
| --- | --- |
| `application` | Actual application root: title to race selection, cancellation, settings, resize, return to title on one stack. |
| `application-load` | Actual application root with an isolated authored save; select and restore, open and close town character workspace and Alchemist shop, enter dungeon. |
| `title` | MainMenuScreen, isolated empty save list; select Settings and capture. |
| `naming` | Human Warrior creation naming screen; type a name with SDL TEXTINPUT. |
| `town` | Default level-one character and spatial town navigation; move from Town Square to Shops. |
| `character` | Default character workspace; change from character to equipment tab. |
| `story` | Three synthetic, non-canon dialogue beats in the real tavern presentation; reveal, history, resize, restore, and advance. |
| `dungeon` | Authored floor-one entrance (5,10,1), east-facing; wait for preparation, turn south, open map. Ambient random encounters disabled for this fixture. |
| `combat` | Actual Giant Rat encounter on adjacent authored cave path (7,10,1), using the production battle engine; attack and capture the result. |
| `nightmare-flight` | Authored floor-two Nightmare room; use actual combat input to observe airborne, grounded and airborne again. A high-HP player and attack-only enemy stack isolate presentation/cadence, not balance. |
| `jester-masks` | Authored Funhouse combat room; real input shows a crimson mask, warning and yellow mask/sprite change. Fixed mask choice and a high-HP player isolate presentation, not readiness. |
| `iron-golem-vents` | Authored Iron Golem room; real combat input shows sealed armor, a warning and exposed core. Attack-only enemy fixture isolates presentation, not balance. |
| `red-dragon-breath` | Authored dragon room; guard a telegraphed breath with real input and inspect the grounded window. High-HP fixture isolates presentation. |
| `cerberus-maul` | Authored Cerberus room; guard the maul with real input and inspect the cooled hide. High-HP fixture isolates presentation. |
| `beholder-ray` | Authored floor-five ordinary combat; a forced first ray in a high-HP fixture exposes the warning, countdown and actual Defend response. The guarded release is logged and the player survives. Presentation and scheduler evidence, not readiness. |
| `behemoth-meteor` | Authored floor-five ordinary combat with a lethal True Strike. Seed 2 exercises Behemoth's real death reaction. The replay captures one Meteor and verifies defeat with zero combat rewards. |
| `spring` | Start on floor three beside the actual locked Spring passage with the accepted Alchemist quest and a key; unlock, walk to the Spring, collect one vial of water, and repeat the interaction without duplicate credit. |
| `grotto` | Start beside the actual floor-three grotto entrance, with the accepted Seraphine quest but no key. Enter, inspect the basin, explicitly restore the channel, repeat the interaction and return; assert completion and the original Spring door still locked. |
| `patrol-report` | Read the two supply-station records in the legacy layout, assert ordered quest updates and popup dismissal, then verify navigation re-arms for the return to town. Seeded new layouts are checked in the patrol integration tests. |
| `watchpost` | Start adjacent to the actual floor-two watchpost alcove; walk onto it, interact, inspect the first patrol record, dismiss its popup, and walk back to the paired return passage. Assert the original dungeon position and capture the area. |
| `conservatory` | Enter from the authored floor-three alcove, inspect the first record with the accepted quest, dismiss its popup and return via the paired passage. |
| `red-alert` | Face a Red Alert at Wisdom 15, capture both map views, turn away and back, and verify the cue never warns or triggers the trap mechanically. |
| `polaris-survey` | Take the fixed floor-five passage, inspect the ledger with O, verify the quest stage, and return through the paired passage. |
| `foundry` | Enter from the floor-four alcove beside a chest, traverse to the construct with the guard and ledger prerequisites seeded, interact to release it, dismiss its popup and return. This isolates interaction and presentation, not combat balance. |
| `keyed-door` | Start west of the authored Barghest door with one Old Key. Movement is blocked before opening; cancel unlock without spending the key, confirm unlock, consume the last key, and move into the door tile. |
| `paired-combat` | Two actual Giant Rats on (6,10,1), with stable fixture IDs and one HP each. Cycle focus in both directions, attack the right target, verify only that target is defeated and focus returns to the survivor. |

All use the production `PygameGame` presenter, production character factory when
applicable, scene controllers and `ScreenRuntime.run_frame()`. SDL keyboard and
mouse events go through the normal event pump, not private command dispatch.
The script's resize operation uses the production display mode API followed by
a resize notification (the dummy driver has no real OS window).

The application scenarios start at the application flow root and continue across
its configured child screens. Other scenarios begin at an individual screen;
completing its root selector ends that session. Child screens already owned by the runtime stack are
driven normally. To inspect another starting scene, launch another session.
The dialogue fixture is not an authored campaign checkpoint, and the combat
fixtures insert real early-game enemies into an isolated map tile. The paired
fixture sets current HP to one to isolate focus and resolution rather than
balance; the keyed-door fixture grants one Old Key and disables ambient encounters.
No save import, arbitrary state mutation, gameplay debug commands, or
remote-control server is provided.

## Script contract (version 1)

Choose a starting scenario, then provide a list of operations. The command
`--script` replaces that scenario's built-in steps. Example:

```json
{
  "version": 1,
  "scenario": "dungeon",
  "steps": [
    {"op": "wait_for", "path": "view.ready", "equals": true, "frames": 180},
    {"op": "wait_for", "path": "view.navigation_ready", "equals": true, "frames": 60},
    {"op": "capture", "name": "before"},
    {"op": "key", "key": "right"},
    {"op": "expect", "path": "player.facing", "equals": "south"},
    {"op": "capture", "name": "after"},
    {"op": "quit"}
  ]
}
```

```bash
./.venv/bin/python -m tools.runtime_session --script /tmp/replay.json \
  --output-dir tmp/runtime-sessions/replay-01
```

| Operation | Fields and semantics |
| --- | --- |
| `key` | `key` (Pygame key name such as `return`, `escape`, `m`); posts press and release on successive frames while active. |
| `text` | `text` (1–256 characters); posts committed SDL text input. |
| `click` | `x`, `y` (integer display pixels); posts left press/release; rejects clicks outside the current surface. |
| `resize` | `width` (640–1920), `height` (480–1080); changes real render dimensions. |
| `wait` | `frames`; advance the real clock and runtime. |
| `wait_for` | `path`, `equals`, `frames`; check state now and after each frame, fail if the condition is not met within the budget. |
| `expect` | `path`, `equals`; compare a scalar JSON field immediately, fail explicitly on missing field or unequal value/type. |
| `capture` | `name`; unique case-insensitive safe basename, not a report or diagnostic name. Capture without advancing a frame. |
| `quit` | No additional fields; must be last; posts SDL QUIT. |

Use dotted paths through snapshot objects, not attributes on live Python
objects. Common paths: `screen` (controller class), `depth`, `running`,
`quit_requested`, `width`, `height`, `player.x/y/z` (separate fields),
`player.facing`, `player.health`, `player.mana`, `view.current_node_key`,
`view.active_tab`, `view.speaker`, `view.transcript_count`,
`combat.living_count`, `combat.living_slots.slot_0` (and subsequent slots),
`player.old_keys`, and the explicit Barghest door flags in `dungeon`. Other scene-dependent keys are visible in the captures
and trace; absence is distinct from JSON null. Numeric array indexing, dynamic
object lookup and expression evaluation are not supported.

In `DungeonExplorationState`, `view.ready` indicates loading completion, not
necessarily acceptance of movement commands. `view.navigation_ready` observes
the runtime input release guard and the production dungeon navigation cooldown
and held-key guards. Wait for this boolean before sending movement or turn keys;
the `dungeon`, `keyed-door`, `patrol-report`, `watchpost`, `spring`, `grotto`, `conservatory` and `foundry` scenarios do so, including after the unlock modal.
This prevents a suppressed key from being mistaken for a locked-door collision.
The observation does not bypass input guards, retry a key, or guarantee a legal
move through a tile.

Scripts are validated before launching, with a 64 KiB input, 200-step limit,
1,800-frame upper budget, and 90-second default wall deadline (1–180 seconds,
configurable with `--timeout`). An isolated subprocess forces dummy video/audio,
a new absolute `FORSAKEN_TENET_DATA_DIR`, and seeded Python/gameplay RNGs.
The supervisor cleans up the worker group and preserves earlier artifacts.
Exit 0 = passed, 1 = runtime/assertion failure or timeout, 2 = invalid
invocation, and 130 = handled interruption.
The reserved internal worker entry is not an end-user API.

## Evidence limits and next use

The seed and script make inputs repeatable; real time-based animations,
native font rendering, machine load, and generated encounter IDs mean that
captures and frame counts are not bit-identical golden references. Built-in
assertions are verified at the default seed (42); a different combat seed can
change the outcome. The single-rat combat replay restarts its seeded gameplay
random stream after fixture construction so reward-table or world generation
changes cannot shift its one-action attack result. It still uses the full-health
rat and production combat resolution. A passing replay establishes the explicit assertions and
successful execution/rendering only, not pixel correctness, campaign completeness,
hardware input/audio fidelity or performance thresholds. Headless screenshots
are for inspection and should not replace manual display acceptance. Extend the
scenario catalog or snapshot contract deliberately when a recurrent issue needs
additional evidence; do not modify gameplay just to make a harness assertion pass.
