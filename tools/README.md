# Development Tools

See the [development tooling resource audit](../docs/exec-plans/completed/2026-12-28-development-resource-audit.md)
for worker defaults, subprocess ownership, and the proposed workstation limits.

## Development workload limits

On Linux, campaign and balance study CLIs and standalone gameplay verification
share one account-wide heavy-run slot across checkouts. The slot and JSONL
run receipts live in `~/.local/state/forsaken-tenet/development/` or under
`XDG_STATE_HOME`. A second independent launch exits with a message. Composite
commands run their own children within the outer slot.

Campaign pools default to one worker. The effective count is bounded by the
request, CPU affinity, the workload size where known, and a RAM estimate.
Swap is excluded. Commands return an error if they cannot admit one worker.
A missing RAM metric falls back to one worker. The defaults below are
configurable per launch through environment variables.

| Variable | Default |
| --- | ---: |
| `FORSAKEN_TENET_MAX_WORKERS` | 4 |
| `FORSAKEN_TENET_MEMORY_BUDGET_MIB` | 8192 |
| `FORSAKEN_TENET_MEMORY_RESERVE_MIB` | 2048 |
| `FORSAKEN_TENET_PARENT_MEMORY_MIB` | 256 |
| `FORSAKEN_TENET_WORKER_MEMORY_MIB` | 1024 |
| `FORSAKEN_TENET_RUN_TIMEOUT_SECONDS` | 14400 |

The launcher sets native library thread limits to one for the managed
workload. Use `python -m black --workers 1` for multi-file formatting in
an interactive session. The fixed code verification and Game CI use that
cap. The regular pytest command remains serial.

The launcher supervises its workload process group and an independent
watchdog cleans up that group if the launcher dies. Interruptions can leave
partial evidence. Completed endgame and diversity route receipts use atomic
renames. Managed runs record duration, process and child RSS high-water
marks, the effective pool size and peak outstanding futures. RSS figures
are individual process maxima. They cannot be added to obtain the
simultaneous memory peak of the whole workload.

Admission limits are estimates. A hard tree-wide memory limit requires
running inside a memory-limited systemd unit or container. The existing
rootless Podman agent path already applies hard limits. Direct pytest,
editor tasks and other unwrapped commands do not take the heavy-run slot.
The watchdog owns its process group, including descendants that remain in
that group. Managed nested launchers have their own watchdogs.

### Optional hard limits and aggregate measurement

From the checkout root on Linux with cgroup v2 and a systemd user manager
supporting `--expand-environment=no` (systemd 254 or newer), use a new receipt
path and an absolute executable path. The launcher is noninteractive.

```bash
./.venv/bin/python -m tools.development_cgroup \
  --metrics /tmp/tenet-benchmark-01.json --memory-mib 3072 --tasks 64 --timeout 120 \
  -- "$PWD/.venv/bin/python" -m tools.encounter_balance_review \
  --route Wizard --variant phases --workers 1 --output /tmp/tenet-benchmark-01.csv
```

The launcher verifies the effective cgroup settings before starting the
command. The service limits swap to zero and applies a whole-unit memory
and task ceiling. Its receipt records elapsed time, aggregate memory and
task peaks where supported, and memory events. A unit-local OOM returns 137,
a deadline returns 124, and cancellation returns 130. If the systemd user
manager or a required controller is unavailable, the launcher fails without
starting the command. A manager failure or forced unit shutdown can prevent
a complete receipt. [Systemd resource controls](https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html)

Run the matched calibration with a new output directory. It runs one cohort
at a time, starts at one worker, and uses both previous peaks and host
admission before increasing the count. It also measures a separate staged
boss fight with and without copied replays.

```bash
./.venv/bin/python -m tools.development_calibration \
  --output-dir /tmp/tenet-calibration-01 --memory-mib 3072 --max-workers 4 --timeout 120
```

See the [calibration record](../docs/exec-plans/completed/2026-12-28-development-resource-calibration.md)
for measured workloads and the desktop acceptance check.

For the full local test suite, use the fixed serial coverage profile. It
takes the shared workload slot and puts pytest's artifacts and save data
under a new output directory.

```bash
./.venv/bin/python -m tools.development_tests \
  --output-dir /tmp/tenet-full-test-01 --memory-mib 3072 --timeout 900
```

`resources.json` contains the aggregate cgroup measurements. `pytest.log`
contains the pytest summary and slowest-test timings. `pytest.xml` contains
test-level timings, and `coverage.xml` contains coverage evidence. The 80%
source coverage floor matches CI.

## Agent Context Gate

