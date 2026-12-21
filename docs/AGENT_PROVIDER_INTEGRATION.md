# Provider-independent implementation and review (Phase 14)

Use the [task execution contract](AUTONOMOUS_TASK_EXECUTION.md), [independent
review contract](INDEPENDENT_AGENT_REVIEW.md), [controlled model adapters](AGENT_MODEL_ADAPTERS.md)
and [independent isolation](AGENT_EXECUTION_ISOLATION.md). Phase 14 integrates
those components; Phase 15 measures live runs. No model provider is configured
or charged by installation, CI, preparation or reporting.

## Supported selections

| Implementation | Independent reviewer | Isolation | Status |
| --- | --- | --- | --- |
| Codex CLI | Codex CLI, OpenAI API, or Copilot CLI | Codex sandbox for Codex; immutable rootless Podman image for the other reviewer transports | Legacy pairing; subject to its own preflight |
| OpenAI API | Codex CLI, OpenAI API, or Copilot CLI | Immutable rootless Podman image for OpenAI/Copilot; Codex sandbox for Codex | Owner-qualified local OpenAI implementation and OpenAI review; Copilot live review pending |
| Offline fixture adapter | Offline fixture or explicitly imported external response | Simulated probes/gates or the standalone fixture exercise | Fixture evidence only, not publication |

Copilot CLI is **review-only**: its soft AI-credit ceiling and unavailable
reliable token/spending accounting cannot satisfy the implementation loop's
strict run-wide reservation contract. It has no native tools, checkout,
write access, or GitHub publication authority. There is no arbitrary shell,
provider endpoint, local-model fallback, or sandbox bypass. Do not reinterpret
a soft account limit as a guaranteed charge cap. Phase 15 needs actual
provider qualification, not simply a recorded fixture pass.

## Local implementation

Prepare and inspect the task exactly as before. Provider choice is trusted
owner configuration, never a manifest field or a model tool. Use an immutable
locally built image following the isolation contract. Set `OPENAI_API_KEY`
in the trusted supervisor environment only, not a worktree, command argument,
configuration file or candidate container. Set the exact priced model snapshot
and obtain current input/output prices; prices and reservation are integer USD
microdollars (one dollar = 1,000,000 microdollars). Confirm a separately
configured provider-side spending policy. It may itself be advisory; account
billing must be checked independently. No subscription implies API approval.

```bash
./.venv/bin/python -m tools.agent_task execute --run-dir "$RUN" \
  --provider openai --model "$IMPLEMENTATION_MODEL" --image "$IMAGE" \
  --input-price "$INPUT_MICROS_PER_MILLION" \
  --output-price "$OUTPUT_MICROS_PER_MILLION" --cost-micros "$APPROVED_MICROS" \
  --approve --approve-cost --confirm-provider-budget
```

`--calls`, `--tool-calls`, `--input-tokens`, `--output-tokens`, `--turn-tokens`
and `--seconds` further bound the experiment. Defaults for implementation are
12 requested model turns, 12 tool requests (including denied requests),
128,000 reserved input tokens, 12,000 reserved output tokens, 3,000 output
cap per turn and 300 seconds per attempt, additionally capped by manifest
agent time. These maxima and the approved monetary reservation apply across
all attempts and resumed sessions of the run, except per-turn/per-attempt
limits. Reservations are checkpointed before requesting a response, never
refunded for failed calls. Retries get actual independent failed-gate feedback
and remain within the original diff and total attempt limits. If the budget is
exhausted, no new model request is started. To change providers, price, limits
or image, prepare a new explicitly approved task. Uncertain interrupted
reservations are not replenished. No cost is claimed to be actual billing;
record provider bills separately in Phase 15.

The supervisor creates a detached standalone snapshot without ignored files,
remotes or shared Git metadata. The controlled Python tools edit this snapshot.
Only a successful bounded response permits transferring exact verified-scope
text edits to the prepared worktree; a failed loop leaves previous task edits
intact. The original supervisor then independently runs all fixed gates on a
fresh checkout using Podman (not the model or its own test requests), compares
fingerprints, and creates the single verified commit. This local commit is not
PR publication, semantic acceptance, or merge authorization. Candidate tests
never inherit model or GitHub tokens. No artifact from a model is executed on
the host. Host Git/snapshot/setup/cleanup operations remain independently
bounded and may outlast the per-model deadline.

### Interruption and recovery

