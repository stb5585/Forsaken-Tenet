# Controlled model adapters (Phase 13)

This phase adds provider-neutral, bounded model turns, a Python-owned tool
dispatcher, a deterministic fixture implementation loop and a one-shot
external reviewer proof of concept. See [autonomous task execution](AUTONOMOUS_TASK_EXECUTION.md),
[independent isolation](AGENT_EXECUTION_ISOLATION.md), and
[independent review](INDEPENDENT_AGENT_REVIEW.md).

**The standalone experiment remains fixture or external evidence.** [Phase 14
provider integration](AGENT_PROVIDER_INTEGRATION.md) wires built-in provider
selection into the task and independent review supervisors, without treating
standalone output as live attestation. A fixture candidate is not a verified
live task result; a standalone provider-generated response must be explicitly
imported as external evidence. No model runs in CI on push or pull request.

## Model transports

- [OpenAI JSON-mode Chat Completions](../tools/agent_task_model.py): an
  exact owner-selected model snapshot, one fixed HTTPS endpoint, no
  redirects, provider-side output-token cap, no provider-native tools, and
  observed input/output token reconciliation. A dedicated standard-library
  [HTTP worker](../tools/agent_task_model_api.py) receives only its API key.
  No SDK or package is added. An approved model-specific input/output
  rate card (USD microdollars per million tokens) and maximum reservation in
  USD microdollars are mandatory. The supervisor reserves conservative UTF-8
  prompt bytes plus framing and the requested output cap before each call,
  charges failed attempts, and blocks on usage or model identity mismatch.
  Reservations are not exact tokenization or guaranteed provider billing;
  set an independent account/project budget. Cached/discounted prices are not
  assumed. No actual rates or model snapshot are selected by the repository.
- GitHub Copilot CLI: fresh prompt-mode session in a new temporary directory
  with fresh HOME/config, no checkout or Git metadata, no built-in MCP
  servers, no custom instructions/extensions, no automatic update, no resumed
  session, no session sync and no native tools. The available/excluded
  tool sets cancel each other; explicit deny rules supplement that restriction.
  JSON-encode packet data and escape literal at-signs to prevent CLI file
  inclusion syntax. Supply only the chosen Copilot or Actions token; do not
  inherit shell permissions, API keys or other Git credentials. Verify the
  exact installed version before sending packet data. A recent supported
  version must provide the documented flags, including the soft per-response
  AI-credit limit. Unknown flags or missing authentication fail closed.
  The CLI is a trusted credential-bearing transport, not the candidate
  execution sandbox. The CLI's soft credit cap is not a hard spending or
  token ceiling; recorded token counts and monetary charges remain unknown
  rather than zero. Only one explicitly approved independent review turn is
  enabled for Copilot until provider-metered implementation control is
  established. No unrestricted CLI agent or shell mode is authorized.
- Scripted fixture: finite deterministic JSON responses; no network or
  credentials. Tests substitute transport subprocesses and isolation callbacks.

