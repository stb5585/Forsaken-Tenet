# Combat Balance Design Gates

This is the durable combat architecture and balance decision reference. It
documents current behavior, locks current defaults, records report questions,
and gates future combat or balance changes behind explicit one-page specs.

## Provisional encounter duration targets

Frequent combat should resolve quickly. These provisional targets guide
review using scheduled actor opportunities, including those lost to control
or spent on phase transitions.

| Encounter | Target turns |
| --- | ---: |
| Standard enemy | 10–20 |
| Challenging regular enemy | About 20 |
| Minotaur | 15–20 |
| Early campaign boss | 20–30 |
| Mid-campaign boss | 30–40 |
| Late campaign boss | 40–50 |
| Most complex late-game boss | 50–60 |

Investigate normal regular encounters at 100 turns or more. The automated
screen uses 50 turns as the upper threshold for late named bosses and 60 for
the finale, including the Guardian trials.

Record all linked battles, including successful early ordinary fights. Review
wins, defeats, timeouts, draws and scripted transitions as distinct outcomes.
Record elapsed time separately during Pygame playtests. Compare matched
earned and rested copies before modifying production coefficients. Preserve
telegraphs, guard windows, class identity, resource settlement and progression.
Shorter defeats are not a balance improvement. Do not change XP or rewards
solely to improve duration.

### Snake Fang poison protection

Snake Fang and its upgraded variant check the shared Poison status protection
rule before the contact rider. This covers innate immunity and equipped mods
such as the Antidote Pendant and Ribbon Pendant. Poison resistance still
gates the proc and reduces its poison damage.

## Elemental weapon strike damage

An equipped weapon (including natural weapons and off-hand weapons) that
declares an element partitions its existing pre-resistance strike damage:
75% physical base, 25% of the declared element. Untyped weapons remain
100% physical. For example, with 100 pre-resistance damage, no armor and no
other modifiers: neutral resistance yields 100, 50% elemental resistance
yields 87 after truncation, elemental immunity yields 75, physical immunity
alone yields 25, and immunity to both yields zero. A weakness amplifies only
its own share. Resistance above 100% cancels that share instead of healing
on the weapon contact path; spell and separate special-effect resolution
remain unchanged.

Armor, contact, shield/stance mechanics, shared weapon modifiers, critical
hits and damage variance still apply as before to the single combined
strike. Do not issue two hit events or two on-hit proc opportunities. Retain
the weapon's elemental hit classification when the elemental component is
not immune; where it is immune, classify the remaining contact as physical.
Explicit ability damage-type overrides retain precedence. This is a mixed
damage mitigation rule, not a new per-component event ledger or save field.
The same shared fraction informs target-aware readiness scoring; item
inspection and equipment exports expose it.

## Review Baseline

### Combat Architecture

- the `src/core/combat/battle_engine/` package owns UI-agnostic combat flow:
  initiative setup, pre-turn checks, forced actions, action execution,
  companion/Totem/post-turn handling, turn swapping, and battle-end rewards.
- `Character.effects()` in `src/core/character/status.py` remains the public
  status-lifecycle entry point. `status_turn.py` owns the ordered owner-turn
  tick sequence; the adjacent `status_tick_start.py`, `status_tick_damage.py`,
  `status_tick_expiry.py` and `status_tick_recovery.py` own its focused phases.
  - Status ticks happen at the active actor's start of turn. Stasis pauses
    subsequent ticks; Doom, delayed bolts, lethal toxins and a continuing Ice
    Block can stop the remaining sequence.
  - Prone recovery precedes Poison, DOT, persistent afflictions, fractures,
    Hallowed Ground and Bleed. Control expiry, wards/stat effects and transient
    timers follow, then invigoration, Regen and Power Up. Preserve this order,
    including the existing distinction between early-stop hazards and later
    periodic damage that continues through subsequent recovery ticks.
  - `status_lifecycle.py` owns shared effect removal, end-of-combat cleanup
    and class integration hooks; `status_tick_contract.py` defines the
    dependency-inverted hook boundary. Tick phases cannot import class
    implementations directly.
  - Application and stacking rules remain with their existing producers. The
    refactor preserves duration sentinels, post-stun immunity, resource
    arithmetic, event timing, random draws, effect maps and save contracts.
  - A status tick can defeat the active actor before they act.
- Enemies use `action_stack` priority rules in the `src/core/enemies/` package when
  configured, falling back to legacy random action selection otherwise.
  - `ActionPriority` currently supports `HIGH`, `NORMAL`, `LOW`,
    `LOW_HP_ONLY`, and `SKIP` style AI decisions.
  - Enemy combat items are surfaced through `_combat_item_choices()` and used
    through the same BattleEngine item action path as player item use.
- `BattleEngine` supports singleton and explicit one-or-two-enemy encounters.
  Curated pairs remain development-only; ordinary random generation is
  singleton.
- `src/core/combat/actor_cycle.py` owns the authoritative virtual-readiness
  player/enemy timing model. `action_queue.py` remains a bounded compatibility
  helper and does not schedule ordinary combat turns.

### Analytics And Tooling

- `tools/analytics/combat_simulator.py` runs simulated fights through the
  real `BattleEngine`.
- `CombatStats` stores per-fight results including winner, turns, HP remaining,
  damage totals, ability usage, status applications, critical hits, and misses.
- `BalanceReport` exports aggregate win rates, average and median turn counts,
  close-fight and stomp rates, ability usage, status frequency, outliers,
  compact summaries, and JSON payloads.
- `tools/run_balance_suite.py` builds representative class/race/enemy matchups
  and supports tier, level, race, gear, meta-loadout, progression, and race
  delta options.
- The CLI startup path has regression coverage in
  `tests/test_development_tools.py` so stale catalog imports are caught before
  they can block a baseline run.

## Current-Slice Decisions

- Keep existing random-roll mechanics. Do not convert rolls to DnD-style dice
  notation without a promoted combat-balance decision.
- Silence and the dungeon's MP Lock suppress abilities that require MP.
  Zero-MP skills, including Resolve and Oath Conviction techniques, remain
  legal subject to their own equipment, resource, health, and target rules.
  `abilities_suppressed(ability)` provides the shared cost-aware check;
  the no-argument form reports whether a suppression source is active.
  Summons check their actual MP cost. Charging skills retain the existing
  commitment/release rule rather than paying or validating their start cost again.
- Keep current status-tick timing: start-of-turn effect ticks resolve before
  the actor's action, and those ticks may defeat the active actor.
- Keep current shield, Reflect, ignore-defense, resistance, dodge, block, and
  damage-resolution order unchanged until a dedicated combat-resolution spec
  defines a replacement order.
- Keep ordinary random generation singleton. The implemented development pilot
  may run one-or-two-enemy encounters through explicit APIs and override keys.
  Normal pair generation and rosters larger than two remain gated; the approved
  virtual-readiness model remains the ordinary combat timing baseline.
- Keep current experience rules. Class/race-specific level scaling,
  charisma-driven experience, unlockable race/class/level strategy, and
  difficulty-level strategy are deferred.
- Keep numeric balance constants unchanged until simulator reports are generated
  and reviewed.

## Approved encounter-specific tuning — floor three/four

