# Execution plan: Phase 13 controlled model adapters

Status: implementation ready; fixture regression and hosted CI required.
Baseline aae21ee (merged PR #111); owner confirmed revised local isolation
qualification passed.

## Scope

Implement provider-neutral bounded model turns, direct API and Copilot CLI
transports, manifest-bound tools and fixture implementation loop. External
review is the initial opt-in, read-only integration. Preserve exact-commit
review import, existing task approval, verification and publication guard.
No new model calls, credentials, billing, gameplay changes, or live task
pairing are authorized by this development work.

## Milestones

- [x] Validate current official API and Copilot CLI contracts and billing limits.
- [x] Provide explicit transport and controlled tool boundaries with fixture tests.
- [x] Provide one-shot external reviewer CLI and manual Actions workflow.
- [ ] Confirm hosted CI and real isolation after deadline clamp.
- [ ] Owner authorizes and configures a bounded live external review experiment.
- [ ] Phase 14: integrate independently selected live pairings, complete budget
  and cleanup leases, evidence classification/metrics and end-to-end gates.

## Decisions and limitations

[Owner contract](../../AGENT_MODEL_ADAPTERS.md). Copilot uses tool exclusion
and fresh credential-bearing trusted CLI process, not a candidate checkout.
Its soft credit limit and unknown token accounting do not qualify it for
the strict live implementation budget yet. Direct OpenAI API uses a fixed
endpoint and explicit price/cap reservation; provider-side billing budgets
are still required. Manual Actions review requires an approved standalone
packet artifact and exact digest; automated artifact production is Phase 14.
No model provider configured or invoked in development.

## Local validation

- 176 focused tests passed (controlled tools, model providers, isolation,
  backend substitution, supervisor, review, context and documentation drift).
- Black, isort, Ruff, strict mypy baseline (25 files), context links,
  dependency architecture and diff whitespace checks passed.
- Repository health: zero errors, three advisories. Hosted CI and live
  Podman/Copilot qualification remain outstanding; no paid requests made.

PR #112 CI follow-up: the first Game CI run passed 4,353 tests but failed
the external-review success fixture because hosted Game CI uses setup-python
instead of a repository-local `.venv`. Reproduced with a synthetic root
without `.venv`; the supervisor correctly blocked before preflight. The test
now uses the existing disposable repository fixture with its own interpreter
reference and asserts that preflight actually ran in both cases. A separate
test verifies that the missing-environment guard still blocks. All three
cases pass with a synthetic no-venv root, and all 177 focused regressions
pass. Production preflight, authorization and isolation are unchanged.
Game CI must pass on the updated commit before integration.
