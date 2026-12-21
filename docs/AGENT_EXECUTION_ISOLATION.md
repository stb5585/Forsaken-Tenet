# Independent execution isolation (Phase 12)

This is the model-independent complement to the [autonomous execution contract](AUTONOMOUS_TASK_EXECUTION.md).
It does not call, authenticate, or select a model. It does not run a pilot,
commit an implementation, publish a candidate, or grant approval. [Phase 14 provider integration](AGENT_PROVIDER_INTEGRATION.md) uses this adapter for independent implementation and review. Isolation qualification is
infrastructure evidence, not a model success or failure.

## Engine choice and acceptance

Use local **rootless Podman** on Linux with working user namespaces, subordinate
UID/GID mappings and delegated cgroups v2 CPU, memory and pids controllers.
Podman does not require a privileged shared Docker daemon. Rootless Docker
could also be considered, but needs a separate adapter and the same
behavioral qualification. A disposable VM remains the fallback if the host
cannot enforce the namespace/cgroup policy; do not substitute a privileged
container, host-network container or unrestricted host execution.

The development workspace has neither Docker nor Podman, no exposed engine
socket or KVM device, and its existing Bubblewrap loopback probe failed.
The adapter cannot be qualified locally in that environment.
The [dedicated CI workflow](../.github/workflows/agent-isolation.yml) provisions
a standard disposable Ubuntu runner; it uses no model, account token or agent
secret in candidate execution. PR #110 passed the hosted qualification.
The owner also reported successful smoke qualifications (run-04 and the post-PR #111 retry) on Ubuntu
with Podman 4.9.3, after addressing session delegation and retrying a cold
container startup timeout. These are host/image/revision-specific results;
run preflight on the intended host for every new session. A failed or
unavailable engine is an explicit infrastructure block.

## Boundary and policy

The [adapter](../tools/agent_task_isolation.py) implements the Phase 11
isolation interface. Trusted orchestration alone supplies fixed Python
commands; there is no arbitrary shell CLI, manifest-specified image, implicit
pull, network or host fallback. Qualification uses an immutable local OCI
image ID. The [image recipe](../packaging/agent-isolation/Containerfile)
pins the upstream Python base by digest and installs every version in the
existing constraints file; preflight checks the lock digest and installed
versions. Image construction and downloads are a separate trusted setup step,
never against a model candidate.

The [snapshot helper](../tools/agent_task_isolation_checkout.py) clones the
approved HEAD using local Git transport with no hardlinks or shared Git objects,
then copies ordinary changed files. It rejects staged changes, deletions,
symlinks, submodules and executable candidate edits. It checks HEAD, changed
paths and content digests and rejects changed cached snapshots. No main checkout,
original linked-worktree metadata, ignored files, credentials, remote or host
hooks pass into candidate execution.

Each command uses a disposable rootless container with:

- Read-only image filesystem and independent checkout (including Git metadata);
  only bounded private temporary storage and a designated disposable evidence
  directory are writable. Headless game state is private temporary storage.
- No external network; private PID, IPC, UTS and cgroup namespaces, nonroot
  mapped UID/GID, no effective capabilities or privilege escalation.
- No host HOME, credential environment, proxy inheritance or engine socket.
  No real saves, GitHub token or provider key are mounted.
- 4 GiB memory, no extra swap, 2 CPUs, 512 processes, 1 GiB temporary filesystem,
  per-file and descriptor limits, wall-clock deadline and existing log cap.
- Forced cleanup by unique container name after each command, including
  failure/timeout, with explicit absence check. Unconfirmed cleanup poisons
  that adapter; no further execution is allowed.

Preflight executes isolated-mode trusted Python independent of candidate
imports. It checks actual nonroot identity, PID namespace, privilege/capability
state, loopback-only networking and routes, credential sentinel absence,
read/write denial outside the workspace, read-only source and Git metadata,
writable disposable evidence, cgroups, pinned dependencies and the **same
asyncio cross-thread wakeup probe** used by Codex. A separate review probe
has no writable evidence mount. A missing completion marker, failed probe,
nonzero exit or unconfirmed cleanup blocks all candidate commands.
Preflight is required for every new session; no previous report authorizes
current execution.

### Preparation and execution timing

The supervisor creates and initializes an OCI container without starting the
configured Python process, then attaches to its start using the same immutable
image and isolation flags. Creation and initialization share a fixed 300-second
host preparation budget (including cold image UID/GID remapping); neither
stage invokes the candidate command. The existing 60-second probe deadline,
3-second synthetic timeout test and per-command verification deadlines still
apply to start/attach. Real commands and both preflight probes keep the same
container-side watchdog as before. Only the fixed synthetic sleeper uses a
10-second backup container watchdog and a 3-second host deadline, so the
host timer and forced removal can be tested independently rather than racing
Podman at the same boundary. Qualification requires the execution-start
marker, an actual host timeout with a nonzero return code, and confirmed
container absence; an arbitrary engine exit (including 255 or 137), an
initialization timeout, or uncertain cleanup cannot qualify. Start/attach
includes launch and output-attachment overhead, not merely Python execution.
There is no fallback or automatic retry on a failed stage. Forced removal and
absence verification are required even when preparation fails.

Each invocation retains bounded `<name>.create.log` and
`<name>.initialize.log` Podman diagnostics and the existing `<name>.log`
probe or command output. The report retains the failed phase, per-stage
status/duration/log paths, preparation and execution budgets, container
watchdog seconds, total lifecycle
duration (including cleanup), and an explicit `probe_started` marker for
preflight. An initialization failure is infrastructure-blocked rather than
a candidate verification failure. Live integration must charge preparation,
execution and cleanup to its overall human-approved budget.

### Limits and future integration

This is a guardrail for reviewed cooperative repository work, not a formally
verified sandbox for arbitrary hostile code. The host kernel, Podman and its
local configuration, trusted base image and host supervisor are trusted.
Use a dedicated nonprivileged account without unrelated secrets. The writable
evidence bind is per-file capped and exported diagnostics are bounded
(100 files, 32 MiB total, 8 MiB per file); aggregate on-disk writes during
execution are not quota-enforced. Use dedicated quota-limited scratch storage
before hostile-code use. Qualification does not provide a durable cleanup
lease after supervisor/host crash. Future live integration must bind preflight
to the adapter/image and session, retain cleanup state, validate model tool/path
controls and prohibit unauthorized model execution.

## Local qualification (no model cost)

On Linux, install and configure rootless Podman using the distribution's
supported packages and subordinate UID/GID configuration. Do not run the
engine or qualification as root. If Podman reports cgroup v2 but lacks CPU
delegation in the terminal session, inspect the current controllers with
`podman info --format '{{.Host.CgroupControllers}}'`. Where systemd user
delegation is configured but the session lacks CPU, open a delegated scope with
`systemd-run --user --scope -p Delegate=yes bash` and recheck the controllers
inside it. Run qualification inside that scope. Do not disable the resource
checks or switch to rootful Podman. See [Podman's documented session-level
delegation issue](https://github.com/containers/podman/issues/14856).

From a trusted clean checkout with the pinned virtual environment:

```bash
podman info
context="$(mktemp -d)"
cp packaging/agent-isolation/Containerfile "$context/Containerfile"
cp constraints.txt "$context/constraints.txt"
podman build --pull=always --format=oci \
  --iidfile "$context/image-id" -f "$context/Containerfile" "$context"
image="$(cat "$context/image-id")"
[[ "$image" == sha256:* ]] || image="sha256:$image"
./.venv/bin/python -m tools.agent_task_isolation \
  --image "$image" --output-dir ../tenet-isolation-evidence/run-01
rm -rf "$context"
```

Use a new output directory each time. Smoke qualification performs both probes
and all fixed code-profile gates except the full test suite: context,
architecture, maintenance, formatting, import order, uncached source-wide
Ruff, strict typing, asset budget, taxonomy, contact-fit, focused tests and
keyed-door runtime checks. Ruff caching is disabled in the fixed command so
it never requires a writable candidate checkout; other tool caches and
coverage state use disposable container storage. An intentionally synthetic
test is added only to a disposable checkout and executes exclusively inside
the container. Add `--full` for the complete fixed code-profile gates
(including source coverage), subject to the resource limits. Qualify the full
profile on the intended host/image/revision before a paid code-profile pilot.
The path-filtered isolation PR workflow runs the full profile without model
credentials; manual workflow dispatch can select smoke or full. This adds
test runtime to relevant PRs, not model requests. Inspect the report, gate
logs and bounded diagnostics before proceeding. Never treat infrastructure qualification as live pilot evidence.
If cgroups or user namespaces are unavailable, configure a supported host or VM,
not weaker flags. No model credentials are needed.

## Copilot feasibility

GitHub Copilot cloud agent can be assigned a human-approved pilot description
as a separate external experiment (if the account/repository has access).
Its ordinary GitHub workflow creates/pushes a branch and may open a PR. That
does not traverse our task supervisor, exact allowed-path checks, preflight,
retry/evidence state or publication gate. Do not count it as a live pilot or
automatically merge. Review its patch and CI separately. A pinned dependency
setup helps ordinary tests, but does not establish our isolation requirement.

Copilot CLI supports automated authenticated execution. Phase 14 supports it as a restricted independent reviewer with explicit credit approval; its soft credit ceiling does not support the controlled live implementation budget. The OpenAI/Podman pairing supplies the initial controlled implementation path. See the provider integration contract for credential separation, metrics and the manual hosted packet handoff. Do not launch Copilot inside
the candidate container or expose the engine socket. GitHub's agent firewall
does not replace the offline candidate boundary. See
[Copilot CLI authentication](https://docs.github.com/en/copilot/how-tos/copilot-cli/set-up-copilot-cli/authenticate-copilot-cli)
and [GitHub agent workflow](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/cloud-agent/use-cloud-agent-on-github).