```bash
./.venv/bin/python tools/check_agent_context.py
./.venv/bin/python -m pytest tests/tools/test_agent_context.py -q
```

A dependency-free, read-only CI check for the agent context entry points:

- required navigation links and relative link targets in the curated guide,
  documentation index, architecture map, quality register and execution plans
  (including plan index coverage);
- a 100-line budget for the root `AGENTS.md` navigation map;
- static imports in `src/core/contracts/`, limited to the standard library and
  other contract modules. Diagnostics identify the source line and remediation.

The link check covers ordinary inline Markdown paths outside fenced code, not
external link availability, heading anchors, arbitrary Markdown syntax, or
semantic freshness. The import check is not an exhaustive runtime dependency
analysis and does not detect dynamically constructed imports. Extend its scope
only after verifying existing contracts against a measured baseline.

## Runtime Dependency Gate

```bash
./.venv/bin/python tools/check_dependencies.py
./.venv/bin/python tools/check_dependencies.py --report /tmp/dependencies.json
./.venv/bin/python -m pytest tests/tools/test_dependencies.py -q
```

The stdlib-only checker parses runtime Python sources without initializing the game.
It checks direction and approved external import roots in all scopes, prohibits
explicit eager cycles, and ratchets existing all-scope cyclic groups against
`tools/dependency_baseline.json`. The optional report is a deterministic JSON
inventory (modules, source-line import references, scope, layer edges and cyclic
components); it is informational and does not bypass validation. The baseline is
never regenerated automatically. See [architecture](../docs/ARCHITECTURE.md) and
[measured inventory](../docs/DEPENDENCY_INVENTORY.md) for resolution limits and debt.

## Continuous Repository Maintenance

```bash
./.venv/bin/python -m tools.repo_health --output-dir tmp/repo-health/first
./.venv/bin/python -m tools.repo_health --previous tmp/repo-health/first/report.json --output-dir tmp/repo-health/next
./.venv/bin/python -m pytest tests/tools/test_repo_health.py -q
```

Read-only standard-library/Git audit: context, architecture, documentation,
explicit release/save metadata, source-backed semantic claims, execution-plan aging, asset budget and source
review observations. See [maintenance contract](../docs/REPOSITORY_MAINTENANCE.md)
for severity policy, scheduled workflow, reports, comparison and review boundaries.

Run the focused semantic contract check without game dependencies:

```bash
python -m tools.check_doc_drift
./.venv/bin/python -m pytest tests/tools/test_doc_drift.py -q
```

It checks explicit current claims, not general prose or historical evidence.

Build a ranked intake snapshot without changing the checkout or tracker:

```bash
./.venv/bin/python -m tools.maintenance_intake triage --report tmp/repo-health/next/report.json --previous tmp/repo-health/first/report.json --output-dir tmp/maintenance-intake/next
./.venv/bin/python -m pytest tests/tools/test_maintenance_intake.py -q
```

