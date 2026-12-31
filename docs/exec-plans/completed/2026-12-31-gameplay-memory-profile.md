# Gameplay memory profiling

Status: Completed in PR #179. Gameplay memory profile and combat-log fix shipped. Physical gameplay and editor cancellation checks remain separate follow-ups.

Starting revision `d972ac2a` includes PR #178. This slice profiles gameplay
memory and fixes measured battle-log retention. It uses the existing
[asset-cache bounds](../active/2026-12-23-asset-cache-audit.md) and
[development workload limits](../../../tools/README.md#development-workload-limits).
Longer earned-campaign measurements follow review of this slice.

## Repeated gameplay transitions

The [gameplay profiler](../../../tools/profile_gameplay_memory.py) uses one
Pygame game, player, and SDL process for 30 loops at each resolution.
The real town menu, dungeon entry, tile combat, outcome flow, and return
stairs execute in order. The fixture stages a level-20 character, a
starting tile, a seeded Giant Rat fight, and the approach to the return
stairs. It advances virtual frame time to reproduce screen transitions
without measuring physical presentation latency. The profile disables
ambient encounters and uses dummy SDL and disposable game data. Each
sample follows Python cyclic collection and records Linux process RSS
and PSS, including native allocations. The cgroup peak is kernel-accounted
memory for the workload and can differ from process RSS or PSS.

```bash
./.venv/bin/python -m tools.development_cgroup \
  --metrics /tmp/tenet-gameplay-memory-unit.json --memory-mib 1536 --timeout 120 \
  -- "$PWD/.venv/bin/python" -m tools.profile_gameplay_memory --cycles 30 \
  --width 1024 --height 768 --output /tmp/tenet-gameplay-memory.json
```

The two baseline and two fixed runs used seed 42, identical workloads, and
separate capped processes. The higher-resolution pair used
`--width 1920 --height 1080`. Raw receipts are in
`/tmp/tenet-gameplay-profile.Hy2tE2`.

| Build | Resolution | Initial town PSS (MiB) | Town PSS after cycle 5 (MiB) | Town PSS after cycle 30 (MiB) | Retained log events at cycle 30 | Cgroup peak (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | 1024×768 | 95.58 | 160.95 | 161.78 | 30 | 151.81 |
| Fixed | 1024×768 | 95.73 | 162.50 | 163.32 | 1 | 152.88 |
| Baseline | 1920×1080 | 134.90 | 261.56 | 262.40 | 30 | 255.42 |
| Fixed | 1920×1080 | 134.95 | 261.57 | 262.39 | 1 | 253.19 |

Town stack depth stayed at two. Warm-up accounted for most of the PSS
increase. The remaining change from cycle 5 to 30 was about 0.8 MiB in
each run. This workload gives no basis for changing the asset-cache
budgets. It does demonstrate that a reused battle logger retained prior
events and would combine them with the metadata from the latest battle.
The logger now clears previous events and turn and round counters at
the start of each battle. The regression also verifies that the next
export identifies only the new opponent.

## Long fights and copied diagnostics

The [combat profiler](../../../tools/profile_combat_memory.py) ran separate
200- and 800-turn fixtures with the real engine. Durable combatants reached
the requested turn caps. The control disabled event collection in the
profiler only. At each turn cap, the enabled and disabled runs had the same
terminal HP, action receipt size, and zero invalid intents.

```bash
OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m tools.profile_combat_memory \
  --workload long-fight --turns 200
```

For the matched control, add `--omit-events`. For the stress case use
`--turns 800`. Each recorded run was wrapped with
`tools.development_cgroup` using a 1,536 MiB cap and 120-second deadline.

| Turns | Structured events | Additional retained Python heap with events (KiB) | Debug export Python peak above pre-export heap, before (KiB) | After (KiB) |
| ---: | ---: | ---: | ---: | ---: |
| 200 | 200 | 139 | 823 | 182 |
| 800 | 800 | 637 | 3,149 | 526 |

Debug file export now streams the same formatted JSON to disk. The
regression compares the file byte for byte with the public string export.
The 800-turn run is a stress probe. No history truncation or gameplay
change was needed.

The staged Vesperion fixture at seed 1337 reached the same 200-turn
outcome and terminal HP in both runs. Two copied diagnostic replays
raised the measured cgroup peak from 61.2 to 71.4 MiB and the elapsed time
from 0.60 to 1.00 seconds. This cost belongs to the benchmark replay path.
Its copies preserve the original outcome and are suitable for opt-in
diagnostics.

```bash
OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m tools.profile_combat_memory \
  --workload copied-diagnostics --seed 1337
```

Add `--diagnostics` for the copied run. The raw figures above came from
separate capped services. The staged profile is independent of any earned
campaign route.

## Verification and handoff

The reused-logger test reproduced the stale event and turn number on
the baseline. The following focused regression run passed 167 tests
after the fix.

```bash
env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 RAYON_NUM_THREADS=1 \
  SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ./.venv/bin/python -m pytest -q \
  tests/integration/test_battle.py tests/core/test_timeline_logs.py \
  tests/core/test_combat_encounter.py tests/ui_pygame/test_combat_manager.py \
  tests/tools/test_runtime_session.py::test_single_combat_replay_defeats_full_health_rat
```

The replay verifies headless resource behavior for a fixed encounter and
viewport sequence. Longer varied play, full physical display behavior,
and editor cancellation acceptance are outside this result. Review and
merge this slice before running longer earned campaign measurements.