The PR #135 [readiness evidence](history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#authored-combat-readiness)
and owner approval authorize only the following boss adjustments. The aim is
a readable opening, a meaningful response for all classes, and bounded
sustain/control rather than global player, contact, reward, or shop tuning.

| Encounter | Authored base HP | MP | ATK / DEF | Magic / MDEF | DEX | Proficiency |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Optional Cockatrice | 580 → 460 | 99 | 53/48 → 36/31 | 71/62 → 46/41 | 22 → 17 | 3 |
| Required Wendigo | 750 → 440 | 130 → 90 | 64/48 → 22/28 | 71/62 → 44/36 | 22 → 12 | 4 → 2 |
| Required Domingo | 1500 → 750 | 999 → 240 | 92/123 → 38/42 | 135/119 → 62/47 | 50 → 19 | 5 |

Values are constructor inputs, not live resource maxima (CON/INT add to
max HP/MP). Cockatrice's STR is 22 instead of 30; Wendigo's is 22 instead
of 32. Domingo's INT/WIS/CON/CHA are 28/24/24/24 instead of 50/40/45/60.
Other attributes remain unchanged.

- **Cockatrice:** Claw II replaces Claw III, while Dragon Tail and flight
  remain. A once-per-fight Petrifying Gaze replaces immediate Petrify,
  retains its original Stone immunity/pendant checks when unguarded,
  and can be blocked by Defend. Piercing Screech is once per fight with
  two owner-turn Silence rather than permanent Silence. Double Strike is
  low priority. Lapidation's Gorgon Pendant remains a post-fight reward.
- **Wendigo:** replace the Demon Claw II offhand (which can secretly use
  Desoul through its weapon special) with an ordinary Claw; its Bite II
  retains identity and disease behavior with instance damage 18 rather
  than 30. The authored Fire weakness and Ice/Poison/Death protections
  remain. The once-per-fight Wendigo Crushing Blow is a 2× strike, with
  50% one-turn stun on an unguarded hit; Defend avoids stun and the
  ordinary physical guard pipeline reduces its damage. The opening
  provides space to react before other pressure. Terrify, Curse of
  Frailty and Double Strike are each limited to one attempt. Berserk no
  longer removes the player's action choice. Regen uses the basic heal
  coefficient 0.10 and two owner turns, once and only below 55% HP.
  The reduced proficiency addresses a floor-three fight before the
  first player promotion, not a general proficiency rewrite.
- **Domingo:** once-per-fight Focused Photon Sphere replaces immediate
  spam and Doublecast, retaining four independent projectiles with 75%
  of the original coefficient; an active Defend halves that coefficient
  again. Magic Missile II and ordinary attacks remain available.
  Mana Shield II, Boost, Ice Block and Desoul are single-use; Desoul
  becomes a low-priority option below 35% HP. Damage to the shield spends
  the finite mana pool, preserving the advantage of sustained pressure.
  Wizard research starts on witnessing the focus, even if interrupted;
  Astromancer spell learning continues to require a successful release.

Each charged opening is selected on the first eligible enemy action, pays
mana once, then takes two further enemy opportunities to release. Defend
is available in all authored boss rooms; Knight Enchanter's Defensive Release
and Sentinel/Stalwart's Hold the Line retain their class behavior and also
grant ordinary guard during these warnings if it is not already active.
One-turn incapacitation interrupts these particular preparations even when
the status expires during the pre-turn tick. The original shared spells,
Screech, Crushing Blow, player promotions and contact coefficients are
unchanged. Single-use choices and debuff failure cooldowns reset on combat
settlement, including a defeat/retry; the three bosses' charges use the
existing pending-action lifecycle. The combat log retains the explicit
Defend instruction instead of replacing it with the generic charge shorthand.

