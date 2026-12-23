# Foundational Gameplay Refactor Plan

Status: `Complete — Foundational Baseline Established`

This document organizes the gameplay-changing work that should be resolved
before broad manual playtesting. It does not approve new mechanics by itself.
Each phase must first replace its open questions with an explicit decision
block covering runtime behavior, UI behavior, compatibility, and validation.

## Why This Precedes Broad Playtesting

Combat timing, targetability, ability classification, encounter size, and the
combat action interface shape nearly every playtest observation. Testing class
balance, pacing, and readability extensively before those foundations settle
would produce short-lived evidence. Focused manual checks remain appropriate
inside each implementation slice; the comprehensive playtest queue resumes
after the refactor baseline is stable.

## Dependency Order

### 1. Ability Taxonomy And Ownership

State: `Approved`

Define canonical metadata for each spell and skill without changing stable
ability IDs merely to improve organization.

The taxonomy should decide:

- origin: arcane, divine, natural, spiritual, extraplanar, innate, or another
  approved set;
- method: manifestation, binding, transformation, channeling, projection, or
  another approved set;
- intent: damage, protection, restoration, control, mobility, information,
  summoning, or another approved set;
- active, passive, reaction, field, summon, and item-action boundaries;
- target scope and target-loss behavior;
- which module owns behavior versus declarative data; and
- how hidden interactions such as Wizard cross-element effects are represented
  without disclosing them in player-facing descriptions.

Implementation should migrate metadata and ownership in small batches with
loader validation and stable-ID regression coverage. File reorganization is a
consequence of the contract, not the first step.

Owner references:

- [`src/core/data/abilities/README.md`](../src/core/data/abilities/README.md)
- [`PROMOTION_ABILITY_RULES.md`](PROMOTION_ABILITY_RULES.md)
- [`MULTI_ENEMY_COMBAT_DESIGN.md`](MULTI_ENEMY_COMBAT_DESIGN.md)
- [`WIZARD_CROSS_ELEMENT_INTERACTIONS.md`](WIZARD_CROSS_ELEMENT_INTERACTIONS.md)

### 2. Combat Timing, Speed, And Accuracy

State: `Approved`

Define one combat timing model before extending the existing action-queue helper
or replacing the actor-cycle UI.

The decision must cover:

- initiative and turn ordering;
- whether Speed changes order, action frequency, accuracy, dodge, or a bounded
  subset of those effects;
- elimination of unintended Dexterity or Speed double counting;
- minimum and maximum turn frequency;
- delayed, charged, forced, companion, summon, Totem, and reaction actions;
- status-tick timing and defeat during pre-turn processing;
- deterministic simulator behavior and diagnostics; and
- whether current saves or in-progress combat snapshots are affected and
  whether local saves must be reset.

Numeric balance changes should follow the structural implementation and a new
simulator baseline rather than being bundled into the architecture change.

Owner reference: [`COMBAT_BALANCE_DESIGN_GATES.md`](COMBAT_BALANCE_DESIGN_GATES.md).

Follow-up: review powerful abilities for action-specific recovery costs that
delay the next readiness opportunity. The planned improvement and required
balance evidence are recorded in that owner document; current action costs and
Speed/contact formulas remain unchanged.

### 3. Visibility, Reveal, And Targetability

State: `Approved`

Define invisibility as a targeting rule shared by combat logic, AI, ability
metadata, and presentation.

The decision must cover:

- whether an invisible enemy can be selected by single-target actions;
- whether area actions can affect an unrevealed enemy;
- Sight, detection, Wisdom, class-feature, and scripted reveal sources;
- sprite, token, HP/MP, status, and target-card visibility;
- target loss after an action is chosen;
- AI behavior when no legal visible target exists; and
- boss, trial, transformation, and multi-enemy exceptions.

Do not implement a Pygame-only concealment rule. Core target validation must be
authoritative.

Owner references:

