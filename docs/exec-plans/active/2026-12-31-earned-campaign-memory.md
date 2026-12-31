# Earned campaign memory baseline

Status: measurements and tooling ready for review. Baseline `e71d8b54`
includes the gameplay memory work in PR #179. This follow-up measures the
headless linked campaign through late encounters and the finale.

## Method

The [previous capped screen](2026-12-30-development-resource-followthrough.md)
stopped at level 9 before *The Broken Patrol Line*. A pilot that searched only
unvisited Path0 and Path1 floor-one tiles also finished below the 2,100 XP gate.
The measured itinerary additionally searches Path2 before the second patrol
report. It uses up to six batches of four new targets per terrain type, the
existing town return between productive batches, and the actual quest offer
predicate to stop exploring. All XP, equipment, recovery, and purchases come
from the linked itinerary. The extra travel is specific to the profiler, so
these measurements do not supersede the ordinary itinerary's balance results.

The five fixed diverse cases used control finale policy, regional counterplay,
and pacing. Each ran in a fresh process and disposable data directory with
dummy SDL drivers. Ten measured invocations ran serially on the Ubuntu
workstation, with one case per unit, a 2,560 MiB ceiling, zero unit swap, a 64-task
ceiling, and a 150-second timeout. The cgroup measures the whole unit, including
report writing. The Python timers measure route execution and the time inside
pathfinding and diagnostic replay calls. Sampled PSS apportions shared pages
across processes. It is useful for seeing where retained memory builds up along
a route. PSS samples can miss transient peaks.

Reproduce using the following commands on a Linux system with the project
virtual environment and a working systemd user manager.

```bash
run_dir=$(mktemp -d /tmp/tenet-earned-route.XXXXXX)
for case_index in 0 2 16 22 23; do
  for mode in linked diagnostics; do
    replay_flags=()
    if [ "$mode" = diagnostics ]; then replay_flags+=(--diagnostics); fi
    ./.venv/bin/python -m tools.development_cgroup \
      --metrics "$run_dir/$case_index-$mode-unit.json" --memory-mib 2560 --timeout 150 \
      -- "$PWD/.venv/bin/python" -m tools.profile_earned_campaign_memory \
      --case-index "$case_index" "${replay_flags[@]}" \
      --output "$run_dir/$case_index-$mode.json" || exit
  done
done
```

## Results

All ten units exited successfully with zero invalid intents, memory-limit hits,
or OOM events. Peak task count was four per unit, including the controller and
threads. There was one Python route process per unit and no route worker pool.
Each matched pair had identical route-level and linked battle pacing receipts
including battle seeds, outcomes, and turns. The separate detailed battle
evidence contains the additional diagnostic replays.

| Case and seed | Earned terminal result | Steps / battles | Linked peak MiB / s | Diagnostics peak MiB / s |
| --- | --- | ---: | ---: | ---: |
| 0 Half Orc Ninja (2027) | Ending complete | 3,674 / 188 | 132.3 / 17.4 | 155.6 / 24.9 |
| 2 Gnome Arcane Trickster (2027) | Defeat at true Vesperion | 3,674 / 189 | 123.1 / 16.4 | 150.2 / 24.2 |
| 16 Human Lycan (2027) | Ending complete | 3,674 / 185 | 130.8 / 16.6 | 144.8 / 23.3 |
| 22 Half Orc Berserker (2027) | Ending complete | 3,674 / 188 | 134.9 / 17.3 | 151.5 / 24.3 |
| 23 Dwarf Grandmaster of Arms (8675309) | Ending complete | 3,676 / 194 | 128.3 / 17.6 | 146.0 / 24.0 |

Peaks in the table are aggregate cgroup peaks and times are whole-unit wall
times. Cases 0, 2, 16, and 22 reached the patrol offer at level 10 after 306
travel steps, including 224 additional steps. Case 23 needed 308 total steps,
including 216 additional steps. The ending or true Vesperion attempts occurred
at level 80 or 81.

Opening PSS sampled around 77–79 MiB. Highest sampled PSS was 109–122 MiB in
linked-only mode and 131–142 MiB with diagnostics, with 4,142–4,160 events per
route. The diagnostics mode added 14–27 MiB and 6.4–7.8 seconds per matched unit
(medians 17.7 MiB and 7.0 seconds). The 18–21 completed replay rows took
1.45–2.32 seconds within the replay helper. The rest of the mode difference
also includes code outside that timer. The study does not attribute it to
scenario copying alone.

A separate capped linked-only Ninja run measured the event history just before
receipt assembly. A recursive `sys.getsizeof` walk through built-in containers
counted each object identity once. The live event graph accounted for 21.1 MiB,
including 19.8 MiB reachable from before/after snapshots. In 4,146 of 4,155
adjacent event pairs, the previous event's after snapshot equaled the next
event's before snapshot. A separate shallow copy of the event list reusing
those equal snapshots reduced the estimated graph by 9.8 MiB. This estimates
Python objects that could be shared for one route. It does not measure an
implemented reduction in RSS.

## Follow-up priorities

1. **Reduce repeated path searches.** Linked runs made 8,325–8,372 calls
   to `route_path`, taking 8.9–9.3 seconds (53–56% of measured route time).
   `CampaignRun.explore` launches a weighted search for each remaining
   destination, and walking rechecks paths as state changes. Prototype sharing
   work across target searches within a fixed traversal state. Preserve
   key-budget and target-dependent rules for instances, boss rooms, and the
   Funhouse, as well as the existing path and target tie-breaks. Compare
   exact itineraries and linked outcomes against the five cases before
   claiming any speedup.
2. **Keep routine broad screens linked-only and target replay evidence.**
   The existing diversity CLI already has `--linked-only`. Use it for broad
   resource screens and replay selected cases that require diagnostic detail.
   If copied diagnostics need a code change, first time input copying and
   trace construction separately. Preserve the live scenario isolation and
   linked parity.
3. **Reduce duplicate snapshots if deeper workloads become memory-bound.**
   Test immutable or shared internal snapshots while preserving the receipt
   schema and event order. Shop seeds depend on event count and the Cambion
   checks prior event history. Compare full linked receipts and capped peaks
   before changing how evidence is retained.
4. **Calibrate the pool before changing admission defaults.** These serial
   results cover five cases and two seeds in one headless harness. The existing
   1,024 MiB estimate applies to other workloads too. Run representative
   two- and four-worker jobs in separate capped units, with a shared budget
   for workers, parent, and output handling. Check aggregate peaks and
   wall time before changing the default.

Raw receipts for this workstation run are in
`/tmp/tenet-earned-route.m4bqVa`. The table and reproduction commands are the
durable evidence. The five samples establish single-route costs without
demonstrating a memory leak or explaining the original workstation OOM.

## Validation

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ./.venv/bin/python -m pytest -q \
  tests/tools/test_profile_earned_campaign_memory.py tests/tools/test_campaign_diversity.py \
  tests/tools/test_campaign_endgame.py tests/tools/test_campaign_resources.py \
  tests/tools/test_development_cgroup.py tests/tools/test_development_resources.py
./.venv/bin/python -m ruff check src tools/profile_earned_campaign_memory.py \
  tests/tools/test_profile_earned_campaign_memory.py
./.venv/bin/python tools/check_dependencies.py
./.venv/bin/python tools/check_agent_context.py
git diff --check
```

All 88 focused tests passed. The commands above, Black and isort checks for
the new files, and the [CI strict mypy baseline](../../../.github/workflows/main.yml)
also passed. This headless benchmark does not add a manual gameplay
acceptance requirement.
