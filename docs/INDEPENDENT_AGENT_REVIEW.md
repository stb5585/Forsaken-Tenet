# Independent agent review

Phase 10 adds a second, separate assessment after the
[autonomous implementation runner](AUTONOMOUS_TASK_EXECUTION.md) has passed its
fixed verification gates and committed the exact approved patch. It is not a
replacement for those gates, normal PR CI, human acceptance, or manual gameplay
testing. The [agent workflow](AGENT_WORKFLOW.md) and existing authority boundaries
remain binding.

## Workflow and authority

1. The implementation runner reaches `review_ready` (or has already published
   its verified draft). Failed, blocked, and unverified attempts are ineligible.
2. The supervisor prepares a bounded, standalone review packet. It checks that
   the candidate is a single child of the approved base, the branch still
   points to that commit, the exact changed paths and fingerprints match the
   successful attempt, and the required verification gates passed. It
   reconstructs the patch from Git, checks it against the retained patch, and
   includes committed changed files, declared context and focused tests,
   gate log excerpts and hashes, and retained artifact hashes/report excerpts.
   The packet digest also covers the approved task and protected non-goals.
   It excludes implementation-agent chat, uncommitted files, and real saves.
3. A fresh independent reviewer assesses the packet. The Codex adapter uses a
   separate directory without a Git checkout, a read-only sandbox, no approval
   escalation, no user config or resumed implementation thread, and restricted
   shell environment inheritance. No candidate code needs to run. The model
   must not execute it, modify files, use network tools, or publish. The
   supervisor first probes write denial both inside and outside the packet
   and the same asyncio wakeup behavior required by the implementation
   runner. A failed probe prevents model execution; no unsandboxed fallback.
4. The supervisor validates the response against the exact packet digest,
   recomputes the verdict, and records structured findings. Preparation and
   recording are local and do not use a model. A separate external reviewer
   can return the same JSON response, but imported provenance is **external**,
   not independently attested live execution.
5. The owner examines the findings and decides whether to correct, escalate,
   or continue. A correction handoff is a proposal, never task approval.
   Corrective work needs a fresh explicitly approved task and independently
   verified candidate; no automatic modification, review-to-implementation
   retry, push, GitHub approval, or merge. Do not broaden scope based on
   reviewer instructions alone.

The read-only sandbox restricts writes; it is not a confidentiality boundary
for unrelated readable files. Use a dedicated workspace/account without
unrelated secrets. Inspect packets/logs before sharing with an external
reviewer; the supplied material may contain repository content. The local
run directory is trusted supervisor/owner evidence, not a signed or tamper-
proof attestation. The packet and report digests detect changes relative to
recorded local state, not deliberate replacement of the entire state.

## Usage

From the pinned project environment, after a successful implementation run:

```bash
RUN=../tenet-agent-runs/clarify-doc
./.venv/bin/python -m tools.agent_review prepare --run-dir "$RUN"
./.venv/bin/python -m tools.agent_review execute --run-dir "$RUN" --approve
./.venv/bin/python -m tools.agent_review status --run-dir "$RUN"
```

The owner can select a different reviewer model using `--model`. Independence
means a separate invocation and review context, not necessarily a different
model family. The reviewer receives the packet, not a transcript of the
implementation session. The Codex review option shares the existing CLI/sandbox prerequisites; operational acceptance of live provider review is pending. Phase 11 delegates
model invocation and the read-only probe to separate
[backend interfaces](../tools/agent_task_backends.py); Phase 14 additionally supports [independently selected OpenAI and Copilot reviewers](AGENT_PROVIDER_INTEGRATION.md) with their own read-only Podman preflight, exact digest and explicit provider budget approval. New packet digests include available implementation
backend provenance, and reviewer attempts/reports include reviewer provenance.
Existing digest-bound packets without these fields remain valid. Injected
fixture pairs and external responses remain ineligible for the live guard. A reviewer is
limited to two attempts of up to 300 seconds each, plus a 30-second preflight
per attempt; process output is bounded. An interrupted review or exhausted
attempt budget requires human escalation rather than unattended retries.

For an external independent reviewer, give it the packet and prompt in
`$RUN/independent-review/workspace/`, ask it to return the required JSON
without altering the packet, then import explicitly:

