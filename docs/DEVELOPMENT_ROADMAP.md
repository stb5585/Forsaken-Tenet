# The Forsaken Tenet Development Roadmap

*Updated: December 17, 2026*

This roadmap contains the current priority, completed baseline summaries needed
for sequencing, ordered candidates, and deferred decision gates. Detailed
shipped history belongs in [`CHANGELOG.md`](../CHANGELOG.md), and runtime
contracts belong in their owner documents.

## Current Baseline

Package baseline: **2.2.6**; save schema remains **3**. Shared and dedicated
UI runtime and manual-playtest fixes are recorded in
[`CHANGELOG.md`](../CHANGELOG.md#226---2026-12-17).
Campaign checkpoint
coverage is recorded in [`CHANGELOG.md`](../CHANGELOG.md#224---2026-12-15).
Selected combat failure boundaries and the dungeon rendering follow-up are recorded in
[`CHANGELOG.md`](../CHANGELOG.md#223---2026-12-15). Quest offers use persisted
access and story rules. Public shops open on arrival and expand their stock at
story checkpoints. Current manual
checks are in [`playtest/CURRENT.md`](playtest/CURRENT.md).

- Pygame is the supported player-facing frontend. Core logic lives under
  `src/core/`; headless tests, simulators, and reports provide non-graphical
  development coverage.
- Flat global progression and all 49 authored class ability trees are shipped.
  [`ABILITY_TREE_DESIGN.md`](ABILITY_TREE_DESIGN.md),
  [`PROMOTION_ABILITY_RULES.md`](PROMOTION_ABILITY_RULES.md), and the
  [`ability_trees/`](ability_trees/) references define the current contract.
- Critical promotion class-kit closure is shipped. Remaining class-kit work is
  evidence-driven tuning, presentation, or separately approved expansion.
- Multi-enemy combat supports one or two enemies through direct APIs and
  development encounter overrides. Ordinary random encounters remain
  singleton.
- The Vesperion/Voluntas endgame route, Class Ring awakening paths, Pygame
  dungeon/town/combat flows, and the current save contract are implemented.
- Enemy ability prerequisite checks now cover priority, legacy, and fallback
  selection, including Cleanse, conditional attacks, theft/resources, equipment,
  defensive magic, and movement/transformation state. See
  [`COMBAT_BALANCE_DESIGN_GATES.md`](COMBAT_BALANCE_DESIGN_GATES.md#enemy-ability-prerequisites).

Development harness follow-up: the [dependency inventory](DEPENDENCY_INVENTORY.md)
records the measured clean eager import graph and the remaining bounded all-scope
circular component. Architecture CI prevents layer violations and component growth; future
coupling reduction remains incremental and does not reprioritize gameplay work.
The [runtime inspection harness](RUNTIME_INSPECTION_HARNESS.md) now provides
bounded scene replay with screenshots and state evidence. The
[repository maintenance audit](REPOSITORY_MAINTENANCE.md) now provides
recurring read-only context, architecture, metadata, plan, source and asset
review evidence, including blocking semantic drift checks for explicitly registered
current runtime and quality claims. Automated maintenance intake ranks stable
findings, distinguishes persistent from changed evidence, and supports an
explicitly selected documentation-task draft; the roadmap remains the priority
authority and no work is automatically approved. The
[autonomous task runner](AUTONOMOUS_TASK_EXECUTION.md) supports one explicitly
approved, bounded task at a time with independent verification, a local commit
and optional draft PR. Live sandbox acceptance is still required; no automatic
task selection or merging is authorized. The [operational pilot](AGENT_OPERATIONAL_VALIDATION.md)
adds comparable task cases, execution metrics and human review evidence. Do not
expand autonomy on the basis of simulated outcomes or a blocked preflight.
The [independent agent review](INDEPENDENT_AGENT_REVIEW.md) adds exact-commit
review packets, separate read-only reviewer sessions, bounded structured
feedback, human-approved correction handoff and an optional live-review
draft-publication guard. Live review acceptance remains pending.

### Agentic development continuation

The owner approved decoupling model invocation from execution isolation after
the existing Codex sandbox blocked live pilots on both the development host
(NETLINK_ROUTE) and the owner's Ubuntu workstation (asyncio wakeup). Preserve
the existing preflight, approval, verification and review gates. The current
sequence is:

| Phase | Scope and exit gate | Status |
| --- | --- | --- |
| 1–10 | Context, dependency enforcement, runtime inspection, maintenance, autonomous execution, measurement, standalone gameplay verification and independent review foundations | Merged; live operational acceptance pending |
| 11 | Separate model and isolation adapter contracts; unchanged manifests, fixed gates and human approvals; fixture substitution | Merged (PR #109) |
| 12 | Validate independent isolation (rootless container or disposable VM); pinned environment, isolated Git/checkouts, filesystem/network/resource/process restrictions, credentials outside, write and asyncio probes | Merged (PRs #110–111); hosted and owner smoke qualification passed, including revised lifecycle |
| 13 | Python-native model adapter and validated bounded tools (read/search/patch/diff/tests/scenarios/blocker); bounded calls, tokens, time and cost; consider packet reviewer first | Merged (PR #112); fixture validation and standalone external review |
| 14 | Independent model selection for implementation/review, exact-commit evidence, provider configurations and provider-independent metrics | Merged (PR #113); owner OpenAI implementation and independent review qualified, Copilot live review pending |
| 15 | Equivalent live pilots on the same baseline; compare success/recovery, violations, time, usage/cost, reviewer accuracy and human effort; no authority expansion without evidence | Three exploratory live pilots verified and human-accepted; guarded PR #118 merged; matched repetitions, calibration and security hardening pending |

See the [Phase 11 execution plan](exec-plans/active/2026-12-19-agent-backend-decoupling.md)
and [autonomous execution contract](AUTONOMOUS_TASK_EXECUTION.md#backend-boundaries-phase-11).
See [Phase 12 independent isolation](AGENT_EXECUTION_ISOLATION.md), [Phase 13 controlled model adapters](AGENT_MODEL_ADAPTERS.md), and [Phase 14 provider integration](AGENT_PROVIDER_INTEGRATION.md). OpenAI implementation and OpenAI/Copilot independent review are wired into the existing supervisor; local OpenAI implementation and independent review have been exercised by the owner; hosted pilot qualification remains pending. Copilot is review-only because its credit ceiling is soft. See the [Phase 15 study and owner runbook](AGENT_OPERATIONAL_VALIDATION.md#phase-15-owner-run-study); the comparison tooling separates the first successful exploratory live observations from matched trials and fixture evidence. Keep Tenet-specific rules in the project and preserve reusable orchestration boundaries without prematurely coupling to an external driver. See the active pilot plan for evidence and security-hardening priorities.


Dungeon rendering follow-up: exploration redraws and combat backgrounds now
exclude pixels hidden by the HUD, and force-field prewarming runs incrementally
in loading preparation instead of scanning the world each frame. See
[rendering evidence](history/DUNGEON_RENDERING_PERFORMANCE_2026_12_15.md) for the
measured impact and remaining frame-cost limits.

Combat reliability follow-up: selected Mage/status/shield and Oath reaction
paths now propagate unexpected rule failures, including their YAML and missile
callers. Normal eligibility checks and numeric balance are preserved. The exact
scope and remaining audit boundary are recorded in
[Combat Mechanic Failure Boundaries](COMBAT_BALANCE_DESIGN_GATES.md#combat-mechanic-failure-boundaries).

Campaign regression follow-up: the fourth ROI target now has a repeatable
[checkpoint harness](CAMPAIGN_CHECKPOINT_HARNESS.md) covering early collection,
first-relic reporting and follow-up timing, two promotions along one route for each
of the five base class lineages, repeated giver visits,
and a boss loss/retry with real managers and full-world disk reloads. This provides
automated regression evidence; broad campaign playtesting remains the active gate.
The [standalone gameplay verification matrix](GAMEPLAY_VERIFICATION.md) combines
the checkpoint and SDL replay cases in fresh processes with bounded deadlines,
including last-key interaction and paired-combat targeting, independent of the
Codex sandbox.

UI runtime follow-up: the fifth ROI target and shared-family follow-up migrate
load/confirmation, choice/reward, popup menus, town/shop/storage selectors, creation
and promotion selectors, acknowledgements, and numeric/naming forms onto
`ScreenRuntime`. Child modals share one stack, with guarded cancellation, native
touch/conventional joystick translation, display replacement, and SDL Unicode/IME
editing. Story, spatial town, character/progression/shortcut, dungeon, and combat
flows use dedicated lifecycle states. Application callback migration and manual
hardware checks are tracked in the [mobile roadmap](MOBILE_PLATFORM_ROADMAP.md#phase-3--screen-runtime-and-modal-migration)
and [current playtest queue](playtest/CURRENT.md#load-and-confirmation-runtime-follow-up).

## Planning States

- `Active`: the next planning or implementation program.
- `Ready`: sufficiently bounded to begin after higher-priority work.
- `Spec Gate`: requires an approved behavior and compatibility contract before
  implementation.
- `Evidence Gate`: requires focused automated or manual evidence before a
  decision.
- `Deferred`: intentionally postponed until its dependency is complete.
- `Watch`: preserve current behavior and record issues encountered nearby.

## Completed Milestone — Campaign Story Through Act III

Status: `Merged — Campaign Playtest Pending`

The Prologue through Act III merged in PR #78. The accepted creative authority is
[`NARRATIVE_FOUNDATION.md`](NARRATIVE_FOUNDATION.md), the reconciled route is
[`MAIN_STORY_OUTLINE.md`](MAIN_STORY_OUTLINE.md), and the first
implementation-ready slice is
[`PROLOGUE_TRIANGULUS_PRODUCTION_PACKET.md`](PROLOGUE_TRIANGULUS_PRODUCTION_PACKET.md).
Campaign chronology, the core cast, Joffrey and the Acolyte, and the
preserve-first mapping for all six relics are settled. Detailed underworld
names, internal factions, and minor-tear mechanics remain intentionally
deferred and do not block the opening slice.

The campaign-board audit is complete. Of the fourteen entries currently
authored as Main, nine remain Main (plus the owner-approved promotion of Something to Cry About); `The Butcher` and `Immovable Object` become
Progression quests; and `Payback`, `Lapidation`, and `No Laughing Matter` move
to Side with chapter-role metadata. The full authored
Side-quest audit is also complete: twenty-nine existing Side entries plus those
three reclassifications now have accepted preserve-or-revise dispositions.
All approved Main/Progression/Side reclassifications now ship in the canonical
catalog and journal. Campaign continuity closes the final approach behind
mandatory reports, the Holy Relics reward claim and Closing Circle, with a
persistent-in-effect derived Campaign Objective. The obsolete floor-two
Joffrey search route and legacy opening/relic save migration are removed;
schema 3 requires a fresh game. Remaining work is playthrough validation,
progression and economy pacing, narrative/world expansion and presentation
polish—not additional technical debt restructuring.

The level-two corpse is an ambient expedition memorial and Joffrey has a
distinct story-gated body on level four. The owner restored Liora's Mad
Waitress confrontation as a mandatory chapter at that cairn: proximity
wails, Widow's Wail, a nonfatal resolution, Tavin's false Brass Key request,
then locker discovery and Liora's recovery. Where's the Beef? retains its
sole Liora ownership and repurposes collected provisions for the church.
No earlier save or alternate route is migrated.

The ordered narrative work is:

1. **Complete:** accept and runtime-verify the
   Prologue-through-Triangulus packet with scene order, dialogue, quest mapping,
   state, migration, presentation, validation, and playtest requirements.
2. **Complete:** implement that opening vertical slice without incidental
   combat, economy, class, map-topology, or balance changes.
3. **Complete:** add a reusable town-style storyline scene surface with active
   speaker portraits, a persistent highlighted transcript, configurable
   slow-print dialogue, click-protected advancement, and popup response menus.
4. **Complete:** add a thematic new-game handoff that carries the title art
   through character creation, fades into illustrated and click-protected P0
   cards, establishes The Thirsty Dog exterior and interior before P1, hands
   cleanly into town control, and reserves the descent illustration for the
   first deliberate dungeon entry.
5. **Complete playtest polish:** add a dedicated barracks map-room venue, move
   the first post-descent route review through a courtyard reception into that
   room, resolve dialogue-bearing quest outcomes before settlement, give
   `Rookie Mistake` a town-arrival reception and full burial consequence, and
   expose encumbrance consistently across exploration, character, and combat
   views.
6. **Next:** playtest whether the first arc establishes an immediate human stake,
   recurring mystery, visible town consequence, and reason to continue.
7. Use that evidence before promoting the remaining principle arcs into
   production packets.
8. **Progression runtime complete:** add later-chapter story-state prerequisites
   with the first production slice that requires them; do not move additional
   content between runtime categories before its owning migration.
9. Apply each accepted Side-quest revision in its owning slice, including its
   mapped world, dialogue, save-migration, reward, and regression consequences;
   do not treat the audit as a copy-only rewrite.

Grounded dark fantasy is the primary tone. Puns, pop-culture references, and
eccentric quest material remain as supporting town and side-content texture;
they should recede during grief, Guardian revelations, Liminal scenes, and the
Vesperion ending.

## Completed Milestone — Foundational Gameplay Refactors

Status: `Complete — Foundational Baseline Established`

[`FOUNDATIONAL_REFACTOR_PLAN.md`](FOUNDATIONAL_REFACTOR_PLAN.md) records the
completed contract: immutable ability slugs and taxonomy, version-2 saves,
one-roll contact, virtual readiness, core concealment and targeting, the
action interface, and bounded multi-enemy support. Its committed reports are
the baseline for all subsequent evidence. Ordinary random encounters remain
singleton because no Pilot 3 pair qualified; dungeon rest remains deferred.

## Paused Program — Post-Foundation Stabilization And Playtest

Status: `Paused — Preserved During Narrative Foundation Work`

Preserve [`playtest/CURRENT.md`](playtest/CURRENT.md) and
[`CLASS_KIT_EVIDENCE_NOTES.md`](CLASS_KIT_EVIDENCE_NOTES.md) for resumption
after the opening story vertical slice. Reproducible correctness defects found
while developing the narrative path may still receive narrow fixes, but numeric,
content, or architecture changes remain subject to their owner gates. Do not
tune combat values merely to resolve an observation.

The ordered stabilization work is:

1. Run the post-refactor smoke, class-kit, progression/interface, and
   world/story evidence queues.
2. Fix reproducible correctness defects, starting with broad exception handling
   in save, progression, simulator, and combat-presentation paths.
3. Extend strict typing through stable non-Pygame contracts and converge
   remaining compatibility seams only when covered by focused regressions.
4. Decompose the largest combat and Pygame functions behind preserved behavior
   and tests.
5. Promote one evidence-supported tuning or presentation slice at a time.

Package-barrel cleanup, asset optimization/LFS evaluation, and public-release
infrastructure (platform builds, release attachments, provenance, and branch
protection) are separate infrastructure initiatives. Do not bundle them into
numeric combat tuning.

### September 2026 Repository Audit Hardening

Status: `Complete — Approved Follow-ups Landed; Residual Backlog Tracked`

The post-foundation repository audit covered gameplay correctness, persistence,
runtime contracts, frontend loops, stale code, assets, static-analysis scope,
and active documentation. The current bounded implementation completed the
following work without choosing new combat or compatibility behavior:

- Fixed the Devil's reachable Regen crash and neutral fallback for unrecognized
  damage types, with direct final-boss regressions.
- Made foundational event, result, action-queue, and base-effect annotations
  runtime-resolvable through a dependency-free combatant protocol; broader
  effect-module annotation cleanup remains incremental.
- Stopped atomic saves from stringifying unsupported runtime objects and kept
  failed writes from replacing the prior save.
- Isolated raw cached quest JSON from runtime reward compilation.
- Removed silent exception suppression from Soul Vessel, player gold bonuses,
  and shield-block class-kit/event rules, preserving their existing tested
  behavior.
- Replaced quadratic inventory flattening in loot and Bestiary presentation,
  and throttled the confirmed busy loop in the empty-chest popup.
- Made the Warlock familiar specialization regression deterministic by fixing
  its previously uncontrolled spell-contact roll.
- Reconciled the root status, mobile status, ability ownership, GUI launch, save
  history, and tracked-tools documentation with the current repository.

The approved follow-up delivered schema-version 2 registries and atomic invalid
save rejection, neutral (`0.0`) ultimate Physical resistance, typed combat
intents and explicit forced-action cancellation, context-local deterministic
randomness for combat-reachable core draws, and narrow exception handling in
save/progression/combat/simulator paths. Version-1 saves are intentionally
rejected with a restart message.

The Pygame frontend now has a typed screen stack, normalized pointer/text/key
input, a 60 FPS owner clock, and a single direct event-queue boundary. Legacy
blocking screens use the centralized compatibility event source while their
state-by-state conversion continues. Verified-unused tutorial, standalone
sex/stat screens, generic sprite tools, alternate presenters, composite-effect
facade, and the completed taxonomy migration script were removed.

CI now checks Ruff B004/B023/B039, strict types for the new stable contracts,
and a committed asset budget: a 243,029,529-byte baseline, 50 MiB aggregate
allowance, and 4 MiB per-file cap. The allowance includes the complete set of
70 appearance-matched, transparent player dialogue cutouts. The baseline also
includes the requested 2,310,839-byte War Turtle shell-stance sprite; its
addition preserves the existing allowance and remaining headroom.

Bounded implementation backlog:

- Triage noncritical broad exception handlers outside saves, progression,
  combat resolution, simulator policy, and migrated runtime observers.
- Dedicated story, spatial town, character/progression/shortcut, dungeon, and
  combat controllers now use `ScreenRuntime` with configured children. The
  application root composes creation, loading, story, settings and town/dungeon
  navigation; remaining synchronous location service and core tile callbacks
  need their own contract migration before retiring compatibility adapters.
- Extend runtime annotation resolution and strict mypy coverage beyond the
  current stable contracts, and stage selected Ruff correctness rules after
  triage.
- Decompose unrelated large combat, status, serializer, and Pygame functions
  only behind preserved behavior tests.
- Migrate remaining non-core/global random sites as they become
  simulation-reachable; the combat simulator and core draws are isolated now.
- The December 18 runtime PNG export addresses the three oversized art
  groups without changing filenames, formats, or budgets. Review the
  [asset export evidence](exec-plans/active/2026-12-18-runtime-art-export.md)
  and complete native-display acceptance before extending the work to WebP,
  audio or other artwork; the budget gate alone is not visual evidence.

## Completed Evidence — Multi-Enemy Pilot 3 Rebenchmark

Status: `Complete — Rollout Blocked By Post-Refactor Evidence`

The post-refactor floor-3/floor-4 matrices are complete. No candidate met every
aggregate gate, so ordinary generation remains singleton. The retained reports
and any future qualified-pair work are owned by
[`MULTI_ENEMY_FUTURE_GATE.md`](MULTI_ENEMY_FUTURE_GATE.md). Floor 5 and rosters
larger than two remain deferred.

## Active Priority — Broad Manual Playtest

Status: `Ready — Campaign Merged`

The comprehensive class-kit, progression, balance, interface, and endgame pass
uses the current queue and evidence format. Start with a melee, caster, and
companion build. Record two promotions, a failed boss attempt and recovery,
resource use across a full floor, and the return to town. For quests, include an
objective completed before acceptance and a second visit to the giver after turn-in.
Compare frame time and memory through a shop, ordinary fight, and dialogue in
windowed and fullscreen modes. Repeat the input checks with the touch overlay.
Record reproducible defects and document evidence before changing balance values.

The initial headless sample used 32 warm draws per mode at 1024×768. The
dungeon background used during combat took about 20 ms median, compared
with 4 ms for the shop and 3 ms for dialogue. Synthetic touch hit-testing
passed in both display modes. These measurements exclude actual display
presentation and remote streaming.

The first seeded level-30 balance sample used eight fights per matchup.
Against Aboleth, Crusader won eight fights while Wizard and Warlock lost
all eight. These are synthetic profiles below second-promotion unlock level 60.
Check the encounter with representative player builds and
inspect the long caster fights before adjusting stats or abilities.

## Ready After The Foundational Refactors

These are bounded follow-ups, not current priorities:

| Area | State | First safe slice | Owner |
| --- | --- | --- | --- |
| Final-room and ending continuity | `Ready` | Story-card and dialogue continuity only; no boss or route-rule changes. | [`STORY_AND_ENDGAME_DESIGN.md`](STORY_AND_ENDGAME_DESIGN.md) |
| Postgame town fallout | `Ready` | Extend the shipped V1 acknowledgement dialogue only with local, repeat-safe copy. | [`QUEST_STORY_INTEGRATION_DESIGN.md`](QUEST_STORY_INTEGRATION_DESIGN.md) |
| Red Dragon continuity | `Ready` | Copy-only distinction between defeat, restoration, and binding outcomes. | [`STORY_AND_ENDGAME_DESIGN.md`](STORY_AND_ENDGAME_DESIGN.md) |
| Presentation readability | `Evidence Gate` | One UI/log or asset fix supported by a concrete readability finding. | [`PRESENTATION_ASSET_DESIGN_GATES.md`](PRESENTATION_ASSET_DESIGN_GATES.md) |
| Class-kit tuning | `Evidence Gate` | One mechanic and one explicit tuning contract. | [`CLASS_KIT_DESIGN_GATES.md`](CLASS_KIT_DESIGN_GATES.md) |

## Deferred Design Gates

| Area | Required before promotion | Owner |
| --- | --- | --- |
| Durability, identification, item modification, equipment actives, and rarity | State model, current serializer, local-save reset policy, UI, economy, and balance contract. | [`EQUIPMENT_ITEMS_ECONOMY_DESIGN_GATES.md`](EQUIPMENT_ITEMS_ECONOMY_DESIGN_GATES.md) |
| Harvesting, salvage, destructible dungeon features, and deeper Cambion rooms | Content beat, tile state, reward, current persistence, and local-save reset policy. | [`DUNGEON_WORLD_ENCOUNTER_DESIGN_GATES.md`](DUNGEON_WORLD_ENCOUNTER_DESIGN_GATES.md) |
| Broader class-kit systems | One track-specific trigger, state, UI, save, action-economy, and tuning spec. | [`CLASS_KIT_DESIGN_GATES.md`](CLASS_KIT_DESIGN_GATES.md) |
| Guardian rooms, mini-bosses, deeper Reflection, and Vesperion tuning | Story trigger, failure/retry behavior, route compatibility, and balance target. | [`STORY_AND_ENDGAME_DESIGN.md`](STORY_AND_ENDGAME_DESIGN.md) |
| Dynamic/spatial audio and final asset replacement | Concrete asset list, runtime routing, fallback, and settings behavior. | [`SOUND_SYSTEM.md`](SOUND_SYSTEM.md) |
| Profiles, achievements, run summaries, and account-wide Bestiary data | Ownership, privacy, storage, migration, and reset contract. | This roadmap plus a future dedicated spec. |
| Mobile and multi-platform support | Phase 1 semantic input remains in progress; Phase 2 native-resolution/adaptive-layout migration and Phase 3 runtime adoption are underway. Promotion beyond the shared foundations still requires a successful Android feasibility spike and explicit release ownership. | [`MOBILE_PLATFORM_ROADMAP.md`](MOBILE_PLATFORM_ROADMAP.md) |
| Broad UI/core cleanup | A concrete duplicated rule or save/testability defect with a bounded extraction plan. | The affected domain owner document. |

The [December 14 AI study](COMBAT_BALANCE_DESIGN_GATES.md#december-14-2026-enemy-ai-findings)
prioritizes Priest and War Turtle tuning evidence; numeric changes remain gated.

## Watch Items

Do not promote these observations directly into numeric or architectural
changes:

- Footpad early damage and survivability.
- Poison duration, application, and immunity consistency.
- Multi-strike accuracy and single-action accounting.
- Ironwall Revenge reliability and Repercussion area tuning.
- Resolve generation and Burst cost.
- Race/class balance deltas.
- Bounty restock pacing.
- Class Ring preservation effects and high-action-economy class kits.

Record combat findings using
[`COMBAT_BALANCE_DESIGN_GATES.md`](COMBAT_BALANCE_DESIGN_GATES.md) and class-kit
findings using [`CLASS_KIT_EVIDENCE_NOTES.md`](CLASS_KIT_EVIDENCE_NOTES.md).

## Working Rules

1. The roadmap owns priority; domain documents own behavior.
2. `CHANGELOG.md` owns shipped history. Do not leave completed phase narratives
   in the active roadmap.
3. Do not implement a `Spec Gate` by inference from a loose idea.
4. Preserve stable ability, node, event, item, quest, and current-save identifiers
   unless the approved slice explicitly requires a local-save reset.
5. Run focused tests for every changed system before broad validation.
6. Update the owner document and roadmap in the same change when a gate is
   promoted, completed, or deferred.

## Deferred Design Gate — Shop Stock And Opening Pacing

No store gate or stock change is approved yet. The current gate and stock-filter
audit is recorded in
[`EQUIPMENT_ITEMS_ECONOMY_DESIGN_GATES.md`](EQUIPMENT_ITEMS_ECONOMY_DESIGN_GATES.md);
the next slice must approve starter access, route guidance, and class-equipment
needs before changing shop availability.

## Playtest Findings

- Level up should show a brilliant light surrounding the player
- Full restoration (like when looting a relic) should appear as a wash over of green/blue energy
- Barghest may need more endurance after its earlier nerf; gather fight-length
  evidence before choosing an HP/defense change or target duration.
- Combine Action Layout with Abilities
- Add an equipment-screen character silhouette with distinct silhouettes for
  each race and sex, aligned to the equipment slots.
- Verify enemy prerequisite filtering during playtesting, including Wayward
  Priest retaining Cleanse until it has an actual removable ailment. Record
  further reproducible wasted-action cases against the shared selection checks.

## Future Perception And Tile Identification

Unify the exploration perception cues with Wisdom and class-specific
recognition (especially Inquisitor and Seeker). Define concealed, sensed,
identified and resolved tile states, and distinctive visual and textual
indicators for Red Alerts, stronger corridors, anti-magic fields and other
anomalies. Keep trap disarming distinct from detection. See the
[future perception design gate](DUNGEON_WORLD_ENCOUNTER_DESIGN_GATES.md#future-improvement-perception-and-tile-identification).
This is future work; no current detection thresholds or assets change.

## World Expansion At Progression Choke Points

Plan small authored zones and quest arcs at measured leveling gaps, following
the Underground Spring model. Prioritize transitions where players currently
need bounty/random-battle grinding, including early floor-3 readiness. Compare
arrival levels and XP gaps across classes, then budget optional exploration or
story-required branches with quests available before one-time objectives.
The detailed candidate audit and acceptance routes live in
`QUEST_STORY_INTEGRATION_DESIGN.md` under World Expansion At Leveling Choke
Points. The first approved zone, the Abandoned Watchpost, adds an optional
floor-two route and repeat-safe quest settlement; further zones and global XP
tuning remain separate content work.
The [progression verification baseline](CAMPAIGN_PROGRESSION_VERIFICATION.md)
now measures 24 class paths across two seeds and six no-bounty reward projections.
It identifies early-floor-three arrival gaps and the late concentration of
second-promotion XP. The [watchpost comparison](CAMPAIGN_PROGRESSION_VERIFICATION.md#floor-two-watchpost-expansion)
measures the first expansion against those original controls. Next review
actual early floor-three combat and the Hexagonum/Joffrey leg: the [Spring
comparison](CAMPAIGN_PROGRESSION_VERIFICATION.md#floor-three-to-floor-four-transition)
shows the three existing quests add 9,450 XP and nearly close first-promotion
arrival timing, but Cockatrice, Wendigo and Domingo combat readiness is still
unverified. The approved Rootbound Grotto adds independently accessible
nature-themed world-building and 2,500 XP. The [grotto comparison](CAMPAIGN_PROGRESSION_VERIFICATION.md#rootbound-grotto-expansion)
reaches first promotion on all 48 measured class-path/seed combinations
when both optional reward groups are completed. The
[authored combat readiness comparison](CAMPAIGN_PROGRESSION_VERIFICATION.md#authored-combat-readiness)
then fixes combat-state and immunity defects, but the prepared tactical
sample still wins none of the Cockatrice, Wendigo or Domingo fights.
Liora resolves in nine of ten samples. The purchase replay also shows
that these independent shopping lists cannot be funded cumulatively.
The [encounter counterplay comparison](CAMPAIGN_PROGRESSION_VERIFICATION.md#encounter-specific-balance-and-counterplay)
adds warned, guardable opening attacks and bounded control/sustain.
Matched tactical wins increase to 7/10 Cockatrice, 8/10 Wendigo, and 10/10
Domingo, while Liora remains 9/10. Named-objective-only probes still win
just 1/10 Wendigo and 5/10 Domingo; the aggressive purchase replay remains
in deficit. The [continuous resource verification](CAMPAIGN_PROGRESSION_VERIFICATION.md#continuous-campaign-resource-verification)
carries actual travel, combat, loot, consumables and town transactions
through 60 matched routes (30 distinct opening paths). None defeats
Minotaur or reaches floor two; ordinary contracts improve some arrival
levels to six, but the later instance comparison is unreached. The
overleveled itinerary fixture confirms both route branches can settle
through Luna without demonstrating normal readiness. The
[opening-floor balance comparison](CAMPAIGN_PROGRESSION_VERIFICATION.md#opening-floor-progression-and-combat-balance)
revises starter XP, preparation access, local enemy pressure and first-boss
counterplay, and corrects two verification limitations. In the same 60
routes, 44 defeat Minotaur, 20 defeat Barghest, and 16 reach floor two.
Three attempt Nightmare without victory; none reach floor three.
The [early attrition comparison](CAMPAIGN_PROGRESSION_VERIFICATION.md#early-campaign-attrition-and-floor-two-readiness)
retains two difficulty tiers per floor but empowers same-floor enemies rather
than drawing from the next floor. Matched Minotaur and Barghest wins remain
44 and 20; floor-two arrivals fall to 14, but Nightmare attempts rise to ten.
The experimental preparation policy does not improve overall survival and
remains opt-in for investigation. Nightmare defeats every linked and rested
challenger sampled at levels 13 and 19.
**Early progression implemented:** the four owner-approved patrol reports
and staged reward redistribution establish the level 10/20/25/30 benchmarks
on the named-only budget across 24 routes and two seeds, without requiring
optional zones or bounties. The final Holy Relics reward was reduced to
452,000 XP in that slice.
Eight of ten fresh linked ordinary runs reached Nightmare with a first
promotion; only one defeated it. See the [authored patrol
evidence](CAMPAIGN_PROGRESSION_VERIFICATION.md#authored-early-patrol-progression)
and [pre-Nightmare progression plan](exec-plans/active/2026-12-24-pre-nightmare-progression.md).
**Intended-tier encounter review:** Minotaur and Barghest now pass all 40
linked routes; Nightmare wins are 32 of 37 attempts (player perspective).
Barghest has 285 live HP and form-specific AI; Pseudodragon uses Gold Toss
once; Nightmare has telegraphed airborne/grounded phases. Preserve the
Liora/Tavin storyline. See [review evidence](CAMPAIGN_PROGRESSION_VERIFICATION.md#intended-tier-encounter-review).
**Floor-three intended-tier investigation:** owner readiness targets are
35 Cockatrice / 40 Wendigo / 45 Jester / 50 Iron Golem / 60 second promotion
and Domingo, Red Dragon, Merzhin / 70 Cerberus / about 80 Vesperion.
Optional exploration should gain importance at depth. The [review](CAMPAIGN_PROGRESSION_VERIFICATION.md#floor-three-intended-tier-and-xp-curve-investigation)
identifies substantial post-30 XP gaps, poor Jester and Iron Golem
intended-tier outcomes, and a key supply shortfall. The one-time
quartermaster key restores the reproduced route to Iron Golem; the
owner-damage/shield-expiry bug is corrected.
**Post-promotion pacing implemented:** the staged 35%/75%/100% marginal
curve keeps the opening requirements intact and revises existing one-time
quest XP, including 165,000 XP for The Holy Relics. The
[post-promotion evidence](CAMPAIGN_PROGRESSION_VERIFICATION.md#post-promotion-xp-curve-and-reward-pacing)
shows the optional authored budget at intended levels, but actual routes
still fail Iron Golem and the sparse named-only path is under target.
**Middle-floor expansion implemented:** Hollow Conservatory and Silent
Foundry provide an optional total of 30,500 quest XP plus four local
encounters. The [linked comparison](CAMPAIGN_PROGRESSION_VERIFICATION.md#middle-floor-optional-expansion)
raises Iron Golem arrivals to levels 48–52, with nine victories in 19
attempts versus zero in 17 before expansion. Three itineraries reach and
settle Domingo, but this is not verification of the ending.
**Jester and Iron Golem counterplay implemented:** the five mask changes
and construct armor vents are telegraphed active-enemy phases, with
bounded control and recovery. The [matched review](CAMPAIGN_PROGRESSION_VERIFICATION.md#jester-and-iron-golem-counterplay)
measures 21/48 optional Jester and 38/48 required Iron Golem rested
victories; all 19 reached Iron Golems are defeated in the repeat linked
profiles. Manual acceptance and class-specific outliers remain open.
**Funhouse attrition implemented:** the four token Mimics have finite tricks
and bounded tier/status effects; all eleven sampled entrants reach Jester
(versus four), but only six win. The [matched diagnostics](CAMPAIGN_PROGRESSION_VERIFICATION.md#funhouse-token-mimic-attrition-and-ordinary-encounter-diagnosis)
identify resource, action-policy and loadout-sensitive ordinary failures
without changing ordinary enemy stats or the established progression targets.
**Earned preparation implemented:** the [matched evidence](CAMPAIGN_PROGRESSION_VERIFICATION.md#earned-mid-campaign-equipment-and-tactical-preparation)
separates elemental equipment blockers from action-policy limits; 12/44
prepared routes settle Domingo versus 10/44 control, with weaker Jester
and Iron Golem results. Broad rested wins remain 85/288 for each policy.
Keep the preparation modes opt-in. Behemoth death-reaction and terminal
turn correctness are fixed in core.
**Mid-campaign encounter counterplay implemented:** the independent Fear
expiry correction plus finite Brain Gorger control/ward, Beholder's guarded
focused ray and Lich's bounded recovery/desperation improve rested review
victories from 85/288 to 261/288. The [matched evidence](CAMPAIGN_PROGRESSION_VERIFICATION.md#mid-campaign-encounter-specific-counterplay)
records 20/44 review and 21/44 prepared Domingo settlements, including one
post-settlement travel-budget stop per cohort. All four tokens and the
level curve remain unchanged. Remaining attrition is concentrated in
Nightmare, Behemoth, ordinary encounters and optional Jester; keep the
preparation modes opt-in and do not infer human readiness.

The [continuous endgame extension](CAMPAIGN_PROGRESSION_VERIFICATION.md#continuous-endgame-verification-pr-150-follow-up)
preserves the PR 150 Domingo counts (20/44 review, 21/44 prepared), reaches
four Golems in 15/44 and 17/44, Red Dragon wins in 8/13 and 8/15 attempts,
and one Cerberus win/Infinitas recovery. No route settles Holy Relics or
reaches Vesperion. There are no new travel-cap stops or invalid intents.
Six zero-Old-Key approaches could not reach the fourth Golem in the pre-drop
baseline. The approved one-Old-Key-per-Golem drop removes all six key stops
in the targeted eight matched reruns: five recover Polaris, one loses to
Basilisk with keys held. All 23 Golem victories return one key. The separate
Cambion-access pilot reaches the Chalice map in two runs; an undefined
AbilityUpgrade reward prevents valid Chalice settlement and needs a design
decision. Headless finale story fixtures are not earned victories.

The [late-boss counterplay follow-up](CAMPAIGN_PROGRESSION_VERIFICATION.md#red-dragon-and-cerberus-counterplay-post-pr-151)
raises matched rested wins to 16/20 and 12/20 at level 60/70, and earned
wins to 13/14 and 9/11, respectively. Eight routes enter the Liminal Gap;
five Echo victories do not settle their Guardian trial and three time out.
**Guardian settlement and Triangulus counterplay:** the
[post-PR 152 review](CAMPAIGN_PROGRESSION_VERIFICATION.md#guardian-trial-settlement-and-triangulus-counterplay-post-pr-152)
fixes production story-state detachment during inventory transactions, with
save/load and retry coverage. The Triangulus level-80 rested screen rises
from 1/20 to 20/20 victories; Infinitas remains 2/20. The continuous comparison
retains earned resources: all eight Liminal arrivals settle the first five
trials, one settles Infinitas and reaches Reflection (timeout), and no route
completes the ending.
**Infinitas through the ordinary ending:** the
[post-PR 153 review](CAMPAIGN_PROGRESSION_VERIFICATION.md#infinitas-reflection-and-ordinary-finale-counterplay-post-pr-153)
adds encounter-local response windows, finite Silence and true-final
counterplay while preserving the scripted first confrontation and six
Guardian counters. The first full 22-route comparison now completes all
eight Liminal arrivals through the ordinary ending, and a hardened replay
verifies their epilogue save/load. The final rested screen is 20/20
Infinitas, 20/20 Reflection and 16/20 true Vesperion (four unpromoted
Sorcerer timeouts). The final targeted earned replay also completes
all eight routes with unchanged entry resources, levels 80–81 and
successful epilogue serialization.
**Earned campaign continuity:** the
[earned-resource continuity and optional Cambion work](CAMPAIGN_PROGRESSION_VERIFICATION.md)
implements the approved permanent single-family Chalice blessing, verifies
the real optional Cambion route, and distinguishes paid continuity preparation
from staged rested fixtures. Cerberus readiness and the later Archvile/Basilisk
changes preserve their encounter identities and existing progression.
The [finale readiness follow-up](CAMPAIGN_PROGRESSION_VERIFICATION.md#finale-readiness-and-companion-persistence-pr-159-follow-up)
establishes companion resource persistence, recovery at a real town rest,
Beast Master use of an earned Silence cure, and a preparation-specific Wizard
reserve policy. The full 88-case report retains both successful and failed
route definitions.

**Templar, Sorcerer and diverse verification:** the
[PR 160 follow-up](CAMPAIGN_PROGRESSION_VERIFICATION.md#templar-sorcerer-and-diverse-classrace-progression-pr-160-follow-up)
bounds Warforged's emergency repair and Silence locally, retains the previous
preparation as the control and records the optional class-readiness candidate
separately. The expanded benchmark includes every terminal class path and every
race, with two matched Human race counterparts. It fixes harness handling of
persistent transformation without changing the production form mechanics.

**Campaign pacing validation:** the [matched comparison](CAMPAIGN_PROGRESSION_VERIFICATION.md#campaign-duration-and-pr-164-validation)
reproduces 8/32 control endings and records 18/32 with scoped tactics.
The [retreat and long-fight follow-up](CAMPAIGN_PROGRESSION_VERIFICATION.md#sorcerer-recovery-and-long-fight-follow-up)
isolates Polydipsia on the return from the Sorcerer Iron Golem leg, identifies
ordinary tactics that clear the 100-turn outliers in the matched screen,
and validates faster Templar Red Dragon and Cerberus counterplay using the
forecast. The [next readiness comparison](CAMPAIGN_PROGRESSION_VERIFICATION.md#sorcerer-wizard-and-earned-finale-protection)
clears the original Sorcerer Golem and Wizard Archvile blockers, then
verifies a paid Dharma Pendant and the original Templar finale. Follow
the remaining Sorcerer blockers with the supplies carried beyond Iron
Golem, recheck the 100-turn Archvile and Behemoth fights in linked play,
and time the late bosses before revising phase rules.
The [post-Golem and pacing follow-up](CAMPAIGN_PROGRESSION_VERIFICATION.md#post-golem-attrition-combat-duration-and-finale-access)
recovers two independent Sorcerer endings, removes the four reproduced
100-turn outliers without losing a completion in that cohort, and
verifies the Behemoth lethal turn in Pygame. The diverse Jeweler check
finds enough gold before shopping at every arrival. Prioritize resource
continuity on cursed returns, Wizard Cerberus after faster Dragon fights,
and the Archdruid finale timeout. [Manual acceptance](playtest/CURRENT.md#campaign-duration-and-class-counterplay)
and the separate empowered finale design gate remain open.

The [diverse balance audit](CAMPAIGN_PROGRESSION_VERIFICATION.md#diverse-campaign-balance-audit-after-pr-168)
covers 106 legal race/class pairings. The [Nightmare Fuel repair](CAMPAIGN_PROGRESSION_VERIFICATION.md#conjurer-nightmare-fuel-dispatch-repair)
clears the three Conjurer execution errors. The
[Hierophant attrition pass](CAMPAIGN_PROGRESSION_VERIFICATION.md#cleric-and-hierophant-attrition)
addressed the Funhouse and Basilisk with earned tactics. The
[four-class pass](CAMPAIGN_PROGRESSION_VERIFICATION.md#four-class-campaign-balance)
checks Knight Enchanter Cerberus, Archdruid Vesperion, Hierophant Red Dragon,
and Seeker Nightmare. The
[reliable class audit](CAMPAIGN_PROGRESSION_VERIFICATION.md#reliable-class-balance-audit)
compares the strongest completion paths across seeds and isolates boss
pressure from individual actions. Carry those results into the hands-on
pass before changing class coefficients.