A private account-wide lock and durable claim under
`~/.local/state/forsaken-tenet/agent-supervisor/` serializes live **controlled**
implementation and review (legacy Codex retains its own existing run guards).
The run lock and active worker PID remain recorded. Before starting each
Podman container, its exact generated name and immutable image are recorded in
`isolation-lease.json`; only confirmed removal clears it. A killed supervisor
or unconfirmed cleanup blocks further controlled sessions even in a different
run until owner inspection and recovery. Do not delete the lease to proceed.
Inspect the recorded supervisor/worker PID, rootless containers and evidence;
no potentially active worker may remain. Then explicitly authorize cleanup:

```bash
./.venv/bin/python -m tools.agent_task recover-isolation --run-dir "$RUN" \
  --image "$IMAGE" --approve
```

The command removes only the recorded container (if any), confirms absence,
and releases the durable host claim. It never executes a candidate or refunds
reservations. An interrupted implementation is blocked; prepare another task
only with renewed authorization. An interrupted independent review remains
interrupted for human escalation. For a standalone external review, use
`tools.agent_task_controlled recover-isolation --output-dir "$EVIDENCE"
--image "$IMAGE" --approve`. Invalid/missing/ambiguous lease data or a live
recorded PID requires manual investigation. PID records are conservative, not
proof of process identity. Separate host accounts/machines are not a shared
billing coordinator; independently enforce the owner-approved account policy.

## Independent reviewer selection

After the supervisor reaches `review_ready`, form and inspect the exact
candidate packet; note its digest and inspect for sensitive text/logs. Choose a
fresh explicit reviewer provider and model, even if implementation used a
different provider. Review requires a separate execution and billing approval
and the exact approved packet digest. For OpenAI, use an independently
approved price/budget and `--provider openai` with the flags above plus
`--packet-digest "$DIGEST"`; review is one response, zero tools, capped at
300 seconds and at most two separately approved attempts. For Copilot:

```bash
./.venv/bin/python -m tools.agent_review prepare --run-dir "$RUN"
./.venv/bin/python -m tools.agent_review execute --run-dir "$RUN" \
  --provider copilot --model "$REVIEWER_MODEL" --image "$IMAGE" \
  --packet-digest "$DIGEST" --copilot-version "$PINNED_CLI_VERSION" \
  --copilot-credits "$APPROVED_SOFT_CREDITS" \
  --approve --approve-cost --confirm-provider-budget
```

Install and authenticate a supported pinned Copilot CLI as described in the
model adapter contract. The CLI uses a fresh session without a checkout; the
supervisor probes a read-only packet environment, verifies the exact packet
again before/after the response, validates criteria and computes the verdict.
Only a built-in live pairing can produce supervisor-attested live evidence;
fixture and standalone/external imports cannot satisfy the optional guard.
Approval and the digest are required before asking either paid provider.
Provider settings do not authorize a correction task or merge. Keep reviewing
human-controlled and, where desired, explicitly require the existing guard:

```bash
./.venv/bin/python -m tools.agent_task publish --run-dir "$RUN" \
  --require-independent-review --approve
```

## GitHub Actions pilot and Copilot handoff

The [Controlled Provider Pilot](../.github/workflows/agent-provider-pilot.yml)
workflow is manual-only on a **private** repository default branch, with read-only repo
permissions. Both paid hosted jobs are skipped on public repositories, including
Tenet. Use the local supervised workflow instead; do not change visibility merely
to run a pilot. An owner selects one of the three existing pilot manifests, exact
current default-branch SHA, canonical task digest (printed by `agent_task
validate`), exact OpenAI model, rates and reservation, and explicitly confirms
both authorization inputs. Configure an eligible dedicated `OPENAI_API_KEY`
Actions secret only after deciding to enable paid execution. No secret is
created as part of Phase 14. Preparation verifies the manifest and base again
before model invocation; the trusted runner builds the pinned image and the
supervisor requires fresh isolation preflight. The secret is available only in the model execution and exact-value export
screening steps, not preparation, upload or candidate verification.

A successful private hosted run stages only the exact screened review packet
and machine-readable summary in fresh private export directories. The
`review-packet` (`packet.json`) and `provider-pilot-evidence` (`report.json`)
artifacts are retained for one day. Any screening or staging failure prevents
all uploads. No raw patch, preflight log, model session or other artifact
is uploaded by these paid workflows. Inspect the packet,
its digest, exact base/commit and authorized workflow run. Next manually
trigger [Controlled Copilot Review](../.github/workflows/agent-copilot-review.yml)
with that successful trusted pilot run ID, the exact approved packet digest,
pinned CLI version, model, soft AI-credit cap and both approval flags. GitHub
Copilot Requests authentication/eligibility and provider billing policy must
be confirmed; no token or paid request is configured by this PR. The workflow
validates the producer run and requires its own read-only isolation probe.
The separate GitHub workflow response is external evidence; it is not an
attested local review and cannot satisfy `--require-independent-review`.

