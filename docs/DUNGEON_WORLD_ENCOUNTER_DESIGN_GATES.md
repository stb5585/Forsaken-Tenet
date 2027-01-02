# Dungeon, World, And Encounter Design Gates

This document is the durable reference for dungeon, world, and encounter
design gates. It maps the roadmap section into implementation slices, runtime
rules, and validation targets. Completed work should move to `CHANGELOG.md`;
this file should keep active, deferred, or decision-gated direction.

## Status

Status: `V1 Baseline Shipped; Optional Expeditions Implemented`

The first implementation slice shipped low-risk improvements that do not
require new maps, generated art, or broad content rewrites:

- Relic-specific discovery text.
- Persistent low-health presentation while navigating the dungeon.
- Chest behavior formalized as one-and-done in V1.
- A small random-encounter nudge toward active quest enemy targets.
- Shared relic discovery copy for Pygame and core relic-room validation.

Heavier dungeon interaction systems and deeper Realm of Cambion content remain
deferred until their content beats are chosen.

## Instance-like locations

Expand the six-floor dungeon with discrete optional locations in the style of
the Jester Funhouse and Realm of Cambion. Give each a distinct environment,
local rules or encounter identity, discoverable entry, story/world-building
purpose, and a reliable return path. Use them to reveal the dungeon's layered
history and provide variety without making every detour mandatory to finish
the base campaign. New maps, rewards and access gates require a separate
design slice. The Abandoned Watchpost was the first expedition.

The terminal playtest frontend shares the fixed passage endpoints, local guard
settlement and retreat, record inspection and local environmental prerequisites
with PyGame for the five dungeon-side expeditions. The basement breach is
available from a copied basement save. The terminal does not invent new entry
or return paths, add a Seeker cache, or bypass explicit record actions. Town
quest offers/turn-in and scripted Funhouse, Cambion and final-realm flows
remain outside the terminal allowlist.


### Abandoned Watchpost

The early floor-two alcove (0, 3, 2), reached via the northern stairs, is an
explicit O-interaction with a fixed counterpart at (1, 7, 10). The 13 × 9
Tiled map (`map_watchpost.json`) consists of three chambers with patrol
records at (2, 2, 10), (6, 2, 10) and (10, 2, 10). The two connecting guardrooms
are one-time singleton Zombie and Twisted Dwarf encounters; they never enter
the ambient spawn catalog or increase a subsequent floor's encounter band.
The original map's wall is the only replaced floor-two tile. There is no
locked door, quest-acceptance gate, promotion gate, automatic descent, extra
Seeker floor-cache reward, or random trap/encounter requirement.

The fixed passage does not need a saved return coordinate: both endpoints are
authored, and the ordinary current-save location, tile visited/read/defeated
state and quest stage are sufficient. On defeat, normal resurrection returns
to town with floor-two pricing; escape cannot clear a living guard or strand
the player past one. Depth-dependent loot and abilities likewise resolve the
watchpost as depth two. The unique HUD and character location labels, marked
minimap tiles, reused rubble and broken-gear props and first-visit record
popups provide the initial visual identity without new asset payload.

The Sergeant's staged side quest is optional and has a one-time 11,200 XP /
2,500 gold settlement. See [quest integration](QUEST_STORY_INTEGRATION_DESIGN.md)
and [readiness evidence](CAMPAIGN_PROGRESSION_VERIFICATION.md). Human
acceptance still requires playing the area with normal combat and equipment.

### Rootbound Grotto

A root-framed opening at (2, 8, 3), on the western approach to the locked
Spring door, connects by O to (1, 7, 11). The two-chamber 11 × 9 Tiled map
(`map_rootbound_grotto.json`) contains a basin (2, 3, 11) and blocked
channel (8, 2, 11). Restoration is an explicit local interaction, persists
in the channel tile's read flag, and changes its floor texture to water.
The only original floor-three map change is the entrance tile. The
paired return is fixed; it neither opens the Spring door nor grants
floor-four access. World ID 11 resolves to depth three and grants no extra
Seeker mapping-cache reward. Roots, fungus and existing floor textures
provide environmental identity without new asset files. No ambient or fixed
combat tiles occur inside.