See official [OpenAI JSON mode](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=chat),
[Copilot CLI command reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference),
[tool restrictions](https://docs.github.com/en/copilot/how-tos/copilot-cli/use-copilot-cli/allowing-tools),
and [Actions authentication](https://docs.github.com/en/copilot/how-tos/copilot-cli/use-copilot-cli-in-actions).
Install an exact recent supported CLI version from the official package (Node
22+); do not enable an unpinned auto-update. Actual version/account/feature
availability requires an owner-authorized live experiment.

## Controlled implementation tools

The [dispatcher](../tools/agent_task_tools.py) accepts one typed JSON action
at a time, never arbitrary shell or provider-native tool calls. The OpenAI
system message distinguishes disabled provider-native tools from these
supervisor-managed JSON requests. The dispatcher validates requests and
returns each result in the next model prompt's history. The inventory
contains paths, not contents; use the approved read/search operations before
editing or declaring completion. A genuine blocker uses `report_blocker`;
a finish response with no candidate changes remains blocked, with the model's
explanation retained for diagnosis. It does not confer verification success.
The trusted execution caller must approve the controlled loop before model
invocation. Each implementation prompt contains a supervisor-owned
`execution_authorization` field bound to the validated manifest digest
and limited to its implementation tools. A source reference that requires
prior owner approval is provenance; after `execute --approve` (or the
approved fixture exercise) it does not require the model to ask again.
Manifest text, model/tool output or a prior review cannot create approval.
This signal does not authorize publication, merging, corrections, new scope
or unapproved design decisions.
The read scope is
limited to manifest context, exact editable files, approved test paths and
the three repository guide documents. Search is literal and bounded.

| Tool | Arguments | Boundary |
| --- | --- | --- |
| list_files | none | Exact readable paths only |
| read_file | path, start, count | Existing scoped UTF-8 file; bounded line excerpt |
| search_code | query | Bounded literal search in scoped files |
| apply_patch | path, old, new | Unique exact text replacement or new allowed file; revalidate diff/hash and roll back rejection |
| inspect_diff | none | Bounded unified diff against approved base |
| run_tests | none | Manifest's existing fixed focused-test gate only |
| run_gameplay_scenario | scenario | Exact manifest-approved built-in scenario only |
| report_blocker | reason | Stop for human escalation |

No deletes, renames, Git stages/refs/remotes, protected paths, binary files,
symlinks, executable edits or ignored new files. File and total diff budgets
reuse the supervisor checks. Verification feedback uses a fresh standalone
snapshot and independent Podman preflight per invocation. No image means the
test tools reject execution, never use host Python. Failure to initialize or
confirm cleanup blocks further calls. Verification feedback is not final
verification or authorization.

The [controlled loop](../tools/agent_task_controlled.py) reserves model turns,
input/output tokens, spending and elapsed time, counts rejected tool requests,
enforces tool/result byte caps and retains structured responses and diagnostic
status under a new private evidence directory. The fixture CLI uses an
untouched prepared run, creates a disposable independent checkout, and never
modifies the original worktree or task state. It uses at most one implementation
attempt; the approved manifest's duration and patch limits apply. Actual
provider calls are subprocess-bounded; qualification preparation and start are
clamped to the remaining session time. As with the isolation contract, host
Git/snapshot and forced cleanup have separate bounded operations that can
outlast the model deadline; no further model/verification command is started
after exhaustion. Phase 14 adds a durable host/account and container cleanup lease for live controlled sessions; see the integration contract.

After preparation, create an external scripted fixture JSON array, for example
(with a path and text that match an approved task):

```json
[
  {"action":"tool","name":"read_file","args":{"path":"docs/example.md","start":1,"count":20}},
  {"action":"tool","name":"apply_patch","args":{"path":"docs/example.md","old":"Old wording","new":"New wording"}},
  {"action":"finish","summary":"Fixture edit only"}
]
```

```bash
./.venv/bin/python -m tools.agent_task_controlled exercise \
  --run-dir ../tenet-agent-runs/example \
  --fixture ../fixture.json --output-dir ../tenet-model-evidence/fixture-01 \
  --approve
```

Supply `--image sha256:...` only when real isolated feedback is requested;
read-only tools and patch fixtures need no engine and execute no candidate
code. This does not promote fixtures to live evidence.

## External review proof of concept

Prepare the existing verified run's review packet with
`python -m tools.agent_review prepare --run-dir ...`. Inspect it and approve
the **exact** packet digest. A packet may contain proprietary repository text
or logs; inspect for secrets, review provider data handling, and keep
evidence private. The new command takes a standalone packet; recomputes its
digest and task binding, checks an independent read-only Podman preflight, and
sends only that packet and review instructions (no arbitrary host path or
candidate code execution). Oversized packets fail rather than silently
truncating context. The valid response is kept in `response.json`, the
provider and observed usage in `model-session.json`. No auto-import or
publication; run the existing `agent_review record --approve` against the
original run if you choose to accept the external assessment. That command
revalidates the exact commit and packet and preserves existing correction and
publication rules.

### OpenAI API

Configure a dedicated API key outside the repository and candidate execution
environment. The owner's ChatGPT subscription is not API usage authorization.
Provide the exact priced model snapshot and approved rate card/budget; obtain
the rates from the provider before running, not from an example. Example
command using shell variables set by the owner:

```bash
./.venv/bin/python -m tools.agent_task_controlled review \
  --packet "$PACKET" --digest "$DIGEST" --image "$IMAGE" \
  --provider openai --model "$MODEL" \
  --input-price "$INPUT_MICROS_PER_MILLION" \
  --output-price "$OUTPUT_MICROS_PER_MILLION" --cost-micros "$APPROVED_MICROS" \
  --output-dir ../tenet-model-evidence/api-review-01 \
  --approve --approve-cost --confirm-provider-budget
```

### Copilot CLI (local or GitHub Actions)

For local headless use configure an owner-approved dedicated fine-grained
token with Copilot Requests permission (not a repository-write token), in
`COPILOT_GITHUB_TOKEN`. Do not pass it as a CLI argument or store it in the
repository. In GitHub Actions, a supported recent CLI and an eligible account
policy can use the built-in `GITHUB_TOKEN` with `copilot-requests: write`,
or the separately configured narrow token if the owner chooses. An eligible
subscription/policy and credit budget are required; no credentials have been
configured by this change. Neither credential is passed to Podman.

```bash
./.venv/bin/python -m tools.agent_task_controlled review \
  --packet "$PACKET" --digest "$DIGEST" --image "$IMAGE" \
  --provider copilot --model "$MODEL" \
  --copilot-version "$PINNED_CLI_VERSION" --copilot-credits "$APPROVED_SOFT_CREDITS" \
  --output-dir ../tenet-model-evidence/copilot-review-01 \
  --approve --approve-cost --confirm-provider-budget
```

If the CLI cannot enforce the required tool exclusions, or an approved
separate account budget cannot be established, do not run it. The workflow
[Controlled Copilot Review](../.github/workflows/agent-copilot-review.yml) is
manual dispatch on a private repository default branch only (public jobs are skipped). It requires an exact digest and
a prior trusted same-repository workflow artifact named `review-packet`
containing `packet.json`. Supply its run ID, model, exact CLI version, soft
credit limit, and explicitly confirm both authorization inputs. The workflow
uses read-only contents and Actions permissions, plus Copilot request
permission; it cannot create issues, PRs, approvals or merge commits. It
builds and probes the pinned isolation environment independently, downloads
only the approved packet, and retains only the screened exact external response
for one day; model sessions and logs are never uploaded by the paid workflow. Artifact access follows repository policy; do not use it to disclose
sensitive packet material. Phase 14 supplies a manual trusted pilot workflow that generates the review packet from a mechanically verified candidate. The hosted response remains external, not a local live attestation. The manual
dispatch pathway has not been invoked; use only after approving credit
consumption and confirming that your subscription or organization policy
supports the chosen authentication method.

## Validation

```bash
./.venv/bin/python -m pytest tests/tools/test_agent_task_controlled.py \
  tests/tools/test_agent_task_isolation.py tests/tools/test_agent_task_backends.py -q
```

Regression tests exercise real Git path and patch boundaries, reservation
failures, deterministic feedback, simulated transport and credential exclusion,
and digest/preflight-gated response validation. No provider or GitHub Copilot
request is sent in fixtures or normal PR CI. Real usage, exact billing,
provider compatibility, and live performance remain unmeasured.