- [`COMBAT_BALANCE_DESIGN_GATES.md`](COMBAT_BALANCE_DESIGN_GATES.md)
- [`MULTI_ENEMY_COMBAT_DESIGN.md`](MULTI_ENEMY_COMBAT_DESIGN.md)
- [`ENEMY_VISUAL_SYSTEM.md`](ENEMY_VISUAL_SYSTEM.md)

### 4. Multi-Enemy Scope And Combat View

State: `Approved; Post-Refactor Evidence Required Before Rollout`

First rerun the Pilot 3 promoted-class matrices now that all authored trees are
complete. Then decide:

- whether curated pairs enter ordinary encounter generation;
- eligible floors, probability, exclusions, telemetry, and a runtime kill
  switch;
- the representative floor-5 second-promotion matrix;
- enemy-authored area-action behavior;
- whether the supported roster remains capped at two;
- battlefield slots, sprite scale, flying offsets, turn-order display, target
  cards, and status readability; and
- reward, quest, Bestiary, loot, and kill-credit behavior for every member.

Do not use local encounter multipliers to hide a class-matrix or action-contract
problem. Do not expand beyond two enemies until the UI and action model have an
approved larger-roster contract.

Owner references:

- [`MULTI_ENEMY_COMBAT_DESIGN.md`](MULTI_ENEMY_COMBAT_DESIGN.md)
- [`MULTI_ENEMY_FUTURE_GATE.md`](MULTI_ENEMY_FUTURE_GATE.md)

### 5. Combat Actions And Resource Presentation

State: `Approved`

Replace or extend the combat ability menus only after ability categories and
combat timing are stable.

The decision must cover:

- a bounded or unbounded action shortcut bar;
- assignment, rearrangement, defaults, empty slots, and controller/keyboard/
  mouse behavior;
- current-save ownership of player layouts and any required local reset;
- access to actions not placed on the shortcut bar;
- separation of active, passive, reaction, and unavailable abilities;
- spellbook and Character Menu responsibilities;
- charged-action preparation and cancellation;
- class-resource meters below HP/MP, including overflow and color/accessibility;
  and
- multi-target selection and action preview.

The first implementation slice should preserve keyboard behavior and expose the
new model behind a compatibility adapter before removing the current picker.

Owner references:

- [`PRESENTATION_ASSET_DESIGN_GATES.md`](PRESENTATION_ASSET_DESIGN_GATES.md)
- [`CLASS_KIT_DESIGN_GATES.md`](CLASS_KIT_DESIGN_GATES.md)
- [`CLASS_RING_SYSTEM.md`](CLASS_RING_SYSTEM.md)

### 6. Dungeon Rest And Recovery

State: `Deferred By Decision`

Decide whether resting is part of this foundational milestone or a later
exploration feature. A promoted spec must define recovery amounts, resource
reset behavior, interruption odds, initiative loss, usable tools/items,
location restrictions, save behavior, and the relationship to Inns and other
recovery services.

Owner reference:
[`DUNGEON_WORLD_ENCOUNTER_DESIGN_GATES.md`](DUNGEON_WORLD_ENCOUNTER_DESIGN_GATES.md).

## Approved Foundational Decisions

These decisions were approved together because ability identity, timing, and
target legality share one action contract. Implementation must preserve this
dependency order and must not bundle unrelated numeric tuning into the
structural work.

### Ability And Action Contract

- Every YAML ability receives an immutable ID equal to its filename stem.
  Display names and legacy Python class tokens remain aliases.
- Canonical taxonomy uses closed axes: `origin` is `martial`, `arcane`,
  `divine`, `natural`, `spiritual`, `extraplanar`, `innate`, or `alchemical`;
  `method` is `strike`, `projection`, `manifestation`, `binding`,
  `transformation`, `channeling`, `movement`, `command`, or `consumption`;
  `primary_intent` is `damage`, `protection`, `restoration`, `control`,
  `mobility`, `information`, `summoning`, or `utility`; `activation` is
  `active`, `passive`, or `reaction`; and `form` is `direct`, `field`,
  `summon`, or `item_action`.
