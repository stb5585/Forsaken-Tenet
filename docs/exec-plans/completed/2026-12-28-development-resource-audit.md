# Development tooling resource and subprocess audit

Status: Completed in PR #175. Workload audit delivered. Calibration and profiling proceeded in successor plans.

The audit baseline is `09d9c2a3` (PR #174). The findings below describe that
revision. The implementation is summarized under [Delivery](#delivery). The scope is checkout tooling, its subprocesses, and
the local and CI entry points that invoke them. Preserve deterministic seeds,
gameplay and save contracts, and the identity, ordering, and meaning of existing
evidence. The original audit made documentation changes only.

## Incident evidence

- The local kernel journal records a **global OOM at 12:48:11 EST on December
  28, 2026**. It selected VS Code process 75519, which had about 631 MiB RSS.
  Only 20 KiB of the 4 GiB swap was free. The workstation has 16 GB installed,
  reports about 14 GiB usable, and now has about 20 GiB of swap. More swap gives
  workloads extra room at the cost of potential paging. It supplies no
  concurrency limit.
- The task table contains **45 entries named `python` and one named
  `python3`**. Three PID clusters each contain 13 Python entries
  (82683–82703, 363098–363135, and 380478–380501). Their summed RSS at the
  snapshot was approximately 1, 189, and 322 MiB, respectively. The first
  cluster was largely swapped out. Python PID 532670 was outside those groups
  and held about **1.96 GiB RSS**, almost entirely anonymous. The snapshot also
  lists Codex and sandbox processes. Summed RSS can count shared pages more
  than once and cannot recover an earlier peak.
- The interpreter used for this audit reports 12 logical CPUs. A Black driver
  plus 12 workers is consistent with the observed group sizes. Local Codex
  command records show earlier uncapped Black invocations and a turn abort at
  the OOM timestamp. The kernel rows give PID and process name only. The
  inspected command and IDE records leave the worker groups and the 1.96 GiB
  process without a command association. Treat Black as a
  plausible contributor to the process count. Attribution of the resident
  peak, earlier aggregate pressure, and any role of campaign workloads
  remains open. The reported disappearance of the Python processes after the
  IDE restarted does not establish when or how they exited.

## Prioritized findings

| Priority | Classification | Finding |
| --- | --- | --- |
| P0 | Confirmed resource-control gap | Black defaults to a process pool sized by logical CPUs in the pinned version. Both fixed verification and Game CI invoke it without a worker cap. Campaign pools default to one worker but accept a higher positive count with no project-level upper bound. Independent local launches, including serial suites, can overlap without a common memory or worker budget. [Agent profile](../../../tools/agent_task_process.py), [Game CI](../../../.github/workflows/main.yml), [Black worker option](https://black.readthedocs.io/en/stable/usage_and_configuration/the_basics.html#workers). |
| P1 | Reproduced lifecycle defects | Gameplay verification kills the process group on timeout or an exception from `wait()`, but returns directly when the child exits, even on a nonzero status. A synthetic descendant survived both kinds of exit and parent-only `SIGTERM`. A one-worker Python 3.12 pool using the same context-manager pattern waited and ran queued work after parent-only `SIGINT`. Its worker survived parent-only `SIGTERM`. The eight pool entry points have no explicit cancellation or case deadline. [Gameplay supervisor](../../../tools/gameplay_verification.py#L89), [Python 3.12 executor contract](https://docs.python.org/3.12/library/concurrent.futures.html#concurrent.futures.Executor.shutdown). |
| P1 | Confirmed avoidable retention | `campaign_endgame` and `campaign_diversity` submit the whole cohort. Their `pending` dictionaries keep completed futures and therefore full decoded result objects alive until the run ends, even after the receipt is on disk. The endgame driver's separate compact CSV rows add to, and do not replace, those retained objects. Several other runners use eager, input-ordered Python 3.12 `map()`. One slow early case can hold many later results in memory and delay durable evidence. [Endgame](../../../tools/campaign_endgame.py#L2057), [diversity](../../../tools/campaign_diversity.py#L513). |
| P2 | Confirmed retention with workload-dependent cost | Single-process campaign commands, report exporters, and the serial balance suite retain output already reducible to rows or counters. Per-route copies, histories, and raw traces are separate costs. Some are required for deterministic evidence and gameplay continuity. Measure the largest case and parent separately before changing what gets collected. [Campaign resources](../../../tools/campaign_resources.py#L1578), [diversity export](../../../tools/campaign_diversity.py#L287), [combat simulation](../../../tools/analytics/combat_simulator.py#L104). |
| P2 | Confirmed observability gap | Gameplay case times and agent process durations already exist. There is no consistent record across tool entry points of effective workers, active processes, peak memory, or cleanup outcome. An OOM task-table snapshot cannot assign a process to a tool invocation. [Gameplay evidence](../../../tools/gameplay_verification.py#L171), [agent metrics](../../../tools/agent_task_report.py), [world-loading profiler](../../../tools/profile_world_loading.py). |

The audit confirms retention for the duration of a run and ways for workers
to outlive a launcher. Reproduction of the global OOM and evidence of growth
across completed cases or invocations remain open.

## Execution inventory

### Process pools, threads, and test runners

All eight first-party process pools pass `max_workers=args.workers` explicitly
and default to `--workers 1`. Even one worker uses a child in a pool-backed
mode. Budget-only and report-only options can skip the pool. No first-party
logical-CPU fallback or explicit multiprocessing start method was found in
these entry points. The checked environment uses Python 3.12 with `fork`.
Historical reproduction commands request as many as eight workers.
[Campaign reproduction evidence](../../history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#continuous-endgame-verification-pr-150-follow-up).

| Entry point | Submission and result handling |
| --- | --- |
| [campaign_diversity](../../../tools/campaign_diversity.py#L513) | Eager submit and completion-order route/error files. Completed futures stay referenced. |
| [campaign_endgame](../../../tools/campaign_endgame.py#L2057) | Eager submit and completion-order route/error files, then index-ordered compact CSV. Completed futures stay referenced. |
| [campaign_endgame_benchmarks](../../../tools/campaign_endgame_benchmarks.py#L213) | Eager ordered map. Writes and flushes CSV per observed result. |
| [cerberus_readiness](../../../tools/cerberus_readiness.py#L300) | Staged probes use an eager ordered map and write CSV by case. Receipt modes read existing evidence serially. |
| [encounter_balance_review](../../../tools/encounter_balance_review.py#L145) | Eager ordered map collected into a list, then CSV. |
| [floor_three_readiness](../../../tools/floor_three_readiness.py#L380) | Eager ordered map collected into a list for CSV and grouped win counts. Budget-only mode is serial. |
| [late_boss_readiness](../../../tools/late_boss_readiness.py#L128) | Eager ordered map, incremental rested CSV or per-route linked JSON. |
| [mid_campaign_readiness](../../../tools/mid_campaign_readiness.py#L280) | Eager ordered maps collected into lists for linked JSON, rested CSV, and grouped win counts. |

| Other surface | Defaults and process behavior |
| --- | --- |
| Black 26.5.1 | For multiple files, uses `--workers` or `BLACK_NUM_WORKERS` when supplied, otherwise `os.cpu_count()` in the installed `black/concurrency.py`. One worker selects a single-thread executor. The library cancels pending formatting futures on handled INT/TERM and waits for executor shutdown. Abrupt loss of the launcher is a separate case. |
| isort 9.0.1 | Serial for checked-in commands. Installed CLI supports `-j/--jobs` and uses a multiprocessing pool sized by CPU count for a negative value. |
| Ruff and native numerical libraries | Ruff performs file work on Rayon threads. For Rayon's automatically sized pool, `RAYON_NUM_THREADS` overrides a CPU-based default. NumPy-backed BLAS/OpenMP thread counts depend on the backend and environment. NumPy is a runtime dependency and SciPy is used by placeholder sound generation. Native threads may add memory and CPU load while sharing a single Python process entry. [Ruff check source](https://github.com/astral-sh/ruff/blob/main/crates/ruff/src/commands/check.rs), [Rayon defaults](https://docs.rs/rayon/latest/rayon/struct.ThreadPoolBuilder.html#method.num_threads), [NumPy configuration](https://numpy.org/doc/stable/reference/global_state.html#number-of-threads-used-for-linear-algebra). |
| pytest and pytest-cov | The dependency pins, pytest options, CI and fixed agent profiles have no xdist fan-out. No xdist plugin or pytest worker environment override was present in the audit venv. Some tests synchronously spawn fixture commands. An external IDE/test launcher can install and enable xdist independently. Recent xdist distinguishes `-n auto` (physical cores with fallbacks) from `-n logical`, and supports an integer cap. [Pytest configuration](../../../pyproject.toml#L75), [xdist worker selection](https://pytest-xdist.readthedocs.io/en/stable/distribution.html). |
| Serial studies | `campaign_resources`, `campaign_progression`, `campaign_checkpoints`, `run_balance_suite`, `capture_balance_suite`, `search_curated_pair_tuning`, and the independent single-process readiness/report tools use serial loops. The asset profilers and static checks do not create a first-party worker pool. The agent's asyncio wakeup probe uses one `to_thread` call. [Probe](../../../tools/agent_task_backends.py#L12). |

### Subprocess ownership and cleanup

| Launchers | Existing behavior and gaps |
| --- | --- |
| [Gameplay verification](../../../tools/gameplay_verification.py) and [runtime session](../../../tools/runtime_session.py#L695) | Matrix runs one case at a time in a new process group, with a case deadline and disk log. Runtime cases run a supervisor and one nested SDL worker in that group. The matrix exception path sends group KILL, then waits without a second deadline, and its normal/nonzero leader-exit path leaves remaining group members alone. Standalone runtime bounds and reaps the immediate worker on timeout through `subprocess.run`. Neither entry point installs an explicit TERM handler. Interrupted evidence can remain `running`. The SDL worker already streams its trace. |
| [Agent subprocess adapter](../../../tools/agent_task_process.py#L131), [Codex backends](../../../tools/agent_task_codex.py), [agent task](../../../tools/agent_task.py), [agent review](../../../tools/agent_review.py), [controlled task](../../../tools/agent_task_controlled.py) and [provider integration](../../../tools/agent_task_integration.py) | Shared adapter uses a new session, disk logs, a wall-clock deadline, an approximate 8 MiB log limit, group KILL in `finally` even after leader exit, and a 10-second leader wait. It cleans up same-group descendants when Python unwinds. Default TERM and parent SIGKILL need outside ownership. Nested session boundaries can put descendants outside a parent's process group. The per-run lock and the account lease for selected controlled paths serialize their own scopes. Recovery tracks leader PIDs or a named container, and direct benchmark, pytest, formatter, and IDE launches are outside those leases. [Lease](../../../tools/agent_task_lease.py). |
| [Rootless Podman verification](../../../tools/agent_task_isolation.py) and [isolation checkout](../../../tools/agent_task_isolation_checkout.py) | Podman create/init/start, inspected engine calls, and checkout commands are subprocesses. The container has a 4 GiB memory limit, zero extra swap, two CPUs of quota, a 512-task limit, and a watchdog. The adapter persists the named container before creation, removes it in `finally`, confirms removal, and supports exact recovery with an existing lease. This covers the qualified container path. The direct Codex path and local tools lack that common boundary. |
| [Remaining balance baseline](../../../tools/run_remaining_balance_baseline.py#L184), [distribution build](../../../tools/build_distribution.py), [audio diagnostics](../../../tools/diagnose_audio.py) | Baseline runs one child at a time, captures its complete stdout/stderr in memory before writing files, and has no timeout. Build invokes one PyInstaller command with no outer timeout/group cleanup. The installed PyInstaller hook machinery spawns isolated Python helpers and has its own child-exit cleanup. Audio runs sequential OS probes with playback deadlines. The initial `pulseaudio --check` has no deadline. |
| Git, CLIs, shell, and tests | Bounded synchronous Git/CLI calls also occur in [agent task](../../../tools/agent_task.py#L111), [agent metrics](../../../tools/agent_task_metrics.py), [agent security](../../../tools/agent_task_security.py), [repository health](../../../tools/repo_health.py), [maintenance intake](../../../tools/maintenance_intake.py), and the gameplay/runtime revision probes. These use direct-child subprocess APIs. Shell game launchers use `exec` or foreground commands. Workflow steps launch tooling sequentially within a job. Workflow-specific GitHub concurrency groups and hosted job deadlines do not coordinate a local workstation. Subprocess tests include tooling/distribution/launch fixtures, combat import checks, and agent, gameplay, and maintenance fixtures. |

## Where to stream and what to retain

- **Endgame, diversity, and linked readiness.** Bound submitted and completed
  but unwritten work to at most a small multiple of effective workers. Remove
  each future promptly after handling it. Commit the indexed result or error
  with an atomic rename, then release the full row. Build ordered summaries
  by iterating those receipts on disk. If parent IPC or serialization still
  dominates, have a worker commit its case file and return a compact outcome
  and path. Keep deterministic case IDs, fresh output directories, and
  explicit incomplete-run evidence. [Endgame and diversity receipt paths](../../../tools/campaign_endgame.py#L2074),
  [diversity exporter checks](../../../tools/campaign_diversity.py#L149).
- **Benchmarks and exports.** Reuse the existing per-case CSV pattern. For
  ordered output, cap the reorder buffer along with the submission window or
  spool by case ID and merge on disk. Maintain keyed wins, counts, sums and
  distributions as rows arrive. Integer turn histograms can reproduce the
  exact median and nearest-rank p90 without storing telemetry rows. Read one
  raw route at a time in diversity, continuity, late-boss and finale exports.
  Retain only compact baseline keys and per-group aggregates. Stage output
  until existing identity/completeness checks pass. [Diversity aggregates](../../../tools/campaign_diversity.py#L267),
  [continuity loader](../../../tools/continuity_report.py#L14),
  [late-boss exporter](../../../tools/late_boss_report.py),
  [finale exporter](../../../tools/finale_readiness_report.py).
- **Serial verification.** `campaign_resources` holds all routes with event
  snapshots and builds a whole JSON string before writing. Emit route
  JSON and summary/ledger rows incrementally. `campaign_progression` retains
  rows and repeatedly serializes the full accumulated report. Use append-only
  progress evidence and assemble the compatible final JSON once, without
  decoding every route at once. The standalone gameplay matrix already
  retains compact status rows and streams child logs. Its fixed, small
  checkpoint catalog and bounded runtime traces are low priority.
  [Resources loop](../../../tools/campaign_resources.py#L1578),
  [progression persistence](../../../tools/campaign_progression.py#L861),
  [checkpoint evidence](../../../tools/campaign_checkpoints.py#L195).
- **Per-route evidence.** Earned campaign routes legitimately hold a live
  player/world, and before/after snapshots support resource ledgers. Selected
  diagnostics copy the pre-fight scenario and then copy it again for each
  isolated replay. Those replay variants run sequentially and retain compact
  receipts, but can add a transient peak. Profile full versus existing
  `--linked-only` first. Consider an optional compact evidence mode or
  recording only the fields needed by each output. Some seed derivations
  use the number of logged events, and Cambion reads clue messages from the
  event list. Preserve the logical event count and required clue data when
  changing retention. [Event snapshots and seed use](../../../tools/campaign_resources.py#L360),
  [diagnostic copies](../../../tools/campaign_resources.py#L1339),
  [Cambion clue processing](../../../tools/campaign_endgame.py#L1634).
- **Combat batches.** `run_balance_suite` reuses a simulator that accumulates
  all prior `CombatStats` in `self.results` while consumers use each matchup's
  returned report. Both lists can point at the same objects, extending their
  lifetime across matchups. The simulator constructs one timeline entry per
  turn, although results export only the last 80. A fixed-size tail and a
  summary-only path can bound those costs. Preserve full action sequences
  and battle logs for consumers that request them. The simulator already
  unsubscribes analytics observers in `finally`. Profile engine logging and
  native allocations before making broader changes.
  [Suite loop](../../../tools/run_balance_suite.py#L1275),
  [combat result retention](../../../tools/analytics/combat_simulator.py#L125),
  [timeline tail](../../../tools/analytics/simulation_outcome.py#L138),
  [observer cleanup](../../../tools/analytics/simulation_runner.py#L135).

## Implementation phases for review

1. **Cap existing launch paths and add receipts.** Start development and CI
   Black at `--workers 1`. Keep regular pytest serial, use explicit integer
   caps if xdist is ever enabled, and use one native thread per worker in
   parallel simulation profiles. Default to one heavy suite per account
   across checkouts and a ceiling of four workers for the development
   profile. Recognize live background commands before starting a retry.
   Wire agent, local and CI entry points to the documented resource policy.
   Preserve each existing gate and its arguments apart from worker settings.
2. **Supervise the whole run.** Use the agent adapter as the starting point for
   a reusable POSIX supervisor with a case/run deadline, streamed file
   output, and a bounded cleanup sequence. Stop submitting on cancellation,
   cancel queued futures, then allow a short grace interval for active
   work. Send group TERM, escalate to KILL, reap owned children, and record
   terminal status and the cleanup result. Cover success and nonzero leader
   exit as well as exceptions. On Python 3.12 put the pool inside a
   supervised workload process rather than reaching into executor internals.
   For abrupt death, prefer a manager-owned Linux cgroup or systemd user
   service with group cleanup on stop, an independent lifetime deadline,
   and ownership across nested sessions. Reuse existing Podman limits
   and recovery for qualified runs. Use a unique scope plus boot ID and
   PID start time when recording local ownership. Reconcile interrupted
   runs before admitting replacement workloads. The uncontained fallback
   can handle ordinary signals and same-group children, with weaker
   guarantees after the supervisor dies. [Python 3.14 executor additions](https://docs.python.org/3.14/library/concurrent.futures.html#concurrent.futures.ProcessPoolExecutor.terminate_workers),
   [systemd termination policy](https://www.freedesktop.org/software/systemd/man/latest/systemd.kill.html),
   [cgroup v2 controls](https://docs.kernel.org/admin-guide/cgroup-v2.html).
3. **Make admission memory-aware and migrate the largest producers.** Add a
   shared limit resolver with explicit CLI requests, configurable worker
   ceiling, RAM budget and workstation reserve, and profile estimates for
   parent overhead and peak per worker. Cap the requested count by the
   task count, configured ceiling, available CPUs (including affinity and
   quota when known), and
   `floor((usable budget - parent allowance) / estimated worker peak)`.
   Compute usable budget from the minimum of configured budget, remaining
   cgroup budget, and host `MemAvailable` after reserve and reservations.
   Avoid double-counting in-use memory already reflected by the live
   readings. Exclude swap from admission. Use serial as the unprofiled
   default inside a bounded scope, and defer a run when there is insufficient
   headroom for even one worker. Enforce hard aggregate memory and task
   limits for managed workloads so a stale estimate cannot exhaust the
   workstation. Make one heavy workload the default even with free CPU.
   Migrate endgame/diversity first, then linked readiness, the already
   incremental CSV producers, and reports. Validate output parity before
   moving to inside-route retention changes.
4. **Calibrate and extend.** Measure small, isolated, one-worker cases
   first, including linked campaigns with diagnostics enabled and disabled,
   a rested benchmark, the balance suite, and a verification gate. Compare
   one, two, then up to four workers on the same inputs, one suite at a time,
   under a host cap. Profile parent and worker growth across repeated cases
   and long diagnostic routes. Use that evidence to tune default estimates
   and decide whether full log or copy reductions, or periodic worker
   recycling, pay for themselves.

### Metrics and incident capture

Extend the existing agent/gameplay reports or add a small sidecar to other
tools. Record run ID, revision, suite/profile and case ID or seed, UTC start,
monotonic elapsed and cleanup seconds, exit reason, requested/effective
workers, observed active worker and task peaks, and peak outstanding results.
Write progress and final receipts incrementally. Capture the resolved
resource budget so a later run can explain why fewer workers were admitted.

On Linux, read per-run cgroup `memory.peak`, `memory.events` and, where
available, `pids.peak` before the unit is removed. The cgroup memory peak
includes the tree and other charged memory such as file cache. For
attribution, separately sample PID/PPID, process group, start time and
`VmHWM` or `smaps_rollup` PSS where accessible. Do not add independent
per-process peak RSS values and call the result simultaneous tree memory.
`tracemalloc` is useful for Python allocations. It does not cover native
SDL/NumPy memory. Store an allowlisted command label and scope identity,
without full environment values or raw command lines. These fields would
make a future kernel task dump correlatable. [Linux memory and PID accounting](https://docs.kernel.org/admin-guide/cgroup-v2.html#memory).

### Regression and acceptance tests

| Test | Required observation |
| --- | --- |
| Real sleeping parent/child/grandchild fixtures | Success, nonzero exit, exception, timeout, parent-only SIGINT/TERM, and a descendant ignoring TERM leave no live owned processes after the cleanup deadline. Verify logs, terminal status and that an unrelated process survives. Run each fixture with an outer test watchdog and guaranteed reaping. |
| Managed supervisor death and restart | Kill only the workload supervisor with SIGKILL. The outside manager cleans up the owned workload, the next launch accounts for incomplete evidence, and stale identity or unconfirmed cleanup cannot cause a double launch. Test Linux-only where the manager is available. |
| Pool failure and bounded backlog | Use one or two workers. Test a worker exception, unexpected worker exit, SIGINT/TERM during queued work, a blocked earliest case, and a slow/failing writer. Assert maximum outstanding submissions and buffered results. Completed receipts remain readable and final order is reproducible. |
| Admission and host contention | Inject CPU limits and memory availability, including absent metrics, constrained cgroups, too little RAM and concurrent reservations. Exercise two lightweight launchers for the same lease. Verify aggregate limits, clear refusal/defer status, recovery and no overlap of heavy work. |
| Streaming/report parity | Compare small deterministic serial and parallel outputs with current route identities, seeds, win/turn counts, exact percentile definitions, failure classification and save receipts. Verify missing/duplicate/wrong-policy cases still fail and cancellation never publishes a complete report. Preserve Cambion clue and logical event-count behavior. |
| Retention and metrics | Use bounded synthetic payloads to assert object release or bounded queue size and count repeated cases. Use isolated opt-in integration measurements for peak memory, worker counts and native allocations with workload-specific budgets. Keep CI unit tests independent of absolute workstation RSS. |

## Verification and handoff

Static searches covered tracked launchers, tooling, quality commands, workflows,
tests, pins and installed dependency implementations. The kernel evidence
was read with the following command. It contains the OOM event and process-name
table used above.

```bash
journalctl -k --since '2026-12-28 12:48:08' --until '2026-12-28 12:48:14' --no-pager -o cat
```

The temporary Linux probe at `/tmp/tenet-resource-audit.Ejxqq4/lifecycle.py`
ran short subprocess fixtures serially. An independent Linux subreaper
cleaned up surviving fixture descendants. Gameplay timeout and the agent
adapter's timeout and successful leader exit cleaned up the same-group
descendant. Gameplay normal/nonzero leader exit, parent-only gameplay TERM,
and parent-only pool TERM left live probe descendants. Parent-only pool INT
waited and ran queued work before exiting. The exact probe invocation was
`env PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 ./.venv/bin/python /tmp/tenet-resource-audit.Ejxqq4/lifecycle.py`.

The focused test run passed 23 tests, including one real campaign checkpoint
case, a runtime timeout, agent timeout, and report integrity fixtures.

```bash
env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 PYTEST_ADDOPTS= SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ./.venv/bin/python -m pytest -q \
  tests/tools/test_gameplay_verification.py \
  tests/tools/test_agent_task.py::test_supervised_real_subprocess_times_out \
  tests/tools/test_runtime_session.py::test_supervisor_enforces_wall_clock_timeout \
  tests/tools/test_campaign_diversity.py::test_report_rejects_wrong_race_policy_missing_and_unsettled_ending \
  tests/tools/test_campaign_diversity.py::test_pacing_export_preserves_itinerary_identity
```

All probes used one pool worker or serial execution and no overlapping
simulation suites. A separate `collection` checkpoint smoke at seed 1337
passed all four checkpoints in 0.565 seconds of case time. GNU time reported
0.59 seconds wall time and 79,100 KiB maximum RSS for the invocation. This
sample is for a short checkpoint and does not give simultaneous process-tree
memory or a budget for a linked campaign.

```bash
env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1 \
  /usr/bin/time -f 'elapsed=%e s max_rss=%M KiB' ./.venv/bin/python -c 'from pathlib import Path; from tempfile import TemporaryDirectory; from tools.gameplay_verification import Case, run_case
with TemporaryDirectory(prefix="tenet-audit-gameplay-") as directory:
    result = run_case(Case("campaign", "collection", 1337), Path(directory))
    print({key: result[key] for key in ("status", "elapsed_seconds", "completed_units")})
    raise SystemExit(result["status"] != "passed")'
```

The context gate, semantic documentation gate (30 claims), source-wide Ruff,
and the fixed strict mypy baseline (31 checked files) passed.

```bash
./.venv/bin/python tools/check_agent_context.py
./.venv/bin/python -m tools.check_doc_drift
RAYON_NUM_THREADS=1 ./.venv/bin/python -m ruff check src
./.venv/bin/python -c 'import sys; from runpy import run_module; from tools.agent_task_process import MYPY_TARGETS; sys.argv = ["mypy", "--strict", "--follow-imports=skip", *MYPY_TARGETS]; run_module("mypy", run_name="__main__")'
```

PR #175 delivered the worker caps, lifecycle supervision, and bounded
submission. The [follow-up calibration](2026-12-28-development-resource-calibration.md)
records the opt-in systemd launcher, measured workloads, and remaining desktop
acceptance.

## Delivery

- Added a single local slot for managed heavy suites, a RAM-aware worker
  ceiling and explicit one-worker Black invocations in both fixed profiles.
- Added process group supervision and an independent EOF watchdog. Synthetic
  tests cover surviving descendants on normal leader exit and supervisor
  SIGKILL. The baseline bundle streams stdout and stderr to files.
- Bounded outstanding results across all eight campaign pools. Endgame and
  diversity persist atomic case receipts. Diversity export reads one route at
  a time and computes turn percentiles from histograms. Linked resources and
  readiness stream their route arrays. Combat traces retain the exported
  80-turn tail and the balance driver releases prior matchup results.
- Run receipts include duration, RSS high-water marks, effective workers and
  outstanding submissions. PR #175 left aggregate cgroup measurements,
  workload calibration, and downstream report retention to the linked follow-up.

See the [current tooling guide](../../../tools/README.md#development-workload-limits)
for settings, operating scope, and receipt locations. Historical worker counts
in campaign evidence describe the commands used at the time.
