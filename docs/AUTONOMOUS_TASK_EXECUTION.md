# Autonomous task execution

This first execution tier turns one human-approved task into a reviewable
change, using the [agent workflow](AGENT_WORKFLOW.md), existing owner contracts,
[maintenance findings](REPOSITORY_MAINTENANCE.md) and
[scripted runtime evidence](RUNTIME_INSPECTION_HARNESS.md).
It does not select priorities, interpret advisory findings as approval, alter
design gates, or merge changes.

## Prerequisites

For the currently supported Codex backend, use a sandbox-capable Linux development machine, the repository's pinned
virtual environment, Git, and an authenticated Codex CLI supporting
`codex exec` and `codex sandbox --permission-profile :workspace`. The available
CLI version used for argument/preflight validation was 0.172.0-alpha.2. Optional remote publication requires an
authenticated GitHub CLI and an ordinary github.com origin with write access.
Use a dedicated workspace/account without unrelated secrets: workspace-write
restricts writes and network access by model-generated commands, not all
filesystem reads. Model invocation can consume the owner's Codex allowance.
Do not bypass a failed sandbox preflight.

The preflight checks both the workspace write boundary and Python asyncio
cross-thread wakeups before any model attempt. Some Codex Linux sandbox
versions deny the local socket send used by asyncio, causing Black and other
tools to hang despite successful sandbox startup. A failed wakeup check is an
environment block, not a model failure; inspect `sandbox-preflight.log` and
use a compatible sandbox rather than disabling network restrictions or checks.

## Approve a task

Save the following example as a JSON file outside the checkout. It is an
illustration, not authorization to make this change.

```json
{
  "version": 1,
  "id": "clarify-atlas-doc",
  "title": "Clarify optional dungeon atlas source directory",
  "goal": "Verify and clarify which dungeon atlas source inputs are optional.",
  "source": {"kind": "human", "reference": "Replace with the owner's approval"},
  "acceptance": [
    "Distinguish optional local inputs from tracked runtime assets.",
    "Preserve existing asset generation instructions and links."
  ],
  "non_goals": ["No asset, runtime, budget or gameplay changes."],
  "context": ["docs/DUNGEON_TILE_ART.md"],
  "allowed_paths": ["docs/DUNGEON_TILE_ART.md"],
  "verification": {"profile": "docs", "tests": [], "runtime_scenarios": []},
  "limits": {
    "attempts": 2,
    "agent_seconds": 300,
    "verification_seconds": 600,
    "changed_lines": 50
  }
}
```

Every field is required; unknown fields and duplicate keys are rejected. The
implementation lives in [manifest validation](../tools/agent_task_contract.py).
Choose specific acceptance criteria and non-goals, 1–15 existing context files,
and 1–20 exact editable file paths (no globs). Sources are:

