# Standalone gameplay verification

The verification matrix is a deterministic, **model-free** development tool. It
requires a normal POSIX checkout (Linux is the CI target), Python 3.12, and the
pinned game/development dependencies. It does not start Codex, use API keys,
invoke an agent, require Git credentials, create a worktree, or depend on the
Codex workspace sandbox. It is not a fix or bypass for that sandbox.

## Run locally

From the repository root, after the pinned dependency installation described in
[Game CI](../.github/workflows/main.yml):

```bash
./.venv/bin/python -m tools.gameplay_verification --profile standard --output-dir tmp/gameplay-verification/standard-01
./.venv/bin/python -m tools.gameplay_verification --profile extended --output-dir tmp/gameplay-verification/extended-01
```

Choose a **new** output directory; existing results are never overwritten. The
supervisor uses the same Python executable to launch each case in a fresh
process, sets dummy video/audio drivers and a unique writable game-data path,
and does not read normal player saves. Campaign saves are retained inside the
case evidence directory. Every case has an outer 105-second wall-clock
deadline, and runtime workers retain their own 90-second deadline. The
supervisor cleans up each case's process group and continues after a case
timeout. Python exits 0 when all cases pass with matching evidence, 1 for a
failed or timed-out case, and 2 for invalid invocation or output path.
Handled interruptions return 130 and record cancellation when the case
supervisor can update its report. Abrupt termination can leave the last
recorded running and pending statuses. The CLI shares the workstation's
[heavy-run slot](../tools/README.md#development-workload-limits).

## Profiles and coverage

| Profile | Campaign checkpoints | Real SDL runtime | Cases |
| --- | --- | --- | ---: |
| Standard | All 9 scenarios at seed 1337 | All 21 scripts at seed 42 | 30 |
| Extended | All 9 scenarios at seeds 1337 and 42 | All 21 scripts at seed 42 | 39 |

The [campaign harness](CAMPAIGN_CHECKPOINT_HARNESS.md) runs actual quest,
progression, combat and save services, including one representative two-tier
promotion route for each of the five base class lineages. The
[runtime harness](RUNTIME_INSPECTION_HARNESS.md) sends actual SDL input and
captures real rendered frames, including last-key interaction and paired
combat focus/target resolution. Runtime seeds stay fixed because scripts
contain exact gameplay assertions; extended is not a random gameplay fuzzer.

The ordinary [Game CI](../.github/workflows/main.yml) executes every built-in
runtime scenario and the campaign pytest replays on changes. The separate
[Extended Gameplay Verification workflow](../.github/workflows/gameplay-verification.yml)
runs the extended profile weekly (Monday 09:15 UTC) and via manual dispatch.
It uses a read-only repository token and fresh dependency installation, never
opens an issue, submits a change, or runs Codex. After merge, use the Actions
workflow's **Run workflow** control to request an immediate independent run.

## Evidence and diagnosis

- `report.json`: checkout revision/dirty flag, profile, per-case status, seed,
  elapsed time, child command, exit code, completed checkpoint/step count,
  error and relative paths to reports/logs. The report is updated before and
  after each case, including pending cases.
- `summary.md`: concise matrix table, also published to the Actions job summary.
- `cases/<family>-<scenario>-<seed>/command.log`: subprocess output.
- `cases/.../evidence/`: campaign checkpoint reports, synthetic saves and combat
  logs, or runtime script, report, SDL captures, trace and worker log.

A missing, malformed, nonmatching or incomplete child report is a failure even
when its command exits successfully. For the fixed runtime script, the runner
also checks each completed trace step and named capture; campaign cases must
retain their expected checkpoint count and corresponding saves. Review the failing
case's child report and command log, then its trace/capture or checkpoint;
reproduce the same scenario and seed with the original harness CLI and a fresh
directory. Cases after a failed case still run. CI retains the aggregate reports,
logs, captures and synthetic checkpoint/trace/battle JSON for seven days;
raw saves, private application data and temp files are not uploaded.

## Limits and extension

This is targeted regression evidence, not a complete playthrough or a proof of
visual quality, input hardware compatibility, game balance, encounter rollout
readiness, or progression across every branch. The fixtures skip travel and
use controlled resources, enemies and presentation adapters where documented.
Wizard affinity, familiar-dependent paths, additional floor and endgame
sequences, key-dependent quest eligibility across disk reload, and full
multi-enemy encounter settlement are separate coverage opportunities. Keep the
[manual queue](playtest/CURRENT.md) open; inspect screenshots and play in-game
for actual acceptance.

Add new bounded scenarios through their owning harness, keep the matrix catalog
and CI inventory aligned (covered by regression and semantic documentation
checks), and test deterministic replays and negative assertions. Do not loosen
verification or approve gameplay changes to make a fixture pass.
