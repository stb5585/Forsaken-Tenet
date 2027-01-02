# Terminal playtest frontend

Status: shared dungeon interactions, optional expeditions, specialized combat selectors, progression choices, character management and
town services; not a full campaign port.

## Launch and remote use

From the current checkout and the pinned project virtual environment:

```bash
./.venv/bin/python game_terminal.py --seed 1337
./.venv/bin/python game_terminal.py --load "/path/to/current.save" --seed 1337
```

On Linux, Python's standard-library `curses` uses the terminal's terminfo
capabilities. No graphical desktop, SDL video/audio initialization, sprite
assets, or additional frontend dependency is required. A working TTY and
non-dumb `TERM` are required. Keep the existing PyGame environment and launch
scripts unchanged. This entry point is not part of the supported PyInstaller
application release.

For remote playtesting, SSH into the workstation and run:

```bash
tmux new-session -A -s tenet-playtest
cd /path/to/Forsaken-Tenet
./.venv/bin/python game_terminal.py --seed 1337
```

Detach at an input prompt with Ctrl+B, D; reconnect with
`tmux attach -t tenet-playtest`. No game turn runs while the selector is waiting
for input. The live process survives a client disconnect, not a reboot or
process termination. Use the terminal client's configured TERM; do not force
a terminal type that does not match the pane. The minimum usable selector
size is 24 columns × 7 rows; a larger pane makes the map and combat log easier
to read.

The menu keeps the archived curses selector's up/down and Enter behavior.
W/S also navigate; Home/End and Page Up/Down scroll larger menus. Numeric
keys 1–9 select the corresponding option directly. Escape or Q returns;
abandoning combat requires confirmation and discards the entire session.
When a pane resizes, selectors redraw using its new bounds. Text uses an
ASCII fallback rather than making assumptions about remote fonts or column
width.

## Supported gameplay

- Create a new character with an authored race/base-class combination using
  the same character factory as PyGame. The authored starting care package
  remains in the barracks locker; use Town services > Barracks storage to
  retrieve it (no extra supplies are granted).
- Load a **copy** of a current schema-3 save with `--load`; select it in the
  main menu. Unsupported schema versions are rejected by `SaveManager`.
- Select a practice floor (1–6), which places the test character on an ordinary
  path without unlocking any campaign gate. The starter floor prefers the
  authored entrance-tier CavePath0. Walk and turn on supported paths, using
  the shared movement and tile mutation APIs; see a discovered ASCII map.
- Face a door or chest and choose **Interact**. The same lock rules used by
  PyGame determine Master Key, Lockpick/Master Lockpick Kit, Old Key, Key and
  hidden vault access. Ordinary consumable keys require confirmation. Chest
  loot is staged for presentation then granted once; the persistent mimic
  roll, combat victory requirement and one-time Chest Lock recovery are shared.
  The Ore Vault Door uses its authored visibility and unlock rules. Face
  the Unobtainium room and interact before entering to collect the ore once;
  stepping onto unclaimed ore is blocked to preserve the visited-flag contract.
- Walking onto ordinary stairs automatically traverses to the shared authored
  adjacent landing. Ladders require **Use stairs/ladder up/down**; they retain
  their paired coordinates. Supported returns to town restore resources through
  the normal town recovery service; town services are available at the authored
  town location. A stair landing
  on an unported tile (including live campaign boss rooms) or a missing
  endpoint is refused before movement. Supported already-defeated ordinary
  campaign boss rooms can be crossed; no alternate landing is
  substituted to circumvent the map. Practice placement remains a separate
  explicit diagnostic override.
- Walk across ordinary decorative terrain, plain false walls and fire paths.
  Quest-gated false-wall subclasses remain unported. Wind, earth and fire
  nature communion use the existing tile callbacks; water communion through
  the underground spring remains unported. Trap warning/disarm, one-use damage and Alert/Red Alert encounter
  resolution use existing core rules. Read the passive Red Alert cue, and
  choose Interact on a recognized gathering node for one-time specialist
  harvest. The Seeker mapping-cache check runs on actual movement and descent.
- Stand on an authored passage and Interact to travel through the fixed
  endpoints of Abandoned Watchpost, Rootbound Grotto, Hollow Conservatory,
  Silent Foundry and Polaris Survey Station. Return via the corresponding
  exit; these are not practice floors and grant no extra descent cache.
  A copied save already at the Thirsty Dog basement can enter/exit its
  breach (with confirmation) and use the basement stairs to return to town
  and use supported town services. A visitor in town can enter the basement
  only when the existing basement quest is present. Quest offer/turn-in remains
  unported.
