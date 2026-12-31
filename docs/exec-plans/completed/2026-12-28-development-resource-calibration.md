# Development workload containment and calibration

Status: Completed in PR #176. Resource limits and calibration evidence delivered. Workstation follow-up is recorded separately.

The [resource audit](2026-12-28-development-resource-audit.md) measured the
workstation OOM and PR #175 delivered admission and process ownership.
This follow-up starts from merge `26848457`. It adds opt-in hard limits and
aggregate measurements on Linux, a repeatable calibration, and bounded
report decoding. The existing execution defaults and game behavior remain
as specified by their owning contracts.

## Implementation

- The [systemd launcher](../../../tools/development_cgroup.py) uses a
  transient user service and checks `memory.max`, `memory.swap.max`, and
  `pids.max` before starting its command. The launcher holds a liveness
  pipe. EOF cancels work even after abrupt launcher death. Systemd owns
  the whole cgroup through unit shutdown.
- The [calibration CLI](../../../tools/development_calibration.py)
  runs matched Templar and Wizard campaign IDs one suite at a time. It
  links the pool count to the cgroup receipt through the systemd invocation
  ID. A separate staged Vesperion fight exercises two copied diagnostics.
  It compares the original outcome and its action trace after stripping
  per-encounter UUIDs.
- Continuity, finale, and late-boss reports validate raw route receipts
  into path indexes and decode the current route or matched pair on demand.
  Attrition consumes legacy JSON arrays a route at a time and retains compact
  rows for matching and sorting. Diversity validates its final cohort
  without retaining all decoded receipts. Some exporters still collect
  compact output rows. These are small compared with retained raw evidence.
  [Development tools](../../../tools/README.md#optional-hard-limits-and-aggregate-measurement).

## Workstation evidence

Ubuntu systemd 259.9 supplied the user manager and cgroup-v2 peak counters.
Commands were run sequentially. The calibration used a 3,072 MiB cap, a
64-task limit, zero swap, and case indices 14, 18, 58, and 62. The worker
settings remained at their defaults.

```bash
./.venv/bin/python -m tools.development_calibration \
  --output-dir /tmp/tenet-calibration.ZiOexQ/results \
  --memory-mib 3072 --max-workers 4 --timeout 120
```

| Cohort | Effective pool workers | Peak memory MiB | Peak tasks | Seconds | Copied replays |
| --- | ---: | ---: | ---: | ---: | ---: |
| Linked only | 1 | 157.3 | 7 | 2.104 | 0 |
| Linked with diagnostics enabled | 1 | 157.5 | 7 | 2.103 | 0 |
| Linked only | 2 | 200.9 | 8 | 1.603 | 0 |
| Linked with diagnostics enabled | 2 | 201.0 | 8 | 1.603 | 0 |
| Staged Vesperion control | serial | 60.6 | 2 | 0.601 | 0 |
| Staged Vesperion with diagnostics | serial | 70.6 | 2 | 1.002 | 2 |

All four selections stopped at the linked `Domingo prefix` stage with
`patrol report unavailable: The Broken Patrol Line`, with matching outcomes
and zero invalid intents. They therefore give a short-prefix memory sample.
The staged battle produced matching outcomes and action sequences, with a
10.0 MiB peak increase in this one measurement. Admission declined four
workers under the observed workstation headroom. Keep the existing worker
estimates until there are measurements for longer earned routes.

A 64 MiB unit accepted a short command and recorded its peak. A separate
unit touched a 96 MiB allocation, returned 137, and recorded a 64 MiB peak
and one unit-local OOM kill. A one-second sleeping fixture returned 124 and
recorded a timeout. A third fixture's launcher received SIGKILL, after
which the service wrote `cancelled` and its workload PID disappeared.
Temporary receipts are in `/tmp/tenet-cgroup-acceptance.yJT8Rr`.

A standalone [late-boss reader](../../../tools/late_boss_report.py) smoke
compared 22 synthetic receipts with 20,000 action strings each. Both readers
returned 440,000 actions. GNU time reported 44,036 KiB maximum RSS for the
previous eager load and 16,772 KiB for the path index and streaming read.
Both elapsed readings were 0.04 seconds. This compares file retention with
synthetic action histories, independently of simulation and cgroup peaks.

## Verification and handoff

Automated verification covers controller configuration, refusal before
launch when a limit is absent, peak receipts, bounded JSON parsing,
and matched report identities. Full-cohort calibration remains open
because these linked inputs stop early. The separate desktop acceptance
check is to cancel an opt-in capped run from the normal VS Code/Codex UI
and verify the terminal unit state and editor responsiveness. The live
command-line cancellation and unit-local OOM checks above are complete.