- Registered namespaced traits express secondary roles and hidden
  interactions. Unknown traits fail validation and `internal.*` traits are
  never player-facing. YAML owns declarative metadata/effects; specialized
  Python modules own only execution that validated effects cannot express.
  Progression remains separate from combat definitions.
- Canonical target scopes are actor-relative. Single-opponent actions retarget
  the current legal focus by default, explicitly locked actions fail if their
  target is lost, and area actions snapshot their roster.
- Six persisted shortcut slots hold typed ability or item references. Attack,
  Defend, Items, All Actions, and Flee remain fixed system commands; contextual
  actions such as Cancel Charge appear only when legal. Unavailable learned
  actions remain visible with a reason.
- Current versioned saves use `schema_version: 2`. Unmarked and version-1 saves are rejected
  with a new-game-required message; no migration is provided for this
  pre-release reset.
- Public contracts introduce typed `AbilityDefinition`, `AbilityTaxonomy`,
  `TargetingPolicy`, `ActionDefinition`, `ActionReference`,
  `ActionAvailability`, timeline entry, visibility state, and combat-resource
  presentation models. Canonical intents carry an action ID and target IDs;
  combat execution accepts canonical `ActionIntent` values; the legacy string
  execution adapter has been removed.
- Actor-relative scopes include `SINGLE_OPPONENT` and `ALL_OPPONENTS`.
  The runtime and public combat exports share the same contract enums. Legacy
  enemy-named YAML values are normalized only at content ingestion; events and
  result ledgers emit canonical actor-relative values. Version-2 saves persist shortcut references, but combat timelines,
  visibility observations, encounters, and mid-combat state remain runtime
  only.

### Timing And Resolution Contract

- Combat uses virtual readiness timestamps. Standard actions cost 100 units.
  Tempo is current effective Speed divided by the encounter-start median,
  clamped to `0.75-1.5`; readiness advances by `100 / tempo`.
- Initial readiness adds seeded jitter in `[-10, 10]` and subtracts at most 10
  units of the existing Luck rating. Surprise acts at time zero; forced-last
  conditions follow every initial opponent.
- An actor may not take more than two consecutive normal turns while another
  living actor waits. A round completes after each combatant present at its
  start receives or loses an eligible turn. Reinforcements act immediately but
  enter that completion set next round. Effects tick at owner-turn start;
  stuns and forced skips consume the opportunity, and pre-turn death removes
  the actor before action selection.
- Charges spend their starting turn and resolve at a later owner readiness.
  Manual cancellation spends that later turn and refunds nothing. Reactions
  cost no readiness and are limited to one execution per triggering result.
- Companions, familiars, and Totems remain attached output. An active summon
  continues to replace the player-side actor slot.
- Each strike makes one contact roll. Weapon evasion uses Speed; spell
  accuracy uses Intelligence and spell evasion uses Wisdom plus the existing
  bounded Charisma term. Weapon accuracy also preserves its fitted base,
  proficiency differential, and explicit accuracy modifiers; armor and
  explicit dodge modifiers contribute to weapon evasion. Authored contests
  remain post-contact checks. Always-hit bypasses contact but not resistance
  or immunity.
- The weapon and spell curves are fitted deterministically to the old combined
  hit/dodge distributions with seed 1337 and regularization. Weighted mean
  error must be at most three percentage points and no ordinary cell may
  exceed seven points; failure blocks implementation rather than authorizing
  hand tuning.

### Visibility And Multi-Enemy Contract

- Concealed combatants cannot be selected by single-target hostile actions.
  Hostile damage/control breaks the actor's concealment on commitment even on
  a miss. Defensive, informational, and self-support actions preserve it unless
  explicitly tagged otherwise.
- Area actions include concealed opponents without revealing them. Existing
  Sight sources reveal automatically; area results redact concealed identity.
  Detect spends a turn and checks every concealed foe independently at
  `clamp(25%, 90%, 50% + 2.5% * (Wisdom - 10) + bonuses - concealment)`.
  Success reveals until concealment is reapplied; failure still spends the
  turn.
