# Execution plan: Phase 15 operational pilot comparison

Status: Owner-run study preparation and reporting; live validation outstanding.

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
- [ ] Confirm explicitly approved draft publication and real remote CI for a
  suitable low-risk candidate. Review evidence with owner before expanding
  agent authority.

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
