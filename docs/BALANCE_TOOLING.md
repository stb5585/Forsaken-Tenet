# Balance Evidence Tools

`tools/run_balance_suite.py` remains the representative build and player-policy
owner. `tools/capture_balance_suite.py` preserves the reusable December 14 study
adapter: it invokes that suite from a selected checkout, records compact per-seed
JSONL plus suite text, and supports named singleton opponents missing from the
stock list. It never edits the selected checkout or gameplay values. Run it in a
fresh Python process, with the project virtual environment and `PYTHONHASHSEED=0`.
Managed balance study commands share the
[development workload slot and resource limits](../tools/README.md#development-workload-limits).

```bash
PYTHONHASHSEED=0 ./.venv/bin/python tools/capture_balance_suite.py --root /tmp/balance-before --output reports/balance_baselines/priest_before.jsonl --tier base --level 10 --classes Footpad --enemy-classes WaywardPriest --iters 100 --seed 1337
PYTHONHASHSEED=0 ./.venv/bin/python tools/capture_balance_suite.py --root . --output reports/balance_baselines/priest_after.jsonl --tier base --level 10 --classes Footpad --enemy-classes WaywardPriest --iters 100 --seed 1337
./.venv/bin/python tools/compare_balance_reports.py --before reports/balance_baselines/priest_before.jsonl --after reports/balance_baselines/priest_after.jsonl --output reports/balance_baselines/priest_comparison.json
```

Prepare `/tmp/balance-before` from the desired baseline commit using `git archive`
and extraction into an empty directory. The December 14 baseline was
`ab5f59b0b0367f242ada20bd44a87e374719389a`. Use the same virtual environment
for both checkouts. Output paths resolve relative to the invoking directory;
existing JSONL or text captures and comparison files are never overwritten.
Use distinct filenames when extending sample sizes.

Capture options include race, classes, singleton enemy classes, level, tier,
iterations, seed, gear, meta-loadouts and progression. Defaults match the study:
Human, tiered gear, meta-loadouts/progression on. Without `--enemy-classes`, use
the stock singleton roster. `Mimic` is instantiated with `z=2` and the requested
player level, matching the stock suite. This is not a curated-pair runner.

The stock suite follows the registered class lineage, base creation eligibility,
and runtime first-promotion gate. Later promotions inherit first-promotion
eligibility rather than consulting stale second-tier lists. For current checkouts,
`--runtime-race-rules` is accepted but redundant; for historical checkouts it
retains the original opt-in adapter. Capture rows record effective race rules;
coverage can change without any gameplay changes. Registered lineages also give
Grandmaster of Arms and Thaumaturgist their previously omitted ancestor trees. Historical base/first/second levels 10/20/30 are regression profiles.
Validate promoted outliers at reachable global promotion levels 30/60 before
proposing tuning.

The adapter seeds both core and legacy standard-library RNG per battle. Scoped
patches substitute measurement callbacks while retaining the suite's player
factory. Only historical checkouts require passive damage-event interception;
current checkouts supply native simulator metrics. Only the known `RuntimeError: Actor cycle
has no valid actors.` is isolated: its seed and message are recorded, and the
battle is excluded from paired outcomes. All other failures propagate. Full
traces are discarded after each matchup to bound memory.

## Simulator architecture

The checkout-only public entry point is `tools.analytics.CombatSimulator`, with
`CombatStats`, `TimelineTurnDiagnostic` and `BalanceReport` re-exported
from their historical modules. The façade owns seeded RNG scopes, batch
accumulation and public methods. Internal responsibilities reside in:

- `simulation_scenario.py`: validated singleton/roster inputs, fresh batch
  objects and the minimal battle-engine tile adapter.
- `simulation_runner.py`: real engine lifecycle, forced turns and policy dispatch.
- `simulation_policy.py`: the default player heuristic (enemy AI stays in the engine).
- `simulation_metrics.py`: event and action accounting, readiness and timeline
  diagnostics; the analytics subscriber is removed on success or failure.
- `simulation_outcome.py`: final state snapshot, settlement and stats assembly.
- `simulation_models.py` and `balance_report.py`: result models and report aggregation.

The established per-battle event-bus reset and RNG draw order remain unchanged;
this is not concurrent simulation isolation. Metrics version 2, report fields,
default-policy scores and gameplay coefficients are unchanged. Terminal
player HP/MP and enemy HP are now captured before settlement mutates the
combatants, so historical defeat-side HP measurements are not comparable
to the corrected snapshots. This does not change damage-event metrics,
winner classification, or the report schema.

## Report comparison

The comparison accepts multiple files per side, matches tier/level/class/enemy/
race/gear/meta/progression and battle seed, rejects duplicate matchup rows or
seeds, and reports unmatched matchups and seed coverage. Pass one final capture
per matchup per side; it deliberately does not silently combine overlapping
reruns. Legacy study captures without build fields use the study defaults.
It reports win-rate changes, mean turns, HP, event-recorded damage, discordant
wins/losses, exact two-sided McNemar p-values, and approximate paired 95% intervals.
Intervals are normal approximations; prefer the exact p-value for sparse outcomes.
Screening many matchups is exploratory and does not correct for multiple testing.

Incoming damage counts nonnegative emitted `DAMAGE_DEALT` and damaging
`STATUS_TICK` events targeting the player character (not companions), excluding
direct HP edits without events. This is event damage, not net HP loss.
Native consumable metrics count player inventory depletion associated with
executed item-use events (including stolen-spell scroll casts on their last
charge), not attempted uses, partially spent scrolls, or enemy items. Captures record `simulation_metrics_version` (2 for corrected
metrics; absent/1 for historical captures). Comparisons suppress consumable
deltas unless both sides use version 2; historical counts are unreliable and
are excluded from identical-result comparisons.
Class-kit and action-economy text classifications remain heuristic. The 200-opportunity cap, automatic reference builds, and player policy
limit extrapolation to manual play. Inspect errors, invalid intents, capped
battles and coverage before interpreting win rates.

The [balance decision reference](COMBAT_BALANCE_DESIGN_GATES.md) owns tuning
requirements. The [archived study](history/balance/2026-12-14-enemy-ai/REPORT.md)
and its adjacent CSV/source metadata preserve findings even when ignored raw
reports are removed. One-off orchestration and AI-rule ablations remain in the
local raw report; the reusable capture and comparison tools are tracked here.

The capture adapter recognizes the pre-relocation simulator path when measuring
older revisions. Current runtime packages have no analytics compatibility shim;
CLI paths and the simulation metrics schema/version are unchanged.


## Authored campaign readiness

The separate opt-in `tools.combat_readiness` study compares three modes on
matching earned-XP checkpoints, real enemy rooms and seeds: the existing
preparation/action control, role-based preparation with the same action
policy, and that same prepared character with a tactical heuristic.
`ReadinessPolicy` uses learned, enabled actions, elemental resistance,
early healing and mana replenishment, bounded support, and relative
offensive scores. The encounter-specific follow-up also responds to actual
charged warnings with Defend and skips ineffective Reflect setup for the
Wendigo and Domingo matchups. It is not an optimal player or a replacement default
policy. Liora's surrender threshold delegates to the runtime's core rule;
other encounters retain their own normal resolution.

```bash
./.venv/bin/python -m tools.combat_readiness --output tmp/progression/readiness.json
./.venv/bin/python -m tools.combat_readiness --route Wizard --seed 42 --output tmp/progression/readiness-wizard.json
```

See [campaign combat readiness](history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#authored-combat-readiness)
for scope, reward/budget accounting, evidence and limitations. The purchase
replay retains previously bought gear by quantity and charges each purchased
consumable; it is a shopping-list feasibility diagnostic, not a linked run.


### Continuous endgame and optional access

`tools.campaign_endgame` extends the legacy linked screen without changing its
endpoint or budget. It uses the same review/prepared route cohort, actual
remaining relic bosses, legal quest settlement and authored finale transitions.
Raw per-route JSON is written as each case completes; `--cambion` selects
a separate optional access itinerary, and `--limit` limits each policy
cohort equally. `--golem-key-subset` reruns the four pre-drop key-blocked
itineraries under both policies (incompatible with `--limit` or `--cambion`).
`tools.campaign_endgame_report` produces compact route,
late-battle and copied-replay receipts; `tools.campaign_endgame_benchmarks`
is an independent rested target-level fixture (not an earned route).
See [methods, commands and results](history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#continuous-endgame-verification-pr-150-follow-up).

### Late boss counterplay

`tools.late_boss_readiness` supports independent intended-level rested
probes and a fixed set of continuous earned routes. `tools.late_boss_report`
compares identical baseline/candidate setups and rejects changed Dragon entry
snapshots. See [matched results and reproduction](history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#red-dragon-and-cerberus-counterplay-post-pr-151).


The post-PR 153 finale slice extends `tools.campaign_endgame_benchmarks --finale`
to both legal policies for Infinitas, Reflection and true Vesperion (60 rested
cases). `tools.late_boss_readiness --mode linked --finale-subset` replays
the eight known Liminal arrivals with original 22-route receipt IDs.
`tools.late_boss_report --finale` requires matching staged setup, exact
Dragon/Triangulus/Infinitas earned entry snapshots and the expected subset;
it reports completion, all six clues and the epilogue serializer receipt.

### Nightmare class readiness (post-PR 155)

`tools.campaign_endgame --nightmare-ready` opts into the reviewed class tactic
at Nightmare only. It retains actual earned inventory, resources, learned
abilities, equipment, and the original route itinerary. Add
`--nightmare-prefix` to stop after the boss is defeated, or omit that option
to continue through the ordinary ending. Both modes capture the actual
Nightmare entry, result, and four copied matched replays (baseline/candidate,
earned/rested), including when the linked encounter succeeds. The baseline
review/prepared cohorts and `--class-ready` remain unchanged. Use a separate
`--seed` override for out-of-sample prefixes; never compare it as though it
were a matched seed.

`tools.nightmare_readiness_report` validates the complete original 88-case
prefix and the twelve former failures' continuation receipts against their
baseline identities, then exports compact CSVs separately from the independent
seed cohort. See [campaign evidence](history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#nightmare-class-specific-readiness-post-pr-155).

### Earned-resource continuity and Cambion (post-PR 156)

`tools.campaign_endgame --continuity-ready` is a separate cohort, retaining
the linked itinerary and Nightmare-specific readiness policy. It purchases
one explicitly held return potion for eligible Sorcerers, budgets later
supplies by restorative capacity and actual gold, checks recovery before
exposed steps, budgets real Old Keys, and prioritizes legal Fire spells until
the existing Sorcerer affinity prerequisite is met. It records actual
affinity, purchases, retreats and named battles. It can also be combined
with `--cambion` to exercise the optional Nimue, Chalice and terminal path.
Add `--cambion-control` to reproduce the pre-resupply/pre-cadence optional
verification fixture only.
Completed raw case receipts are written as workers finish; the final CSV is
still ordered by original case index.

`tools.campaign_endgame_benchmarks --merzhin` produces 20 fixed level-60,
rested encounters (five lineages, two seeds, two policies). The Wizard
fixture explicitly stages training through the ordinary spell-cast hook;
it is not evidence of earned affinity or a linked class promotion. Add
`--merzhin-control` for the pre-cadence staged encounter.
`tools.continuity_report` checks the exact original 88-case identities and
the 13 selected optional identities before exporting compact receipts.
