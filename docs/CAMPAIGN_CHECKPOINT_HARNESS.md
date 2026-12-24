# Campaign Checkpoint Harness

Introduced in package 2.2.4; the current campaign uses save schema 3.

The fourth ROI implementation target connects representative campaign sequences
through production quest, progression, combat, and persistence code. The runner is
[`tools/campaign_checkpoints.py`](../tools/campaign_checkpoints.py); its automated
regressions are in
[`tests/integration/test_campaign_checkpoints.py`](../tests/integration/test_campaign_checkpoints.py).

## Run And Reproduce

From the repository root, using the project environment:

```bash
./.venv/bin/python -m tools.campaign_checkpoints --seed 1337
./.venv/bin/python -m tools.campaign_checkpoints --scenario boss-recovery --seed 1337 --output-dir /tmp/tenet-boss-checkpoints
./.venv/bin/python -m pytest tests/integration/test_campaign_checkpoints.py -q
```

Omit `--scenario` to run every scenario, or repeat it to select several. Each starts
independently with the same seed, so selection order does not change its results.
The runner prints its artifact location, defaults to a retained directory under
`/tmp`, and refuses to overwrite existing scenario directories. Use a new output
location for each run. These are development tools that require the checkout,
including its test helpers; they are not a packaged game command.

Every successful checkpoint writes a normal version-3 save, reloads the complete
authored world, and compares campaign state. Reports include named checkpoints,
state snapshots, UI transcripts, seed, status, and the active checkpoint on failure.
Boss attempts also export production battle logs. A failed invariant exits with
status 1; unexpected exceptions retain their traceback and write a failed report.
Earlier checkpoints and saves remain available. Re-run the named scenario with the
same seed to reproduce the sequence; retained saves can also be inspected with the
existing save tools. No normal user save directory is used.

## Scenario Coverage

| Scenario | Connected sequence | Checkpoints |
| --- | --- | --- |
| `collection` | Six Rat Tails before acceptance → save/load → Barkeep accepts Rat Trap → save/load → automatic completion and turn-in → save/load → three further visits | 4 |
| `first-report` | Sergeant accepts Uncertain Reports → collect Triangulus through the shared acquisition rule → report with the authored scene → repeat visits without premature follow-up → 20 recorded exploration steps → explicitly accept The Holy Relics | 6 |
| `campaign-continuity` | Opening ledger, first relic report, tavern/barracks continuity, Joffrey, Liora’s rescue, key rejection and recovery, all six relics, reward settlement, Closing Circle → final gate | 11 |
| `promotions` | Earn XP to global level 30 → purchase Warrior prerequisites and Weapon Master promotion → save/load → earn XP to 60 → purchase a legal style route and Grandmaster of Arms promotion → save/load | 2 |
| `boss-recovery` | Lose to the authored Minotaur → return to town → save/load → retry and win → save/load → accept the already-completed Butcher contract → save/load → claim two keys and 200 XP → save/load → repeat visits | 5 |
| `mage-promotions` | Half Orc Mage → Spellblade at 30 → save/load → Knight Enchanter at 60 → save/load | 2 |
| `footpad-promotions` | Elf Footpad → Thief at 30 → save/load → Rogue at 60 → save/load | 2 |
| `healer-promotions` | Gnome Healer → Priest at 30 → save/load → Archbishop at 60 → save/load | 2 |
| `pathfinder-promotions` | Half Orc Pathfinder → Ranger at 30 → save/load → Beast Master at 60 → save/load | 2 |

Assertions cover exact quest rewards, consumption of quest items, repeat-safe
turn-ins, delayed follow-up eligibility, global level and tier retention, earlier
purchases, boss reset after a loss, boss settlement after victory, and kill credit.
Save comparisons include quest stages and follow-up thresholds, inventories,
gold, XP and progression budgets, learned ability slugs, attributes, resources,
location, story state, gameplay counters, and the Minotaur's defeated flag.

### Campaign continuity

The `campaign-continuity` case adds eleven checkpoints from opening to the final
threshold: first relic report and follow-up, second relic report before
Joffrey's departure, recovery and Liora's reply, her rescue, key rejection, locker and recovery, late reports, all six relics
before reward claim, settlement before the Closing Circle, and reopened
threshold after the tavern visit. Uses real inn/barracks scene owners and
quest reward settlement with deterministic presentation choices, real
save/reload at each checkpoint, and fixtures for travel/combat and the
courtyard return. It does not claim an end-to-end difficulty playthrough.

## Boundaries And Extension

The runner uses the real GUI `QuestManager` with presentation adapters, the real
progression service and `BattleEngine`, authored quest data and maps, and the
normal `SaveManager` disk boundary. Only windows, menus, reward choices, and
level-up presentation are replaced. Gameplay exceptions are not suppressed.
Application event bus, save paths/load diagnostics, and RNG state are restored on
success and failure. Run the harness serially: its scoped presentation and path
adapters modify process globals.

Fixtures skip travel and most campaign encounters. The starting character uses
explicit Human Warrior stats for the original cases, or authored race-plus-class
starting attributes for the four new promotion routes. All use 100 HP, 50 MP,
and 1,000 gold. Promotions award XP
through the real growth service and spend earned points; they do not grant free
prerequisites or bypass promotion rules. Alternative prerequisites select an owned
option first, otherwise the first authored option, giving one repeatable route.
The boss loss begins at one HP. The retry deliberately supplies 5,000 HP, Strength
100, and Attack 1,000 so the scenario tests settlement rather than difficulty.
The exploration delay uses the real step counter without walking a route.

The [campaign progression verification](CAMPAIGN_PROGRESSION_VERIFICATION.md)
complements these fixtures with authored reward supply and all class paths.

This is not evidence that the campaign is balanced or manually playtested. The
melee/caster/companion routes, floor-long resource pacing, alternative class promotion branches (including affinity and familiar gates),
quest branches, endgame continuity, and graphical/input checks remain in
[`playtest/CURRENT.md`](playtest/CURRENT.md). No numeric gameplay rules or save
schema changed for this harness.

Validation on December 15, 2026: all 17 checkpoints passed independently with
seeds 1337 and 42. All 12 harness regressions passed, including deterministic
replays and injected failures. The related integration, quest-manager, and flat
progression run passed 231 tests:

```bash
./.venv/bin/python -m pytest tests/integration tests/ui_pygame/test_quest_manager.py tests/core/test_flat_progression.py -q
```

The [standalone gameplay verification matrix](GAMEPLAY_VERIFICATION.md) runs all
checkpoints independently of the Codex sandbox; the extended profile uses two seeds.

To add a scenario, register its CLI name in `SCENARIOS`, implement the matching
method on `CampaignHarness` (or add an explicit `PROMOTION_ROUTES` entry),
update the standalone matrix catalog, and set `self.step` before each action. Use production
entry points, explicit invariants, and `reload()` at meaningful boundaries. Keep
fixtures documented and presentation adapters narrow. The parametrized integration
test automatically exercises each registered scenario twice and compares reports;
separate failure-injection tests prove that lost save state, incorrect rewards,
and unexpected rule exceptions identify the failing checkpoint.
