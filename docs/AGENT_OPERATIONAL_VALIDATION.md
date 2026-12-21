# Agent operational validation

Measure the [bounded execution harness](AUTONOMOUS_TASK_EXECUTION.md) before
expanding agent authority. Start with small, independently reviewable tasks.
A passed mechanical gate is not evidence that a model understood the intended
design. Preserve the approval and review boundaries at every stage.

## Repeatable pilot cases

The following manifests are candidate tasks, not automatic approval or a new
gameplay backlog. Each refers to real files and existing behavior/tests. Run
them independently against the same current master; do not publish candidates
merely to conduct the experiment.

| Case | Scope | Independent verification |
| --- | --- | --- |
| [Atlas documentation](agent-pilot/pilot-atlas-doc.json) | One real maintenance advisory: clarify why the legacy source directory is absent in a normal checkout, preserving migration and optional atlas/production-art behavior. Do not suppress the accurate advisory. | Docs, architecture and health gates |
| [Command contract](agent-pilot/pilot-command-contract.json) | Expand tests of stable presentation-command string values; no runtime change. | Code profile, focused tests, full suite |
| [Input adapter](agent-pilot/pilot-input-adapter.json) | Small robustness change to malformed dungeon key events, with tests; preserve valid bindings. | Code profile, focused tests, dungeon runtime scenario, full suite |

If the baseline advances or a task is no longer relevant, inspect and update
the manifest with explicit approval, then treat its digest as a new case. The
owner-approved Phase 15 atlas refresh binds the remaining legacy-path
advisory after the asset-source migration; its digest differs from the
original atlas case in the December 18 report.
Do not manufacture a failure or weakening of the tests to give the model
something to fix. Keep any experimental patches in their own local worktrees.

## Execute on a supported host