- Enemy AI Detects when it has no legal hostile target. Otherwise it chooses
  among visible legal targets plus self/area actions, and Defends if nothing
  else is legal. Bosses, trials, and transformations receive no implicit
  exception.
- Default single-target loss is `RETARGET_FOCUS`; charged, delayed, and
  identity-dependent actions can explicitly use `LOCKED`, and area actions use
  `SNAPSHOT_ROSTER`. If no legal retarget exists, the action fails with clear
  diagnostics while retaining its time and resource cost.
- Supported hostile rosters remain capped at two. Enemy area actions use the
  same structured all-opponents result pipeline; the initial player side has
  one active player-or-summon slot.
- Ordinary generation remains singleton until the new model is benchmarked.
  Passing authored floor-3/4 pairs occur 15% of the time behind a default-on
  runtime kill switch. Tutorials, quests, chests, bosses, trials, and scripted
  encounters are excluded. Telemetry records encounter key, roster, timeline
  turns, invalid intents, and resolution outcomes. If no pair passes the
  existing Pilot 3 bands, rollout stays blocked without local tuning. Floor 5
  remains deferred.

### Presentation And Recovery Contract

- Keyboard keys 1-6 activate shortcuts. Empty shortcut slots are inert and
  shortcuts are excluded from keyboard menu traversal; pointer and touch input
  can still activate them directly. The
  Character Menu's Abilities workspace combines the learned Skills and Spells
  catalog with an icon-based, drag-and-drop shortcut editor; All Actions is a
  read-only combat catalog. Mouse and controller navigation provide equivalent
  selection, target, detail, and cancellation operations.
- Weapon Swap always opens the carried-weapon chooser, including when invoked
  from a shortcut. Cancelling the chooser spends no turn; the core action never
  selects an inventory weapon implicitly.
- Ordinary cave paths can contain persistent gathering nodes. Every character
  sees the node overlay, but Druid/Archdruid identify and harvest Acorn, Vine
  Seed, Fungus Spore, and Hemlock Root, while Assassin identifies and harvests
  Deathcap Mushroom. Harvesting is an explicit interaction; unqualified
  characters receive generic unfamiliar-growth feedback. Node state persists
  per save, including legacy Deathcap-node conversion.
- Shortcut references contain an ability slug or existing item serializer
  token. Missing items leave a disabled assignment. Empty slots auto-fill from
  learned active abilities in acquisition order without overwriting a player
  choice; upgrades replace their predecessor in place.
- YAML abilities declare their own slugs. Active Python abilities in the
  player progression catalogs receive validated canonical slugs from their
  unique catalog names; a rename requires an explicit compatibility alias.
- All Actions lists every learned active action and keeps assigned or
  unavailable entries visible with a specific MP, status, equipment, target,
  item-count, or class-resource reason. Passives and reactions remain read-only
  Spellbook categories. Single targets use legal focus and area actions preview
  all affected lanes.
- Keyboard Q/E, lane clicks, and controller LB/RB change focus. Controller
  parity uses D-pad navigation, A confirm, B back, Y for All Actions, and X for
  resource details.
- The HUD combines the current actor with the next six predicted normal actor
  opportunities. Player-side and enemy-side token outlines reuse the established
  blue and red turn colors, while text retains complete meaning without color.
  Defeated actor badges remain through their sprite fade. Up to three prioritized
  class-resource rows are supplied under stable provider keys; extra rows collapse
  behind an accessible `+N` detail entry.
- Encumbrance remains a core player-state rule rather than a frontend-only
  calculation. The shared dungeon/combat HUD presents a text-complete warning,
  and the Character Menu reinforces the same state by coloring the carry-weight
  value red.
- The minimum supported layout remains 1024x720 and the existing two enemy
  lanes remain authoritative. Concealed lanes show only a generic presence.
- Dungeon and paid Inn resting are deferred. Current town auto-heal remains
  unchanged throughout this milestone.

