# Agent guide — The Forsaken Tenet

This is a navigation map, not the complete engineering handbook. Start here,
then load only the owner documents and code relevant to the task.

## Before editing

- Read the [agent workflow](docs/AGENT_WORKFLOW.md) and
  [engineering rules](docs/ENGINEERING_RULES.md); both apply to every change.
- Check the [development roadmap](docs/DEVELOPMENT_ROADMAP.md) for priorities
  and design/evidence gates. Do not treat an idea or historical plan as approval.
- Use a feature branch based on current `origin/master`, never implement on
  `master`, and preserve unrelated user changes.
- Use the [execution-plan index](docs/exec-plans/README.md) for multi-stage,
  cross-domain, risky, or resumable work. Small changes need only a brief plan.

## Find the right context

| Task | Start with |
| --- | --- |
| Runtime boundaries, imports, saves, paths | [Architecture](docs/ARCHITECTURE.md), [dependency inventory](docs/DEPENDENCY_INVENTORY.md) |
| Any domain or owner document | [Documentation index](docs/README.md) |
| Abilities, progression, class kits | [Ability tree design](docs/ABILITY_TREE_DESIGN.md), [class kit gates](docs/CLASS_KIT_DESIGN_GATES.md) |
| Combat, targeting, timing, balance | [Foundation contract](docs/FOUNDATIONAL_REFACTOR_PLAN.md), [combat gates](docs/COMBAT_BALANCE_DESIGN_GATES.md) |
| Dungeon, encounters, world | [World gates](docs/DUNGEON_WORLD_ENCOUNTER_DESIGN_GATES.md), [pair rollout gate](docs/MULTI_ENEMY_FUTURE_GATE.md) |
| Story, quests, canon | [Narrative foundation](docs/NARRATIVE_FOUNDATION.md), [quest integration](docs/QUEST_STORY_INTEGRATION_DESIGN.md) |
| Items, equipment, shops | [Economy gates](docs/EQUIPMENT_ITEMS_ECONOMY_DESIGN_GATES.md) |
| Scripted visual/runtime inspection | [Runtime harness](docs/RUNTIME_INSPECTION_HARNESS.md) |
| Pygame, input, modal lifecycle, presentation | [GUI contract](src/ui_pygame/gui/GUI_README.md), [presentation gates](docs/PRESENTATION_ASSET_DESIGN_GATES.md) |
| Assets and generated data | [Asset provenance](docs/ASSET_PROVENANCE.md), [development tools](tools/README.md) |
| Continuous maintenance, repository health | [Maintenance audit](docs/REPOSITORY_MAINTENANCE.md) |
| Bounded autonomous execution of approved tasks | [Autonomous task execution](docs/AUTONOMOUS_TASK_EXECUTION.md) |
| Agent pilot cases, performance and human review | [Operational validation](docs/AGENT_OPERATIONAL_VALIDATION.md) |
| Validation, unresolved evidence | [Tests](tests/README.md), [playtest queue](docs/playtest/CURRENT.md), [quality evidence](docs/QUALITY_SCORE.md) |

Keep `src/core/` UI-independent. `src/core/contracts/` is dependency-free;
frontends adapt core APIs rather than own mechanics. Preserve actor-relative
stable IDs, the versioned-save boundary, and existing gated encounter behavior.
Do not change approved design, numeric balance, or compatibility policy as
incidental cleanup. See the owner documents for the exact contracts.

## Verify and hand off

- Use `./.venv/bin/python` for local tests and tools, not global packages.
- Run focused regressions and the relevant existing gates; keep the source-wide
  Ruff check and strict mypy baseline intact. CI is defined in
  [Game CI](.github/workflows/main.yml).
- Run `./.venv/bin/python tools/check_agent_context.py` when changing
  agent context, and `./.venv/bin/python tools/check_dependencies.py` when
  changing imports or architecture; see [the tool guide](tools/README.md).
- For changes visible in-game, record the specific manual checks still needed;
  automated headless tests are not proof of visual or hardware acceptance.
- Update the owning contract, plan/evidence and affected navigation in the same
  change. Report exact validation commands, results, assumptions and blockers.
- Submit for human review; never merge or bypass a gate without explicit approval.
