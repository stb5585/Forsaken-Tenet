# Earned campaign memory baseline

Status: Completed in PR #180. Serial route results and benchmark changes recorded. Future pool admission work requires separate multi-worker evidence.
Baseline `e71d8b54`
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

## Implementation follow-up

1. Exploration batches waypoint targets on the same floor into one weighted
   search. The pathfinder reuses each tile's entry checks within the search.
   Walking still replans after each step. The initial batching-only comparison
   removed roughly 4,450 searches per route and saved 0.2 seconds of median
   path time. That motivated reducing entry checks inside the remaining
   searches.
2. The diversity CLI defaults to linked-only evidence. `--diagnostics` opts in
   to copied replays, including in the calibration driver. `--linked-only` and
   Python API defaults are preserved.
3. Consecutive events share equal snapshots through a route-local reference.
   Recorded snapshots are read-only evidence. The JSON fields, event order,
   and event counts remain the same.

The final implementation reran the same ten serial profiles under the same
2,560 MiB cap. Each full parsed route receipt matched the baseline at
`59e70d00` in its corresponding mode, including encounter traces and copied
replays. The ten runs exited successfully with zero limit hits or OOM events.

| Case | Linked wall time (s) | Linked peak (MiB) | Diagnostics wall time (s) | Diagnostics peak (MiB) |
| --- | ---: | ---: | ---: | ---: |
| 0 | 17.4 → 14.9 | 132.3 → 124.9 | 24.9 → 22.8 | 155.6 → 143.6 |
| 2 | 16.4 → 13.8 | 123.1 → 115.2 | 24.2 → 21.8 | 150.2 → 139.2 |
| 16 | 16.6 → 14.5 | 130.8 → 121.8 | 23.3 → 21.0 | 144.8 → 142.8 |
| 22 | 17.3 → 14.9 | 134.9 → 121.6 | 24.3 → 22.2 | 151.5 → 135.4 |
| 23 | 17.6 → 14.8 | 128.3 → 115.8 | 24.0 → 21.3 | 146.0 → 138.8 |

Each route used 3,910 searches, down from 8,325–8,372. Median paired path
time fell by 2.59 seconds linked-only and 2.53 seconds with diagnostics.
Median paired wall time fell by 2.50 and 2.30 seconds, respectively. Median
paired unit peak fell by 9.0 MiB linked-only and 11.0 MiB with diagnostics.
These compare the complete implementations in the same mode and do not
attribute the entire peak change to snapshot sharing alone. They measure
serial routes, so pool admission still requires multi-worker evidence.

The temporary raw receipts were written to `/tmp/tenet-earned-final.5cn2HK`.

The rerun of the focused pytest command above, plus
`tests/tools/test_development_pool.py`, passed 99 tests in a 1,536 MiB unit
with zero memory-limit hits. Source-wide Ruff, the CI strict mypy baseline,
Black and isort for the changed Python files, dependency directions, agent
context, semantic documentation checks, and `git diff --check` passed.

The calibration smoke check also passed. Both CLI modes admitted one worker and
stopped at the same patrol offer on the ordinary itinerary. The separate
staged Vesperion fight produced zero copied replays in control mode and two with
diagnostics.

```bash
./.venv/bin/python -m tools.development_calibration --case-index 18 --max-workers 1 \
  --memory-mib 1536 --timeout 90 --output-dir /tmp/tenet-calibration-smoke
```
