# Execution plan: terminal frontend restoration

Status: Active — PR 186 merged; fifth character/town-service slice review-ready.

## Goal and scope

- Restore a useful terminal-based core playtesting frontend, prioritizing
  reuse of archived menu behavior and modern core APIs without restoring
  obsolete compatibility methods.
- Current starting revision: master `b31c44f` (PR 182). Original recovery
  source: `a980649a73c965c4ad1db56f22d79773e7950a2d` (pre-retirement).
- PyGame remains the supported campaign product. No balance, save schema,
  story progression or distribution changes. See the
  [terminal contract](../../TERMINAL_PLAYTEST.md) and
  [architecture](../../ARCHITECTURE.md).

## Milestones

- [x] Recover old frontend history, compare APIs and choose a bounded slice.
- [x] Adapt reverse-highlight menu behavior, shared input commands and
  resize-safe terminal entry point.
- [x] Extract shared new-character factory and item-picker eligibility,
  retaining current PyGame behavior.
- [x] Port ordinary exploration, interactive core combat, equipment,
  progression and read-only save-copy import; enforce layer isolation.
- [x] Add focused controller, dependency and real PTY regressions.
- [x] Owner reported successful tmux launch and some capability checks after PR 186.
- [ ] Owner manual tmux detach/reconnect and mobile SSH client qualification.
- [x] Second slice: route ordinary doors, chest/mimic/loot, stairs/ladder
  landing and movement through shared domain services; surface core trap,
  fire, gathering and Seeker mapping behavior. Preserve all graphical
  storyline/instance gates and popup grant timing.
- [ ] Manual acceptance of shared interaction slice (see playtest queue).
- [x] Third slice: share special-tile coordination, paired expedition
  passages, record/Locate updates, environment prerequisites, and local
  guard settlement/retreat. Port supported relic/warp/boulder/vault/Joffrey
  interactions and copied-save basement traversal.
- [ ] Manual acceptance of special interactions and optional expeditions.
- [x] Fourth slice: share combat eligibility/option catalogs, port specialized
  combat selectors, owner support and gated promotions with permanent choices.
- [ ] Manual acceptance of specialized selectors and permanent choices.
- [x] Fifth slice: share public shop/locker transactions and rewards, inventory
  and equipment management, real town recovery, companion roster, unlocked
  Jump modifications and gated town class services.
- [ ] Manual acceptance of character workspace and town services.
- [ ] Remaining advanced class configuration/selection where supported by
  authoritative core rules.
- [ ] Port remaining special interactions (spring/Nimue, water communion,
  scripted realm entry/defeat/exit and Liora) with their existing gates.
- [ ] Later slices: remaining town story/service access, quest/dialogue and scripted boss flow; genuine
  campaign save/export only after the corresponding gates are covered.

## Decisions and blockers

The original archived fixed-size windows, game loop and compatibility layer
were not cherry-picked wholesale because they depend on retired callbacks,
single-enemy menu actions and stale persistence contracts. Reuse the
presentation conventions and active core APIs instead. A session uses
a disposable writable root; an explicitly selected practice floor is not
campaign travel. Unsupported interactions are blocked rather than skipped.
No change to the active PyGame default entry point.

## Verification

Local pinned-checkout verification:
- 10 terminal tests passed, including real Linux PTY resize/save isolation,
  real combat settlement, spell/consumable use and equipment selection.
- 126 existing PyGame game, combat manager and dependency tests passed;
  the dependency gate separately verifies the new terminal boundary.
- Real PyGame runtime replay: application, application-load, combat and
  keyed-door passed.
- Repository-wide Black, isort, Ruff, context, dependencies, asset budget,
  ability taxonomy, deterministic contact fit, strict typing baseline and
  compile checks passed.
- Full coverage suite in progress at publication preparation; CI runs the
  complete suite and all runtime scenarios before acceptance.
- The PTY smoke is not actual tmux/hardware evidence; that qualification
  remains in the manual playtest queue.

## Second-slice verification

Starting revision: master `1c9f1e8` (merged PR 183). No authored maps,
balance, quest access policy or save shape changed. Actual stairs use
the graphical landing policy; a terminal-only allowlist refuses unported
landings before committing the step rather than choosing a different path.
339 focused terminal, PyGame, core, quest-access, floor-three integration
and dependency tests passed; real runtime replays (keyed-door, dungeon,
application and jester-masks) passed. The second Linux PTY scenario (authored
keyed-door cancel/unlock/entry with original save checksum) passed alongside
the resize/combat scenario. Repository-wide Black, isort, Ruff, context,
dependency architecture, asset budget, ability taxonomy, deterministic
contact fit, strict typing and compilation gates passed. Both frontend
flows retain their own presentation and call the shared service.
Full-suite coverage and actual manual tmux/phone acceptance remain required.

## Third-slice verification

