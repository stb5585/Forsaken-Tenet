# Execution plan: Combat simulator decomposition

Status: Review-ready

## Goal and scope

- Audit slice 6 following PR #125. Separate the single-battle simulation
  responsibilities without changing combat behavior, tuning or balance data
  formats.
- Preserve the public analytics API, real BattleEngine execution, singleton
  and roster entry points, seeded factory/deepcopy order, custom policies,
  forced actions, timeline and metrics semantics, and batch results.
- Starting remote revision: `7561867b18aec2baae33b0a12a0a407d573863ce`;
  branch `refactor/combat-simulator-decomposition`.
- Owner: [balance tooling](../../BALANCE_TOOLING.md). Independent agentic-driver
  integration is outside scope.

## Milestones

- [x] Characterize existing seeded singleton and paired-encounter outcomes.
- [x] Extract scenario and batch inputs, player policy, event metrics,
  runner, outcome assembly, result models and report aggregation.
- [x] Retain public re-exports and verify complete report equivalence.
- [x] Bound simulator-only event subscription lifetime on all exits.
- [x] Update balance tooling and event consumer ownership documentation.

## Decisions

- The facade delegates to the runner; it retains seed/RNG behavior and
  the existing result collection contract. No new gameplay abstraction is
  introduced between the engine and simulator.
- Initial encounter policy mode and primary enemy remain fixed at startup,
  including if the hostile roster changes during a battle.
- The existing global bus reset remains in place. Only the simulator's
  subscription is cleaned up in the runner's finally block; this is not a
  claim of thread safety or isolation of all runtime subscribers.
- No metric version, policy coefficient, combat rule, report format, or
  balance capture CLI changes.

## Verification and handoff

A nine-battle characterization includes singleton, paired roster, capped,
zero-turn, custom consumable intent, factory batch, and deepcopy batch
paths. The PR #125 reference and extracted implementation produce identical
export, summary and text payloads in fresh processes with both RNG sources
seeded and UUIDs deterministic. The golden regression uses a fresh process
to avoid unrelated runtime state mutated by other tests. Additional
regressions verify public type aliases, initial policy mode and collector
cleanup on successful and exceptional exits.

See the PR validation for complete commands and results. The remaining
audit sequence is status-effect lifecycle decomposition, remaining
ScreenRuntime application orchestration, narrow dependency-cycle reduction
and development-tool relocation, then evidence-driven asset-cache profiling
and behavioral coverage.