- `human`: explicit task approval and reference to the decision.
- `roadmap`: a human-selected roadmap item; include the roadmap in context.
- `maintenance`: a human-selected finding's exact stable ID in
  `source.reference`. Supply its complete, clean report matching the current
  master revision to preparation with `--report`. The finding is included as
  evidence, not an instruction. Generate the report using the maintenance
  tool on the clean current master revision. The [intake and triage tool](REPOSITORY_MAINTENANCE.md#automated-maintenance-intake-and-triage)
  can draft a single human-confirmed documentation link/path defect; examine
  the draft and approve separately. Other findings require manual scope.

The first tier allows ordinary Python and Markdown only under source, tests,
tools and docs. Governance, CI, dependency policy, save/data boundaries,
assets, test infrastructure, execution plans and harness tools are protected.
File deletion, binary patches, symlinks, executable changes, staging by the
agent, and commits by the agent are blocked. Review the exact permitted paths
before execution. Domain ownership and explicit design gates still apply even
to an allowed file.

## Prepare, execute and review

From the main repository directory, using an external run directory that does
not yet exist:

```bash
./.venv/bin/python -m tools.agent_task validate --task /tmp/task.json
./.venv/bin/python -m tools.agent_task prepare --task /tmp/task.json --run-dir ../tenet-agent-runs/clarify-doc
./.venv/bin/python -m tools.agent_task execute --run-dir ../tenet-agent-runs/clarify-doc --approve
./.venv/bin/python -m tools.agent_task status --run-dir ../tenet-agent-runs/clarify-doc
```

Preparation fetches current origin/master, validates input paths against that
revision and creates a unique feature branch/worktree without invoking a
model. Optional `--expected-base` (full current master SHA) and
`--expected-task-digest` (canonical digest from validate) reject drift before
allocating a workspace; neither allows older baselines or authorizes execution. Inspect the copied manifest and state before approval. Execution binds
the manifest digest, runs the sandbox preflight and invokes Codex
noninteractively with the fixed task prompt; optional `--model` selects a CLI
model. It does not use an arbitrary manifest-provided shell command.

The [runner](../tools/agent_task.py) owns scope validation and the state machine;
the [process utilities](../tools/agent_task_process.py) own bounded process
groups, fixed commands and verification profiles. The trusted
[backend interfaces](../tools/agent_task_backends.py) separate model invocation
from non-model isolation; the [Codex adapters](../tools/agent_task_codex.py)
preserve the existing command policy. The agent gets feedback from
failed gates, with a maximum of 1–3 total attempts, 30–900 seconds per model
attempt and 30–900 seconds per verification phase. Choose enough verification
time for the full suite on the host. Patch size is limited to 1–1,000 added
plus removed lines, 256 KiB per file and 256 KiB total patch. The runner also
limits subprocess logs. These are supervisor limits, not token/spending caps.

Each eligible diff is applied to a fresh detached worktree based on the same
base commit; ignored files from the agent workspace are not copied. Fixed
gates run there under the sandbox, with isolated game state and dummy SDL.
The runner compares file content, modes and patch before/after verification
and commits only the verified paths.

| Verification profile | Gates |
| --- | --- |
| docs | Context, dependencies, repository health; Markdown-only edits. |
| code | Docs gates, Black, isort, source Ruff, strict mypy baseline, asset budget, ability taxonomy, contact fit, explicit focused test files, designated runtime scenarios and full tests with 80% source coverage floor. |

Code tasks must list actual focused test files. A Pygame Python task must
also choose at least one existing built-in runtime scenario. Test and runtime
artifacts do not prove visual, gameplay or semantic acceptance. Check the
behavior and any modified tests manually. This runner is a guardrail for
reviewed cooperative tasks, not a security sandbox for hostile code; test
code can execute Python and the fixed gates are not proof of correctness.

## Backend boundaries (Phase 11)

The supervisor controls the approved manifest, task prompt, attempt limits,
fresh detached verification checkout, exact fixed command list, scope snapshots,
candidate hashes and commits. The model adapter invokes a bounded implementation
or read-only review session, returns a normalized outcome and exposes usage or
the final review response for supervisor validation. The isolation adapter
performs the required write/asyncio preflight and runs fixed verification
commands without invoking a model. Backend results use the existing process
record (status, returncode, seconds, log, error); success requires passed and
returncode zero. Unknown usage remains null.

The legacy built-in pairing is Codex model + Codex sandbox. The model CLI still owns
its internal shell sandbox; its paired isolation adapter uses the separate
non-model sandbox command with the same restrictions. CLI arguments, approval
flags, prompt, allowed paths, verification command list and budgets remain
unchanged. There is no host execution fallback and no CLI switch to arbitrary
backends. Trusted Python callers may substitute a `BackendPair` in the
supervisor/reviewer for fixture testing; every explicit pair or injected process
is classified as fixture, never live. Do not use fixture candidates for real
publication or acceptance. Manifest data and model responses cannot choose
a backend or elevate authority. [Phase 13 controlled model adapters](AGENT_MODEL_ADAPTERS.md) add fixture and external-review transports; [Phase 14 provider integration](AGENT_PROVIDER_INTEGRATION.md) enables the independent OpenAI/Podman implementation pairing and independent review selection with explicit budget approval.

Each new session retains separate model and isolation names/observed versions
in `backends` alongside existing requested model, CLI version and evidence kind.
Existing v1 state and review packets remain readable (missing provenance means
unknown; do not reconstruct historical facts). The review packet includes the
implementation pairing when present and binds it in the digest. New reviewer
attempts record their own pairing; a fixture or external review cannot satisfy
the live-review guard.

Phase 12 adds a [model-free rootless Podman adapter and qualification](AGENT_EXECUTION_ISOLATION.md). The independent isolation backend must pass real host qualification and per-run preflight before alternative live execution. Investigate rootless Docker/Podman or disposable VMs, pinned
dependencies, independent Git metadata/checkouts, restricted filesystem
reads/writes, network, processes and resources, separate credentials and
preflight enforcement including asyncio. Phase 13 may then add controlled
model tools and an approved provider. The existing Codex preflight failures
are unresolved; no new service, dependency or credential is introduced.

## Durable state and publication

Git and GitHub CLI subprocesses launched by the supervisor receive an
explicit host-variable allowlist, not the model-provider environment. GitHub
authentication and SSH/proxy settings are forwarded only to selected remote
operations; provider credentials are never forwarded by this policy. Disable
Git hooks and filesystem-monitor commands for supervisor Git operations and
stage exact candidate bytes with index plumbing and no clean filters. Local
Git configuration and the owner's home remain trusted host prerequisites:
checkout, diff and other Git operations may still use configured filters;
this is not a general hostile-Git execution sandbox. Do not configure
untrusted Git helpers/filters or rely on environment filtering to protect
secrets readable from disk. Use normal Git credential storage/authentication
rather than an arbitrary inherited environment. New run directories are
created with owner-only permissions (0700); inspect existing directories,
artifacts and backups separately. No automated secret/egress scanner or
retention policy is implied by these controls.

The run directory contains the copied task, state JSON, attempt prompts and
logs, verification diagnostics, and (on success) a review patch and review
summary. Do not commit these artifacts or share logs without inspecting for
sensitive contents. Status is local; no model is invoked.

- **prepared**: ready for explicit execution approval.
- **paused**: interruption, model failure or timeout; inspect logs and resume
  with the same execute command and approval if attempt budget remains.
- **blocked**: cannot continue under the approved scope or budget;
  review the reason and explicitly prepare a new task if warranted.
- **review_ready**: fixed gates passed and the verified commit exists locally.
- **published**: the commit was pushed and a draft PR was opened or recovered.

Only publish deliberately:

```bash
./.venv/bin/python -m tools.agent_task publish --run-dir ../tenet-agent-runs/clarify-doc --approve
```

Alternatively supply `--publish` to the approved execute command to authorize
that handoff upfront. Publication checks the unchanged verified branch,
origin and upstream base, pushes without force, and opens a draft against
master. If remote master advanced, prepare another task on the new base.
Inspect the draft and remote CI, then decide whether to accept, request
changes or close. No auto-merge, approval bypass, automatic task selection or execution of findings, or background paid execution scheduler is configured. An optional independent model reviewer requires separate human approval.
Scheduled maintenance intake generates review evidence only.

When finished, retain the artifacts as needed and remove the dedicated Git
worktree using Git after reviewing any uncommitted changes; branch deletion is
a separate owner decision.

## Operational measurement

For repeated, human-approved pilot tasks and read-only run summaries, use the
[operational validation contract](AGENT_OPERATIONAL_VALIDATION.md). New runs
retain supervisor measurement sessions, attempt outcomes and available token
usage; review decisions must remain human-provided and bound to the verified commit.

## Evidence limitations

The orchestration regression suite uses real isolated Git repositories and
simulated agent/gate outcomes, including retry, rejection and publication
handoff. The development container could not initialize the Codex Linux
sandbox. Live model execution and authenticated runner publication therefore
remain to be confirmed on a sandbox-capable host. The preflight prevents
proceeding in an unsupported environment.

## Independent review

After mechanical verification, use the [independent review contract](INDEPENDENT_AGENT_REVIEW.md)
to prepare a commit-bound packet, obtain a separate reviewer assessment and
retain correction proposals. For an opt-in live-review publication gate, use
`publish --require-independent-review --approve`; human approval and CI remain required.
