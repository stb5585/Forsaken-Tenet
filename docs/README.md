# Documentation Index

Use this index as the front door for project documentation. The roadmap owns
priority, owner documents define current behavior and decision gates, and
[`CHANGELOG.md`](../CHANGELOG.md) owns shipped history.

Current package baseline: **2.2.6** (December 17, 2026); saves use schema 3; earlier saves require restarting.
The current baseline includes `ScreenRuntime` selectors and dedicated controllers,
conjure capacity/availability rules, combat presentation fixes, shared Esc menus,
scrollable quest details, recovered Chest Locks, and cohesive painted ability icons.
The [GUI runtime contract](../src/ui_pygame/gui/GUI_README.md)
and [mobile roadmap](MOBILE_PLATFORM_ROADMAP.md#phase-3--screen-runtime-and-modal-migration)
record shipped behavior, compatibility boundaries, and manual acceptance work.
The [campaign checkpoint harness](CAMPAIGN_CHECKPOINT_HARNESS.md) retains repeatable
quest, promotion, and boss recovery regressions across disk saves.
The [combat failure boundaries](COMBAT_BALANCE_DESIGN_GATES.md#combat-mechanic-failure-boundaries)
and [rendering evidence](history/DUNGEON_RENDERING_PERFORMANCE_2026_12_15.md)
record scope, measured results and validation limits. Earlier enemy AI balance
findings remain available in the combat owner document.

## Start Here

- [Agent guide](../AGENTS.md) — concise task routing and non-negotiable boundaries.
- [Agent workflow](AGENT_WORKFLOW.md) and [engineering rules](ENGINEERING_RULES.md)
  — how to execute and verify work without losing established constraints.
- [Execution plans](exec-plans/README.md) — versioned task state for substantial work.
- [Quality evidence](QUALITY_SCORE.md) — current verification surfaces and gaps.
- [Dependency inventory](DEPENDENCY_INVENTORY.md) — measured runtime import graph and cycle debt.
- [Standalone gameplay verification](GAMEPLAY_VERIFICATION.md) — local and recurring campaign/runtime evidence without the agent sandbox.
- [Runtime inspection harness](RUNTIME_INSPECTION_HARNESS.md) — replay real Pygame scenes with screenshots and state evidence.
- [Continuous repository maintenance](REPOSITORY_MAINTENANCE.md) — periodic read-only health, semantic drift and automated review intake.
- [Autonomous task execution](AUTONOMOUS_TASK_EXECUTION.md) — approved task manifests, bounded Codex runs, independent gates and review handoff.
- [Independent execution isolation](AGENT_EXECUTION_ISOLATION.md) — rootless Podman qualification and credential-separated fixed gates.
- [Controlled model adapters](AGENT_MODEL_ADAPTERS.md) — provider transports, bounded tools and external reviewer experiments.
- [Provider-independent supervisor integration](AGENT_PROVIDER_INTEGRATION.md) — Phase 14 provider selection, durable budgets and hosted pilot handoff.
- [Independent agent review](INDEPENDENT_AGENT_REVIEW.md) — exact-candidate review, structured findings, correction handoff and optional draft-publication guard.
- [Agent operational validation](AGENT_OPERATIONAL_VALIDATION.md) — pilot cases, run measurement, evidence cohorts and manual acceptance.

- [`DEVELOPMENT_ROADMAP.md`](DEVELOPMENT_ROADMAP.md) — current priorities,
  ordered candidates, and deferred gates.
- [`FOUNDATIONAL_REFACTOR_PLAN.md`](FOUNDATIONAL_REFACTOR_PLAN.md) — completed
  gameplay-refactor contract, implementation record, and preserved boundaries.
- [`CONTACT_MODEL_CONTRACT.md`](CONTACT_MODEL_CONTRACT.md) — active fitted-contact
  behavior and characterization acceptance thresholds.
- [`CAMPAIGN_CHECKPOINT_HARNESS.md`](CAMPAIGN_CHECKPOINT_HARNESS.md) — repeatable
  quest, promotion, and boss recovery sequences with checkpoint saves and reports.
- [`CAMPAIGN_PROGRESSION_VERIFICATION.md`](CAMPAIGN_PROGRESSION_VERIFICATION.md) —
  earned XP and promotion pacing, economy supply, and bounded combat probes.
- [`PLAYTEST_CHECKLIST.md`](PLAYTEST_CHECKLIST.md) — playtest index and current
  evidence policy.

## Gameplay And Progression Contracts

- [`ABILITY_TREE_DESIGN.md`](ABILITY_TREE_DESIGN.md) — authored tree rules,
  identities, and ownership boundaries.
- [`ability_trees/ABILITY_TREE_STATUS.md`](ability_trees/ABILITY_TREE_STATUS.md)
  — completion table and links to all 49 tree references and diagrams.
- [`PROMOTION_ABILITY_RULES.md`](PROMOTION_ABILITY_RULES.md) — promotion,
  retention, closure, and transactional purchase rules.
- [`CLASS_KIT_DESIGN_GATES.md`](CLASS_KIT_DESIGN_GATES.md) — shipped class-kit
  contracts plus separately gated expansion and tuning rules.
- [`CLASS_RING_SYSTEM.md`](CLASS_RING_SYSTEM.md) — awakening, persistent state,
  class-specific effects, and presentation rules.
- [`CLASS_STAT_PRIORITIES.md`](CLASS_STAT_PRIORITIES.md) — player-facing stat
  effects and class priorities.
- [`WIZARD_CROSS_ELEMENT_INTERACTIONS.md`](WIZARD_CROSS_ELEMENT_INTERACTIONS.md)
  — developer-only hidden interaction reference.

## Combat And Encounters

- [`COMBAT_BALANCE_DESIGN_GATES.md`](COMBAT_BALANCE_DESIGN_GATES.md) — current
  combat contract, foundational refactor gates, balance evidence, and
  validation commands.
- [`MULTI_ENEMY_COMBAT_DESIGN.md`](MULTI_ENEMY_COMBAT_DESIGN.md) — implemented
  one-or-two-enemy architecture and remaining rollout decisions.
- [`MULTI_ENEMY_FUTURE_GATE.md`](MULTI_ENEMY_FUTURE_GATE.md) — rollout block,
  floor-5 boundary, and larger-roster requirements.
- [`DUNGEON_WORLD_ENCOUNTER_DESIGN_GATES.md`](DUNGEON_WORLD_ENCOUNTER_DESIGN_GATES.md)
  — dungeon interaction, encounter, recovery, and world-content gates.

## Content, Story, Items, And Presentation

- [`NARRATIVE_FOUNDATION.md`](NARRATIVE_FOUNDATION.md) — accepted campaign-wide
  story identity, tone, canon boundaries, reveal schedule, relic mappings, and
  narrative-debt ledger.
- [`MAIN_STORY_OUTLINE.md`](MAIN_STORY_OUTLINE.md) — reconciled prologue,
  three-act route, ten chapter functions, supporting arcs, and implementation
  order.
- [`PROLOGUE_TRIANGULUS_PRODUCTION_PACKET.md`](PROLOGUE_TRIANGULUS_PRODUCTION_PACKET.md)
  — implementation-ready Prologue-through-Chapter-2 scene, state, migration,
  runtime mapping, and validation contract.
- [`STORY_AND_ENDGAME_DESIGN.md`](STORY_AND_ENDGAME_DESIGN.md) — current
  Vesperion/Voluntas canon, route contract, and future story gates.
- [`QUEST_STORY_INTEGRATION_DESIGN.md`](QUEST_STORY_INTEGRATION_DESIGN.md) —
  quest staging, persisted-state normalization, and postgame dialogue boundaries.
- [`EQUIPMENT_ITEMS_ECONOMY_DESIGN_GATES.md`](EQUIPMENT_ITEMS_ECONOMY_DESIGN_GATES.md)
  — equipment, item state, shop, and economy gates.
- [`PRESENTATION_ASSET_DESIGN_GATES.md`](PRESENTATION_ASSET_DESIGN_GATES.md) —
  screen, cue, asset, and generated-bitmap workflow.
- [`DUNGEON_TILE_ART.md`](DUNGEON_TILE_ART.md) — dungeon texture manifest and
  asset-generation instructions.
- [`ENEMY_VISUAL_SYSTEM.md`](ENEMY_VISUAL_SYSTEM.md) — combat sprites, tokens,
  inspection art, and scale rules.
- [`SOUND_SYSTEM.md`](SOUND_SYSTEM.md) — audio runtime, routing, assets, and
  future audio gates.
- [`spreadsheets/README.md`](spreadsheets/README.md) — generated CSV snapshots
  for classes, races, specials, items, enemies, quests, and Google Sheets.

## Architecture And Development References

- [Dungeon rendering performance](history/DUNGEON_RENDERING_PERFORMANCE_2026_12_15.md)
  — measured scenery costs, viewport-clipping boundaries, and reproducible
  profiling commands; excludes complete frame and input latency.

- [`ARCHITECTURE.md`](ARCHITECTURE.md) — runtime boundaries, public APIs,
  combat/targeting flow, save policy, resource paths, and distribution.
- [`MOBILE_PLATFORM_ROADMAP.md`](MOBILE_PLATFORM_ROADMAP.md) — active,
  incremental native-layout and semantic-input path toward a supported
  desktop-and-Android release while preserving one core game engine.
- [`ASSET_PROVENANCE.md`](ASSET_PROVENANCE.md) — runtime and source asset
  inventory, known provenance, and attribution gaps.
- [`EVENT_EMISSIONS.md`](EVENT_EMISSIONS.md) — event contracts, emitters,
  consumers, and payload-enrichment gate.
- [`CURSES_UI_RETIREMENT.md`](CURSES_UI_RETIREMENT.md) — why Pygame is the only
  supported player-facing frontend and what headless coverage remains.
- [`../tests/README.md`](../tests/README.md) — test layout and commands.
- [`../tools/README.md`](../tools/README.md) — development and asset tools.
- [`../src/core/data/abilities/README.md`](../src/core/data/abilities/README.md)
  — ability-data schema and authoring workflow.

## Playtest References

- [`playtest/CURRENT.md`](playtest/CURRENT.md) — preserved post-refactor manual
  queue and milestone exit criteria.
- [`CLASS_KIT_EVIDENCE_NOTES.md`](CLASS_KIT_EVIDENCE_NOTES.md) — evidence
  ledger and capture format.
- [`history/playtest/SHIPPED_REGRESSIONS.md`](history/playtest/SHIPPED_REGRESSIONS.md)
  — detailed historical/manual regression prompts; not the current queue.
- [`playtest/DEFERRED_SPEC.md`](playtest/DEFERRED_SPEC.md) — features that need
  a promoted design contract before implementation or broad testing.

## Historical Material

[`history/`](history/README.md) contains tracked, browsable records whose
original evidence remains useful but is not current implementation authority.
Deleted stale tracked material remains recoverable through Git history.
Local recovery copies are not current implementation authority.