## Implementation Sequence

Each slice updates its owner documentation, avoids unrelated numeric tuning,
and is developed as a short sequential branch from the preceding reviewed
foundation:

1. Decision and characterization: approve all gates and freeze ability,
   contact, singleton, and Pilot 3 evidence.
2. Core contracts: add typed models, save rejection, validators, and temporary
   compatibility adapters without changing combat behavior.
3. Ability migration: migrate all 197 YAML definitions in coherent families,
   shrink the legacy allowlist, switch serialization to slugs, and gate the
   complete taxonomy in CI.
4. Resolution: fit and introduce one-roll contact, concealment/Detect,
   symmetric targeting, retarget behavior, and structured enemy areas.
5. Timeline: replace the actor cycle and migrate charges, forced actions,
   reactions, owner-turn statuses, rounds, logs, and simulator diagnostics.
6. Interface: implement shortcuts, All Actions, availability reasons,
   resources, timeline ribbon, concealed lanes, and controller parity.
7. Evidence and rollout: rerun singleton and Pilot 3 matrices and enable only
   qualifying floor-3/4 pairs at 15% behind the kill switch.
8. Closure: remove internal adapters, update baselines and playtest material,
   and record rest as deferred.

Post-foundation interface polish keeps target focus actor-ID based: hostile
lanes remain directly selectable and expose previous/next focus controls with
keyboard and controller labels. Timeline token colors are stable per hostile
lane, while the player remains blue; these colors are presentation only and do
not alter action legality or engine targeting.

Current slice status:

- Decision and characterization: complete in `8e64224`.
- Core contracts: complete; typed models, v2 registry-backed saves, atomic
  invalid-data rejection, and explicit no-v1-migration behavior are established.
- Ability migration: complete; all 197 definitions have canonical IDs,
  taxonomy, aliases, targeting policy, and registered traits. CI rejects any
  incomplete definition and new saves serialize ability slugs.
- Resolution: complete; one-roll contact, core concealment/Sight/Detect,
  canonical target-loss behavior, symmetric enemy-area results, and concealed
  area-result identity redaction are complete.
- Timeline: complete; virtual readiness owns actor scheduling with
  seeded initial jitter, bounded Luck head starts, encounter-median tempo,
  two-consecutive-turn protection, and owner opportunity round accounting.
  Charges are complete: their pending intent records the starting owner turn,
  cannot resolve or cancel on that same opportunity, preserves its committed
  target through subsequent charge ticks, and refunds nothing on cancellation
  or target loss. Forced actions are complete: canonical intents cannot bypass
  Berserk, charge, Jump, or cancellation decisions, and a cancellation stays
  enforced for its owner opportunity after clearing its charge state. If an
  actor becomes disarmed while a weapon-tagged action is charging, turn
  preparation cancels the pending intent and ability charge before it can be
  forced to release; non-weapon charges are unaffected.
  Reactions now resolve inside their triggering result without advancing
  readiness and cannot re-enter through a counter-result. Statuses now tick
  only at their owner's pre-turn readiness opportunity, including Paladin
  encounter timers. Battle logs record each event's virtual readiness, round,
  actor-turn ID, and scheduled opportunity actor. Simulator results now retain
  a bounded normal-opportunity trace, final actor readiness, monotonic-time
  check, and consecutive-actor diagnostic for deterministic investigation.
- Interface: complete; the Pygame combat surface projects six persisted typed
  shortcut slots as an icon-capable action bar, fixed compact system commands,
  and an All Actions catalog that keeps learned-but-unavailable actions visible
  with an engine-derived reason. The Character Menu Abilities workspace is the
  only shortcut editor. The HUD receives prioritized text-complete class-resource
  rows, active environmental-effect feedback, and a combined current-actor and
  six-token projection of core-owned readiness opportunities; readiness numbers
  remain diagnostic-only.
  Existing concealed enemy lanes retain their generic presence presentation.
  Keyboard menu traversal covers fixed commands rather than shortcut tiles;
  keys 1-6, mouse, and touch directly activate shortcuts. Keyboard/mouse
  operations now have controller parity for navigation, confirmation,
  cancellation, focus, All Actions, and resource details.