The hosted pilot cannot push, create a PR or merge. Its detached runner
expires; artifact packets are evidence, not a portable publishable
Git run. If a durable candidate is needed for publication, execute and review
on an owner-controlled supported host. Do not reconstruct a trusted run from
an artifact. Artifact access follows repository permissions, not owner-only permissions.
Private access alone is insufficient; authorize only a repository whose
collaborators may access the packet and summary. Private hosted execution
remains unqualified; no paid trial was run. Inspect local retained packet and
report contents before authorizing any external sharing; a digest is not redaction. No push,
PR, schedule or ordinary CI automatically invokes a paid model.

## Evidence and comparison

The existing reporter retains independent model/isolation provenance and
non-secret configuration, requested model turns, tool requests/rejections,
observed partial input/output tokens, usage completeness and conservative
cost reservation in microdollars (not actual spend). Independent reviewer
attempts/metrics, evidence kind, verdict, exact packet and human review effort
remain separate. Unknown values stay null. Legacy Codex usage stays unchanged;
OpenAI does not fabricate the legacy cached-token field. Infrastructure-blocked
runs are distinguished from model outcome denominators, including a failed
preflight, provider transport or final container lifecycle failure. Fixture
runs cannot pool with live outcomes; external review remains external.

Compare identical baseline, manifest digest, runner revision, provider
configuration, isolation image, host and verification profile. Do not count
a fixture, external report, or provider failure as live model success. Real
reviewer accuracy, token/spending measurements, workflow permissions and
provider availability still require Phase 15 live trials.


## Credential screening and evidence lifecycle

The supervisor screens known OpenAI/GitHub/AWS/Slack/Google token signatures,
private-key markers, credential-bearing service URLs and long authorization
header values, as well as exact values of environment variables whose names
indicate secrets (eight or more characters). It checks approved task/controlled
source text before slicing, candidate edits before transfer and commit,
model prompts and decoded responses, tool feedback before retaining it,
review packet content (including full gate logs before selecting excerpts),
imported review responses, and the publication patch, full changed blobs
and PR body before pushing. A detection stops the affected operation; it
does not silently rewrite source, packet digests or verification evidence.
Recognized credential-bearing diagnostic text is replaced with a generic
withheld message before copying to state or model feedback. Raw local logs
can still contain secrets and are not safe to share. No detector can prove
absence of credentials: unknown formats, obfuscation, short/fragmented values,
credentials not in the current environment and data in opaque legacy Codex
sessions may evade detection. Keep the repository, approved context, owner
documents and local run environment free of credentials. Do not use an
agent task to handle or remove a suspected real secret; revoke it and
remediate the exposure separately.

New task, standalone reviewer, isolation qualification and operational
report roots use owner-only directory permissions (0700); nested local
evidence is protected by its root. Live implementation and review refuse
insecure or non-owned historical run/review roots. Before resuming a
historical run, inspect its contents and, if appropriate, explicitly set
`chmod 700 -- "$RUN"` and `chmod 700 -- "$RUN/independent-review"` (when
present). This does not retroactively revoke copies, restrict the owner or
privileged processes, or remove credentials from previous evidence.

Retention policy: keep raw local evidence in owner-controlled storage
outside the repository while review/correction/publication or measurement
is pending. Within 30 days after final disposition, inspect and remove
unneeded raw logs, model sessions, temporary checkouts and packets using the
owner's approved cleanup process; retain only reviewed, screened summaries
and necessary digest-bound verification records for agreed research or audit
needs. Do not delete evidence required by an unresolved review or incident.
No automated deletion or retroactive permission modification is performed.
For prior hosted runs, inspect artifact access and remove unnecessary
historical artifacts as the owner; deletion of an artifact cannot undo
previous access.

Git local inspection/checkout disables external configured clean, smudge
and process filters, filesystem-monitor commands, hooks, external diff and
textconv. Filter-dependent checkouts (such as required Git LFS materialization)
are not qualified by this change. Host Git binary/configuration, credential
helpers for approved remote operations, on-disk credential stores and
repository ownership remain trusted host prerequisites; this is not
process-level host sandboxing. No model or verification isolation policy is
relaxed.

OpenAI worker captures only a validated `x-request-id` when returned, as
`turns[].request_id` in private model-session evidence; it is optional and
absent when unavailable. No authorization or arbitrary response headers are
retained. Copilot CLI exposes no equivalent validated request ID here.
