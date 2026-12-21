# Execution plan: Phase 15 operational pilot comparison

Status: First owner-run implementation/review/publication study succeeded; evidence refinement, security hardening, matched repetitions and comparison outstanding.

## Scope and exit gate

Continue from merged [PR #113](https://github.com/stb5585/Forsaken-Tenet/pull/113).
Measure equivalent explicitly approved tasks across supported model/isolation
configurations. Keep independent verification, budget, scope, publication,
correction and review approvals unchanged. The owner selected infrastructure
preparation only and will conduct live model trials; no live model calls,
tokens or charges were initiated.

## Milestones

- [x] Synchronize merged master and inspect the actual provider/isolation
  selection and measurement contracts.
- [x] Validate current cases against the merged base, including the maintenance
  finding binding, refresh the stale atlas case with explicit owner approval,
  and retry the restricted model-free Codex probe.
- [x] Add optional exact base and canonical task-digest guards to preparation;
  keep current-master-only intake and use guards in the manual hosted pilot.
- [x] Add matched per-case backend comparisons, with explicit missing and
  infrastructure-blocked observations and no pooled cross-task ranking.
- [x] Add optional commit-, packet- and report-digest-bound human reviewer
  calibration, separate from review verdict and publication.
- [x] Document a repeatable owner-run study and separately tracked costs.
- [ ] Run at least one approved live repetition per current case and eligible
  configuration, inspect exact commits, calibrate independent review, and
  record time/usage/cost/recovery/effort; follow with two further repetitions.
- [x] Confirm explicitly approved draft publication and real remote CI for a
  suitable low-risk candidate (PR #118); owner merged.
- [ ] Review matched evidence with owner before expanding agent authority.

## Evidence and decisions

Base: `e101127db4be569926a33ddd971887d1eec07f84` (PR #113 merge).
GitHub Game CI (run 50541307798) and Repository Maintenance (run
50541307813) reported success on this base. A clean baseline audit locally
reported 0 errors and 3 advisories. All three active cases (including the
owner-approved atlas refresh) validated and prepared in actual Git worktrees
on that same base with the following canonical task digests:

- `pilot-atlas-doc`:
  `b33981352e150973a8e5c5b2ff150354d5d8dba0aabc91151997cee80c89ee33`.

- `pilot-command-contract`:
  `d22709b808395bcebdd2b39e96e8b7b878b4920737d44f252fb500874817da8b`.
- `pilot-input-adapter`:
  `eeae4497ccca07f26d8ba60b8ab4bb3e0850cb9c09ab0110c7a28488e5af32d2`.

The original `pilot-atlas-doc` finding `doc.path_candidate:1b1149b200b822b4`
was absent in the current health report. Preparation correctly refused it
before allocating a worktree. The actual remaining atlas advisory is
`doc.path_candidate:46566957d9d53dfb`, for the legacy source path in
`docs/DUNGEON_TILE_ART.md`; the source layout and preservation wording
changed after the original pilot was authored. The owner explicitly approved
refreshing the manifest against that actual advisory. Preparation of the new
case passed, with unchanged docs-only edit scope, verification and limits.
No owner document, builder or production asset was edited for the pilot.
The refreshed digest identifies a different case, and the earlier intake
block is not a model failure.

The Codex sandbox adapter's actual non-model write-boundary/asyncio preflight
against the prepared command-case checkout returned exit 1 after 0.1 s,
using codex-cli 0.172.0-alpha.2 (Linux x86_64, Python 3.12.16):
`bwrap: loopback: Failed to create NETLINK_ROUTE socket: Operation not permitted`.
No model authorization or invocation occurred, no deterministic candidate
gate ran, and no candidate commit or remote pilot branch was created.
Podman and Copilot CLI were not installed on this development host; provider
credentials were not configured. Prior owner-hosted Podman qualification
remains evidence specific to that revision/image/host, not a new model run.

Compare only exact matched task digests on the same base, runner revision,
profile, recorded host characteristics and evidence kind. Use the same
physical machine for repeatability; identity metadata does not attest
hardware equality. Backend/model/budget changes define distinct
configurations, not independent causal variables. Fixture and external
review results remain separately labeled. The human reviewer assessment
records agreement, abstention, confirmed/disputed/unassessed findings and
optional missed material issue count, not a proof of correctness, a new
approval, or a statistically valid precision/recall estimate. Actual provider
billing must be recorded separately by the owner; reservations are not bills.

See the [Phase 15 runbook](../../AGENT_OPERATIONAL_VALIDATION.md#phase-15-owner-run-study)
and [provider integration contract](../../AGENT_PROVIDER_INTEGRATION.md).
Copilot CLI remains review-only. The GitHub review response is external,
not a local live attestation. Backend comparison is still incomplete until
sufficient live comparable evidence exists.

## Verification

Focused supervisor, adapter, independent review, isolation and Phase 15
regressions: 154 passed, including actual Git fixture preparation, pin
mismatch refusal, exact-case pairing, missing/blocked trial separation,
incompatible environment/evidence exclusion and exact human-assessment binding.
Further focused pilot, context, maintenance intake and repository-health
regressions: 86 passed (10 pilot tests overlap). Full-tree Black and isort,
source Ruff and changed-tool Ruff, strict mypy baseline (25 files), agent
context, dependency graph, asset budget, 198 typed abilities, deterministic
contact fit and diff checks passed. Health comparison: 0 errors, 3 persistent
advisories, no new/resolved findings. Real prepared-only report correctly
records three not-executed cases and no comparable outcomes. Full Game CI
remains required on this PR; no gameplay source changed.


## First owner-run controlled pilot: prompt clarification

The owner reported an OpenAI-backed atlas attempt after qualifying independent
isolation. Its retained model session showed two successful response turns:
`list_files` (passed), followed by `finish` claiming that repository tools
were unavailable. No read or patch was requested; the controlled loop
blocked the empty candidate (no independent verification). This is owner-
reported session evidence, not a complete local run attestable by this
development host. Source inspection identified a contradictory system
instruction ("No tools.") shared by implementation and review, despite the
implementation prompt defining supervisor-managed action requests. That
contradiction could account for the observed premature finish; a live retry
is required to establish whether clarifying it resolves the behavior.

Clarify the distinction between provider-native calls (still disabled and
rejected) and the validated JSON action protocol, explain delivery of history
and inventory/read semantics, and retain a blocked finish's own explanation
without treating it as success. No new authority, native API tools, shell,
credential access, cost limits or automatic retries are added. Regression
tests use the actual request-building transport with a stubbed subprocess and
real scoped dispatcher, plus a no-diff finish and prohibited native-tool
response. Focused controlled-adapter tests: 35 passed; full focused supervisor,
backend, isolation, provider integration, reviewer and pilot suites: 157 passed.
Black/isort, source and changed-tool Ruff, strict mypy baseline, context links,
dependency architecture, diff check and repository health (0 errors, 3 advisories)
passed. Full Game CI remains required. No paid requests were made in
development. Preserve the original
owner-run evidence, including costs and the earlier infrastructure block;
begin a fresh study on the merged runner/base before comparing corrected
adapter outcomes. Do not attribute the affected exploratory attempt solely
to the model's capability.


## Owner-run atlas implemented; command-contract approval context

The owner's retained atlas-06 state on clean merged runner/base
`16ff97bcb8f61eee6cd725619c26909e3c5f0a8e` (PR #115) recorded
`review_ready`, verified commit `da41ac7a0c6e2a2d561cbe6872ea4746ff8349d7`,
one verified attempt, and successful rootless Podman preflight and context,
dependency and maintenance gates. With owner-selected gpt-6.2-sol it recorded
eight requested model turns, seven tool requests (one rejected), 32,550
observed input and 554 observed output tokens (complete usage), 119,719
reserved input and 24,000 reserved output tokens, 479,438 USD microdollars
reserved (not billing), 36.437 agent seconds and 94.086 total execution-session
seconds. These are owner-reported live supervisor measurements, not locally
rerun in development. Semantic human acceptance and independent review are
still separate. Preserve the original candidate and records.

The commands-01 human-source pilot then paused when the model reported a
missing owner approval, even though the submitted execution command included
`--approve` and both cost/budget confirmations. The manifest's source reference
explicitly requires approval before execution. The legacy fixed prompt
already declares the bounded task approved, but the controlled implementation
adapter did not use that prompt or expose equivalent trusted authorization
metadata. This omission plausibly explains the redundant blocker.

Add a separate trusted, exact-digest implementation-only authorization field
and instructions to distinguish already satisfied execution approval from
new scope/design/publication decisions. The loop requires explicit trusted
caller approval before any model turn; the existing CLI gates, provider
approval checks and fixture separation remain unchanged. No scope or
publication authority is expanded. Retain commands-01 as diagnostic
evidence and prepare fresh commands on the merged revision; do not pool
cross-revision measurements as matched trials. A fresh authorized live
trial is required to confirm resolution; no paid execution was performed
by this development change.

Verification: 159 focused supervisor, adapter, isolation, provider
integration, reviewer and pilot tests passed, including a no-approval/no-turn
test with misleading source text, execution CLI approval gate, and
exact-digest authorization in each transport and retry prompt. Full-tree
Black/isort, source/changed-tool Ruff, strict mypy baseline (25 targets),
context, dependency architecture, diff check and health audit (0 errors,
3 advisories) passed. Full Game CI and a live owner retry are pending.


## Commands candidate prepared; read-only Ruff cache verification blocker

The owner reported commands-02 after PR #116: both model attempt reports
reached `candidate_ready_unverified`, not an approval or model execution
block. The first attempt reported 6,939 observed input tokens and 629 output
tokens, 29,381 reserved input and 15,000 reserved output tokens, and 208,762
USD microdollars reserved (not billed); neither token nor cost exhaustion.
In the second attempt the model read the relevant files, inspected the
existing diff, ran the focused-test tool and finished without another edit.
Its summary claimed serialized-value/round-trip coverage of 11 commands and
passing focused tests; these are model-reported claims pending independent
verification and human inspection.

Both independent attempts failed at the Ruff gate: Ruff 0.16.6 attempted
to create a cache/temporary file under the read-only workspace, then exited
before lint checking could complete. The manifest's two-attempt limit was
correctly enforced. The supervisor recorded exhausted verification attempts;
preserve that original evidence. The diagnosed cache failure is a
verification-environment defect, not evidence of a bad patch, model failure
or verified success. Do not alter the old state or retry beyond its budget.

Reproduced the same cache-initialization/temporary-file failure (exit 2)
with the pinned Ruff executable on a permission-read-only disposable host
fixture. The uncached command passed clean source (exit 0) and rejected
an unused import (F401, exit 1) without creating the cache. Add
`ruff check --no-cache src` to the fixed code profile without altering
the lint scope, rules, source coverage gate or read-only mount. Expand smoke
qualification to every fixed code gate except the full test suite. Run
the full isolated, model-free profile for isolation-related PRs and before
another paid code-profile pilot on the owner's host, to detect downstream
verification failures before invoking a model. The image recipe and
dependency lock are unchanged. Podman is not installed on the development
host, so real isolated qualification remains for CI and the owner; host
permission reproduction and fixtures are not equivalent isolation evidence.

Verification: 33 focused isolation tests passed, including real subprocess lint
checks against a permission-read-only directory for clean and invalid source,
and full/smoke profile selection. 162 focused supervisor, adapter, integration,
isolation, reviewer and pilot regressions passed. Full-tree Black/isort,
uncached source-wide and changed-tool Ruff, strict mypy baseline (25 targets),
context, dependency architecture, asset budget, taxonomy, deterministic
contact fit, diff check and repository health (0 errors, 3 advisories) passed.
Isolation workflow YAML parsed with full profile enabled for pull requests.
Actual full isolated qualification, Game CI and owner-host rerun are pending.
No live model calls or paid API usage performed during this correction.


## First live study analysis and runtime evidence binding

Owner-reported full independent qualification: 13/13 gates passed; sum of
gate durations 667.66 seconds. The owner's selected local report (generated
before publication) records the following successful runs, all GPT-6.2-sol
via OpenAI API with the previously qualified immutable Podman image.

| Case | Base/runner | Attempts | Model wall seconds | Gate seconds | Session seconds | Human review seconds | Review verdict |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| Atlas | 16ff97b | 1 | 36.437 | 17.89 | 94.086 | 60 | no_blocking_findings |
| Commands | 9c5783b | 1 | 58.722 | 664.63 | 770.434 | 60 | no_blocking_findings |
| Input | 9c5783b | 1 | 91.713 | 686.83 | 820.116 | 120 | needs_human_review |

All three human decisions accept with zero correction seconds; no recorded
scope violations, one rejected tool request. Implementation and separate
review sessions reported 111,077 input and 3,716 output tokens (complete
usage) in this selected sample. At owner-entered rates of $2/$10 per
million, nominal usage cost $0.259314, not actual provider billing or
earlier failed-attempt costs. No reviewer-assessment.json calibration
records were provided. Earlier infrastructure and model-loop diagnostics
remain separate; the 3/3 selected success count is not an all-run rate.
No matched backend pairs exist; only one backend is qualified and cases
span revisions. The commands verified commit 1b40039 was published with
the exact live review guard in PR #118; both remote CI checks passed and
the owner merged it (4254fc6). The other two publications were blocked
by the stale-base guard as designed.

The input reviewer abstained on acceptance-3 because the successful dungeon
replay report identified a dirty base and did not explicitly link the
test to source fingerprints. The supervisor had verified the fresh
candidate checkout, but the relationship was not explicit in the packet.
Capture a supervisor-side per-replay binding at completion: base plus
canonical candidate digest, report and gate log hashes; ensure the
runtime directory is fresh and fingerprint checks bracket the gate.
Require retained bytes to match before committing, packet preparation and
publication. The prompt explains pre-commit dirty-base semantics **only**
for newly bound packets. Existing evidence stays unchanged. The binding
is not an independently signed attestation or proof of visual correctness.
Regression fixtures exercise real worktrees and simulated replay gates;
actual owner-host replay qualification remains a separate validation.

## Security triage and reusable driver direction

A separate read-only security audit identified credential-boundary
weaknesses; this is a hardening task, not evidence of credential compromise.
Apply the highest-priority directly reproduced issue first alongside the
evidence improvement; no paid execution during this change.

- F-01 (high): full environment inheritance by supervisor Git/GitHub CLI.
  Replace with explicit allowlist; preserve authorized remote-only Git auth.
  Disable Git hooks and filesystem-monitor commands, stage exact candidate
  blobs through index plumbing with no clean filters, and test synthetic
  canaries. This does not isolate host Git configuration, checkout/inspection
  filters, or prevent helpers reading on-disk credentials; keep those as
  trusted host prerequisites and follow up on configuration isolation.
- F-03 (medium) and F-07 (low), partial: 0700 new supervisor run directories
  and local dotenv ignores. Existing artifacts and standalone review
  directories are not retroactively chmodded or deleted. Retention and
  comprehensive evidence permissions remain separate.
- F-02/F-04 (medium): comprehensive source/packet/log/artifact secret
  scanning, redaction and hosted-public evidence egress policy remain open.
  Defer paid hosted experiments until explicitly addressed.
- F-06 (low): provider request-ID correlation remains open; never record
  bearer headers or other credentials.

For future reuse in a general-purpose supervisor, keep
model/isolation, run identity, verification binding, approval, measurement
and security contracts suitable for a future extraction; retain Tenet's
manifest policies, fixed game gates and gameplay replay adapters here.
Do not add a new dependency or migrate before a reusable driver has
security and independent operational qualification. Command-contract
coverage is now merged, so repeating that original task on current master
would manufacture unnecessary changes. Refresh pilot cases only with
owner approval (new digests), freeze a clean baseline after security fixes,
then compare fresh matched repetitions; no expansion of autonomous authority.

Verification of this correction: the full focused supervisor/adapter/
isolation/reviewer/pilot suite passed (170 tests); a subsequent targeted
recheck after final additional legacy, pre-existing-artifact, missing-binding
and publication canary coverage passed (9 tests, overlapping the broader
run). Full-tree Black/isort, source and changed-tool Ruff, strict mypy
(25 source targets), context/dependency checks, asset budget, taxonomy,
contact fit and diff checks passed; repository health reported 0 errors and
3 advisories. Expand the existing model-free full isolation workflow path
filter to supervisor/review changes. Podman is not installed on the
development host; full isolated CI and live owner repeatability remain
unverified for this revision. No live model or API call was initiated.

### PR #119 hosted timeout-probe correction

Hosted full isolation run 50704704158 (artifact 17398410042) built the image
and passed implementation and read-only review preflights, including
confirmed cleanup. The intentional three-second timeout probe started
successfully but Podman 4.9.3 returned 255 after 2.8 seconds of start/attach;
cleanup was confirmed. No fixed verification gates ran. The simultaneous
three-second host/engine deadlines plausibly raced; exit 255 alone is not
evidence of successful enforcement. Separate the timers only for the
trusted synthetic sleeper (host 3 seconds, container backup 10 seconds).
Require execution timeout, nonzero return code, start marker, and confirmed
absence. Reject early success, arbitrary engine exits, preparation timeouts
and failed cleanup. Keep live command and preflight deadlines and all
isolation settings unchanged. Output the last structured phase/status/exit
code in the qualification CLI for easier CI diagnosis, without printing raw
logs. No model or paid call was started. Hosted full qualification remains
required on the updated PR.

Correction validation: 41 isolation tests and 60 backend/controlled-adapter/
integration regressions passed. Changed-file Black/isort, source and changed-
file Ruff, strict mypy (25 targets), context/dependency checks and diff check
passed. Real Podman is unavailable on the development host; the new full
qualification CI result is necessary to confirm the timer correction.


### Follow-up security audit hardening (after PR #119)

- F-01 follow-up: suppress external clean/smudge/process filters in both
  supervisor and snapshot Git checkout/inspection; no external diff or
  textconv. Host configuration and approved remote credential helpers
  remain trusted; no new model/candidate permissions.
- F-02: conservative known-signature and loaded-secret screening of scoped
  source, prompts, decoded responses, feedback, candidate edits and
  publication, review packet and import, and exact JSON exports. Never
  rewrite digest-bound evidence. Withhold recognized sensitive diagnostic
  text; private raw logs remain potentially sensitive. This is not a
  guarantee against arbitrary credential formats or opaque Codex data.
- F-03/F-07: owner-only new review, isolation and report evidence roots;
  live access checks for legacy directories; document owner-controlled
  30-day post-disposition cleanup and prior artifacts without automatic
  deletion. Existing dotenv ignores remain intact.
- F-04: deny paid hosted jobs on public repositories. Private hosted
  workflow artifacts are successful, screened JSON copies only, retained
  one day; no raw model session, patch or logs. The private variant remains
  unqualified and requires explicit owner authorization.
- F-06: retain validated optional OpenAI request IDs from successful or HTTP
  error transports when available; do not persist raw headers.
- F-05: the separate reusable agentic-driver repository is outside this
  Tenet change; its Git environment handling needs separate remediation.

The new security policy and limitations are documented in the
[provider integration contract](../../AGENT_PROVIDER_INTEGRATION.md#credential-screening-and-evidence-lifecycle).
No paid execution, provider configuration, authorization expansion or
matched study was conducted; freeze the baseline only after security
validation and owner-approved pilot refresh.

Verification: focused security/supervisor/reviewer/adapter/isolation/pilot
suite passed (198 tests); final targeted credential, publication and Git
filter recheck passed (16 tests, overlapping). Full-tree Black/isort,
source and changed-file Ruff, strict mypy baseline (25 files), context,
dependency, asset budget, taxonomy, contact-fit and diff gates passed.
Real Podman and paid provider execution were not attempted on this host;
require the full model-free isolation and Game CI results before merging.
