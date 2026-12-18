# Agentic context harness — first slice

Status: Complete — [PR #95](https://github.com/stb5585/Forsaken-Tenet/pull/95) merged.

## Goal and scope

Adapt the repository for progressive context discovery, durable task state and
mechanical enforcement, inspired by [harness engineering](https://openai.com/index/harness-engineering/).
Starting master: `0e44a52`; branch: `chore/agentic-context-harness`.

Acceptance criteria:

- A concise agent map routes to existing authoritative documentation and tools.
- Existing engineering restrictions and design gates remain binding.
- Complex tasks can persist scope, decisions, progress and evidence across sessions.
- CI checks the curated context links and one proven architecture boundary.
- No gameplay, assets, save policy, release version, balance, or merge policy changes.

## Milestones

- [x] Audit existing documentation, CI, architecture, and development tooling.
- [x] Preserve existing rules; introduce the agent workflow, plan lifecycle and quality evidence index.
- [x] Add context and contract-import checks with focused regression tests.
- [x] Confirm remote CI and human acceptance before moving this plan to completed.

## Decisions

- Retain [the existing architecture document](../../ARCHITECTURE.md) and
  [documentation index](../../README.md) as authorities rather than cloning
  them in a parallel hierarchy.
- Keep the [roadmap](../../DEVELOPMENT_ROADMAP.md) as the priority and debt
  authority. The quality register links evidence, not a competing backlog.
- Start with the dependency-free `src/core/contracts` layer: its six current
  Python modules import only standard-library or sibling contract modules.
  A broader dependency graph needs a measured baseline before enforcement.
- Preserve human review and existing CI gates; do not adopt automatic merging,
  model-specific skills, scheduled agents, or speculative architecture rules.

## Verification and handoff

The checker and focused tests are in
[tools/check_agent_context.py](../../../tools/check_agent_context.py) and
[tests/tools/test_agent_context.py](../../../tests/tools/test_agent_context.py).
The [tool guide](../../../tools/README.md) describes what is and isn't enforced.
The [quality evidence index](../../QUALITY_SCORE.md) lists candidate follow-ups.

Local verification used a Python 3.12 virtual environment and a partial checkout
assembled from the pinned GitHub tree: exact contents for the edited guides and
six contract modules, and the tracked path inventory for link-target existence.
Direct Git transport was unavailable, so this was not a full game checkout.

- `./.venv/bin/python tools/check_agent_context.py`: passed against that snapshot.
- `./.venv/bin/python -m unittest discover -s tests/tools -p test_agent_context.py -v`:
  eight focused tests passed.
- Full pytest/coverage, Black, isort, Ruff, mypy and artifact smoke checks remain
  for CI; no gameplay or manual visual checks were performed.

Completion: [Game CI](https://github.com/stb5585/Forsaken-Tenet/actions/runs/50203219111)
concluded successfully; the human merged PR #95 into master (`91a6a70`).
The dependency-enforcement phase follows in a separate execution plan.
