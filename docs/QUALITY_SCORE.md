# Quality evidence and gaps

This is a qualitative evidence index, not a second roadmap or a numeric score.
A gate's existence is not proof that the current revision passes it. Record
measured results (revision, command, outcome, artifact or owner reference)
in the relevant owner document or execution plan; priority and deferred work
remain in the [development roadmap](DEVELOPMENT_ROADMAP.md).

Initial inventory from the 2.2.6 baseline (master at `0e44a52`, 2026-12-17).
Statuses below describe available evidence and known limitations, not a new
full test run.

| Surface | Evidence / enforcement | Remaining gap or follow-up |
| --- | --- | --- |
| Maintenance feedback | [Repository maintenance audit](REPOSITORY_MAINTENANCE.md), weekly and per-change reports with finding/metric deltas and ranked intake snapshots | Intake never selects work; advisory candidates require owner review; explicit source-backed claims are gated; unregistered prose, unused code and gameplay correctness still require review. |
| Agent operational measurement | [Pilot protocol and reporting](AGENT_OPERATIONAL_VALIDATION.md), three scoped cases, evidence-kind and revision cohorts, token/elapsed-time and review observations | Initial real preflight blocked, no model attempts; performance rates unknown until live acceptance. |
| Autonomous execution | [Task runner](AUTONOMOUS_TASK_EXECUTION.md): immutable task scope, separate verification checkout, bounded retries, review commit | Fixture-tested; actual sandbox/model acceptance still required. Human review remains authoritative. |
| Agent context | [Agent guide](../AGENTS.md), [workflow](AGENT_WORKFLOW.md), context/contract check in [CI](../.github/workflows/main.yml) | Check covers curated entry points and foundational imports; semantic claims are separately handled by the maintenance gate. |
| Runtime dependencies | [Measured dependency inventory](DEPENDENCY_INVENTORY.md), CI directional/third-party/eager-cycle gate and all-scope component baseline | No eager cycles or layer violations after two type-import repairs; 189-module core group and 2-module story group remain bounded debt. Static analysis is not runtime initialization proof. |
| Combat and ability data | [Combat gates](COMBAT_BALANCE_DESIGN_GATES.md), taxonomy validation, deterministic contact fit, focused regression tests | Further combat failure-boundary audit and balance work need focused evidence; no ordinary pair rollout without approval. |
| Gameplay verification | [Standalone fixed matrix](GAMEPLAY_VERIFICATION.md), scheduled and manual Actions run with campaign checkpoints and runtime traces | Representative routes and headless input only; not a balance, full traversal, or manual acceptance gate. |
| Saves and progression | [Architecture](ARCHITECTURE.md), [checkpoint harness](CAMPAIGN_CHECKPOINT_HARNESS.md), [integration tests](../tests/integration/) | Broader campaign routes and pacing still need manual acceptance. |
| UI and input | [GUI contract](../src/ui_pygame/gui/GUI_README.md), [UI tests](../tests/ui_pygame/), [scripted runtime inspection](RUNTIME_INSPECTION_HARNESS.md) with actual SDL events, captures and CI artifacts | Scenario-boundary replay is not full campaign traversal or hardware/visual acceptance; callback migration remains open. |
| Performance and assets | [Rendering measurements](history/DUNGEON_RENDERING_PERFORMANCE_2026_12_15.md), asset budget and profiling tools | Existing scene timings exclude full frame/input latency; avoid hardware-dependent CI thresholds without a baseline. |
| Build and typing | [Game CI](../.github/workflows/main.yml), [test guide](../tests/README.md) | Strict typing is incremental; Linux frozen artifact is the verified packaging target, with cross-platform acceptance deferred. |

## Maintenance routine

During planned repo health passes, inspect active plans, the roadmap, owner docs,
test evidence and the current playtest queue. Check whether links and asserted
contracts still match code, whether outstanding decisions have owners, and whether
newly repeated failures can become targeted checks. Do not auto-rewrite design
or record unexecuted checks as passed.

Use the [continuous repository maintenance audit](REPOSITORY_MAINTENANCE.md)
for recurring static checks and report comparison. Review new and changed
findings first; submit targeted repair PRs under the existing engineering rules.
Use focused, separately approved refactors to shrink existing dependency groups.