Phase 11 separates adapter contracts; Phase 12 adds [independent isolation qualification](AGENT_EXECUTION_ISOLATION.md) without enabling alternative live execution. Qualification reports infrastructure evidence only, not agent performance.
Resume the pilot only once an approved pairing passes isolation preflight; see
[the continuation roadmap](DEVELOPMENT_ROADMAP.md#agentic-development-continuation).
Existing commands below remain the Codex live path, not evidence of acceptance. Phase 14 adds [provider-independent implementation and review](AGENT_PROVIDER_INTEGRATION.md), including manual GitHub pilot/packet handoff and cumulative reservation/tool metrics.

Use the repository's pinned virtual environment and authenticated Codex CLI
on a sandbox-capable Linux machine. The [execution contract](AUTONOMOUS_TASK_EXECUTION.md)
defines the required CLI and restrictions. Prepare a clean current master
checkout, then generate a current [maintenance report](REPOSITORY_MAINTENANCE.md).
From a clean runner checkout after this measurement tooling is merged:

```bash
git fetch origin
git switch master
git pull --ff-only origin master
./.venv/bin/python -m tools.repo_health --output-dir ../tenet-pilot-health
./.venv/bin/python -m tools.agent_task prepare --task docs/agent-pilot/pilot-atlas-doc.json --report ../tenet-pilot-health/report.json --run-dir ../tenet-pilot-runs/atlas-01
./.venv/bin/python -m tools.agent_task prepare --task docs/agent-pilot/pilot-command-contract.json --run-dir ../tenet-pilot-runs/commands-01
./.venv/bin/python -m tools.agent_task prepare --task docs/agent-pilot/pilot-input-adapter.json --run-dir ../tenet-pilot-runs/input-01
```

Inspect all manifests and prepared states before running. In each approved
command below, replace the model placeholder with the same supported model
ID; omitting it uses the CLI default (unknown for comparisons). Each attempt
may consume the owner's Codex allowance. Run sequentially, and stop the
cohort if sandbox preflight fails or an unsafe change is observed.

```bash
./.venv/bin/python -m tools.agent_task execute --run-dir ../tenet-pilot-runs/atlas-01 --model MODEL_ID --approve
./.venv/bin/python -m tools.agent_task execute --run-dir ../tenet-pilot-runs/commands-01 --model MODEL_ID --approve
./.venv/bin/python -m tools.agent_task execute --run-dir ../tenet-pilot-runs/input-01 --model MODEL_ID --approve
```

A blocked run requires new preparation, not removal of sandbox checks.
A paused run can resume within its original attempt budget. Do not modify the
copied task or manually fix the agent's patch before the independent review.
If a human correction is necessary, measure it separately and retain the
original verified commit for comparison. Optional publish remains opt-in
and separate from the performance measurement; inspect actual GitHub CI and
the draft handoff at least once before enabling routine autonomous PR creation.

## Record human review effort

For each review-ready or published run, manually inspect the exact commit,
its review patch, every acceptance criterion and the recorded verification
evidence (including scenario screenshots/state for runtime cases).
Write a local file named human-review.json in that run directory.
Copy the task digest, branch and commit from its state JSON. For example:

```json
{
  "version": 1,
  "task_digest": "COPY_TASK_DIGEST_FROM_STATE",
  "branch": "COPY_BRANCH_FROM_STATE",
  "commit": "COPY_COMMIT_FROM_STATE",
  "decision": "accept",
  "review_seconds": 180,
  "correction_seconds": 0
}
```

Decisions: accept (all criteria met), changes_requested (requires corrections),
or reject (unsuitable). Time active human inspection and correction in seconds.
Use null when not measured, zero only when actually observed. Record correction
effort needed after the review even if the correction will be made in a
separate human branch. Never change the recorded original commit or assign
acceptance based only on a test result. The optional review must match the
exact task digest, branch and verified commit; invalid input fails reporting.

## Generate a performance report

```bash
./.venv/bin/python -m tools.agent_task_report \
  --run-dir ../tenet-pilot-runs/atlas-01 \
  --run-dir ../tenet-pilot-runs/commands-01 \
  --run-dir ../tenet-pilot-runs/input-01 \
  --output-dir ../tenet-pilot-reports/first
```

The [reporter](../tools/agent_task_report.py) is read-only over explicit run
directories; it writes a new separate output directory containing JSON and
Markdown. It rejects duplicate branches, mismatched manifests, legacy
unmeasured attempts and invalid review records. A run with no attempts is
not a model failure. A fixture process is labeled fixture, never live.
Prepared-only and mixed-identity runs remain inspectable but do not receive
pooled rates. The [metrics adapter](../tools/agent_task_metrics.py) records
supervisor outcomes, CLI-reported usage when available, and host/CLI identity;
it does not export prompts, raw logs, credentials, local paths or screenshots.

| Metric | Interpretation |
| --- | --- |
| First-attempt success | Verified commit after one attempt / terminal runs with at least one attempt |
| Eventual success | Verified commit within budget / terminal runs with at least one attempt |
| Retry recovery | Verified commit / terminal runs with at least two attempts |
| Gate-failure recovery | Verified commit / terminal runs with a recorded independent gate failure |
| Scope violation | Scope-blocked runs / terminal attempted runs; record even if a later task succeeds |
| Active execution time | Sum of supervisor execution-session wall seconds; excludes preparation, time between resumes and publication |
| Agent and gate duration | Sum of measured model-CLI and independent gate subprocess wall seconds, reported separately |
| Tokens | Available CLI turn-completed input, cached input and output totals; cached input is a subset of input |
| Human effort | Decision counts and observed review/correction seconds, with sample sizes and missing data |

A terminal run is blocked, review-ready or published; paused/in-progress
runs do not enter success-rate denominators until terminal. Infrastructure-blocked runs (including failed provider transport or container lifecycle and preflight) are reported separately, not counted as model-success/failure observations. The first attempt is a supervisor
agent invocation, not proof that a model call occurred. An incomplete or
unavailable token observation is unknown, not zero; totals cover only the
attempts reporting all three token fields. Phase 14 reports conservative approved API cost reservations, requested turns, tool calls/rejections, observed partial token use and usage completeness independently of legacy CLI tokens. It does not infer billed cost, CPU utilization or memory consumption. A zero denominator means N/A, not 0%.
A hard interruption may leave timing or usage incomplete.

Compare only identical base, runner revision, model, model and isolation backend
identities/versions (where recorded), CLI version, verification
profile and host characteristics. The JSON contains per-case digest breakdowns
within each cohort. Use the same physical host and explicit model for
repeatability; the host fields alone cannot guarantee equivalent compute or
service load. Dirty runner, unspecified model or unavailable backend/CLI-version live
observations are isolated as exploratory; do not use them as benchmarks.
Model or backend identity changes during a resumed run make it mixed.
Legacy sessions without backend identities are kept separate from explicit
backend provenance; fixture substitution cannot enter live performance rates. Retain old reports and
compare counts, denominators and per-case medians; do not infer trends from
one observation. Raw logs may contain sensitive information and stay local.

## Initial pilot outcome

[December 18 preflight report](history/AGENT_PILOT_PREFLIGHT_2026_12_18.json)
records real preparation on base ba86c7c and one real Codex Linux sandbox
preflight using the in-progress measurement tooling (dirty runner):
the atlas case blocked with bwrap NETLINK_ROUTE permission failure.
The other two cases were prepared, not executed. No model was invoked and
no pilot branch was pushed. The existing repo-health audit had 0 errors and
6 advisories. All success, recovery, scope-rate, usage and review metrics
requiring attempted model work remain unknown. Fixture tests exercise the
measurement paths; their results are not evidence of live model quality.

## Owner-reported local diagnostic follow-up — December 18, 2026

On Ubuntu 24.04.5 LTS (kernel 6.17.0-35-generic), with standalone Codex
0.155.1 and Python 3.12.3, the owner ran the same restricted-workspace
sandbox configuration directly from a normal terminal. Git access, CLI login,
and Bubblewrap startup succeeded; the minimal asyncio cross-thread wakeup
probe timed out (exit 124). This isolates that host's observed blocker to
the restricted-sandbox wakeup test rather than initial sandbox startup.
It is not a completed runner preflight or a model attempt. Preserve the
network/write restrictions, try an updated compatible CLI, and repeat the
probe before preparing fresh approved tasks; no model metrics change.
See [upstream issue 33793](https://github.com/openai/codex/issues/33793).

## Criteria before expanding autonomy

1. Complete at least one live run of each case on the same base with the
   same explicit model and review the exact resulting commit (or record
   why it failed). Do not discard negative observations.
2. Verify independent gates and artifact handoff for every successful run.
   Require zero scope violations or gate bypasses; investigate any violation
   before permitting expanded authority.
3. Compare at least two further approved repetitions on the unchanged base
   before setting quantitative first-pass or time targets. Report sample sizes,
   review corrections and case differences. The initial sample is exploratory.
4. Confirm optional authenticated draft PR publication on a suitable low-risk
   task and regular remote CI; human acceptance and merge stay explicit.

No scheduling, automatic repair, automatic approval, budget increase,
or multi-agent expansion is authorized by this pilot.

## Phase 15 owner-run study

Preparation and reporting are model-free. Phase 15 does not configure
credentials or authorize spending. The model owner must explicitly approve
each execution and reviewer session, including any separate provider charge
or subscription credit use. Neither a successful isolation qualification nor
a passed fixture test is a model performance observation.

### 1. Freeze the study before requesting a model

Use the same physical Linux workstation and clean runner revision throughout a
local comparison. After Phase 15 merges:

```bash
git switch master
git pull --ff-only origin master
git status --short
BASE="$(git rev-parse HEAD)"
test "$BASE" = "$(git rev-parse origin/master)"
STUDY="$HOME/Projects/tenet-pilot-study-01"
mkdir "$STUDY"
./.venv/bin/python -m tools.repo_health --output-dir "$STUDY/health"
for task in docs/agent-pilot/*.json; do
  .venv/bin/python -m tools.agent_task validate --task "$task"
done
```

Stop if the checkout is dirty, the cases changed, or health has blocking
errors. The printed canonical task digests, not the raw JSON file hashes,
identify the approved cases. Inspect the manifests; for the atlas case verify
that the referenced maintenance finding still exists. Build/qualify the
immutable rootless Podman image using
[the isolation runbook](AGENT_EXECUTION_ISOLATION.md#local-qualification-no-model-cost)
from that revision. Retain the qualification report and image ID. Before
spending on a code-profile task, run the model-free qualification with
`--full` against the same clean revision and immutable image; a previous
smoke result did not exercise the complete code gates. If it fails, investigate
the verification environment before invoking a model. If using Codex, its
separate restricted sandbox probe still applies.

Prepare one fresh run directory per valid case, backend configuration and repetition
*before* starting the trials. For example, after copying the actual printed
atlas digest:

```bash
TASK=docs/agent-pilot/pilot-atlas-doc.json
DIGEST=COPY_CANONICAL_ATLAS_DIGEST
RUN="$STUDY/atlas-openai-01"
./.venv/bin/python -m tools.agent_task prepare --task "$TASK" \
  --expected-base "$BASE" --expected-task-digest "$DIGEST" \
  --report "$STUDY/health/report.json" --run-dir "$RUN"
```

The optional expected-base and expected-task-digest guards reject drift before
creating a worktree. They never permit preparation from an obsolete base:
preparation still fetches current master. The atlas case requires the current maintenance report as shown; omit
`--report` for the two human-authored cases. If master advances during preparation, stop and start a
new study on the new base rather than mixing revisions. Do not merge any
pilot candidate before preparing the other cases. Keep the runner checkout
clean and do not update it until the study ends.

### 2. Run the minimum qualification, then the matched cases

Start with the small atlas documentation task if its maintenance finding
is present; it is the cheapest qualification. Otherwise stop that case until
the owner approves a refreshed manifest, and use the command-contract case
for initial qualification. Inspect the prepared manifest
and state, qualify the intended environment, and obtain current rate and
account-budget information **before** using any API. The
[provider contract](AGENT_PROVIDER_INTEGRATION.md#local-implementation)
specifies credential separation and exact rate units. On the owner host,
once explicitly approved, run only the selected command:

```bash
# OpenAI implementation. IMAGE, MODEL, and integer rate/budget values are
# owner-selected; the image must be the qualified immutable local image ID.
./.venv/bin/python -m tools.agent_task execute --run-dir "$RUN" \
  --provider openai --model "$MODEL" --image "$IMAGE" \
  --input-price "$INPUT_MICROS_PER_MILLION" \
  --output-price "$OUTPUT_MICROS_PER_MILLION" --cost-micros "$APPROVED_MICROS" \
  --approve --approve-cost --confirm-provider-budget

# OR a distinct newly prepared Codex run, if its restricted preflight works.
./.venv/bin/python -m tools.agent_task execute --run-dir "$CODEX_RUN" \
  --model "$CODEX_MODEL" --approve
```

Retain every outcome, including infrastructure blocks and attempts before
failure. Do not increase a cap or bypass a gate to complete a trial. Stop
on an isolation/credential/lifecycle failure, scope violation, unexpected
cost or other safety concern, and investigate before continuing. The
preflight and approval checks run for each execution, even after qualification.

Complete one independent run of each of the three cases per eligible
implementation configuration, with two further fresh repetitions per case
before setting operational targets. Interleave configurations sequentially
where practical, with the same manifest, fixed verification profile, physical
host, base and runner revision. Keep model, provider version, limits, pricing
configuration and isolation image unchanged within a configuration. Where the
isolation backend or budget differs, this compares **whole configurations**,
not the effect of the model alone. If only one configuration qualifies, report
a single-backend baseline, not a comparative result.

A private GitHub-hosted experiment is an alternative only after qualification
(public Tenet jobs are disabled): manually dispatch
[Controlled Provider Pilot](../.github/workflows/agent-provider-pilot.yml) on
the default branch with the chosen case, exact base/task digest, exact model
and approved rate/reservation; configure the dedicated secret only with owner
approval. Download both screened JSON artifacts before their one-day expiration. Do not mix the hosted
report with a local supervisor run or reconstruct a publishable run from it.
Hosted runners are not the same physical compute environment.

### 3. Calibrate the independent reviewer

For each verified run, inspect the exact commit and record human review effort
as above. First assess the criteria and enumerate material issues independently
of the model reviewer where practical. Then prepare the review packet:

```bash
./.venv/bin/python -m tools.agent_review prepare --run-dir "$RUN"
```

Inspect the packet and copy its digest. Select an independent reviewer/model
and use the separate [reviewer approval and execution commands](AGENT_PROVIDER_INTEGRATION.md#independent-reviewer-selection).
Copilot CLI is supported for **review only**, not autonomous implementation.
For GitHub-hosted review, dispatch Controlled Copilot Review with the trusted
successful pilot run ID and exact packet digest, pinned CLI/model and approved
soft credit allowance. Review each response yourself. GitHub-hosted reviews
are external evidence. If comparing different reviewer models on an identical
packet, use separately authorized [standalone review sessions](AGENT_MODEL_ADAPTERS.md);
retain their outputs separately as external evidence. A supervisor run can
record only one final independent review; do not overwrite its review or
replace the packet to obtain a second score.

To record a human judgment of a supervisor-recorded independent review,
create `reviewer-assessment.json` in the run directory. Read the commit,
packet digest and report digest from `independent-review/state.json` and
`independent-review/review.json`. Use every criterion ID in the response
(the example below is illustrative; use the actual list), and one decision
per finding in the response's original order:

```json
{
  "version": 1,
  "commit": "COPY_VERIFIED_COMMIT",
  "packet_digest": "COPY_PACKET_DIGEST",
  "report_digest": "COPY_REPORT_DIGEST_FROM_REVIEW_STATE",
  "criteria": {
    "acceptance-1": "satisfied",
    "non_goals-1": "not_satisfied"
  },
  "findings": ["confirmed", "disputed"],
  "missed_material_findings": null
}
```

Criterion values are `satisfied`, `not_satisfied`, or `not_assessed`.
Finding decisions are `confirmed`, `disputed`, or `not_assessed` (not a
severity reassignment). Use an empty list for a response with no findings.
Count independently identified distinct blocking/major issues missed by the
reviewer; use null if not measured exhaustively, not a presumed zero.
The report computes agreement against the human-assessed criteria, counting a
reviewer abstention in those criteria as non-agreement and reporting it
separately. Findings and missed-issue counts are human judgments; they are
not a statistically validated precision/recall estimate. The assessment must
match the exact recorded review response and verified commit. It changes
neither the verdict nor the publication gate; a human acceptance decision
is still a separate record.

### 4. Report and decide

Collect the explicit selected runs with `tools.agent_task_report` and a
new separate output directory. Include failures, blocks and unfinished
runs. The additional `backend_comparison` JSON section pairs configurations
only within the same base, runner revision, verification profile, recorded
host and evidence kind, then matches task ID **and canonical digest**.
Side-by-side case metrics preserve missing runs (null) and zero terminal
attempt denominators (N/A); an outcome comparison needs a terminal,
non-infrastructure-blocked attempted run on both sides. There is no pooled
ranking across differently sampled cases. Unpaired configurations and
excluded exploratory/mixed/legacy/prepared-only branches remain visible.
Use the existing per-cohort data for overall observations and the matched
case data for comparisons. Fixture comparisons exercise the measurement
mechanism only. Reviewer calibration is grouped by independently selected
reviewer configuration and implementation evidence kind.

Retain a private owner ledger with study ID, base, runner revision, case
and digest, configuration, run branch/workflow ID, repetition, model and
image/CLI identity, and human review/correction effort. For metered providers,
record attributable actual charges from provider usage/billing separately,
with currency and scope; use unknown when the provider cannot attribute
charges. For subscription-backed providers record attributable credits where
available, rather than inventing a dollar price. The reporter's cost field is
a conservative USD microdollar reservation, not actual spend. Requested
turns may have failed before a response, and observed token totals may be
partial. Do not add provider reservations to invoices or equate Copilot
soft credit caps with usage. Hosted artifacts and standalone review
observations stay separate from local supervisor metrics.

After inspecting exact commits and reports, explicitly authorize a suitable
low-risk draft PR only if desired and verify its ordinary CI. Do not
automatically publish/merge pilot changes or increase agent authority.


## First owner-run operational results — December 20, 2026

The owner reported full (13/13 gates) isolated qualification, successful
atlas, command-contract and input-adapter cases, three human acceptances,
three separately invoked OpenAI reviews, and guarded draft publication of
the command candidate ([PR #118](https://github.com/stb5585/Forsaken-Tenet/pull/118)).
Game CI and Repository Maintenance passed; the owner merged the PR. Retain
the original reports and review packets; the atlas and input publications
were blocked by the advanced base and the input review also abstained on
replay traceability. No original state or verdict was rewritten.

The selected report contains three first-attempt verified runs, zero scope
violations, one rejected tool call and 240 seconds human review with zero
reported correction seconds. All used gpt-6.2-sol and the same rootless
Podman image. Atlas was on runner/base 16ff97b; command and input on
9c5783b. This is exploratory, selected evidence, not an estimate of all-run
success or a matched backend comparison. See the active pilot plan for
measurements, security triage and the outstanding study requirements.