- Evidence and rollout: complete; the seed-1337 singleton baseline and all
  three promoted Pilot 3 matrices were regenerated against the completed
  resolution and timeline. No floor-3/4 pair met every existing aggregate
  gate, so `QUALIFIED_PILOT3_PAIR_KEYS` is intentionally empty and ordinary
  generation remains singleton. The default-on rollout kill switch, 15% gate,
  source exclusions, and roster/timeline/intent/resolution telemetry are in
  place for a future evidence-qualified pair; no local balance tuning was made.
- Closure: complete; internal engine, simulator, and Pygame combat consumers use
  `ActionIntent.action_id` and the string execution boundary is removed. The
  regenerated singleton/Pilot 3
  evidence is committed, the playtest queue is rebased onto this baseline, and
  dungeon rest remains deferred by the approved decision.

## Progression Boundary

The flat-level, separate-currency, point-purchased tree system is the current
shipped baseline. All 49 trees were completed after the earlier
progression checkpoint, so that checkpoint is no longer an active plan.

Do not reopen progression as incidental cleanup. A replacement progression
proposal must explicitly decide:

1. whether global levels and separate progression/attribute currencies remain;
2. whether abilities, passives, and promotions share one tree;
3. how learned abilities participate in later class development;
4. how promotions close or carry options forward;
5. which class resources are inherent versus purchased; and
6. how node ownership is serialized and whether local saves must be reset.

State: `Hold Unless Explicitly Promoted`.

## Decision Block Template

Every phase must answer:

```text
Problem:
Current behavior:
Target behavior:
In scope:
Out of scope:
Core owner:
UI surfaces:
Stable IDs and current-save/reset policy:
Failure and fallback behavior:
Automated regression targets:
Focused manual validation:
New simulator or diagnostic evidence:
```

## Milestone Exit Criteria

The foundational refactor milestone is complete when:

- approved core contracts are implemented without unresolved compatibility
  adapters that change gameplay;
- stable identifiers and current-save behavior are validated;
- combat simulator baselines have been regenerated for the new rules;
- the supported combat UI represents every legal action and target state;
- focused automated and manual checks pass for each changed slice; and
- [`playtest/CURRENT.md`](playtest/CURRENT.md) has been rebased onto the new
  gameplay baseline.

## Post-Foundation MP Lock And Combat Ward Correction

The existing Anti-Magic environment is presented as **MP Lock**. Retain the
`anti_magic_active` save/map state and `environment.anti_magic_field` presentation
key at the compatibility boundary; no save reset or map-ID migration is needed.
Silence and MP Lock block MP-consuming abilities, while zero-MP skills and
class-resource techniques remain legal. Shared core checks, enemy selection,
action availability, and Pygame menus must agree. Do not alter readiness costs,
contact curves, or already-committed charge release timing in this correction.

Resist Shadow is usable in combat at its existing 15 MP cost, granting 50%
Shadow resistance for five owner-turn ticks. Its outside-combat cast continues
to grant the existing 100-step exploration ward. It is a combat-active catalog
spell under the immutable `resist_shadow` slug, rather than exploration-only.

### Stun application and refresh prevention

Every stun source uses `Character.apply_stun`, including Shield Ricochet, Bad
Omens, Temporary Stasis, and Polydipsia incapacitation. An active stun cannot
be refreshed, extended, or replaced by another stun. The existing recovery
immunity after expiration remains authoritative. Temporary Stasis must not
reset its timer when stun application is rejected. Retain owner-opportunity
status ticking and readiness scheduling; this correction does not alter stun
lengths or the scheduler.

### Approved enemy balance follow-up

The requested Invisible Stalker correction is an isolated post-refactor balance
change: reduce its base Dexterity, Strength, and Attack and limit its Kidney
Punch setup. Preserve its stealth/critical ambush identity and the shared
contact and readiness contracts. Measurements and the exact changes belong to
`docs/COMBAT_BALANCE_DESIGN_GATES.md`.

