# Execution plan: Provider-independent integration (Phase 14)

Status: Review-ready

## Goal and scope

- Human-approved Phase 14 after PR #112: integrate independent implementation and
  reviewer provider selections into the existing task and review supervisors.
- Starting baseline: 72dfccf (merged PR #112). Existing manifest schema, fixed
  verification, human authorization, exact commit/digest binding, correction
  handoff, publication and merge gates remain authoritative.
- OpenAI controlled implementation, OpenAI/Copilot one-shot review, and legacy
  Codex pairing. No unrestricted native model tools, credentials committed to
  the repo, or actual paid execution. Copilot remains review-only until hard
  usage/budget enforcement permits equivalent implementation authority.
- Retain provider provenance, cumulative reserved budgets, tool/usage evidence,
  and separate infrastructure/fixture/external/live observations. Manual hosted
  pilot workflow produces a verified packet for a separately approved review.

## Milestones

- [x] Wire trusted role-specific selection and bounded implementation/review.
- [x] Preserve independent verification and durable cleanup/attempt accounting.
- [x] Extend metrics and manual GitHub Actions packet handoff.
- [x] Exercise offline end-to-end supervision and failure paths; document live
  qualification requirements before Phase 15.

## Decisions and blockers

The model cannot choose providers, authorize spending, execute a shell or
publish. Reviewer selection is separate from implementation and uses a fresh
session on the exact commit. Hosted artifacts are external evidence when
imported, not supervisor-attested live reviews. No paid live execution approved.

## Verification

- 190 focused tests passed (real Git fixture-based controlled implementation,
  retry, budget resume, provider selection, independent review, lease recovery,
  isolation, supervisor, context and documentation drift); final 45 targeted
  tests passed after evidence classification and reporting adjustments.
- Black, isort, Ruff (source-wide and touched tools), strict mypy baseline
  (25 files), context and dependency architecture passed.
- Repository health: zero errors, three advisories. No live provider requests,
  new credentials, dispatch or live candidate container execution took place
  in this development environment. Full hosted CI and real pilot/provider
  qualification remain pending.

## Handoff

Review the PR and hosted CI. In Phase 15, begin with explicit owner approval
of rates, model IDs and provider policy; independently qualify one review on
an eligible host before implementation comparison. Do not treat a hosted
artifact as a local attestation or expand authority on fixture results.