- Read automatic patrol evidence and Watchpost records; interact explicitly
  with records that require deliberate inspection, including the survey
  station. Restore the grotto channel and operate the foundry release only
  after their existing prerequisites. These use existing Locate-stage
  updates; NPC quest offer and turn-in remain in PyGame.
- The seven local guardrooms use actual core battles and one-time settlement.
  Flee returns to the authored safe approach and leaves the guard unresolved
  for retry; victory clears the room. Loading a live guardroom requires
  resolving the encounter before navigation. No live campaign boss is
  supported.
- Face a relic pedestal and Interact to collect the relic using the canonical
  quest service (including Triangulus's identity choice on floor one).
  Cancellation leaves it unclaimed. Joffrey's recovery and locket use the
  existing story gate; the subsequent scripted Liora battle remains blocked.
  Warp points require the existing authorization and confirmation and return
  to town. Boulder rewards use the existing spring-drink and Chalice
  prerequisites; use a copied save with the corresponding state.
- Map legend: **D** closed door, **/** open door, **C/c** closed/open chest,
  **</>** up/down stair or ladder (also facing arrows at the player's cell),
  **P** instance passage, **R/r** unread/read record, **G** live local guard,
  **W** warp point, **!** fire path, **#** wall, **?** unported feature,
  **.** traversable path.
  Unvisited plain fake walls and undiscovered vault doors appear as walls.
- Encounter naturally generated ordinary enemies, or explicitly select a
  practice opponent from the current tile's base encounter catalog.
  Selecting one is a test override, not an ordinary encounter rollout or
  an empowered encounter guarantee.
- Take turns using core action intents, the learned-action catalog, valid
  item selections, stable target IDs and engine-owned forced actions, AI,
  companion/end-turn effects, and settlement. The inspector surfaces HP/MP,
  resource summaries and action logs. A rejected player intent does not
  rerun the start-of-turn phase; rejection by the AI or a forced action ends
  the disposable session without awarding rewards. Actual paired rosters
  attach through the existing encounter contract when generated by a tile.
- Inspect character statistics, equipment and inventory, equip legal
  inventory items through the real equipment API, see a read-only quest
  list, buy available progression nodes and attributes, and promote when the
  existing level, attribute, point and prerequisite gates permit it. The
  scrollable preview shows class bonuses, closing branches and equipment
  conflicts. Confirm a Paladin vow, a Warlock familiar/name or a permanent
  Xenid choice when required; cancellation makes no purchase.
- The Character workspace includes inspectable stats, learned abilities, normal
  and key/special inventory, equipment slots and stat-difference previews.
  Equip one legal slot at a time, unequip with confirmation, use carried potions,
  elixirs, stat items, Water Bladders, Sanctuary Scrolls on supported routes,
  and select crossbow ammunition. Confirm quantity and permanent discard;
  special items are read-only. Inspect familiars and summons, and switch,
  rename or release real tamed companions through core roster operations.
  Downed companions remain downed until authentic town recovery. Toggle
  unlocked Jump modifications within their existing limit.
- At the actual town coordinate, Town services exposes Blacksmith, Alchemist,
  Jeweler, Magic Shop and Thieves Guild counters, with the same stock tiers,
  class eligibility, prices and earned guild discount. Inspect stock, choose
  quantity and inspect the total before purchasing/selling; equip purchased
  gear using the existing API. Visit the barracks for the actual locker and
  one-time quartermaster milestone deposits (already turned-in quests only).
  Visit the Church for existing curse cures, missing Paladin vows and gated
  Demonologist contracts/ring awakening; use the Ancient Grove for the existing
  Archdruid rituals. Craft an ultimate weapon and a Draconite Pendant only
  when their original material/class gates allow. These services do not offer
  quests, guild initiation, scripted class trials, or campaign saving.
  Enter dungeon (practice descent) uses the authored entrance without marking
  introductory story events as seen. Direct floor placement still bypasses
  travel only as an explicitly separate test override.
- Combat selectors support ordinary spells and skills, Resolve/Bursts,
  transformations, companion commands and optional tame names, mastered
  repertoire, Runic Boost, stolen/inscribed scrolls, living summons and
  Xenid owner support (eligible skills, items and Recall). Choose and read
  actual contract terms before accepting, select a legal Weapon Swap, and
  confirm a previously unbound Calling. Slot Machine uses core random
  rolls and displays the resulting log, not a graphical card animation.
  Use Focus opponent to inspect/select a revealed paired opponent without
  spending an action; a single-target action still asks which target to use.
  Cancel a secondary chooser to return to the current actor opportunity.

## Boundaries and safety

The terminal frontend uses `src/core/player/creation.py`,
`src/core/combat/action_interface.py`, `src/core/dungeon_interactions.py`,
`src/core/special_dungeon.py`, `src/core/town_services.py`, `src/core/character_management.py`,
the real game rules and existing data,
and does not import PyGame or tools. The dependency gate explicitly allows
the new terminal layer but forbids reverse and cross-frontend imports.
There is no restoration of the removed curses APIs in Player or map tiles.

Each invocation uses a newly created temporary writable root, before
`src.paths` is imported. The source save (if given) is copied there, never
opened for writing. The player, temporary transformation data and any other
runtime writes live inside that disposable process boundary. There is no
save/export of the practice session. Quitting or abandoning it discards
changes on normal exit; the existing campaign save remains untouched. An
abrupt process kill may leave the isolated temporary copy for OS cleanup. The existing
FORSAKEN_TENET_DATA_DIR override is not used as the terminal data root.

`--seed` seeds the core gameplay random router; a new character's separately
generated dungeon trap/layout seed is not guaranteed to match another new
character. Use an identical copied save, identical placement and actions for
repeatable combat studies.

Non-goals for this slice: full story/quest/NPC interactions, hidden shop
access, guild initiation, town scripted trials,
underground spring/Nimue, water communion, live campaign bosses and the
scripted Funhouse, Cambion and Liminal/final-realm entry/exit/defeat flows,
the scripted Liora encounter, and campaign persistence. Unsupported paths
are stopped before entry rather than silently bypassing their mechanics.
Remaining out-of-combat class configuration (including shortcut editing),
movement magic beyond Sanctuary Scrolls, and a complete player-facing HUD
remain deferred. The data-driven Totem Surge does not
expose a shared unlocked-aspect selector; this slice does not invent aspect
eligibility. Multi-cast selection retains existing engine behavior rather
than adding a new spell-selection rule. The displayed opponent HP is a
development diagnostic, not an assertion of PyGame information-visibility parity. Terminal use validates
core rules, not graphical or audio behavior.

## Qualification

```bash
./.venv/bin/python -m pytest tests/ui_terminal tests/tools/test_dependencies.py -q
./.venv/bin/python tools/check_dependencies.py
```

The Linux PTY integration regression exercises the actual curses program,
a copied current save, resize, practice placement, selecting a combat,
discarding the encounter, and clean exit. The second PTY case uses an authored
keyed door from a copied save, verifies cancel, unlock and entry, and leaves
the source unchanged. The third PTY case enters and returns from the
authored Watchpost passage, checking the original save checksum. A fourth
PTY case performs a gated promotion and Paladin vow through the actual
curses screens and again verifies the source save checksum. A fifth PTY case
withdraws the starting Health Potions from the barracks locker and checks
source-save isolation. Town and character
controller regressions cover commerce, capacity, cancellation, independent
charged items, storage milestones, inventory, companion recovery, class gates
and authentic town arrival. Real-engine
selector regressions cover cancellation, weapon choice, contract terms,
runes, repertoire, theft, summons/support, companion commands, Slot Machine,
paired targets, and permanent progression choices. Controller regressions
cover authored stairs/ladder
travel, lock and loot idempotence, actual weakened-mimic settlement, trap
warning/damage, gathering and fire defeat. Special-interaction regressions
cover all five paired expedition passages, a basement route, explicit records
and release prerequisites, guard retreat and actual battle settlement,
Joffrey recovery, relic cancellation and idempotent claims. The scripted combat regression
plays a seeded real battle to victory and checks settlement. The owner reported successfully launching the terminal game in tmux after
PR 186 and trying some capabilities without issues. Actual tmux
detach/reattach, phone clients and the new services remain manual acceptance tasks (see the
[playtest queue](playtest/CURRENT.md)).