Seraphine's optional investigation can be discovered independently of
quest acceptance, and completed once for 2,500 XP and two Great Health
Potions. See the [quest design](QUEST_STORY_INTEGRATION_DESIGN.md#third-slice-rootbound-grotto-floor-three)
and [progression evidence](history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#rootbound-grotto-expansion).

### Hollow Conservatory

The floor-three root-framed entrance (2, 11, 3) leads by O to (1, 7, 12)
in a 13 × 9 three-chamber map. Naturalist's notes at (2, 2, 12),
(6, 2, 12) and (10, 2, 12) describe cooperation amid the Wendigo's hunger.
An Ankheg and a Black Slime guard the passages. Neither is an ambient
spawn or a required campaign boss. Each guard must be defeated locally
to read the following note; ordinary kills of the same species do not
clear the guard. Roots, fungus and crystal tiles distinguish the refuge.
Seraphine's one-time report rewards 11,500 XP and two Great Health Potions.

### Silent Foundry

The soot-marked entrance (4, 0, 4) leads by O to (4, 11, 13) in a 9 × 13
workshop map. Records at (2, 10, 13) and (6, 6, 13) explain how compulsory
labor replaced the assistants' rest cycles. Gargoyle and Fire Myrmidon
guard the passages. After reading both ledgers and defeating both local
guards, stand at (4, 2, 13) and press O to repair the latch and release
the damaged construct. This permanent local interaction is not a summon,
equipment unlock or Funhouse-token substitute. Griswold's one-time
report rewards 19,000 XP and an Elixir.

Both additions replace exactly one wall on their parent floor, have
fixed return endpoints, use depths three/four respectively, and grant
no additional Seeker floor-cache reward. Neither requires a key, quest
acceptance, a promotion, or the Jester. Escape retreats toward the entrance
and cannot bypass a living defender. Local records, guard defeats and
release persist using existing current-save flags; no legacy migration.
There are no ambient fights inside the instances. Existing artwork and
tile overlays represent the areas; dedicated conservatory and construct
art is a later refinement. See [quest design](QUEST_STORY_INTEGRATION_DESIGN.md)
and [earned-route evidence](history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#middle-floor-optional-expansion).

### Polaris Survey Station

The faded survey crest at (0, 3, 5), just beyond the first floor-five stairs,
connects by O to (4, 5, 15). The 9 × 7 station reads as depth five. Its quiet
branches contain the ledger, an outdated west arrow, and the corrected
marker in the east. The return is fixed and the station has no encounters,
traps, locks, or required campaign objectives. Visiting or revealing a record
does not read it.

## Dungeon Interaction V1

Decorative dungeon tiles remain traversable visual and message hooks by
default. This preserves existing movement, map authoring, renderer fallback,
and save behavior.

Future interaction mechanics should attach to the existing tile classes:

- `RootGrowthTile`: roots, fungus, or lichen harvesting.
- `FungusPatchTile`: fungus harvesting, poison risk, or cleansing hooks.
- `RubbleTile`: destruction, clearing, or hidden-drop hooks.
- `CrystalClusterTile`: mana interaction, projectile, or resonance hooks.
- `BonePileTile`: inspection or lore-drop hooks.
- `BrokenGearTile`: salvage hooks.

Any new per-tile state must define current-save defaults. Missing state should
behave like the current decorative hook—traversable, readable, and inert—or the
implementation must document a required local-save reset.

Hidden passages remain opt-in discovery beats. `Keen Eye` and the Magic Shop
`Oculus` can reveal the suspicious shimmer of nearby unvisited fake walls, but
the wall still behaves as map-authored terrain until the player moves through
or otherwise visits it. Quest-gated false walls, such as the Thieves Guild
trial wall, must remain non-enterable and non-detectable until their quest state
explicitly opens them.

## Chest Policy

V1 chest policy is that opened chests stay open and do not respawn. Existing
authored behavior remains the compatibility baseline:

- locked chest unlock flow;
- Master Key, Key, and Lockpick/Master Lockpick skill behavior, including the
  required limited-durability Lockpick Kit. Lockpick Kits lose durability on
  successful picks and can break early; Dexterity lowers break chance, and
  Master Lockpick lowers it further;
- mimic chance for ordinary chests, currently an explicit bounded chance for
  level 5+ players with higher odds on locked/enhanced chests and a modest Luck
  reduction;
- guaranteed Funhouse Mimic Chest behavior: the distinct capped token
  encounter always grants one token on victory, independently of random
  loot; four unique chests remain necessary for the Jester gate;
- stepping onto the active floor-four Funhouse teleporter triggers the trap
  immediately. Defeating the Jester opens the return route;
- loot popup presentation;
- inventory grant timing;
- empty chest fallback.

The shared `src/core/dungeon_interactions.py` service now owns lock selection,
key consent/consumption, mimic creation, chest completion and staged loot
rewards for both frontends. PyGame retains its existing modal presentation
and grant timing; terminal practice uses the same operations without
campaign persistence. Funhouse token policy remains in the service for the
graphical caller, but the terminal does not yet expose the Funhouse instance.

Future chest-randomness changes may tune loot tables or mimic odds, but they
must not introduce chest respawns without a separate save/state spec.

## Encounter Bias

Random encounters may receive a small luck/charisma-based nudge toward active
quest enemy targets. The nudge is intentionally soft:

- It only affects random encounters from ordinary cave paths.
- It only selects quest targets that already exist in that floor's random enemy
  catalog.
- It never guarantees the target.
- It does not affect fixed encounters, boss rooms, special events, Funhouse
  encounters, chest mimics, or bounty-board generation.
- Debug random-enemy overrides remain authoritative.

The bias should remain isolated behind a deterministic helper that accepts
player quest state, encounter level, stat access, and an injectable RNG.

## Realm Of Cambion

The current Realm of Cambion compatibility baseline is:

- Nimue entry from the Underground Spring;
- portal pairs and portal flavor;
- MP Lock switch and clue code (legacy `anti_magic_active` state);
- alarm enemies;
- Merzhin encounter and return handling;
- one corridor connecting the (16,4,8) portal to the previously isolated
  clue/boss sector; preserve all four clues and portal pairs;
- save/load of MP Lock state, discovered clues, alarms and spring return
  location (legacy missing return falls back to the spring);
- the Golden Chalice remains optional: Nimue grants one permanent chosen
  ability-family +10% direct damage blessing, 15,000 XP and access to her
  follow-up without promotion bypass.

Deeper Cambion rooms, rewards, special tiles, and encounter variants are
deferred until a concrete content beat is chosen. That future beat should define
map scope, reward source, new save flags, and regression tests before code
work starts.

## Relic Discovery Text

Relic rooms use relic-specific discovery text instead of the generic `You found
a relic` message. This is narrative-only. It must not change:

- relic item classes;
- special inventory behavior;
- relic room `read` state;
- health and mana restoration;
- Holy Relics quest completion;
- save shape.

Missing text mappings fall back to a readable generic message.

Runtime relic discovery text is owned by `src/core/map_tiles/rules.py` and
reused by the Pygame dungeon manager. Core `RelicRoom.special_text()`
validation uses the same mapping and fallback.

## Town Hint Flavor

Town hint work should extend existing systems rather than adding a new town
content engine:

- quest `Help Text`;
- tavern patron comments;
- Sergeant/Barracks quest-lead hints;
- existing special-event dialogue.

Reactive tavern gameplay tips and broader Barracks adventurer flavor remain
content-table additions unless they require new state.

## Additional Improvements

Foundational decision: dungeon camping, paid Inn recovery, bedrolls,
interruption encounters, recovery supplies, and out-of-combat status duration
are deferred until after the foundational combat milestone. Preserve current
town auto-heal in the meantime; this section is not implementation authority.

- Create casino/gambling hall/backroom poker/blackjack/etc.
- Remove auto-heal when entering town
  - Add resting at the Tavern/Inn
    - Amount to heal affects the cost
  - Allow resting in the dungeon
    - Bedrolls make it more efficient for healing
    - Resting in general can trigger combat
    - There should be items to reduce encounter chance
      - Firestarter Kit
  - Make status effects last outside of battle
    - Healing status effects requires item, spell, or cleansing from Priest
- Implement traps throughout the dungeon
  - they need to be random so they are not predictable

## Low-Health Navigation

Low-health presentation should persist outside combat while the player is
navigating the dungeon. V1 uses a visual overlay cue at or below 25% HP.

This cue is presentation-only. It must not change movement, random encounter
rates, combat rules, save data, damage, healing, or death handling. It should
coexist with the existing short damage flash used by floor hazards.

## Validation

Focused regression coverage now covers:

- decorative dungeon tiles remain traversable and continue to show intro text;
- opened chests stay open and do not regenerate loot;
- locked chest, ordinary chest mimic chance, Funhouse Mimic Chest, mimic reward,
  and empty chest behavior;
- encounter bias can choose an active quest target with seeded RNG;
- encounter bias falls back when the target is absent or the soft roll fails;
- fixed and special encounters continue to bypass encounter bias;
- shared relic text mappings, generic fallback, inventory grant, `read` state,
  and full HP/MP restore in Pygame and core relic-room validation;
- low-health overlay visibility at or below 25% HP and absence above the
  threshold.

## Current Hazard And Access Contract

Traps spawn only on ordinary encounter paths at depths 1–6, excluding the
first-floor CavePath0 starter band and the six-step town approach. The same
eligibility check filters restored traps. Stairs and other non-combat tiles
cannot acquire random traps or an MP Lock overlay. Cambion alone owns its
realm-wide MP Lock state; initialization elsewhere cannot activate it.

Unlocking a keyed door opens it immediately and refreshes the doorway visual.
Successful encumbered forward movement has a nonblocking 250 ms minimum
interval; turning, menus, and blocked movement remain responsive. Fire damage
clamps HP at zero, completes its flash without further input, and uses the
normal defeat/return flow before another encounter can start.

Persisted quest-access milestones follow actual traversable routes and source
regions. Ordinary and stronger corridors now draw from the current floor's
catalog, and stronger encounters receive the bounded local empowerment
described below. Full Red Alerts retain forced initiative; visiting either
danger tile no longer grants early access to another floor's materials.
Seeing a stair
or doorway through a wall does not prove access. See
[`QUEST_STORY_INTEGRATION_DESIGN.md`](QUEST_STORY_INTEGRATION_DESIGN.md) for the
per-quest matrix and evidence rules. The watchpost is the first approved
leveling-zone implementation; the roadmap retains gates for subsequent zones.

## Future optional areas

Manual playtesting found the early area around town becomes repetitive quickly,
leaving grinding or risky deeper exploration. Consider additional instance-like
optional areas distributed throughout the dungeon, including an early option,
using the Jester's Funhouse and Realm of Cambion as examples. Define their
entry, difficulty, rewards, story and save-state behavior before implementation;
this note does not approve a particular map or balance change.


### Thirsty Dog basement

The optional basement opens from the tavern once Oren's Rat King contract is
accepted. Its separate map ID maps to encounter depth zero. The stone storage
room has a 4×4 walkable footprint and shelved perimeter walls. Inspect the far
corner to accept or decline passage through the crumbling wall. The other side
leads through switchback dirt tunnels and returns through the same breach.
The entry stairs return to Oren's tavern.

Ordinary encounters stay singleton. The storage room is quiet. The tunnels
use Giant Rats, with an 8% eligible chance of a young Wererat after reaching
level 7 in the deeper bends. Young Wererats have weaker physical stats and
fight in rat form. The fixed Rat King lair uses ordinary guard retreat and
save persistence, with a single quest trophy for Oren on victory.

## Same-floor danger tiers — December 2026

The owner confirmed that `CavePath2` is the harder portion of the **same**
floor; it is not intended as an early introduction to the next floor's
encounter table. Full Red Alerts likewise summon a strengthened local
enemy rather than importing a more advanced species. This supersedes the
opening-floor-specific candidate restriction and the deeper upshift rule.

- On ordinary dungeon floors 1–6, both `CavePath1` and `CavePath2` select
  from the current floor's catalog; the latter empowers its random enemy
  instance. The protected floor-zero band stays ordinary. Explicit Bard
  band-lowering effects and quest-biased selection retain their existing
  behavior. Debug forced encounters remain explicit and unmodified.
- A single danger empowerment adds 20% maximum HP (rounded up), a 1.10
  multiplier to weapon, offhand and spell ratings, and 25% XP (rounded up).
  No change to species, gold, drop table, equipment, resistances, AI,
  encounter probability or authored fixed fights. The modifier is
  instance-local, idempotent and follows the enemy through combat; the
  enemy save records its earned XP and reconstructs the modifier without
  doubling saved health. Empowered random generation remains singleton.
- Full Red Alert also grants the enemy initiative; partial avoidance draws
  an unempowered local enemy with initiative, full avoidance summons none.
  The trap replaces the ordinary corridor encounter, so it cannot stack a
  second empowerment on `CavePath2`. Ordinary Alert is unchanged.
- Material-source access and assumed-success projections now follow
  the same-floor catalog and boosted XP. Historical pre-change report rows
  remain valid for their original revisions; do not apply them to current
  arrival-level projections.

The [attrition study](history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#early-campaign-attrition-and-floor-two-readiness)
separates the runtime change from the optional expedition-policy comparison.

## Perception and tile identification

The Red Alert pilot gives a passive **Red Alert ahead** cue for the walkable
tile immediately in front of the player on floors one through six. It
requires current Wisdom of 15, or 13 for Inquisitors and 11 for Seekers.
Pygame announces each recognized location once per dungeon session and
marks the tile with an exclamation point in both map views while visible.

The cue is derived from the current stats, facing, and serialized trap state.
It uses no discovery flag and does not set the mechanical `trap_warned` flag
or change entry, detection or Dexterity-based disarming. Turning away, falling
below the threshold, or resolving the trap removes the live map cue.

CavePath2, MP Lock, fake walls, gathering nodes, and special passages retain
their own hints. Shared identification tiers, longer range, remembered
discoveries, and other hazard cues remain future design work.
