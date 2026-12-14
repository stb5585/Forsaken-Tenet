# Combat Balance Design Gates

This is the durable combat architecture and balance decision reference. It
documents current behavior, locks current defaults, records report questions,
and gates future combat or balance changes behind explicit one-page specs.

## Review Baseline

### Combat Architecture

- the `src/core/combat/battle_engine/` package owns UI-agnostic combat flow:
  initiative setup, pre-turn checks, forced actions, action execution,
  companion/Totem/post-turn handling, turn swapping, and battle-end rewards.
- `src/core/character/status.py` owns status and effect ticking through
  `Character.effects()`.
  - Status ticks happen at the active actor's start of turn.
  - Poison, DOT, Bleed, Doom, Ice Block, Prone, Silence, Stun, Sleep, Defend,
    Reflect, Totem, and related effects are resolved there.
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

- `src/core/analytics/combat_simulator.py` runs simulated fights through the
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
- Nightmare and flying creature land/takeoff behavior.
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