### Combat menu navigation

Horizontal keyboard and controller navigation wraps within the bottom combat
command row. Shortcut slots remain directly selectable and do not interrupt
that cycle. Ordinary location option panels retain their compact quarter-screen
height regardless of option count; centered rows and labels fit within that
panel. Tavern patrons instead use stable room hotspots with story-dependent
NPC artwork, mouse selection, and directional keyboard navigation. The tavern
background fills the viewport; nameplates are omitted and unselected portraits
are dimmed while the selected portrait retains its normal brightness. Both paths
retain the shared input-release guard and existing conversation flow.

The Pathfinder base-route revision is authored in the shared manifest; see
`PROMOTION_ABILITY_RULES.md` for the revised joins and Naturalism level gates.

### Counted quest recap presentation

The victory recap snapshots active counted quest objectives before combat
rewards settle and displays only count changes afterward, alongside existing
bounty updates. Completed objectives show their final count; intermediate
stage transitions remain distinct from quests ready for reward. This is a
presentation change and does not alter kill credit, acceptance, or rewards.

Compact location menus use shop-equivalent vertical option spacing. Tavern
conversation titles identify the selected NPC without restoring room nameplates.

### Exploration casting and conjured physical damage

Detect spells expose the existing field-cast flag so the Abilities menu offers
confirmation and applies the usual MP check. Their existing canonical slugs
remain resolvable for versioned saves despite being exploration-only actions.

Conjure Blade remains an MP-costed Arcane spell with Intelligence-based scaling
and spell potency. Its conjured weapon resolves the Physical damage channel
for target resistance/reduction. The casting action remains a spell; its
independent strikes use companion damage events.
This requested channel correction does not retune shared mitigation caps.

Quantity dialogs keep separate tens and ones controls. Typing or keypad input
replaces the selected decimal digit without advancing focus; Backspace/Delete
clears that digit. Input exceeding the caller's stock, affordability, or storage
limit is rejected without changing the other digits. Arrow/wheel controls and
higher digits in existing stacks above 99 remain supported.

The dungeon HUD shows the active Detect family and remaining exploration steps,
updates after movement or replacement, and removes the label on expiry.
Conjure Blade uses the weapon impact visual while retaining its spell action
and Physical damage contract; reflection/status result visuals retain priority.

### Targetable conjurations and temporary blades

Transient helpers share the owner's side without replacing the player-side
actor slot or adding readiness actors. Each follows committed player actions,
including its summoning turn. Capacity defaults to one; the optional level-50
Conjurer passive `plural_conjuration` raises it to two different helpers. A spell
whose helper is already active is unavailable, including core intent validation
and direct cast adapters, before MP, RNG, or an opportunity is spent. At capacity,
a different conjure replaces the oldest active helper; composed descriptions
report capacity and name that replacement. Permanent Xenids retain a separate
one-summon slot; Plural Conjuration does not expand their roster activation.

Conjure Blade occupies one helper slot for 3–6 random player-turn opportunities,
including its first and last strike. Level/Intelligence and spell potency set
its damage at creation; each strike uses Physical mitigation. Inactive helpers
still consume a blade opportunity. Blades clear at battle end, including fleeing.
Ordinary creature helpers retain their existing exploration-step durations.

Each helper has independent HP, status, expiry, and an `Allied` display prefix.
Stable target IDs begin with `ally:conjuration`; subsequent helpers receive
`:2`, `:3`, etc. without RNG draws or ID reuse within an encounter. Enemy
single-opponent choices can target any living allied combatant; typed area casts
include all of them and pay once. Allies are target choices,
not hostile encounter members. Defeat removes the helper without defeating its
owner, granting loot, or advancing permanent summon XP/bonds. The owner remains
available to act. Helper damage/status ticks resolve on owner opportunities.

