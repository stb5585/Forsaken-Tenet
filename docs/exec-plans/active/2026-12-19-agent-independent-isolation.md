# Execution plan: Phase 12 independent execution isolation

Status: Merged (PRs #110–111); hosted and owner smoke qualification passed, including revised lifecycle.

## Goal and scope

Starting revision 8a1d9fa (merged PR #109). Implement a non-Codex
execution environment for deterministic verification and controlled candidate
execution with pinned dependencies, separate Git metadata, credential
separation, resource/network/filesystem controls, asyncio and write probes.
Retain existing task/review/approval/verification contracts. No provider
integration, model calls, paid services, or live pilot is authorized.

See the [owner contract](../../AGENT_EXECUTION_ISOLATION.md),
[adapter](../../../tools/agent_task_isolation.py),
[regressions](../../../tests/tools/test_agent_task_isolation.py), and
[qualification workflow](../../../.github/workflows/agent-isolation.yml).

## Milestones

- [x] Inspect merged adapter interfaces and feasibility of rootless container/VM.
- [x] Implement pinned rootless Podman adapter, snapshot and preflight.
- [x] Add model-free qualification and focused regression fixtures.
- [x] Observe actual rootless candidate/gate execution on a supported host.
- [x] Separate bounded OCI preparation from probe/verification timing and retain stage diagnostics.
- [x] Owner confirmed post-PR #111 workstation requalification passed; hosted workflow subject to normal PR CI.
- [ ] Review evidence, host-specific requirements and risks before live integration.

## Decisions and blockers

Rootless Podman is preferred over a privileged shared Docker daemon; rootless
Docker or a VM remain alternatives requiring their own validation. Local
development environment lacks both OCI engines and KVM; original Bubblewrap
NETLINK_ROUTE failure still reproduces. The local qualification correctly
reports infrastructure_blocked for absent Podman, before candidate/model
execution. Do not relax flags, preflight, or resource requirements to pass.
The separate, credential-free GitHub-hosted qualification is infrastructure
evidence only. No model authority, credential or costs are introduced.

## Verification

- Final focused isolation regression: 22 passed, including real detached
  linked Git worktree snapshots and simulated failure/cleanup/probe behavior.
- Broader agent task, backend, review, context and documentation regressions:
  135 passed before the three final qualification tests were added.
- Formatting/import order, Ruff, strict mypy baseline, context, dependency,
  repository health, assets, taxonomy, contact, compilation and diff checks passed.
- Real local absent-engine CLI qualification emitted a failed preflight and
  zero checks; no container execution claimed.
- PR #110: hosted Game CI, Repository Maintenance and Independent Agent
  Isolation all passed. The owner confirmed a local Ubuntu Podman 4.9.3 smoke
  qualification (run-04, baseline e7f7fad), after using a systemd delegated
  user scope. Run-03 timed out at 60 seconds with an empty preflight log;
  a cold-start delay is a hypothesis, not a measured root cause.
- Follow-up: retain per-stage logs and timings for create, init, start/attach
  and cleanup. Preparation has a shared 300-second bound; execution deadlines
  and all isolation flags are unchanged. Use CI and owner requalification to
  validate the new lifecycle; the development host still lacks Podman.
- Follow-up: 144 focused agent/context/documentation regressions passed (28
  isolation cases). Formatting, imports, source and focused Ruff, context,
  dependencies, strict mypy baseline and diff checks passed; repository health
  has 0 errors and 3 unchanged advisories. Absent-engine preflight still blocks
  before candidate execution.

## Handoff

Inspect hosted qualification results and re-run the documented qualification
on the intended rootless Linux host after the lifecycle refinement. If blocked, diagnose infrastructure
or evaluate a disposable VM; do not bypass the isolation boundary.
Once qualification passes, investigate the Phase 13 controlled model adapter.
Copilot cloud agent is an external experiment, not current supervisor wiring.