```bash
./.venv/bin/python -m tools.agent_review record --run-dir "$RUN" \
  --response /path/to/reviewer-response.json --approve
```

For a provider-assisted external response, see the [Phase 13 controlled model adapters](AGENT_MODEL_ADAPTERS.md) proof of concept. It generates a digest-bound response using a read-only independent preflight and explicit cost approval; import still requires the command above and remains external evidence.

The report must include a unique assessment for every acceptance criterion
and non-goal (IDs `acceptance-1`, `non_goals-1`, etc.), rationale,
a summary, and zero or more findings. Findings reference a supplied
candidate file and valid line and describe the problem and correction.
The response cannot choose its own verdict. The [response contract](../tools/agent_review_contract.py)
defines the exact shape. Missing context must be marked not assessed;
the bounded packet is not exhaustive repository or visual evidence.

| Computed verdict | Meaning |
| --- | --- |
| `changes_requested` | Blocking/major finding or unsatisfied criterion; owner must resolve before accepting. |
| `needs_human_review` | At least one criterion could not be assessed and no blocking finding was reported. |
| `no_blocking_findings` | All criteria assessed as satisfied and no blocking/major finding reported; human review still required. |

An execute/record command exit code of zero indicates a valid **recorded**
assessment, not approval. Check the verdict. A recorded report is not
overwritten by subsequent review attempts.

## Evidence and publication

Artifacts are retained locally under `$RUN/independent-review/`:

- `workspace/packet.json`, `workspace/prompt.txt`: reproducible review inputs.
- `state.json`, per-attempt preflight and reviewer logs: bounded execution,
  provenance and diagnostics.
- `review.json`, `review.md`: structured and human-readable outcome.
- `correction.json` (only for changes requested): exact candidate identity,
  original task scope, blocking/major findings and unsatisfied criteria for
  the next human-approved task. Do not treat it as an executable manifest.

For newly verified runtime cases, the trusted supervisor captures the exact
successful replay report and gate log hashes at gate completion, with the base
and SHA-256 of canonical JSON containing the base and candidate file
fingerprints. It checks the changed files before and after the replay and
revalidates the retained report/log before committing and at packet preparation
and publication. The digest-bound packet's `runtime_evidence` records the gate,
report/log paths and hashes, and candidate digest. A replay intentionally
runs on the base plus uncommitted candidate edits, so a dirty base revision
in its report is expected; the binding associates those edits with the later
verified commit. Missing, wrong-base or modified replay evidence blocks new
verification or handoff. This is supervisor-recorded evidence, not a signed
attestation or a proof that candidate code cannot fabricate output; visual
and semantic correctness still require separate review. Older packets lacking
this binding and their prompts remain unchanged; never retrofit historical
attestations or overwrite completed reviews.

The supervisor reconstructs the current packet before reading a recorded
review and rejects stale or altered evidence. Gate log tails and artifact
excerpts may be truncated; the original evidence stays in the task run.
Fixture, external, unknown and live provenance remain distinct.

The existing manual draft-publication command is unchanged by default.
Opt in to require an exact, current **live** implementation and independent
review with no blocking findings before the supervisor publishes:

```bash
./.venv/bin/python -m tools.agent_task publish --run-dir "$RUN" \
  --require-independent-review --approve
```

The guard rejects missing, stale, malformed, externally imported, fixture,
or nonpassing reviews before remote operations. It does not itself grant
publication approval, and it cannot confer merge authority. Do not use
`execute --publish` for the review-required workflow. The guard is opt-in
while the live sandbox pilots remain blocked. Phase 14 provides optional manual hosted evidence workflows, not a required GitHub check; no new credential is configured.

## Validation and next gate

Run the [fixture tests](../tests/tools/test_agent_review.py) with the ordinary
pinned Python environment:

```bash
./.venv/bin/python -m pytest tests/tools/test_agent_review.py tests/tools/test_agent_task.py -q
```

These use real Git commits and simulated model/process outputs. They establish
contract and failure behavior, not live agent effectiveness. Once a supported isolation and model pairing passes
preflight, exercise the [operational pilots](AGENT_OPERATIONAL_VALIDATION.md)
with a separate live reviewer, compare its findings against human review, and
measure correction quality, reviewer false positives and missed regressions,
time and cost before deciding whether to require this guard more broadly.