Starting revision: master `37bdcf0` (merged PR 184). Reuse the authored
passage and record tile APIs, quest services, BattleEngine and guard retreat
contract. No maps, balance, quest policy, save schema or distribution changes.
Live campaign bosses and the Funhouse, Cambion and Liminal/final-realm
scripted transitions remain blocked. The new PTY passage case verifies a
Watchpost round trip and the unchanged original save checksum. Eight real
PyGame runtime replays passed: patrol-report, watchpost, grotto, conservatory,
foundry, polaris-survey, keyed-door and spring.
212 focused terminal, PyGame, map-tile, expedition and dependency regressions
passed, including 19 new controller cases and all three PTY scenarios.
Repository-wide Black (796 files), isort, source Ruff, context, dependency
architecture, asset budget, ability taxonomy, deterministic contact fit,
strict typing (31 source files), compilation and diff whitespace checks
passed. Actual tmux/mobile acceptance and the full CI coverage suite remain
required.

CI follow-up: the first PR 185 full-suite run reported 5,088 passes and
one failure in the split map-tile export contract. The new shared
`BoulderOptions` result was missing from the public facade and explicit
added-class inventory. Export it, annotate the result, and retain the
original 85-class baseline and identity checks for every split class.
The boulder regression verifies the public result before and after the
reward claims. All 176 focused export, map-tile, terminal, PyGame dungeon
and dependency tests passed; the repository-wide formatting, Ruff, context,
dependency architecture, asset budget, taxonomy, contact fit, typing,
compilation and whitespace checks passed again. Full-suite CI requalification
is pending.

## Fourth-slice verification

Starting revision: master `1a5f471` (merged PR 185). Extend the shared action
presentation and existing promotion transaction without changing balance, level
or point gates, class mechanics, maps, save format or distribution. The terminal
stages secondary weapon and contract choices until an action is submitted,
uses the engine owner-support path, and confirms permanent choices through core
APIs. Graphical ordinary and direct shortcut selections now use the same
secondary chooser flow. The promotion PTY case checks the copied save before
and after the actual Paladin/vow screens. The combat consumable fixture now
starts injured to eliminate the initiative-dependent full-health potion check.

569 focused terminal, graphical, combat, progression, class-kit, paired
encounter/integration, compatibility facade and dependency tests passed.
Five real graphical runtime replays passed: combat, paired-combat,
nightmare-flight, jester-masks and application-load. Repository-wide Black
(798 files), isort, Ruff, context, dependency architecture, asset budget,
ability taxonomy, deterministic contact fit, strict typing (31 source files),
compilation and diff whitespace checks passed. Full coverage CI and manual
SSH/tmux/mobile qualification remain acceptance requirements. Totem aspect
selection lacks an active shared unlocked-aspect API, so no new eligibility
or multi-cast rules are introduced; out-of-combat class configuration remains
deferred.

## Fifth-slice verification

Starting revision: master `e849234` (merged PR 186). Owner confirmed launching
the terminal game inside tmux and experiencing no issues with the capabilities
they tried; detach/reconnect and mobile-client acceptance were not reported.
Public shop catalogs, quantity/cost quotes, transactions, locker transfer and
milestone deposits, inventory use/discard/unequip, class crafting/rituals and
town recovery use shared core operations. The initial care package remains in
the real locker. The terminal town entrance is a practice descent without
invented story flags. Quest/NPC dialogue, bounty acceptance/turn-in, guild
initiation, warehouse/warp research, scripted trials and campaign saving
remain deferred.

Bulk transfers retain the individual item instances and purchases create
distinct items. Equipment replacement rejects insufficient return capacity
and unowned gear, removes the selected actual carried item, and recomputes
encumbrance. Unequipping a shield does not displace a compatible two-handed
weapon; equip and preview now recognize the authored Levitation Pendant name.
Tests that previously mocked ownership now use real inventory; the abandoned
combat and consumable/cast fixtures start with sufficient HP to survive an
enemy-first opportunity.

Qualification (isolated writable data root and dummy SDL):

```bash
export FORSAKEN_TENET_DATA_DIR=$(mktemp -d) SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy
core=$(find tests/core -maxdepth 1 -type f | grep -E '/test_(items|character|player|equipment|crossbows|archdruid|dragoon|lancer|tamed_companion|persistent|warlock|demonologist|paladin|town|remaining_module_exports|next_module_exports|save|inventory)' | sort)
./.venv/bin/python -m pytest tests/ui_terminal tests/ui_pygame $core \
  tests/core/test_class_ability_mechanics.py tests/tools/test_combat_readiness.py \
  tests/tools/test_dependencies.py -q
```

1,743 focused regressions passed, including all PyGame and terminal tests,
selected core and tool tests. All 68 terminal tests passed again after the
final purchased-instance and companion inspection regressions. Five real
graphical runtime replays passed:
`town`, `character`, `application-load`, `keyed-door` and `combat`. Run with
`python -m tools.runtime_session --scenario <name> --output-dir <isolated-path>`.
Repository-wide Black (802 files), isort, Ruff, agent context, dependency
architecture, asset budget, taxonomy, contact model, strict mypy baseline
(31 files), compilation and whitespace checks passed. Full-suite coverage CI
and manual qualification of the new services remain required.

## Handoff

Human review of the first slice after CI and Linux workstation qualification.
Expand only through modern shared APIs and update the terminal contract and
manual queue as each additional interaction family is accepted.