CI produces the same JSON/Markdown artifacts after the audit. Use the
[maintenance intake contract](../docs/REPOSITORY_MAINTENANCE.md#automated-maintenance-intake-and-triage)
to interpret review order or explicitly draft a confirmed documentation
finding. Drafting does not approve, prepare, execute or publish a task.

## Autonomous Task Execution

```bash
./.venv/bin/python -m tools.agent_task --help
./.venv/bin/python -m pytest tests/tools/test_agent_task.py tests/tools/test_agent_task_backends.py -q
```

Prepare a human-approved task in a separate Git worktree, run bounded Codex
attempts, independently verify the exact patch, commit locally and optionally
open a draft PR. Read the [owner contract](../docs/AUTONOMOUS_TASK_EXECUTION.md)
for manifest schema, prerequisites, scope policy, resumability and acceptance limits.
The [backend interfaces](agent_task_backends.py) separate model invocation and
isolation; [Codex adapters](agent_task_codex.py) remain the only live pairing.
Fixture substitution requires trusted Python wiring, not manifest fields.

## Independent Execution Isolation

```bash
./.venv/bin/python -m tools.agent_task_isolation --help
./.venv/bin/python -m pytest tests/tools/test_agent_task_isolation.py -q
```

The [isolation contract](../docs/AGENT_EXECUTION_ISOLATION.md) describes
building the pinned image, rootless configuration, standalone qualification,
fixed gates, evidence limits and the remaining live-integration boundary.

## Independent Agent Review

```bash
./.venv/bin/python -m tools.agent_review --help
./.venv/bin/python -m pytest tests/tools/test_agent_review.py -q
```

Prepare a bounded exact-commit review packet, collect a separate read-only
review or explicitly import external findings, and retain proposed corrections.
See the [review contract](../docs/INDEPENDENT_AGENT_REVIEW.md) for commands,
provenance, limits and the opt-in live-review publication guard.

## Agent Operational Measurement

```bash
./.venv/bin/python -m tools.agent_task_report --run-dir ../tenet-agent-runs/first --output-dir ../tenet-agent-reports/first
```

Read-only summary of explicit runner directories with measured denominators,
separate evidence cohorts, elapsed and available token observations, and
optional exact-commit human-review records. Phase 15 adds per-case matching
across configurations and exact-review-bound human reviewer calibration;
missing trials and infrastructure blocks never become model failures. See the [pilot protocol](../docs/AGENT_OPERATIONAL_VALIDATION.md)
for case manifests, reporting, and interpretation.

## Agent Runtime Sessions

```bash
./.venv/bin/python -m tools.runtime_session --list-scenarios
./.venv/bin/python -m tools.runtime_session --scenario story --output-dir tmp/runtime-sessions/story-01
./.venv/bin/python -m pytest tests/tools/test_runtime_session.py -q
```

Drive actual Pygame screen controllers through the SDL event queue with bounded
declarative steps, captures, state assertions and isolated per-run user data.
See the [runtime inspection owner document](../docs/RUNTIME_INSPECTION_HARNESS.md)
for scenarios, script format, artifacts, exit statuses and limitations.

## Ability Portrait Atlas

Regenerate the per-ability SVG source, runtime PNG, and reviewed JSON mapping:

```bash
./.venv/bin/python -m tools.build_ability_icons
```

The builder covers concrete exported abilities, including passives/enemy actions,
and YAML definitions. Painted subjects, distinct secondary motifs (without name abbreviations),
and rank marks separate related spells while matching the original icon family.
The retained 6x6 source sheet `tools/artwork/painted_ability_motifs.png` was generated
with the image-generation skill using the original atlas as its style reference.
`MOTIFS` records its row-major subject order. The SVG layout references that sheet;
Pillow packs the runtime atlas and Pygame rasterizes fixed vector badge lettering.
Rebuilding needs no external fonts, API keys, or image-generation service. Runtime
PNG/JSON outputs live in `src/ui_pygame/assets/ability_icons/ability_portraits.*`;
editable SVG is retained in `tools/artwork/ability_portraits.svg`. Pillow exports
a compact 192-color runtime atlas within the existing asset budget. The generic
category, stat, and promotion atlas is rebuilt from the same painted source.
Icon regressions check every progression ability,
unique frame/pixel data, atlas bounds, caching, and reproducible SVG/JSON output.
When adding or renaming an ability, regenerate this atlas and the spreadsheet
exports, review catalog-count assertions, and run the icon-manager and ability-
module export tests before pushing.

The recovered Chest Lock has its own material illustration. Its retained source is
`tools/artwork/chest_lock_source.png`; the runtime image is a 512 px, 256-color PNG
at `item_art/materials/quest/chest_lock.png`, mapped explicitly in the item-render
and icon catalogs. Source art matches the existing quest-material paintings.

## Standalone Gameplay Verification

Use the pinned environment without Codex or its sandbox:

```bash
./.venv/bin/python -m tools.gameplay_verification --profile standard --output-dir tmp/gameplay-verification/standard-01
./.venv/bin/python -m tools.gameplay_verification --profile extended --output-dir tmp/gameplay-verification/extended-01
```

The matrix runs every built-in runtime script and campaign checkpoint scenario in
a fresh bounded process; extended repeats campaign cases at a second seed. See
[the verification guide](../docs/GAMEPLAY_VERIFICATION.md) for evidence, scope,
and recurring CI.

## Campaign Checkpoints

Run repeatable quest, story, promotion, and boss recovery sequences through real
managers and versioned disk saves:

```bash
./.venv/bin/python -m tools.campaign_checkpoints --seed 1337
```

Use `--scenario NAME` to select a sequence and `--output-dir PATH` to retain its
saves, checkpoint reports, dialogue, and combat logs at a chosen location. The
default also retains artifacts under `/tmp`. See
[the harness guide](../docs/CAMPAIGN_CHECKPOINT_HARNESS.md) for coverage, fixtures,
failure reproduction, and extension instructions.

## Runtime PNG export inventory

Use the existing packaging bounds to stage only oversized PNGs without
modifying the runtime tree:

```bash
./.venv/bin/python -m tools.measure_runtime_art --output-dir tmp/art-review
```

The output directory must be new and outside the asset tree. The JSON manifest
contains every targeted PNG, original and runtime dimensions, exact byte counts
and SHA-256 hashes. Only resized candidates appear under `candidates/`. Each
candidate is decoded and compared against the expected RGBA pixels after
aspect-fitting; this is not proof of visual acceptance. Preserve recoverable
source art, inspect the rendered candidates and verify the package and budget
before adopting them. The immutable source revision and original hashes for the
December 18 export are documented in [asset provenance](../docs/ASSET_PROVENANCE.md#runtime-png-export).

## Asset Budget

Validate the committed aggregate and per-file asset limits used by CI:

```bash
./.venv/bin/python tools/check_asset_budget.py
```

The thresholds and asset root are defined in `tools/asset_budget.json`.

## dev_tools.py

Command-line interface for testing and developing game systems.

### Usage

```bash
# From project root
./.venv/bin/python tools/dev_tools.py [command] [options]
```

### Commands

#### Test Effect System
```bash
./.venv/bin/python tools/dev_tools.py effects
```
Shows all available effect types and demonstrates composite effects.

#### Test Action Queue
```bash
./.venv/bin/python tools/dev_tools.py queue
```
Demonstrates priority-based turn ordering and action scheduling.

#### Test Event System
```bash
./.venv/bin/python tools/dev_tools.py events [--verbose]
```
Shows event emission and subscription. Use `--verbose` for detailed logging.

#### Test Ability Loader
```bash
# Load all abilities from directory
./.venv/bin/python tools/dev_tools.py abilities --directory src/core/data/abilities

# Load specific ability file
./.venv/bin/python tools/dev_tools.py abilities --file src/core/data/abilities/fireball.yaml
```
Tests YAML ability loading and displays parsed ability data.

#### Generate Sample Abilities
```bash
./.venv/bin/python tools/dev_tools.py generate --output /tmp/sample_abilities
```
Creates example ability YAML files for reference. Use a scratch directory unless
you intentionally want to add new checked-in ability data.

#### Balance Simulations
```bash
./.venv/bin/python tools/dev_tools.py balance --iterations 1000
```
Runs combat simulations for balance testing (requires Character instances).

For the representative class, race, gear, progression, and enemy matrices used
by the design-gate documents, use the standalone suite:

```bash
./.venv/bin/python tools/run_balance_suite.py --help
```

#### Export Game Spreadsheets

Regenerate the reviewable CSV snapshots under `docs/spreadsheets/` after
changing classes, races, abilities, items, enemies, or quests:

```bash
./.venv/bin/python tools/export_game_spreadsheets.py
```

### Help
```bash
./.venv/bin/python tools/dev_tools.py --help
./.venv/bin/python tools/dev_tools.py [command] --help
```

## Running from Different Directories

Both tools expect to be run from the project root directory. If you need to run from elsewhere:

```bash
cd /path/to/the-forsaken-tenet
./.venv/bin/python tools/dev_tools.py [command]
```

Or adjust Python path:
```python
import sys
sys.path.insert(0, '/path/to/the-forsaken-tenet')
```

## Rendering Performance

Run these module entry points from the project root with the repo virtual
environment. Dummy SDL drivers allow repeatable headless comparisons:

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ./.venv/bin/python -m tools.profile_dungeon_rendering --frames 100 --clip-to-viewport
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ./.venv/bin/python -m tools.profile_cold_frames --repeats 3
```

`profile_dungeon_rendering` reports JSON median, p95 and maximum scenery-draw
times at an authored camera after explicit warmups. Set `--width`, `--height`,
`--position X Y Z` and `--facing` to compare other views. Use
`--clip-to-viewport` to match exploration and combat manager rendering; omit it
for the full-surface control or an older baseline checkout. Optional
`--profile /tmp/dungeon.prof` writes cProfile data; collect profiling separately
from uninstrumented timing comparisons.

`profile_cold_frames` measures first-use and repeat draws across dungeon entry,
turns, door changes, combat art, shops and dialogue. Its scenery calls use the
same viewport clipping as the managers. Neither tool measures display flip,
streaming or input latency, and scenery-only results omit combat sprites and
HUD work. They are evidence tools, not hardware-dependent CI performance gates.

See the [rendering evidence](../docs/history/DUNGEON_RENDERING_PERFORMANCE_2026_12_15.md)
for the baseline commit, retained data, limits and validation commands.

### Phase 13 model transports and controlled tools

See [the controlled model adapter contract](../docs/AGENT_MODEL_ADAPTERS.md)
for fixture-only implementation exercises and approval-gated external review
using the OpenAI API or GitHub Copilot CLI. No automatic live task provider or
publication gate is enabled.

### Integrated provider supervision

See [Phase 14 provider integration](../docs/AGENT_PROVIDER_INTEGRATION.md) for
`agent_task execute --provider openai`, independent `agent_review execute
--provider copilot`, cumulative budgets, recovery and the manual hosted pilot.
The standalone fixture and external-review commands remain separate evidence.


## Checkout-only development utilities

- `tools.analytics.CombatSimulator` owns simulation orchestration and metrics;
  run balances with `python tools/run_balance_suite.py`. The capture adapter
  also supports older checkout layouts.
- `python tools/export_game_spreadsheets.py` generates catalog CSV snapshots
  using `tools.spreadsheet_exports`.
- `python tools/preview_combat_presenter.py --frames 180` previews the legacy
  combat presenter with mock characters.

These utilities are not part of the shipped runtime.


`profile_asset_caches` exercises title and vignette resize histories and
real asset manager catalog samples. Use the reproducible command and
interpretation limits in the [phase 10 evidence](../docs/history/ASSET_CACHE_AUDIT_2026_12_23.md).
Its JSON includes pixel-buffer retention, timing samples and activity counters
where supported; it is not an RSS or hardware frame-rate measurement.

### Gameplay memory profiling

On Linux, these commands profile a single Pygame process and a separate
long combat fixture. Use a new output path. The gameplay profiler uses
dummy SDL drivers and disposable save data, and samples process RSS and
PSS at matched screen boundaries.

```bash
./.venv/bin/python -m tools.development_cgroup \
  --metrics /tmp/tenet-gameplay-memory-unit.json --memory-mib 1536 --timeout 120 \
  -- "$PWD/.venv/bin/python" -m tools.profile_gameplay_memory --cycles 30 \
  --width 1024 --height 768 --output /tmp/tenet-gameplay-memory.json
OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m tools.profile_combat_memory \
  --workload long-fight --turns 200
```

Add `--omit-events` for the logging control. Use `--workload copied-diagnostics
--seed 1337` with and without `--diagnostics` to measure replay copies
separately. See the [gameplay memory profile](../docs/exec-plans/completed/2026-12-31-gameplay-memory-profile.md)
for the measured workloads and benchmark limits.

## Campaign Progression Verification

Project authored no-bounty reward supply across all terminal class paths, with
optional independent combat probes. See the
[method, baseline, and limitations](../docs/CAMPAIGN_PROGRESSION_VERIFICATION.md).

```bash
./.venv/bin/python -m tools.campaign_progression --output tmp/progression/baseline.json
./.venv/bin/python -m tools.campaign_progression --profile watchpost --watchpost-combat --output tmp/progression/watchpost.json
./.venv/bin/python -m tools.campaign_progression --profile watchpost --profile spring --profile grotto --profile spring-grotto --transition-combat --route Wizard --output tmp/progression/transition.json
./.venv/bin/python -m tools.campaign_progression --seed 1337 --profile exploration --combat --route "Wizard" --output tmp/progression/wizard.json
```

Choose a new report path. The CLI appends each completed projection and
threshold probe to `<output>.progress.jsonl`. During execution, use the
journal for progress. The final `--output` JSON retains the same schema and
ordering and is assembled once from the journal. A handled failure or
cancellation publishes completed records with its terminal status. After
abrupt termination, the journal preserves complete records.

For matched actual-room readiness probes, use the separate preparation and
tactical-policy study (the existing projection and simulator defaults are unchanged):

```bash
./.venv/bin/python -m tools.combat_readiness --output tmp/progression/readiness.json
./.venv/bin/python -m tools.combat_readiness --profile spring-grotto --route Wizard --seed 42 --output tmp/progression/readiness-wizard.json
```

The JSON records equipment, purchases, earned rewards, combat resources,
and actions. These are independently resupplied checkpoint probes, not
a linked playthrough. See the [readiness evidence](../docs/history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#authored-combat-readiness).


For opening-floor encounter diagnostics, use
`./.venv/bin/python -m tools.opening_floor_readiness --output tmp/progression/opening-rested.json`.
The 110 independent cases explicitly assign XP and additional budgets; never
count their wins as linked progression. Compare them against the continuous
route using the same three exploration policies, two seeds, five class paths
and both instance profiles:

```bash
./.venv/bin/python -m tools.campaign_resources --exploration weak-first --exploration broad --exploration contracts --output tmp/progression/opening-linked.json --summary tmp/progression/opening-linked.csv
```

The route retrieves eligible existing quartermaster locker supplies and
records the original enemy identity even when a boss transforms. Combat
simulation forfeits cancelled forced opportunities as the game UI does,
instead of submitting a rejected synthetic action.

### Floor-two readiness and attrition comparison

`tools.floor_two_readiness` adds budget-explicit, rested probes for local
floor-two enemies and Nightmare. Use `--compare-local` for paired ordinary
and empowered instances; the fixture gold is assigned, not earned.

`tools.campaign_resources --preparation expedition` is an opt-in alternate
known-map strategy: prefer calmer corridors, retrieve wielded weapons,
fund mana-consuming martial actions, use owned field potions earlier and
retreat when low on supplies. The default baseline preserves the historical
policy. Neither creates gold, replenishes resources away from town, grants
victories, nor consults future RNG. It is not an in-game AI or a perception
feature.

`tools.campaign_attrition --run LABEL JSON_PATH --run LABEL JSON_PATH
--output PATH` joins matched linked route keys and validates contiguous
resource snapshots before writing terminal stages, resources, attempts,
milestones and expenses. A terminal defeat remains a failure.


### Authored patrol progression

Use `tools.early_campaign_budget --output PATH` for a conservative
named-only XP ledger including the alternate key and optional Pseudodragon
controls. `--without-reports` omits the four new reports while retaining
current reward data; it is not a historical catalog replay.
Use `tools.opening_floor_readiness --profile intended --output PATH --csv PATH`
for independently rested target-level probes. In the linked simulator,
`--pacing patrols` adds the four actual report settlements, and
`--pacing patrols-pseudodragon` additionally attempts the optional boss
before the last report. The default historical itinerary uses current data.
See [patrol evidence and commands](../docs/history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#authored-early-patrol-progression).

### Intended-tier encounter review

Run matched rested counterfactuals (legal builds at the intended boss
levels, assigned gold; not an earned-resource playthrough):

```bash
./.venv/bin/python -m tools.encounter_balance_review --output tmp/progression/encounter-review.csv --workers 4
./.venv/bin/python -m tools.encounter_balance_review --variant phases --variant staged-phases --output tmp/progression/flight.csv --workers 4
```

The review policy is opt-in. For linked runs, add
`--preparation review` to `tools.campaign_resources` and select the
`patrols` or `patrols-pseudodragon` pacing, desired routes and exploration.
The per-battle trace records normalized action IDs and status counts.
The runtime harness `--scenario nightmare-flight` verifies phase transitions
through the production combat controller, using an isolated presentation fixture.

### Floor-three intended-tier and XP-curve review

Run the named settlement budget, alternative XP curves (no runtime
changes), and intended-level rested probes:

```bash
./.venv/bin/python -m tools.floor_three_readiness --output-dir tmp/floor-three-review --workers 4
./.venv/bin/python -m tools.floor_three_readiness --output-dir tmp/floor-three-sensitivity --workers 4 --enemy Jester --enemy "Iron Golem" --allowance 5000 --allowance 15000 --counterfactuals
./.venv/bin/python -m tools.campaign_resources --profile ordinary --pacing patrols-cockatrice --preparation review --output tmp/floor-three-cockatrice.json
./.venv/bin/python -m tools.campaign_resources --profile ordinary --pacing patrols --preparation review --exploration contracts --route Templar --seed 42 --output tmp/floor-three-key-regression.json
```

The optional Cockatrice itinerary only accepts and settles the existing
Lapidation quest. It does not yet replay the optional Funhouse or Cambion
puzzles. Matched rested cases assign gold and use legal staged builds;
the budget assumes prior successes. Curve comparisons do not mutate
the actual XP thresholds. The optional key-budget argument to
`route_path` measures how many unopened ordinary doors a known path
requires, rather than reusing a single consumable key; historical
default route choices are preserved.

### Post-promotion XP pacing

```bash
./.venv/bin/python -m tools.floor_three_readiness --budget-only --output-dir tmp/post-promotion
./.venv/bin/python -m tools.campaign_resources --profile ordinary --pacing patrols --preparation review --output tmp/post-promotion/ordinary.json --summary tmp/post-promotion/ordinary.csv
./.venv/bin/python -m tools.campaign_resources --profile ordinary --pacing patrols-cockatrice --preparation review --output tmp/post-promotion/cockatrice.json --summary tmp/post-promotion/cockatrice.csv
./.venv/bin/python -m tools.campaign_resources --profile instances --pacing patrols-cockatrice --preparation review --output tmp/post-promotion/instances.json --summary tmp/post-promotion/instances.csv
```

The budget-only output includes `pacing.csv` for all 24 routes and two
seeds. It distinguishes ordinary, optional Cambion without Merzhin,
Merzhin before Domingo, and Merzhin after Red Dragon. The `pre-revision`
curve is analytical only, and `live` uses the runtime threshold directly.
The named-only ledgers assume prior victories/settlements; they do not
walk Funhouse/Cambion puzzles, credit random fights, or prove victory.
The linked itineraries do not yet include Jester or Cambion and stop on
actual defeat. All post-30 reports use the revised curve and quest XP.

### Middle-floor optional expansion

Compare the two new authored instances without the Funhouse, holding the
prior weak-first/review policy and two seeds fixed. The linked itinerary
ends after Domingo's settlement; completion does not mean the campaign
ending was reached. The additional budget report contrasts Jester
inclusion and excludes its reward on the no-Jester route.

```bash
./.venv/bin/python -m tools.floor_three_readiness --budget-only --output-dir tmp/optional-expansion/budget
./.venv/bin/python -m tools.campaign_resources --profile expanded --pacing patrols --preparation review --output tmp/optional-expansion/no-other.json --summary tmp/optional-expansion/no-other.csv
./.venv/bin/python -m tools.campaign_resources --profile expanded --pacing patrols-cockatrice --preparation review --output tmp/optional-expansion/cockatrice.json --summary tmp/optional-expansion/cockatrice.csv
./.venv/bin/python -m tools.campaign_resources --profile expanded-instances --pacing patrols-cockatrice --preparation review --output tmp/optional-expansion/all-instances.json --summary tmp/optional-expansion/all-instances.csv
```

### Funhouse and ordinary encounter sensitivity

`tools.mid_campaign_readiness` compares the former and token-specific
Mimic profiles at levels 45/52, then runs matched 44-case earned-route
comparisons. It keeps the existing review policy in the linked run.
Optional copied diagnostics restore only HP/MP or test legal owned cures,
action choices and prebattle equipment; their outcomes and rewards never
advance the original route. See the
[results and commands](../docs/history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#funhouse-token-mimic-attrition-and-ordinary-encounter-diagnosis).


### Earned mid-campaign preparation

The historical `review` mode remains the default. Use `--preparation
equipment` to isolate regional carried loadouts, `tactical` for ordinary
post-Nightmare action selection, or `prepared` for both plus bounded
public-stock counterplay purchases. `--ordinary-rested` tests matched
prepared/review policy probes at levels 55 and 60 (24 class paths by
default); `--ordinary-route` and `--ordinary-seed` select additional
cases. `--gear-subset` and `--behemoth-subset` reproduce the targeted
earned-route experiments. See the [matched results and commands](../docs/history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#earned-mid-campaign-equipment-and-tactical-preparation).


### Floor-five encounter-specific counterplay

The ordinary rested and linked modes reproduce the matched control and
counterplay matrix without changing the preparation policies. Run
`--beholder-response` to compare the historical review policy against
the same policy replacing only active-ray Defend with legal Attack.
The fixed-budget isolated study is not earned-route evidence. Use
`--linked --preparation review` and `--linked --preparation prepared`
to repeat the 44 continuous earned-resource cases for each policy.
See the [matched results and reproduction commands](../docs/history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#mid-campaign-encounter-specific-counterplay).

### Targeted progression and diverse class/race campaign screen

Run the opt-in linked cohort on the ordinary campaign with earned inventory,
real town preparation and the established finale continuity contract:

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ./.venv/bin/python -m tools.campaign_diversity \
  --cohort targeted --workers 4 --output-dir /tmp/progression-targeted
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ./.venv/bin/python -m tools.campaign_diversity \
  --cohort diverse --workers 4 --output-dir /tmp/progression-diverse
```

For a serial Linux memory baseline through the late campaign, use the earned
route profiler. It visits additional floor-one encounter tiles through normal
travel and town returns to reach the actual patrol offer. Use a fresh output
and metrics path for each invocation. Run the same case again with
`--diagnostics` to measure the cost of copied replays.

```bash
./.venv/bin/python -m tools.development_cgroup \
  --metrics /tmp/tenet-earned-route-0-unit.json --memory-mib 2560 --timeout 150 \
  -- "$PWD/.venv/bin/python" -m tools.profile_earned_campaign_memory \
  --case-index 0 --output /tmp/tenet-earned-route-0.json
```

The receipt includes the linked route, travel and encounter counts, samples of
process RSS and PSS, and timing counters for pathfinding and diagnostic replays.
The unit receipt includes the aggregate memory peak and limit events. See the
[earned campaign baseline](../docs/exec-plans/completed/2026-12-31-earned-campaign-memory.md)
for the measured cohort and interpretation.

The targeted cohort retains the 32 original Human Templar/Wizard route IDs;
the diverse cohort contains all 24 terminal-class options, seven races and two
same-itinerary Human race comparisons. `--cohort race-grid` preserves
the 26 diverse IDs and adds every other legal race/class pairing.
All races on the same class path use the same seed, itinerary and
preparation. By default the CLI collects linked turns, resources, outcomes
and save receipts. Use `--diagnostics` with selected `--case-index` values for
copied encounter replays. `--linked-only` explicitly selects the default.
When reproducing older replay studies, add `--diagnostics` to the receipt
generation command. `--control`
uses the existing finale policy on the current production runtime;
`--case-index` permits duplicate-free named cohort subsets. CLI execution
requires a new output directory and retains terminal failures. Export with
the same cohort, policy and optional case-index arguments plus
`--export-dir reports/campaign_progression --prefix <unique-prefix>`.
With `--control --counterplay --pacing`, repeat `--study` to combine
Sorcerer Iron Golem recovery (`golem-readiness`) or the Shock priority
comparison (`golem-shock`), the shorter Church
return with owned drinks (`church-return`), Wizard Ice Block against
Archvile (`wizard-archvile`), and a paid Dharma Pendant purchase for
true Vesperion (`death-protection`). The
[readiness plan](../docs/exec-plans/active/2026-12-27-sorcerer-wizard-finale-readiness.md)
lists the matched case IDs and control flags.
Use `sorcerer-attrition` to compare immediate offense after Iron Golem,
`ordinary-pressure` to compare sustained Archvile and Behemoth fights,
and `late-pressure` or `wizard-dragon-pressure` for forecast guard
comparisons. The
[attrition and pacing plan](../docs/exec-plans/active/2026-12-27-campaign-attrition-pacing-and-finale-access.md)
records the paired cohorts and the Jeweler and Behemoth checks.
Use `--study cleric-attrition` to compare Cleric and Hierophant tactics at the
Funhouse Mimics, Jester, Unicorn and Basilisk. See the
[paired attrition results](../docs/CAMPAIGN_PROGRESSION_VERIFICATION.md#cleric-and-hierophant-attrition).
Use `--study four-class-balance` to compare the Knight Enchanter, Archdruid,
Hierophant and Seeker policies. Add `--study archdruid-surge` to prioritize
earned Fourfold Surge training from level 75. The
[four-class comparison](../docs/CAMPAIGN_PROGRESSION_VERIFICATION.md#four-class-campaign-balance)
records matched cohorts, controls and encounter outcomes.
For the targeted cohort, supply `--baseline` pointing to the prior full
finale-readiness routes CSV. Export rejects wrong identities, invalid
intents, errors and incomplete receipts. This is a screening design, not
a full factorial race/seed study or proof of optimal builds.

Use `--cohort full` for all 88 original Human itineraries. Use
`--control --counterplay` for the PR #163 tactics, and add `--pacing` to
compare immediate offense for Templar/Basilisk, Cleric/Beholder, and
Sorcerer/Iron Golem. The route CSV's `pacing` value identifies the itinerary.
`pacing_ready` records use of the experimental tactics.

The pacing CSV includes linked battles, scripted transitions, and canonical
dungeon depth. Optional maps retain their raw location IDs. The duration
summary groups turns by encounter type and outcome using nearest-rank p90.
Raw battle and copied replay evidence carries measured action counts,
damage, resource use, emitted healing and block amounts, and status events.
Status durations are the values emitted at application. Direct HP changes
and mitigation that emit no event may appear only in the resource traces.
Rested copies begin with full HP and mana drawn from the same earned entry.
The encounter seed, inventory, gear, build, and existing afflictions are
carried over. See the [campaign pacing plan](../docs/exec-plans/active/2026-12-27-campaign-pacing.md).

With `--control --counterplay --pacing`, repeat `--study` to combine
independent comparisons. `recovery` heals earlier against Iron Golem,
`retreat` uses owned Mana Potions to hold a pending thirst tick,
`ordinary` tests immediate offense against the measured Archvile and
Behemoth cases, and `guard` uses the visible timeline and countdown for
Templar Red Dragon and Cerberus guards. Compare `late` immediate offense
and `windows` exposed-phase offense in separate runs. Use distinct raw
directories and repeat the same flags for export. For a seed holdout,
use `--seed` on a subset with one case per otherwise identical itinerary.