Liora's narrative, wail, surrender threshold, reward and return to the tavern
are unchanged. See the paired evidence and residual risks in
[encounter counterplay](history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#encounter-specific-balance-and-counterplay).
Manual acceptance remains open.

## Opening-floor progression and combat balance — December 24, 2026

After PR #137, the owner directed the opening-floor balance slice. The linked
baseline had 0/60 Minotaur victories; even independently rested level-five
builds won 0/10, and level-three builds won 0/10 Battle Toad fights. The
changes below are encounter-local or belong to the opening XP and economy
bands, not a global combat-coefficient retune.

- Every ordinary entry-band victory now gives at least 25 XP (the first
  level threshold); the six ranges are Green Slime 28–38, Giant Rat 25–35,
  Goblin 28–38, Bandit 30–40, Skeleton 30–42, and Scarecrow 30–42.
  Ordinary floor-one enemies give 22–52 XP depending on species. Derived
  Goblin2, Bandit2 and Panther2 retain their original experience ranges;
  the shared XP curve and named-boss rewards are unchanged.
- Scarecrow strength 12→8, with one Sleeping Powder attempt. Battle Toad
  STR/DEX/ATK 10/15/11→8/12/6, worn knuckles deal 6 rather than 12 per
  hand, and it retains a single Jump rather than Kidney Punch followed by
  a leap. Panther attack 13→10; Kidney Punch and Disarm are low priority,
  and those and Backstab each have a single attempt. Quasit may still
  transform into a Battle Toad. Player versions, item catalogs and
  shared control effects remain unchanged.
- Minotaur keeps 100 live HP, 250 XP, 200 gold and loot. STR/DEX/ATK/DEF/MDEF
  18/12/24/15/17→14/9/10/10/12; its worn Broadaxe has instance damage 14
  instead of 30. **Minotaur Rush**, a once-per-fight charged 1.8× strike,
  replaces the old combination of immediate Mortal Strike and 2.5× Charge.
  First eligible action warns the player, costs 10 MP once, and two later
  enemy opportunities permit Defend or interruption. Guard uses ordinary
  physical mitigation and prevents the 50% one-turn stun; an unguarded hit
  can stun. Disarm is one low-priority attempt. Shared basic Charge, Mortal
  Strike and Broadaxe remain unchanged.
- Barghest retains its 153 live HP, resistance in hybrid form, 500 XP,
  600 gold, Old Key, and three forms. STR/ATK/DEF/MDEF 22/34/30/32→
  16/10/18/18; proficiency 2→1; hybrid and Direwolf forms use ordinary
  claws (8 primary, 4 offhand instance damage). The Goblin form uses
  worn 10/6 damage weapons and STR/DEX 16/12; Direwolf STR/DEX 16/13.
  These forms keep their identity and distinct equipment. Enfeeble and
  Kidney Punch are single-use; the latter is low priority. The intent
  is endurance with less unavoidable burst, not a shorter HP bar.
- The first floor's dangerous paths and full Red Alert traps select
  Panther, Twisted Dwarf, Battle Toad or Satyr from the stronger band,
  rather than the entire floor-two catalog. Deeper danger bands are
  unchanged; ordinary alerts and forced initiative still work.

The danger-pool decision above records the PR #138 baseline. It is superseded
by the owner-approved [same-floor danger tiers](DUNGEON_WORLD_ENCOUNTER_DESIGN_GATES.md#same-floor-danger-tiers--december-2026):
strong corridors and full Red Alerts now empower local enemies, rather than
importing the next band. No named boss coefficients are changed by that rule.

Owner pacing clarification: historical manual playtesting placed Minotaur at
about level 10 or higher (reassess after this change), Barghest around 20,
Pseudodragon around 25, and Nightmare around 30 (first promotion). The
reductions above were calibrated against the earlier underleveled campaign
arrivals, not against that full progression curve. Reassess them only after
earning the intended-level XP and preparation; check both excessive
difficulty and trivialization, preserve telegraphed counterplay, and do
not restore hard quest level gates or blindly revert the coefficients.
See [the early progression owner contract](QUEST_STORY_INTEGRATION_DESIGN.md#pre-nightmare-promotion-pacing).

The [opening-floor verification](history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#opening-floor-progression-and-combat-balance)
separates rested fixture results from linked resource evidence. The
[starter economy changes](EQUIPMENT_ITEMS_ECONOMY_DESIGN_GATES.md#opening-floor-starter-access--december-2026)
are limited to the regular consumables and access described there.
Manual counterplay and all starting classes remain acceptance requirements.

## Balance Report Plan

Canonical report commands for later validation:

```bash
./.venv/bin/python tools/run_remaining_balance_baseline.py --dry-run
./.venv/bin/python tools/run_remaining_balance_baseline.py
./.venv/bin/python tools/run_balance_suite.py --tier base --level 10 --iters 30 --seed 1337
./.venv/bin/python tools/run_balance_suite.py --tier first --level 20 --iters 30 --seed 1337
./.venv/bin/python tools/run_balance_suite.py --tier second --level 30 --iters 30 --seed 1337
./.venv/bin/python tools/run_balance_suite.py --tier all --level 20 --iters 30 --seed 1337 --races Human Elf "Half Elf" "Half Giant" Gnome Dwarf "Half Orc" --delta --baseline-race Human
```

The wrapper writes timestamped text and JSON summaries under
`reports/balance_baselines/` and includes the deferred
`remaining_improvement_tuning_report()` target list. The report directory is
ignored so local baseline runs do not dirty source control.

Report questions to answer before changing balance values:

- Stat-dump tradeoffs: do high single-stat builds win too reliably, lose too
  sharply, or create obvious dead stats in the representative suite?
- Poison, stun, and crit scaling: do status/control builds create runaway
  outcomes, excessive no-action turns, or too many low-interaction wins?
- PvE outliers: which class/enemy pairs produce extreme win rates, very short
  stomps, long stalls, or repeated draws?
- Enemy item usage after stealing consumables: once a player removes an enemy's
  potion or elixir, does the enemy AI stop selecting that missing item and fall
  back cleanly?
- Race baselines: after class kits stabilize, do race/class restrictions and
  racial stat/resistance packages create acceptable deltas against Human?
- Progression modeling: do `--progression on`, tiered gear, and meta-loadouts
  produce believable late-game approximations before they are used for tuning?

Numeric tuning remains out of scope until the reports above are generated,
saved, and reviewed against actual playtest findings.

### Evasion Modifier Correctness

The Evasion Ring's `Dodge` equipment modifier and the learned Master Monk
`Evasion` skill each contribute 0.10 dodge points to weapon and spell contact;
equipping the ring and learning the skill contributes 0.20 before the existing
defensive modifiers and clamps. These are dodge-input points, not a guarantee
of ten or twenty percentage points of final contact-chance reduction.

The former chained membership comparison prevented either bonus from applying.
The authoritative contact-input builder and legacy dodge calculator now share
the same independent modifier calculation. This restores the existing
coefficient without changing the fitted curves, contact roll count, modifier
ordering or legacy dodge cap. Regression coverage in
`tests/core/test_contact_resolution.py` checks neither, ring alone, skill alone
and both for weapon and spell contact, including actual contact resolution and
the legacy probability calculator.

## Combat Mechanic Failure Boundaries

The 2.2.3 reliability slice (December 15) removes 41 broad exception fallbacks from
selected combat rules and their callers. An unexpected rule failure must reach
the calling resolver with its original exception, rather than report an ordinary
hit, an unmodified damage value, missing talent, or absent reaction.

| Selected path | Failure behavior now enforced |
| --- | --- |
| Mana Shield, Water Totem absorption and Nature Shield orbs | Scaling, absorption and orb-spend failures propagate; Water Totem healing-event failures also propagate. |
| Mage weapon enhancements | Terra Firma scaling, Wind Currents accuracy, Fire Inside crit/consumption and Electrified retaliation do not silently disappear. |
| YAML spells and missiles | Mana-cost calculation, Fire Inside, potency/output/affinity and critical scaling failures propagate through the cast, including nested talent and Threaded Cast hooks. |
| Python Mage spells | Mana Rupture potency/follow-up, Prismatic Cataclysm observation/convergence and Polymorph duration-scaling failures propagate. |
| Mage cast hooks | Demonologist cast processing and progression talent lookups do not substitute a no-effect result when broken. |
| Oath's Judgment / Retribution Shelter | Counter execution and reflected-damage event failures propagate through weapon/spell reduction callers; they cannot consume a reaction and then silently return no counter or unreduced damage. |
| Status and healing | Silent Lucidity eligibility, racial/Lycan healing, purge immunity, stun contests and stun-event emission do not hide implementation or invalid-state errors. |

Existing eligibility guards remain normal behavior: an absent talent, inactive
shield, absent/expired Oath effect, missing weapon, resisted Polymorph or missing
target still uses its authored neutral/rejection result. A character without a
progression tree is not an error merely because the shared talent hook runs.
No success probabilities, multipliers, costs, event ordering, resource spending,
reaction limits, targeting rules or status timing change in the healthy path.

This is a bounded rule-hardening slice, not a transaction or recovery layer.
A late error can follow HP, MP or reaction-state changes already made by the
resolver. It must unwind to the caller instead of continuing combat as if that
result succeeded; this slice does not add rollback, automatic retry, or error
recovery. Preserve existing reaction-scope cleanup when an exception unwinds.

Optional event subscribers retain their existing logged, bounded
`EventDispatchFailure` diagnostics in `events/event_bus.py`; this does not
change that separate observer boundary. Broad catches in other class-kit,
item, economy and presentation paths remain separate audit work. In particular,
this pass does not claim that every combat hook has been migrated.

Regression coverage in `tests/core/test_combat_mechanic_failures.py` injects
both runtime and missing-contract errors at actual damage, cast, status and
counter entry points, and checks malformed purge state and neutral unlearned
mechanics. Existing Mage, nature, Paladin and status tests preserve authored
successful behavior. Validate with:

```bash
./.venv/bin/python -m pytest tests/core/test_combat_mechanic_failures.py -q --tb=short
./.venv/bin/python -m pytest tests/core tests/integration tests/test_data_driven_abilities.py tests/test_balance_tuning.py -q --tb=short
./.venv/bin/python -m ruff check src
```

### Combat progression and companion follow-up (December 22)

The follow-up removes fallback-only catches from the remaining character attack,
contact, defense, stat and spell resolution paths and their selected class-kit,
progression and YAML callers. Mercy, Frozen Armor, shield absorption, Devotion
counters, Resolve/talent checks, damage/critical/reaction events, racial/Paladin
XP, favored-enemy practice and companion bond evolution no longer substitute a
neutral result when their rule fails. Data-driven ability effect dispatch no
longer skips an effect after an unexpected exception. Unsupported targets and
absent talents/effects retain explicit eligibility or neutral behavior. The
EventBus's logged, bounded subscriber isolation remains unchanged.

Reconstruct a tamed familiar before publishing its roster state and familiar
reference. A failed reconstruction must not report a successful rename, switch,
release, load or tame; failed taming does not defeat the target. Constructor
signature binding selects the supported argument shape without retrying a
constructor-internal TypeError. Preserve the existing deterministic seed and
RNG restoration, inactive/unknown-companion handling and save format.

The regression audit exposed three hidden defects: Death contests now use the
enemy catalog's boss predicate rather than a broken package import; Inspect
explicitly handles a target without the enemy inspection interface; Slot Machine
Speed outcomes use Dexterity (the base Speed stat) rather than a nonexistent
Combat.speed field. Other stat scaling, event ordering and healthy-path balance
remain unchanged.

This does not add general rollback or automatic recovery: a late combat rule
failure may follow already-committed resources or reactions. Individual effect
implementations, other class/economy/exploration paths, normalization and
presentation remain outside the exhaustive scope of this slice. See
[the execution plan](exec-plans/active/2026-12-22-combat-exception-boundaries.md)
for verification and handoff.

## Combat Counterplay Feedback

The player-facing Cleanse description in combat lists the currently active
status entries the cast would clear, including an empty-state message.
The player's selection remains available when legal. Enemy combat labels
identify elemental absorption (resistance above 100%),
using the existing Sight rules. For example, a Unicorn absorbs the Holy
rider from Smite. The weapon hit and the Holy rider resolve separately.

## Enemy Ability Prerequisites

Enemy priority, legacy, and fallback candidate pools share deterministic
relevance checks keyed by immutable ability slugs. These selection checks do
not spend resources, roll success chances, or impose new player restrictions.

- Cleanse requires an active ailment that it actually removes. Beneficial
  statuses, physical injuries, stat debuffs, and damage-over-time effects alone
  do not qualify. Nightmare Fuel requires active Sleep with remaining duration.
- Dispel requires a positive stat modifier or an active magic effect on its
  removal list. Authored narrower conditions, including Jester's stat-only
  preference, still apply.
- Mana Drain requires MP on the opponent, even if the caster's MP is full.
  Gold Toss checks its private spending pool when present, otherwise ordinary
  gold. Steal and Consume Item require inventory or gold on the opponent.
  Destroy Metal shares the effect's item eligibility predicate, including its
  exclusions for ultimate and zero-rarity items.
- Mana Shield requires its authored effect activation cost and is not selected
  merely to toggle an active shield off. Shield Slam requires an equipped shield;
  Disarm requires a disarmable weapon that is not already disarmed.
- Surface requires the actor to be underground; Tunnel cannot be selected again
  while underground. Shapeshift respects moonlight suppression and its existing
  cooldown. Mirror Image, Reflect, and Resist Shadow wait for their existing
  effect to expire before recasting.
- Existing ability availability hooks and configured incapacitation requirements
  apply in every candidate pool. Full-health direct healing remains excluded
  even when a priority stack falls back to ordinary selection.

Damage-bearing actions retain their useful primary effect: Mug remains eligible
without loot, and Health/Mana Drain remains eligible against an opponent with
health but no MP. Existing Regen setup/refresh preferences, action weights,
numeric costs, and combat success rolls are preserved. Already committed charged
releases keep their existing continuation behavior.

Regression coverage: `tests/core/test_enemy_action_conditions.py` and
`tests/core/test_enemy_priority.py`.

## December 14, 2026 Enemy AI Findings

Status: `Evidence Recorded — Numeric Tuning Not Yet Approved`

The prerequisite fix leaves most historical matchups unchanged but substantially
increases pressure in specific encounters. Prioritize Wayward Priest, then War
Turtle; review early Mimic and Night Hag separately. Preserve the relevance
checks when proposing tuning. No numeric balance changes accompany this fix.

All cases below use Human reference builds and matched seeds starting at 1337.
Win rates are player wins; changes are percentage points, not relative percent.

| Matchup | Successful paired seeds | Before → after | Change |
| --- | ---: | ---: | ---: |
| Level 10 Footpad / Wayward Priest | 100 | 79% → 39% | -40 pp |
| Level 20 Warrior / War Turtle | 100 | 91% → 66% | -25 pp |
| Level 10 Pathfinder / Mimic | 100 | 12% → 2% | -10 pp |
| Level 10 Mage / Mimic | 200 | 32.5% → 26.5% | -6 pp |
| Level 20 Pathfinder / Night Hag | 100 | 88% → 80% | -8 pp |

Priest attribution runs isolate the two checks: original AI won 79/100 player
fights, ward repetition filtering alone 69/100, irrelevant Cleanse filtering
alone 56/100, and both 39/100. Cleanse casts fell from 122 to zero while Holy II
rose from 136 to 287 and Heal II from 105 to 218. Event-recorded incoming damage
rose from 144.49 to 267.18 per fight. War Turtle Reflect casts fell from 247 to
185, Headbutt rose from 256 to 377, and incoming damage rose from 272.66 to
352.58. This supports reviewing offensive pressure and resource/cadence tradeoffs.
Mimic attacks after exhausting its Gold Toss pool; Night Hag avoids Nightmare
Fuel on awake targets and retains MP for useful actions.

The broad screen covered all 49 classes × 23 stock singleton enemies, eight
seeds each, with 9,013 successful paired fights per side. Three identical
pre-existing actor-cycle failures per side were excluded, never counted as
losses. Of 1,127 matchups, 999 had identical captured outcomes. Historical tier
win rates changed by -0.33 pp (base), -0.82 pp (first), and -0.14 pp (second).
These aggregate reference-build rates are not campaign difficulty estimates.
The identical `Actor cycle has no valid actors.` failures were level-20
Assassin/Necromancer (seed 1344), Conjurer/Mimic (1337), and Thief/Necromancer
(1344); track these as simulator defects separately from difficulty.

The documented level-10/20/30 tier presets are historical regression profiles;
first and second promotions actually unlock at global levels 30 and 60. Large
synthetic Diviner/Mimic and Arcane Trickster/Night Hag drops did not recur as
win-rate drops at their unlock levels (2% → 4% and 100% → 100%, respectively,
100 seeds). Do not tune promoted classes using below-unlock results alone.

The stock suite omits Human Demonologist and Shadowcaster through stale second
promotion race lists; separate runtime-rule captures filled those rows. Legacy
standard-library effect RNG also needs explicit per-battle seeding. The current
stock incoming-damage and consumable counters are unreliable; the study used
passively recorded damage events and drew no conclusions from consumable counts.
Direct HP changes without events, automatic player policy, and the simulator's
200-opportunity cap limit extrapolation. No new failing seed/matchups appeared.

The [full study](history/balance/2026-12-14-enemy-ai/REPORT.md),
[confirmation data](history/balance/2026-12-14-enemy-ai/confirmed_matchups.csv),
and [source provenance](history/balance/2026-12-14-enemy-ai/experiment_metadata.json)
are committed. Full raw local reports and command manifests remain ignored under
`reports/balance_baselines/20261214_enemy_ai/`.
[Balance tooling](BALANCE_TOOLING.md) documents reusable capture and paired
comparison commands. Next: manually check the floor-3 Priest route and Turtle
encounters with representative equipment before promoting any numeric spec.

## Existing Balance Requirements And Target Register

These predate the AI study and remain open unless their owner says otherwise.
They are evidence requirements and intended outcomes, not approved new constants.

| Target | Existing requirement / next evidence | Owner |
| --- | --- | --- |
| Early Footpad | Check high damage versus fragility; no blanket damage/defense/stealth nerf. | Remaining tuning gates below |
| Poison, multi-strike, Enfeeble, Dilong | Compare named sources, immunity/duration, per-hit accounting, application rates, and grounded Earth semantics before changing shared curves. | Remaining tuning gates below |
| Ironwall Revenge / Repercussion; Resolve / Burst | Measure reliability, area output, resource generation and spend costs. | [Roadmap watch items](DEVELOPMENT_ROADMAP.md#watch-items) |
| Race/class and stat-dump deltas | Compare Human controls, restrictions, dead stats, and extreme builds with progression/gear recorded. | Balance report plan above |
| Class meters | Watch if a payoff usually cannot occur within three eligible ordinary fights, stays capped, or repeats without meaningful cost. | [Class-kit thresholds](CLASS_KIT_DESIGN_GATES.md#class-kit-balance-thresholds) |
| Rings and action economy | Preservation must smooth rather than become mandatory; watch bonus output exceeding direct actions and low-input wins. Repeatable preservation or autonomous win loops require a spec. | [Class-kit gates](CLASS_KIT_DESIGN_GATES.md) |
| Class progression cadence | Preserve the existing track-specific milestone/cadence references; record meter, ring and event evidence rather than treating them as universal numeric targets. | [Class-kit pacing reference](CLASS_KIT_DESIGN_GATES.md) |
| Barghest | Intended-tier review increases live HP to 285, restores form-specific actions, retains rewards and all three forms; manual duration and counterplay acceptance remain open. | [Playtest findings](DEVELOPMENT_ROADMAP.md#playtest-findings) |
| Aboleth / caster stalls | Earlier 8-seed level-30 Crusader 8/8 versus Wizard/Warlock 0/8 needs representative reachable builds and long-fight inspection. | [Roadmap](DEVELOPMENT_ROADMAP.md) |
| Ordinary drops and Bounty restock | Protect early consumables, quest/guaranteed sources and useful optional Steal/luck; collect drop/restock evidence before changing rates or prices. | [Economy gates](EQUIPMENT_ITEMS_ECONOMY_DESIGN_GATES.md#ordinary-drop-rate-tuning), roadmap |
| Leveling choke points | Measure class arrival levels and XP gaps, especially early floor 3, before adding zones, quests or XP changes to reduce grinding. | [Roadmap world expansion](DEVELOPMENT_ROADMAP.md#world-expansion-at-progression-choke-points) |
| Shop opening and starter access | Approve starter access, route guidance and class equipment needs before changing stock or opening gates. | [Economy gates](EQUIPMENT_ITEMS_ECONOMY_DESIGN_GATES.md) |
| Ordinary enemy pairs | Future approved candidates need 55–75% player wins, 1.25–2.0× harder-singleton turns, 20–60% median winning HP, no invalid intents or capped loops. None currently qualify; ordinary generation stays singleton. | [Multi-enemy gate](MULTI_ENEMY_FUTURE_GATE.md) |
| Contact, timing, recovery costs | Preserve seed-1337 contact weighted mean error ≤3 pp and ordinary-cell maximum error ≤7 pp, tempo bounds and two-turn protection; separate numeric tuning from structural changes. Future ability recovery needs explicit slug-specific costs and timeline/log support. | [Contact contract](CONTACT_MODEL_CONTRACT.md), [foundation plan](FOUNDATIONAL_REFACTOR_PLAN.md), recovery gate below |

Every tuning proposal still needs manual evidence and a one-page spec naming the
problem, playable builds, target behavior, exact constants/triggers, regressions,
simulator commands and manual checks. The AI results supply evidence for that
process; they do not approve a blanket enemy nerf or a new universal win target.

## Remaining Improvement Tuning Gates

Status: `Evidence Required`

The following tuning ideas are known watch items, not implementation-ready
tasks. Before changing any numbers, run
`./.venv/bin/python tools/run_remaining_balance_baseline.py` and review the
`remaining_improvement_tuning_report()` payload alongside manual playtest notes.

- Footpad early-level damage and survivability: watch whether Footpads hit too
  hard while remaining too fragile, especially before lower dungeon-level
  scaling smooths out. Do not nerf damage, defense, Evasive Guard, stealth
  skills, or enemy matchups without a focused evidence row.
- Poison consistency: compare `Poison Dart`, `Poison Breath`, `Poison Strike`,
  `Hex`, enemy poison sources, resistance, immunity, duration, and tick-damage
  outcomes. Do not normalize poison globally without preserving named ability
  identity.
- Multi-strike accuracy: progressively lower accuracy only if simulator and
  manual evidence show multi-hit skills are outperforming single-hit peers
  without enough miss risk. The spec must name affected skills and whether
  accuracy decays per extra hit, per target, or per repeated use.
- Enfeeble baseline: application chance is `70% + 2%` per point of caster
  Intelligence minus target Constitution, clamped to `20-95%`. A hit lowers
  base Attack and Defense by `20%` for four turns. Further tuning still requires
  application-rate, duration, and enemy-priority evidence for both sides.
- Dilong damage: after the Earth/flying correction, use focused combat evidence
  before changing Dilong's physical attack, Earth Maw, or the global physical
  damage curve. Flying targets are not blanket immune to Earth; only grounded
  Earth spells such as `Tremor`, `Mudslide`, and `Earthquake` miss flying
  targets.

## Class-Kit Threshold Use

`docs/CLASS_KIT_DESIGN_GATES.md` owns the class-kit balance thresholds for
promotion meters, ring preservation, and action-economy loops. Those thresholds
are watch-first evidence gates. A `Watch` or `Tuning Gate` finding should record
manual observations, simulator payloads, class/race/enemy matchup, level,
gear/loadout, ring state, and relevant `class_kit_events` or
`action_economy_events` counts before any tuning is proposed.

Threshold findings do not authorize immediate numeric changes. Numeric tuning
still requires a promoted one-page balance spec that states the observed
problem, affected class tracks, target behavior, exact constants or trigger
rules to change, regression coverage, simulator commands, and manual playtest
checks.

## Deferred One-Page Spec Gates

Each item below needs a one-page spec before implementation. Each spec must
define current behavior, target behavior, UI text/surfaces, current-save/reset
behavior, tests, and balance assumptions.

### Ability And Menu Ergonomics

The foundational action-interface spec now lives in
`FOUNDATIONAL_REFACTOR_PLAN.md`. It owns the shortcut bar, active/passive
separation, action cancellation, class-resource presentation, and compatibility
requirements. The smaller follow-ups below remain independent gates.

- Spell and skill sorting, including mana-cost ordering and broader action menu
  ordering beyond current `Runic Boost` insertion.
- Status-gated skill visibility and messaging.
- Out-of-combat timed buffs/debuffs.
- Monk/Master Monk bare-handed skill support and attack bonuses.
- Polearm Mastery as a future quest/item-unlock hook. Do not wire it without a
  trigger, reward source, UI text, and balance decision.

### Ability Reworks

- Wind eject effects and reward handling.
- Elemental attack spell secondary-effect parity. Fire, Ice, Electric, Water,
  Wind, and Earth attack lines have baseline secondary effects; future tuning
  needs a promoted spec before changing family-wide proc identities or rates.
  The spec should define current named exceptions, target proc identities,
  status/immunity behavior, boss boundaries, combat-log text, simulator impact,
  and regression coverage.
  Current Earth/flying semantics: flying is not blanket Earth immunity; only
  ground-contact Earth spells such as `Tremor`, `Mudslide`, and `Earthquake`
  should fail against flying targets, while non-grounded Earth damage such as
  `Sandstorm` remains valid.
- Absorb Essence rework.
- Mana-percentage damage abilities.
- Prismatic Rays.
- Throw inventory-item ability.
- Magic-stat success scaling.
- Low-stat-benefit abilities or effects. A promoted spec must name the affected
  abilities/effects, define exact scaling rules and caps, explain whether the
  benefit rewards a low actor stat, a low target stat, or a stat gap, and
  include simulator/playtest evidence. The spec must also update
  `docs/CLASS_STAT_PRIORITIES.md` if it changes the current stat-priority
  guidance.
- Always-hit spell flags. A promoted spec must define resistance behavior,
  boss-immunity boundaries, UI text, combat log text, and regression tests.

### Combat Semantics

The foundational combat decisions in `FOUNDATIONAL_REFACTOR_PLAN.md` are live:
bounded virtual-time readiness, one fitted contact roll, owner-turn effects,
core concealment and Detect, actor-relative target scopes, and default focus
retargeting. Preserve those formulas and semantics unless a separately approved
spec changes them; numeric tuning remains separately gated.

- DnD-style dice roll conversion.
- Charisma or alternate-stat experience modifiers.
- Silence edge cases beyond current `abilities_suppressed()` behavior.
- Nightmare has encounter-local flight phases: two active airborne attack
  opportunities, a landing opportunity without an attack, three grounded
  attack opportunities, and a takeoff opportunity without an attack.
  Grounded physical resistance is
  25% instead of 50%; Earth attacks can connect, Stomp is ground-only and
  Sleep/Nightmare Fuel are airborne-only. Incapacitation pauses the cycle.
  Flight transitions run without text announcements. A dedicated visual
  indicator is future presentation work.
  Fire immunity, ice weakness, tier and 432 live HP remain unchanged.
  General flight behavior for other creatures remains deferred.
  See [intended-tier review](history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#intended-tier-encounter-review).
- Whether status ticks should continue after enemy defeat in any future
  multi-actor flow.
- Ignore-defense semantics and shield/Reflect/damage-resolution order.
- Attack of Opportunity. Candidate triggers include picking up a weapon,
  standing from Prone, and charging a skill, but no trigger is implementation
  ready until a promoted spec defines action timing, eligible actors, dodge or
  mitigation rules, UI/log text, simulator impact, and regression coverage.
- Unlockable races, unlockable classes, level caps, and difficulty tiers.

### Ability-Specific Turn Recovery — Planned Improvement

Review powerful abilities for an explicit recovery cost that delays the user's
next readiness opportunity. Choosing a heavier action should be able to trade
power for turn frequency under the shipped Speed-based scheduler. This is a
future balance slice; no ability costs or Speed values change in this fix.

Prefer an action-specific readiness cost over changing the actor's Speed stat:
Speed also contributes to evasion, and a recovery penalty should affect when the
actor acts again without implicitly changing contact odds. Standard actions
currently cost 100 readiness units, divided by current bounded tempo. A future
spec must name the affected immutable ability slugs and define each cost,
including charge start/release, cancellation, failure, item, reaction, summon,
and forced-action behavior. Delays must be core-owned and reflected in timeline
previews, combat logs, and player-facing descriptions.

Preserve the encounter-start median, tempo bounds, and two-consecutive-turn
protection. Validate costs with deterministic scheduler and simulator tests,
then compare seed-1337 class and encounter reports before shipping numeric
changes. UI animation pauses remain independent of gameplay readiness.

### Architecture Expansions

- Multi-enemy combat has an implemented development pilot. Its post-refactor
  rebenchmark qualified no ordinary pair; floor 5, ordinary generation, and
  rosters larger than two remain gated in `MULTI_ENEMY_FUTURE_GATE.md` and
  `FOUNDATIONAL_REFACTOR_PLAN.md`.
- Unbounded or multi-action speed-stack extensions remain a spec gate. They
  must not replace the shipped virtual-readiness timing, two-consecutive-turn
  protection, UI messaging, simulator diagnostics, or save compatibility by
  inference.

## Validation

Docs-only spec changes should run:

```bash
rg -n "COMBAT_BALANCE_DESIGN_GATES|Combat Balance Design Gates|Needs Exploration|Needs Design Decision" docs README.md
git diff --check
```

Focused exploratory tests are optional unless executable examples or simulator
behavior are changed:

```bash
./.venv/bin/python -m pytest tests/core/test_combat_simulator.py tests/core/test_combat_simulator_advanced.py
```

## Combat Log Presentation — Planned Follow-Up

Revisit combat logging to combine adjacent messages from one action into a
concise, readable result when the meaning remains complete. For example,
`Hero uses Double Strike` followed by a miss can become `Hero uses Double
Strike, but it misses.` A successful action can combine its damage and applied
status into one sentence instead of repeating the actor and ability on several
lines. Distinguish individual strikes and separate targets when needed.

Keep structured combat events, action IDs, actor/target IDs, readiness stamps,
and debug battle exports intact. Condense the player-facing projection, retain
important costs, immunity, resistance, charge, and status information, and test
misses, multi-strikes, reactions, concealed targets, and area results before
changing formatting. This entry records future work; it does not merge combat
log messages in the current fix.

## Invisible Stalker: Targeted Ambush Balance Correction

Reduce Dexterity from 29 to 23, Strength from 19 to 17, and base Attack from
21 to 18. Kidney Punch uses normal priority and is selectable once per
encounter. Preserve invisibility, Sight, both Shadow-element Invisible Blades,
critical-hit stun procs, opportunistic Backstab, Piercing Strike, and Smoke
Screen. These are explicit enemy balance changes, separate from the contact
model and readiness scheduler; shared abilities and weapons are unchanged.

A seed-1337 sample of 1,000 ordinary dual-blade attacks against the same
level-25 Warrior with Chain Mail, Sight, and no Shadow resistance measured
52.690 damage per action before and 48.344 after (about 8% lower). Multiplying
by effective Speed gives a relative ordinary-attack pressure reduction of
about 27%. This is a fixed-defender comparison, not universal battle DPS or
win-rate evidence, and excludes skill selection and the new stun-setup limit.
The regression test preserves the old stats as a counterfactual, checks reduced
attack pressure, and verifies that the enemy retains its ambush tools. Runtime
AI coverage checks that Kidney Punch cannot be selected twice.

## Parry Calculation Clarification

Parry currently has no cap based on the defender's weapon or incoming weapon
size. Without a shield, base success probability is
`clamp(0.25 + (Dexterity - 10) * 0.03, 0.10, 0.85)`, with explicit class/talent
bonuses capped at 0.95. A successful Parry has a 20% full-deflection branch;
otherwise it removes a uniformly chosen 50–85% of the incoming strike damage,
rounded down (minimum one point). Thus an unbuffed 23-Dexterity Invisible
Stalker has a 64% Parry chance and can fully deflect a 120+ damage two-handed
strike. Weapon handedness does not change this calculation. This documents
and regression-tests existing behavior; it does not rebalance shared Parry.


## Campaign combat readiness (floor three/four)

The [120 matched authored-room probes](history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#authored-combat-readiness)
use real public stock, earned quest rewards, and an opt-in tactical policy.
They correct two defects without tuning coefficients: Liora's combat
state and scripted surrender path, plus instant-kill checks ignoring
existing status protection. They also capture pre-settlement HP/MP.
The combined reward route still yielded no sampled victories over
Cockatrice, Wendigo or Domingo, even on independently rested prepared
characters; Liora resolved in nine of ten tactical probes.
One Wendigo run capped rather than dying.

**Needs design decision:** prioritize the mandatory Wendigo and Domingo
encounters. Verify access to class-appropriate damage, sustain, defensive
responses, and status counters; then separately review targeted encounter
AI/stat adjustments if needed. Cockatrice is optional and its protection
reward follows victory. Do not conflate its optional difficulty with
mandatory campaign closure. Retain Liora's wail and recovery. No combat
coefficient change has been authorized by this readiness study.
See the linked evidence for the purchase-replay deficit, sample limits,
and remaining manual/linked-route verification work.

### Floor-three/four intended-tier follow-up

The [owner level targets](QUEST_STORY_INTEGRATION_DESIGN.md#campaign-level-and-optional-progression-targets)
supersede underleveled arrival as a tuning reference. The [measured review](history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#floor-three-intended-tier-and-xp-curve-investigation)
shows Cockatrice 48/48 rested at level 35, Wendigo 36/48 at 40, Jester
5/48 at 45 and Iron Golem 4/48 at 50 with the same assigned 5,000 gold.
This is the **pre-counterplay baseline**. More gold alone did not solve
either; a single-use Jester Gold Toss control did not improve results, and
disabling Iron Golem recovery alone did not suffice.

**Implemented encounter-specific follow-up:** both bosses now advance their
phases on active enemy opportunities with one-turn warnings and a spent
transition opportunity, rather than on incoming player actions. Jester
retains all five adaptive masks, sprite/technique tables, 1,138 live HP
and reward; charisma is 70 instead of 99, Silence can be attempted once
and lasts three status ticks, blue Regen is one attempt at 10% for two
ticks, and mask-owned defensive effects end on departure. Other signature
tricks are limited to once per visit; Gold Toss retains its separate
encounter budget. Mirror Image II is correctly resolved. The Iron Golem
retains 1,250 HP and its sealed stats/equipment, elemental weaknesses and
loot. Two sealed opportunities precede a three-opportunity vent window:
the force field is disabled, physical resistance falls from 50% to zero,
base DEF/MDEF drop by 20, base attack drops by 20 and the ordinary Laser
replaces Laser II; Crush and Triple Strike are withheld while venting.
Goad is once per encounter and Triple Strike once per sealed cycle.
At 10% HP the Golem can spend two opportunities on a single, telegraphed
repair sequence (at most 187 HP) followed by venting. Control delays phase
progress; it cannot cause a repeated heal. No global damage/status or
shared ability/item definition changes.

The [new comparison](history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#jester-and-iron-golem-counterplay)
measures Jester 21/48 at 45 and Iron Golem 38/48 at 50 under the same
rested budget. The optional encounter remains challenging; both require
manual acceptance, especially class-specific play and resources.

A separate correctness regression fixes owner-turn damage text being
misinterpreted as Crusader shield expiration. The status tick now
records the specific transient damage amount, and pre-turn consumes it
once; unrelated owner damage must not hurt an opponent.


### Funhouse token Mimics

Token chests use a distinct encounter profile: floor-four baseline and at
most progression tier five (level 41–50). Delaying the optional detour beyond
50 does not make its four required fights scale indefinitely. Each can attempt
Lick, Gold Toss and Slot Machine once per encounter; the remainder of its
opportunities are normal attacks. Lick's control is three ticks, except Doom
(six ticks); poison remains 5% maximum HP per tick. Modern Slot Machine pair
outcomes are limited to three ticks (six for Doom), at most 8% maximum HP
per damage-over-time tick and at most 50% of base stat for stat increases.
Existing longer effects are not shortened. The card draw, luck reversals,
immunities, countermeasures and rewards remain live. The ordinary chest
Mimic and other users of Lick/Slot Machine keep their original rules.
The Funhouse Copycat mirrors combat actions. Exploration-only abilities
such as Detect Animal are excluded from its copy pool.

### Behemoth death reaction settlement

Players discover the death reaction when it occurs in combat. Do not add
advance notifications that reveal hidden enemy reactions or vulnerabilities.

Behemoth's existing death-only Meteor is a single 60% opportunity, not a
separate roll for both generic post-action effects and the late-death
check. The reaction identity must be shared when the lethal hit has
already occurred; the late-death path still handles delayed lethal damage.
Chance, damage, eligibility and rewards are not retuned. If the reaction
also kills the last allied actor, the fixed actor scheduler must not
schedule a nonexistent next opportunity; terminal settlement owns
defeat and grants no victory rewards. The scheduler still rejects
an empty actor set during an active encounter.

The Pygame singleton lethal-hit branch for Behemoth runs the shared
post-turn processing before choosing the victory or defeat screen. The
scripted Pygame replay uses a lethal True Strike and observes one Meteor,
then defeat with zero combat rewards. Ordinary manual verification still
covers a surviving character and the visibility of the Meteor during the
enemy's death animation.

### Ordinary floor-five counterplay

Fear's positive duration expires on owner turns, including the final
forfeited opportunity; indefinite Fear is not implicitly shortened. This is
a shared lifecycle correction, not an encounter stat adjustment. The three
ordinary encounters use instance-local Terrify (one attempt, two owner ticks,
no critical duration extension and no refresh of active Fear). The ordinary
Terrify factory and other users retain their authored duration and contests.

- **Brain Gorger:** one Mana Shield attempt per encounter. Dispel or depleting
  the shield's mana ends the ward for the remainder of that encounter. Keep
  its activation cost, redirection, Brain Gorge and elemental defenses.
- **Beholder:** one Focused Disintegrate attempt, with an initial commitment
  and two later active enemy opportunities. The charge locks its target,
  warns and exposes a persistent phase/countdown; legal interrupts can
  cancel it. Scheduled player opportunities before release can still be
  consumed by existing Fear; retain this residual control/gear interaction
  for targeted human acceptance. Defend protects against instant death and halves fallback
  damage, not all damage. Ice Block, Death immunity and the unguarded
  disintegration contest remain meaningful. Ordinary Disintegrate is
  unchanged; a canceled attempt is spent.
- **Merzhin (optional Cambion):** one Focused Disintegrate attempt with the
  same guard, interruption and two active-opportunity charge as the Beholder.
  The phase label identifies the forming spell. Retain the arcane spell kit,
  Mana Shield, reward, stats and maze MP Lock. Immediate unguardable
  Disintegrate was lethal on the first action even with rested resources;
  two matched earned routes now win, return and settle. This is not
  evidence of all classes being ready at the level-60 target. The next
  matched level-60 review bounds Boost, Mirror Image, Mana Shield and
  Photon Sphere to one attempt each per encounter. Surviving the burst or
  removing a defense now creates a lasting opportunity; Magic Missile,
  Ruin and Attack remain repeatable, and all stats, rewards and realm
  mechanics are unchanged. The guardable Disintegrate contract remains.
- **Lich:** Desoul is a single, low-priority desperation attempt below 35%
  HP (not a charged skill); Ice Block is a single two-owner-tick recovery
  attempt available below 35% HP or 15% MP, with higher priority below
  10%. Each tick caps restoration to 15% of maximum HP and MP before
  ordinary healing modifiers. The reforming phase remains visible, and
  normal Ice Block users are unchanged. Preserve the Phylactery reward.

Keep the encounters dangerous through ordinary attacks, resource pressure,
status contests and resistances. Do not change enemy HP, damage stats, XP
or rewards to force a route completion. In particular, the optional
four-token Funhouse and level benchmarks are not changed by this slice.

### Red Dragon and Cerberus (post-PR 151)

- Red Dragon: base HP 1900 → 1450, MP 500 → 300, attack 118 → 82,
  defense 124 → 100, magic 96 → 68, magic defense 148 → 115,
  dexterity 32 → 22. Only the boss uses the telegraphed breath/ground cycle;
  grounded defense and magic defense are 50, with ice/water weakness and
  normal physical/earth resistance. Guard halves the breath's raw damage;
  legal interruption also spends the charge. Five active enemy opportunities
  in the grounded phase. The flight transitions run without announcements,
  and no new breath charge starts while grounded.
  One Regen (6% base coefficient, two ticks), Doublecast and Mortal Strike
  per encounter. Keep the transformation's original equipment and abilities.
- Cerberus: base HP 2500 → 1800, MP 500 → 280, attack 151 → 88,
  defense 142 → 100, magic 108 → 86, magic defense 132 → 100,
  dexterity 38 → 25. Hot armor 26, retaliatory fire capped at 18;
  cooled armor 10, no reactive fire, defense/magic defense 52 and
  normal physical resistance with ice/holy weaknesses. Three-Headed Maul
  is a two-opportunity telegraph with guardable stun and damage. A release
  or legal interruption opens five active recovery opportunities, then
  a warning and reignition. One Regen (5% base coefficient, two ticks),
  Shell and one-turn Trip per encounter.

Keep the stated level 60/70 targets and all encounter rewards intact.
These values apply only to the named bosses; earlier encounter tuning gates
and shared skills are unchanged.

### Triangulus Echo (post-PR 152)

Preserve the choice, no-reward/retry semantics, base HP 900, MP 260 and
poison immunity. The fixed identity has two active enemy opportunities,
followed by a telegraphed transition (no attack) to five active fractured
opportunities; the return transition also forfeits the attack. Stun does
not advance the counter. Fixed attack/defense/magic/magic defense are
74/68/72/68; fractured values are 56/35/54/35. Every non-poison damage type
has -15% resistance during exposure (fixed physical 25%, other elements
15%). Set encounter proficiency to 7 rather than 38 and limit Ruin to one
use per fight. No shared spell, Infinitas Echo or ordinary boss changes.
Keep manual acceptance open, especially faster martial wins and
cross-class resource pressure.


### Infinitas, Reflection and ordinary true-final Vesperion (post-PR 153)

Keep the Guardian choices, no-reward trials, retry behavior, false-final
threshold/three-turn transition and all six relic counters. The stage-80
reference stays unchanged; these are encounter-local ratings, not player
levels or promotion requirements.

- Infinitas Echo: HP/MP unchanged (before Constitution/Wisdom adjustments,
  1100/260), proficiency 38 → 7, one Ruin. Three active enduring opportunities
  (attack/defense/magic/magic defense 76/74/76/72), a forfeited transition,
  five broken-loop opportunities (55/37/52/37, -15% non-poison resistance),
  and a forfeited return. Enduring resistance, including Holy 25%, is restored.
  No automatic HP recovery or resource gift.
- Reflection: preserve player HP/MP scaling, class/profile identity and
  original martial/mystic/hybrid action preferences. Base ratings
  80/68/84/68; mirror 60% of the player's raw combat ratings within a 95
  cap (also cap the mystic magic bonus). Proficiency 40 → 7. Ruin and Silence
  once each; Silence lasts three target ticks instead of indefinitely. Two mirroring opportunities, five unwritten opportunities, each
  separated by a forfeited transition; exposed defenses capped at 40,
  attack/magic 75% of mirrored ratings, -15% non-poison resistance.
- Ordinary true-final Vesperion: keep HP/MP, stats, immunity and 66%/33%
  phase thresholds; proficiency 99 → 9. Imposing ratings 108/100/108/96,
  exposed ratings 76/42/75/24 and -10% non-poison resistance. Exposed
  Wisdom/Charisma are 36/39 instead of 72/78, so magical contact and effective
  defense also respond to the window. Two imposing
  and five exposed active opportunities separated by forfeited transitions.
  Each new health band starts imposing and opens one `Choose Fate`;
  revisiting an old band via healing cannot reopen it. Silence, Ruin,
  Oblivion and Regen at most once per fight. Silence lasts three target
  ticks, rather than the shared indefinite spell. Keep all six Guardian counters
  and their once-per-phase effect; ordinary Holy III remains available.
  The authored first confrontation explicitly uses the original ratings,
  AI and no additional phase cadence. The rematch restores Defend and class
  commands via the shared fixed-combat action list, retaining Flee.
- Oblivion's instant-kill roll consults the shared Death protection rule.
  The Dharma Pendant and Ribbon Pendant block that roll. Shadow damage,
  the death-resistance check and stat drain on a surviving target still
  resolve through the existing spell effect.

All three phase counters advance only on active enemy opportunities after
the shared status/death checks. Poison immunity remains in all windows.
The epilogue remains non-combat, with no additional reward. No empowered
level-90–95 variant is introduced.

### Warforged emergency recovery and control

The Warforged preserves its construct armor, cannon, Crush, Silence, health
and reward identity. At below 10% HP it can curl into its existing armoured
stance for one emergency repair reserve: at most two pulses of 25% maximum
HP each, ending when exhausted or above 50% HP. The active phase is visible
using the existing combat phase label. Lethal damage stops repair and
incapacitation pauses it; repeating the low-health threshold cannot renew
the reserve.
Its own Silence retains the authored contest but is limited to one attempted
cast and three status ticks; global Silence and unrelated enemy scripts
are unchanged. Matched evidence and unresolved class failures belong to the
[campaign verification](CAMPAIGN_PROGRESSION_VERIFICATION.md).