Persist health, maximum health, and assigned combatant IDs as primitive fields
inside version-2 helper dictionaries. The oldest remains `transient_companion`;
optional `additional_transient_companions` stores the others and defaults to an
empty list in earlier version-2 saves. Runtime Character projections and status
objects remain encounter-local. Old version-2 dictionaries without health
initialize it from owner level while retaining remaining steps. Combat Focus
shows helper identity, HP, and steps/turns rather than XP, including additional
helpers alongside class resource rows. Blades clear independently at battle end.

The capacity increase is an intentional Conjurer power change requiring manual
balance evidence. Existing helper damage/duration numbers, seed-1337 acceptance
thresholds, save schema 2, and singleton ordinary encounter policy are preserved.

Web is skipped by enemy AI when its target is already Prone. Core intent
validation also rejects a stale Web choice without paying MP or consuming an
opportunity, and the authored Web definition cannot extend an existing Prone.
Learned progression node borders are bright white; available remains gold and
unlearned/blocked remains soft gray, including the existing hover-path precedence.

### Dedicated frontend lifecycle follow-up

Combat encounter, decision, and presentation states now run on `ScreenRuntime`.
`BattleEngine` still owns canonical intents, actor/target IDs, legality, contact,
and virtual-readiness scheduling. UI holds consume elapsed presentation time only;
resize/render/resume never resolve another action or award another outcome.
Synchronous slot callbacks choose the result once, then queue the visual reveal
after the engine step and before its next timed hold or decision. Nested action
composers drain effects once in FIFO order. Result flushing does not insert an
extra render-only frame before an impact: HP, logs, and the effect appear together.
Presentation ordering does not change contact, readiness, or action resolution.
Authored application callbacks remain documented compatibility boundaries in the
GUI runtime contract.

### Manual playtest presentation follow-up

Action and post-turn messages precede their matching terminal-member announcements,
including helpers that deal lethal damage on their summoning turn. Victory keeps
its 18-frame death fade and then a 900 ms presentation hold before reward handling.
Player defeat also holds its result for 900 ms before the defeat popup.
These holds affect presentation time only, with no change to virtual readiness or rules.

Ability artwork keys use `ability:<immutable-slug>` across shortcuts and learned
ability surfaces. Passive/non-action records without an action slug use a
name-derived artwork key only; this is not a new action/save identity. The
committed dedicated atlas covers every concrete exported/YAML ability and every
ability node in the progression catalog. Generic stat/talent/promotion categories
and unrevealed icons retain their existing manifest contract. Progression views
resolve and cache dedicated art separately from authored generic category metadata.

Town Esc opens the shared Menu; there is no Menu row among town locations. Settings
children can receive a live background renderer, preserving title/town/dungeon
artwork after native display replacement instead of reusing a stale snapshot.

### Continued manual-playtest UI and quest follow-up

The current typed YAML catalog has 198 definitions after adding Plural Conjuration;
the original 197-definition migration and historical seed-1337 evidence remain intact.

Town C returns directly to Character Menu, sharing dungeon keyboard behavior;
Esc opens the shared Menu without a Character Menu entry. Quest journals clip
description/reward drawing
inside the details panel and scroll it independently of quest selection. Arrows
navigate quests, Page Up/Down and Home/End scroll details, wheel targets the hovered
pane, and the details scrollbar is pointer accessible. Geometry changes clamp the
offset and selecting a different quest resets it; rendering does not mutate quests.

Dedicated ability portraits now compose retained painted source motifs matching
the category, stat, and promotion atlas. Per-ability artwork keys and numbered tier
badges remain; painted secondary motifs distinguish abilities without name
abbreviations. The builder
and source sheet ship as developer inputs, while compact PNG/JSON runtime outputs
remain within the existing asset budget.

Loose Ends requires recovered Chest Locks, with one per opened locked chest and
an optional version-2 tile recovery flag. No save-schema increase or unmarked-save
migration is introduced. The quest integration document owns progress refresh,
legacy opened-chest recovery, and preservation of already-turned-in quest history.
