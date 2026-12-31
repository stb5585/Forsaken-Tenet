# Campaign Progression Verification

Status: initial reproducible progression and readiness evidence; not a completed
start-to-finish playtest or authorization to change balance.

The [campaign checkpoint harness](CAMPAIGN_CHECKPOINT_HARNESS.md) verifies
quest/story transitions, real promotion purchases, and disk saves, but supplies
XP directly at promotion thresholds and fixtures most travel and victories.
This complementary tool measures the authored reward supply before those
thresholds, the availability of class development, and isolated combat
readiness. The existing checkpoint and balance tools retain their respective
roles.

## Reproduce

From the checkout in the pinned project environment:

```bash
./.venv/bin/python -m tools.campaign_progression --output tmp/progression/baseline.json
./.venv/bin/python -m tools.campaign_progression --seed 1337 --profile exploration --combat --route "Beast Master" --output tmp/progression/beast-master.json
./.venv/bin/python -m tools.campaign_progression --profile watchpost --watchpost-combat --output tmp/progression/watchpost.json
./.venv/bin/python -m pytest tests/integration/test_campaign_progression.py tests/integration/test_watchpost.py -q
```

By default the runner uses seeds 1337 and 42, all six profiles (named, exploration, watchpost, spring, grotto, spring-grotto), and every
three-tier path in the production class graph (currently 24). Repeat
`--seed`, `--profile`, or `--route` to select a subset. `--combat` adds
independent engine probes and is intentionally opt-in; all routes can take
several minutes. For a full combat run, select one seed and profile first.
The JSON report is written after each completed route, will not overwrite an
existing output, and marks an unexpected failure with its error while
retaining earlier routes. A report left in `running` status is incomplete.

## Method and boundaries

- **Named:** modeled wins over Minotaur, Barghest, Nightmare, Wendigo, Liora's
  Mad Waitress, Domingo, Iron Golem, all four Polaris Golems, Red Dragon and
  Cerberus; named Main/Progression settlements after the relevant objectives.
  No random battles, bounties or collection-quest rewards. This is an
  assumed-success income control, not a feasible level-one boss route or a
  proof of the shortest path.
- **Exploration:** same named path, plus Pseudodragon/Payback and
  Cockatrice/Lapidation; one seeded, neutral one-in-five draw per distinct
  ordinary encounter tile in the actual floor maps, using its real encounter
  band and enemy catalog. Distribute the sampled encounters across that floor's
  named bosses in equal-sized groups. No revisits, bounties, quest-biased
  encounters, class/overlevel encounter modifiers, traps, treasure or collection
  rewards. That is a common comparison budget, not a real walked route,
  empirical encounter-rate measurement, or guarantee of access to every tile.
- **Watchpost:** exploration plus the two fixed watchpost encounters and the
  Sergeant’s one-time 11,200-XP / 2,500-gold settlement before the second-floor
  boss milestones; no ambient encounters within the watchpost.
  `--watchpost-combat` probes only the new authored rooms (real boss tiles)
  using the same independent, restored-health, budget-constrained policy.
- **Spring:** watchpost plus the three existing floor-three location/collection quests, modeled as a successful town turn-in after the first portion of the floor-three exploration sweep and before Cockatrice. No extra battles, Fuath, or Cambion rewards. The real Spring needs a key; the projection assumes that access and does not grant the key.
- **Grotto:** watchpost plus the optional Rootbound Grotto's one-time
  2,500-XP settlement (two Great Health Potions reported, not granted to
  comparison combat probes); no extra battles or key requirement.
- **Spring-grotto:** watchpost plus both optional floor-three reward groups.
  Both groups are credited before Cockatrice after the initial exploration
  sweep. Reward order is Spring/draft, then grotto.
- All profiles use the shipped character builder with Human as a common race that can
  enter all first-promotion paths. Combat XP uses the production player
  multiplier, quest XP uses the authored amount (as the actual quest manager
  does); enemy gold is base authored gold before spending and incidental
  modifiers. Actual XP is credited through the growth service, and ability
  purchases and promotion requirements through their real APIs. The runner
  chooses one authored-order prerequisite path, including prerequisites of
  already-known inherited nodes; it does not grant missing points or affinity.
  Paladin chooses Protection and Warlock chooses Homunculus; these are
  reproducible examples rather than every choice.
- The narrative order is explicit: recover Joffrey, settle A Bad Dream, rescue
  Liora and resolve Tavin's key deception before Domingo; acquire Polaris after
  four Golems and before Red Dragon. The Iron Golem is modeled at the floor-four
  descent after Domingo. Collect relics through the usual acquisition service.
  The guaranteed locker reward is obtained through the actual locker helper
  with the assumed rescue/turn-in flags, and the six-relic reward is recorded
  **separately**, after Infinitas and before the final threshold. The checkpoint
  harness, not this fixture, verifies quest eligibility, scenes and repeat-safe
  settlement. Other item reward choices are reported, not granted or equipped.
- The report captures arrival and pre/post-fight XP, level, next promotion and
  XP gap, unspent points, purchase blockers, available abilities, equipment,
  inventory, HP/MP, gross gold, authored quest reward options, and row-level
  public shop potion prices and affordable equipment counts. The shop probes
  exercise the live shop row builder and public shop opening rules; counts mean
  individually affordable, not simultaneously affordable. No secret/Guild
  stock, chest loot, random drops, class-ring awakening or specialized reward
  selection is included.
- Combat probes use independent copies, restored HP/MP, real earned/banked
  progression points, and a simple purchasing policy: withdraw stored starting
  potions, buy at most two visible health and two mana potions, then choose
  class-legal equipment by higher listed item value within the remaining
  gross-gold budget. Reserve outstanding promotion points; spend other
  points on nonexclusive combat nodes. No two-handed main weapon is removed to
  buy an offhand. This is deliberately a diagnostic policy, not an optimized
  player build or a cumulative spending plan. The real combat simulator's
  default action policy executes at most 200 actor turns, with a local
  guard against selecting an already-active conjured helper. Every probe starts
  independently at the same projected checkpoint, so a failure never feeds
  a false win into actual combat evidence or stops the hypothetical XP budget.
  Boss trials may time out or fail; they are observations, not test failures.
- Endgame probes isolate the combat-heavy Guardian echoes using their first
  authored answers, Reflection mirrored from the probe character, and Vesperion
  with six assumed-completed Guardian counters and true-final unlock. They do
  not replay the false final, Liminal navigation, trial consequences, loss
  recovery, return or epilogue. They cannot establish full campaign completion.

## Initial findings (December 23, 2026)

Baseline: merged PR #131, master `342456d6ef6e633472e05c5a35e92a0ade709e61`,
tree `27102ebba10f53b0ce41144139c16e17bd792b7d`. The verification makes no balance, story or save-schema changes. It includes
a narrow classless-combatant Magic Missile crash fix exposed by a probe. Two seeds, 24 paths and two
profiles produced 96 reward projections and 48 independent threshold probes.

### Arrival levels and XP

Ranges include both seeds and all Human paths; variation reflects the seeded
enemy/growth draws and production multipliers. Quest buckets are not level
gates, so the levels below are observations, not prescribed floor targets.

| Checkpoint | Named: level / XP | Exploration: level / XP |
| --- | --- | --- |
| Floor 1 arrival | 1 / 0 | 1 / 0 |
| Floor 2 arrival | 9 / 2,025 | 11–12 / 3,783–3,899 |
| Floor 3 arrival | 15 / 8,425 | 18–19 / 15,738–18,920 |
| Floor 4 arrival | 20 / 21,025 | 26–27 / 50,946–54,673 |
| Before Liora | 21 / 24,525 | 28–29 / 62,448–67,691 |
| Before Domingo | 23 / 32,275 | 31 / 79,802–83,957 |
| Floor 5 arrival | 38 / 159,475 | 42–43 / 213,562–220,922 |
| Before Red Dragon | 41 / 194,675 | 45–46 / 265,748–280,639 |
| Floor 6 arrival | 47 / 307,675 | 51 / 378,748–393,639 |
| Before Cerberus | 47 / 307,675 | 51–52 / 390,528–401,144 |
| Six relics before settlement | 59 / 589,675 | 61–62 / 672,528–683,144 |
| Final threshold after settlement | 72 / 1,089,675 | 74 / 1,172,528–1,183,144 |

- **Early floor 3:** the roadmap's level-22 Warrior playtest reference is
  26,890 cumulative XP. The exploration supply leaves a gap of 7,970–11,152
  XP at arrival; the named control leaves 18,465. The existing Spring quests
  (The Spring's Reflection, 850 XP; Naivete, 7,500 XP) could contribute 8,350 XP
  after arriving, if completed; they cannot address arrival readiness on
  their own. Measure ordinary early-floor-three fights and pre-entry side
  content before specifying an additional instance.
- **First promotion:** level 30 costs 71,587 XP. The named control has not
  reached it at the cairn or Domingo; exploration reaches it after Liora,
  before Domingo. The modeled first-promotion gap at floor-three arrival is
  52,667–55,849 XP even in exploration. Do not assume first-promotion abilities
  are usable against early floor-three enemies or Liora. The narrative
  confrontation and damaging wail must remain intact.
- **Second promotion:** level 60 costs 614,458 XP. Even exploration is
  213,314–223,930 XP short before Cerberus. Named is 306,783 XP short.
  After Cerberus and before the final report, named is still 24,783 XP short;
  exploration is above the threshold. The 500,000-XP Holy Relics turn-in
  then jumps 59 to 72 or 61–62 to 74. The result is very little main-dungeon
  opportunity to experience the terminal class kits even on the sweep route.
  Measure alternative quest/instance timing or reward distribution before
  deciding whether to change it.
- **Economy:** before spending, the named control arrives at floor 3 with
  12,050–12,100 gold, and exploration with 15,699–17,003. At floor 6 the
  respective projection is 155,550–155,600 and 188,083–193,163. These are
  gross supplies, not estimates of wealth after survival, repairs, town
  travel, equipment purchases, or potion use. The early level-gated public
  shops and rarity filtering can constrain choice even when gold is present.

### Class progression gates

All 24 first promotions succeed in the independent level-30 probe for both
seeds. At level 60, 23 terminal paths succeed without extra persistent-kit
progress; Wizard retains its intended school-affinity requirement rather
than being granted a false promotion. In the separately labeled focused
affinity fixture, the actual Fire affinity service reaches 30 from 15
successful Firebolt cast events and the Wizard purchase succeeds at the
same XP. This proves the gate is achievable through its mechanic, not that
15 eligible casts necessarily happen at the right campaign point or within
available MP. The assumed-success reward projections leave Wizard at
Sorcerer in both profiles because they intentionally do not credit casts
from comparison-only battles.

The threshold tests include all four first branches from each of the five
base classes, including both Weapon Master, Warlock, Cleric and Druid
terminal branches. They are not a coverage claim for every race, talent,
vow, familiar, specialization, persistent class resource or ultimate quest.
Bespoke mechanic cadence (affinity, companions, bonds, grove, runes,
conduits, oath, Crescendo, and class-ring awakening) remains a separate
playthrough requirement.

### Combat readiness signals

Seed 1337, exploration profile: 24 paths × 15 named/optional dungeon battles
and four Liminal/true-final combat probes = **456 independent probes**. The
result was 69 wins, 62 turn-limit outcomes, and no rejected intents in the
corrected diagnostic matrix. Per-path and per-checkpoint evidence is retained
in the [projection CSV](../reports/campaign_progression/2026-12-23-projections.csv)
and [combat CSV](../reports/campaign_progression/2026-12-23-combat-probes.csv).
Combat outcomes are W (win), L (loss), T (turn limit), or D (other draw).

| Encounter | Wins / 24 | Turn-limit outcomes |
| --- | ---: | ---: |
| Minotaur | 1 | 0 |
| Barghest | 0 | 0 |
| Pseudodragon | 0 | 0 |
| Nightmare | 0 | 0 |
| Cockatrice | 0 | 0 |
| Wendigo | 0 | 0 |
| Mad Waitress | 3 | 0 |
| Domingo | 0 | 0 |
| Iron Golem | 0 | 4 |
| Golem 1 / 2 / 3 / 4 | 13 / 15 / 16 / 15 | 2 / 2 / 3 / 3 |
| Red Dragon | 0 | 0 |
| Cerberus | 0 | 0 |
| Triangulus echo | 3 | 16 |
| Infinitas echo | 2 | 18 |
| Reflection | 1 | 14 |
| Vesperion with Guardian counters | 0 | 0 |

**Interpretation:** this is not a 15.1% human player win-rate estimate.
The default policy is not an optimized class-specific player, the projected
build banks prerequisite points, reward equipment and class progression are
incomplete, and fight samples are paired with hypothetical victories. A
loss is a serious candidate for investigation, not a numerical balance
verdict or proof that an encounter is impossible. The weak results even
with independent resupply make actual linked combat verification a higher
priority, rather than declaring the campaign playable because continuity
checks passed.

One genuine crash surfaced: a Conjurer-line probe triggered a Magic Missile
cast against a classless combatant. The Wizard/Crusader class checks now
handle that legitimate state without changing their bonuses, costs or
damage. Both classless caster and target have direct regressions. After
the fix, the old diagnostic policy repeatedly tried to recast an active
Conjure Animal; the real engine correctly rejected the intent 1,936 times
over ten probes. The progression-only selector now excludes the active
helper using the engine's existing availability rule, restoring the
spellbook before the real intent executes. The corrected Thaumaturgist
route completes with five wins, two turn-limit outcomes and zero rejected
intents. Other paths had no rejected intents under the original policy.
No existing balance-suite policy was changed.

### Regression evidence

- Repository suite: 4,568 passed, 85.27% source coverage on the initial
  progression-tool candidate, before the narrow missile fix, updated
  progression tests and policy guard.
- Final affected data-driven ability, campaign checkpoint and campaign
  progression groups: 891 passed. Includes 30 progression regressions
  and two classless-combatant regressions. An existing random Sandstorm
  blind test failed in the first affected-group run, then was made
  repeatable using the real RNG service and a fixed seed (no gameplay
  change); the affected-group rerun passed.
- Existing standalone extended verification: 29/29 cases passed.
- Full-repository Black, isort, Ruff, strict typing baseline, context
  links, dependency boundaries, and semantic documentation drift checked.
  Run the full repository suite again on the exact PR in CI.

## Acceptance still outstanding

1. Walk a fresh character from creation to the ending without bounties or
   forced wins, then repeat with optional exploration, recording actual
   steps, fights, losses, restocks, gear, quest settlements and point spends.
2. Measure early floor 1 survival, floor 3 arrival (including Invisible
   Stalkers), Liora and Domingo, Polaris and Red Dragon, and floor 6/
   Cerberus. Compare actual combat logs against this projection.
3. Carry spending, loot and resource state through multiple fights and town
   returns instead of giving each probe the same gross income. Include
   mundane and class-specific item choices and quest reward use.
4. Verify sustained class-specific progression (including Sorcerer affinity)
   with the actual selected abilities and limited resources. Confirm second
   promotion remains useful before the final encounter through appropriately
   paced play, not a threshold fixture.
5. Walk the false final, Guardian trials, Reflection, return, Vesperion and
   epilogue with the same character and saves. The full campaign is not yet
   empirically verified as finishable.

Use the observed XP gaps to prioritize small authored instance/quest arcs
rather than introduce unmeasured grinding, change Liora's narrative, or
immediately increase arbitrary XP rewards. Connect any future content to
the [world-expansion backlog](QUEST_STORY_INTEGRATION_DESIGN.md#world-expansion-at-leveling-choke-points--planned-content)
and [manual playtest queue](playtest/CURRENT.md).

## Floor-two watchpost expansion

Owner-approved first pacing slice on PR #132's merged master
(`19c5699314b3c9196f7b8f06183c79058442f392`). The optional Abandoned
Watchpost is reached before the floor-two bosses and pays 11,200 quest XP /
2,500 gold, plus ordinary rewards for two fixed encounters. The original
named and exploration controls reproduced all six floor-arrival level and XP
values across the 96 original path/seed/profile combinations exactly.

| Floor-three arrival | Level range | Cumulative XP range |
| --- | ---: | ---: |
| Named control | 15 | 8,425 |
| Exploration control (no watchpost) | 18–19 | 15,738–18,920 |
| Exploration + watchpost | 21–22 | 26,835–30,229 |

The watchpost profile models completion before both floor-two bosses, and
increases paired arrival XP by 11,058–11,438 (random reward and growth draws
can diverge). 46 of 48 arrivals reach level 22; the other two are within
55 XP of the 26,890 reference. This does not make level 22 a requirement or
a guarantee of combat readiness. The reward is left at the approved 11,200
rather than tuned to the last few XP in a particular seed.

The [48-row watchpost evidence](../reports/campaign_progression/2026-12-23-watchpost.csv)
includes baseline and expansion XP and independent probes against the actual
fixed boss rooms. At modeled floor-two arrival, using the earlier
budget-constrained preparation and default-action policy, the player defeated Zombie in 46/48 trials and Twisted Dwarf in 38/48 (84/96 combined; no
timeouts or invalid intents). Both were won in 38/48 paired independent
trials; the Ninja path lost both, and Demonologist, Shadowcaster, Crusader
and Stalwart Defender lost the Twisted Dwarf at both seeds. These are still
base-class builds following different promotion prerequisites, not level-60
characters. Losing a probe does not affect the assumed-success projection;
a player may return after additional ordinary exploration or the floor-two
bosses, or skip the area entirely. Neither encounter is required for
campaign access.

To test whether the reward addresses the actual early floor-three threat,
`--floor-three-combat` uses the same seed and independent purchasing policy
at each selected profile's floor-three arrival, against the ordinary Invisible
Stalker. Five representative base-class paths (Ninja, Templar, Wizard, Beast
Master and Grandmaster of Arms) across two seeds yielded 3/10 wins without
the watchpost and 6/10 with it. There were no invalid intents or turn-limit
outcomes. The [20-probe evidence](../reports/campaign_progression/2026-12-23-watchpost-stalker-probes.csv)
records each result. This small, diagnostic sample improves on the baseline
but **does not close combat readiness for every class**; the Ninja path
still lost both probes. A full campaign still needs human playtesting,
ability/equipment decision review and further pacing analysis.

```bash
./.venv/bin/python -m tools.campaign_progression --profile named --profile exploration --output tmp/progression/controls.json
./.venv/bin/python -m tools.campaign_progression --profile watchpost --watchpost-combat --output tmp/progression/watchpost.json
./.venv/bin/python -m tools.campaign_progression --floor-three-combat --profile exploration --profile watchpost --route Ninja --route Templar --route Wizard --route "Beast Master" --route "Grandmaster of Arms" --output tmp/progression/stalker.json
./.venv/bin/python -m tools.runtime_session --scenario watchpost --output-dir tmp/runtime-sessions/watchpost
```

The runtime replay exercises real input, entry, an automatic first-record
popup, dismissal, the return passage and the restored floor-two position.
Focused integration tests verify pre-offer credit, staged progression,
repeat-safe settlement, current-schema save/reload, topology, retreat and the
actual fixed room's win/escape/defeat outcomes. They are not a full combat
playthrough of the location. See [manual acceptance](playtest/CURRENT.md#floor-two-watchpost-acceptance).


## Floor-three to floor-four transition

Measured against PR #133 merged master `a929e99419619c306eed55340f644d9ab1a97eab`.
The watchpost and exploration controls reproduced all six arrival level and
XP pairs across all 96 original profile/path/seed rows. Extending the
Stalker comparison from five representative paths to all 24 paths and two
seeds produced 27/48 wins without the watchpost versus 31/48 with it; no
timeouts. One watchpost Master Monk-path probe had a rejected Leg Sweep
intent ("Choose one enemy target"; missing target ID). It did not
reproduce in a subsequent diagnostic run with the same nominal seed. The
observed rejection remains in the evidence; its precise cause is not
established, and the earlier diagnostic policy is unchanged.

Existing optional contracts add useful progression without new XP tuning:

| Contract | XP | Other reward |
| --- | ---: | --- |
| The Spring's Reflection | 850 | 2 Great Mana Potions |
| Naivete | 7,500 | 3 Elixirs |
| A Breath Between Stones | 1,100 | 3,500 gold |
| **Total** | **9,450** | **3,500 gold plus consumables** |

The Spring and strange draft are accessible before either floor-three boss.
The Spring's west approach requires opening the existing door at (3,7,3)
with an Old Key or normal lock-opening tool. The Butcher supplies two Old
Keys, but spending them elsewhere can require finding another. The draft
does not require a key. Seraphine and Mara's existing town service opening
rules (levels 3 and 10 respectively) remain intact. Actual prior visits to
the Spring and draft are now credited when accepting their Locate quests;
near/revealed map tiles do not count. Naivete still requires accepting the
vial and returning with a real water sample.

| Watchpost-based route | Before Cockatrice | Before Wendigo | Floor-four arrival | First promotion at floor-four arrival |
| --- | --- | --- | --- | ---: |
| Skip Spring and draft quests | 23–24 | 26–27 | 28–29 | 0/48 |
| Complete the three existing quests | 25–26 | 28 | 29–30 | 46/48 |

Watchpost-only floor-four arrival XP is 62,134–66,032 versus
71,466–75,752 with the three quests (level 30 costs 71,587 XP). The
remaining two rows are at most 121 XP short. Both routes reach the modeled
first-promotion gate before the Mad Waitress, with the Spring profile at
level 31–32 rather than 30. The results use real purchases and progression
requirements, but assumed victories and gross rewards, not actual
continuous navigation or resource spending. Consumable quest rewards are
reported, not granted to these comparison probes, matching the prior policy.

The `--transition-combat` option isolates four encounters at the same
checkpoints using the previous independent combat policy. Five representative
paths and two seeds give ten probes per encounter/profile:

| Encounter | Watchpost only | Watchpost + Spring quests |
| --- | ---: | ---: |
| Cockatrice | 0/10 | 0/10 |
| Wendigo | 0/10 | 0/10 |
| Mad Waitress | 3/10 | 5/10 |
| Domingo | 0/10 | 0/10 |

No rejected intents or turn-limit outcomes in these 80 probes. This indicates
an unresolved readiness issue independent of the promotion threshold; the
policy repeats first-available offensive abilities, spends against gross
gold, and does not use all spare attributes or reward gear. Do not interpret
these observations as player win rates or proof of impossibility. Class-aware
tactical testing, appropriate gear and consumable use, and an actual linked
route are still necessary. Do not weaken the authored encounters, remove
Liora's wail, or inflate rewards based only on this result.

Evidence:
- [96 Stalker trials](../reports/campaign_progression/2026-12-23-floor-three-stalker-all.csv).
- [96 paired reward projections](../reports/campaign_progression/2026-12-23-floor-three-spring-projections.csv).
- [80 transition probes](../reports/campaign_progression/2026-12-23-floor-three-transition-probes.csv).

```bash
./.venv/bin/python -m tools.campaign_progression --profile exploration --profile watchpost --floor-three-combat --output tmp/progression/stalker-all.json
./.venv/bin/python -m tools.campaign_progression --profile spring --output tmp/progression/spring.json
./.venv/bin/python -m tools.campaign_progression --profile watchpost --profile spring --transition-combat --route Ninja --route Templar --route Wizard --route "Beast Master" --route "Grandmaster of Arms" --output tmp/progression/transition.json
./.venv/bin/python -m tools.runtime_session --scenario spring --output-dir tmp/runtime-sessions/spring
```

### Rootbound Grotto expansion

Approved December 23, 2026. The grotto is an independently accessible,
optional floor-three location (map ID 11), not a new dungeon depth.
Seraphine Voss offers **Water Finds a Way** once the floor-three route and
her town service are open. The player investigates a dry basin and restores
its blocked channel by interaction, preserving the living roots. The
one-time settlement is 2,500 XP and two Great Health Potions; no gold or
additional combat is required. The Spring's original lock and the mandatory
story route are unchanged.

All 288 combinations (six profiles, 24 paths, two seeds) completed the
assumed-success projection. The 192 original profile/path/seed rows
reproduce all six original floor-arrival XP and level pairs.

| Watchpost-based route | Before Cockatrice | Before Wendigo | Floor-four arrival | Floor-four arrival XP | First promotion at floor-four arrival |
| --- | --- | --- | --- | --- | ---: |
| Skip both | 23–24 | 26–27 | 28–29 | 62,134–66,032 | 0/48 |
| Grotto only | 24–25 | 27 | 29 | 64,536–68,330 | 0/48 |
| Existing Spring/draft quests only | 25–26 | 28 | 29–30 | 71,466–75,752 | 46/48 |
| Both optional reward groups | 26 | 28–29 | 30 | 74,167–77,987 | 48/48 |

The grotto alone is a modest alternative when the Spring is still locked;
it does not independently close the first-promotion gap. Both groups
together cross the level-30 threshold in this modeled route. This is not a
new promotion or progression gate; players can skip either or both.
The [192-row comparison](../reports/campaign_progression/2026-12-23-grotto-projections.csv)
records intermediate XP, levels and class advancement. No combat reward or
boss tuning was changed.

```bash
./.venv/bin/python -m tools.campaign_progression --output tmp/progression/all-six.json
./.venv/bin/python -m tools.campaign_progression --profile watchpost --profile spring --profile grotto --profile spring-grotto --transition-combat --route Ninja --route Templar --route Wizard --route "Beast Master" --route "Grandmaster of Arms" --output tmp/progression/grotto-transition.json
./.venv/bin/python -m tools.runtime_session --scenario grotto --output-dir tmp/runtime-sessions/grotto
```

The headless runtime scenario uses the actual dungeon navigation and an
accepted authored quest. It enters without an Old Key, inspects the basin,
walks to the blocked channel, checks that arrival alone does not complete
it, restores the channel, dismisses its message, repeats the interaction,
and returns to the original floor-three tile. The original Spring door stays
locked. Screenshot review confirms the water floor texture
replaces the dry channel texture. Integration tests cover discovery-first
acceptance, persisted restoration, one-time turn-in and topology.
[Manual acceptance](playtest/CURRENT.md#rootbound-grotto-acceptance) remains
outstanding.

### Grotto transition combat comparison

A fresh run of the four watchpost-based profiles sampled the same five
representative paths and two nominal seeds (160 independent probes).
The Great Health Potions from the grotto and the other quest reward
consumables were not added to the probe loadout; the comparison retains
the same gross-budget purchasing and default-action policy.

| Encounter | Skip both | Grotto only | Spring only | Both |
| --- | ---: | ---: | ---: | ---: |
| Cockatrice | 0/10 | 0/10 | 0/10 | 0/10 |
| Wendigo | 0/10 | 0/10 | 0/10 | 0/10 |
| Mad Waitress | 2/10 | 6/10 | 4/10 | 5/10 |
| Domingo | 0/10 | 0/10 | 0/10 | 0/10 |

[160-probe evidence](../reports/campaign_progression/2026-12-23-grotto-transition-probes.csv).
All probes resolved without invalid intents or turn-limit outcomes. The
Mad Waitress control results differ from the earlier nominal-seed run;
these samples are not fully reproducible or a controlled estimate of player
win probability. The extra XP alone does not establish boss readiness.
No Exploit Weakness action occurred in this probe run, which preceded the
unrelated indefinite-Sleep wakeup crash fix found by the full test suite.
The next phase should evaluate class-specific tactics, actual consumables
and equipment, and cumulative costs with realistic travel/retreat rather
than increase campaign rewards solely from these trials.


## Authored combat readiness

The post-grotto phase compares actual boss-room tiles and the floor-four
Joffrey cairn rather than a synthetic combat tile. Liora's real confrontation
now enters combat state so that the cave tile exposes combat actions.
Her existing below-10%-HP surrender is also applied in the probe; the
wail, rescue, misleading key, quest and later recovery remain unchanged.
Petrify and Death contests now honor equipped/active status protection.
The simulator also records terminal resources before settlement resets them.

The comparison uses the combined watchpost/Spring/grotto profile and the
five representative terminal paths previously sampled: Ninja, Templar,
Wizard, Beast Master and Grandmaster of Arms, at seeds 1337 and 42.

- **Control:** the historical preparation and action policy on the actual room.
- **Prepared/default:** actual quest item rewards from the distinct preceding
  settlements, legally purchased and equipped role-ranked gear, spent spare
  combat/attribute points with the next promotion reserved, and real publicly
  available potions; same action policy.
- **Prepared/tactical:** identical starting build to prepared/default, with
  earlier healing/mana restoration, bounded support and damage selection
  accounting for resistances, armor and learned actions.

Each checkpoint starts rested and spends only its gross earned gold, including
the assumed earlier victories; supplies and points are not invented. The
study does **not** carry battle damage, spending, consumable depletion or
failure forward. Independent budgets are deliberately generous and cannot
establish continuous route affordability. There is no bounty, farming,
dynamic travel pressure, optimal manual policy, or balance change. Later
checkpoints are counterfactual when preceding mandatory fights cannot be won.

```bash
./.venv/bin/python -m tools.combat_readiness --output tmp/progression/readiness.json
```


### Results (120 matched probes)

| Encounter | Level | Control | Prepared/default | Prepared/tactical | Best tactical enemy HP remaining |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cockatrice (optional) | 26 | 0/10 | 0/10 | 0/10 | 33.7% |
| Wendigo (required) | 28–29 | 0/10 | 0/10 | 0/10 | 39.4% |
| Mad Waitress (required) | 31–32 | 6/10 | 6/10 | 9/10 | Surrender |
| Domingo (required) | 33–34 | 0/10 | 0/10 | 0/10 | 87.8% |

All 120 probes had zero invalid intents. The seed-42 Healer/Templar
Wendigo tactical probe reached the 200-opportunity cap with 304/771 enemy
HP and 308 player HP remaining; it is a timeout, not a victory or death.
All other probes resolved. The seed-42 Wizard-route Sorcerer lost to
Liora with 59/500 enemy HP remaining, nine HP above the 10% surrender
boundary. Four other sampled paths won both tactical Liora probes.
These are small paired screens, not population win rates.

[Detailed 120-row evidence](../reports/campaign_progression/2026-12-23-combat-readiness.csv)
records levels, prepared equipment, actual shop purchases, rewards, supplies,
terminal resources, action summaries, outcomes, and purchase replay.
The capped sample and previous erroneous post-reset HP reporting should not
be interpreted as wins. The Footpad path was rerun after adding the target
incapacitation guard to the heuristic; the other four paths had neither
conditional Backstab/Sneak Attack nor disarm in their tactical traces.

### Cumulative purchasing diagnostic

The prepared tactical snapshots spend 21,000–25,250 gold against
Cockatrice, 28,700–32,500 against Wendigo, 40,490–44,182 against Liora,
and 43,357–48,483 against Domingo. These are independent gross budgets.
The purchase replay retains previously bought equipment by item name
and quantity, charges each requested consumable purchase, and assumes
no resale. Under those specific shopping lists all ten representative
path/seed combinations exhaust cumulative income by Wendigo
(shortfalls 242–16,003 gold), even after avoiding repeat gear purchases.
By Domingo the notional shortfall is 36,448–63,298 gold.

This is a diagnostic of a deliberately aggressive gear heuristic, **not**
a minimum campaign cost: inexpensive equipment can be retained, potions
may survive earlier battles, alternate shop/loot choices and item sales
may reduce expenditure. Actual travel, retreat, repeated encounters,
and continuous inventory are not modeled. With no winning Wendigo
trajectory in the tested sample there is no verified linked no-bounty
campaign route; later results are isolated conditional checkpoints.

### Design handoff

- **Cockatrice:** although its Gorgon Pendant is the authored Lapidation
  reward, it arrives after victory; public stock uses a level-dependent
  rarity threshold (0.48 at level 26, above its 0.4 rarity). No prepared
  probe had Stone protection. All ten tactical losses ended with ordinary
  attacks, so earlier petrification protection alone cannot explain or
  fix the difficulty. Review accessible protection, physical offense and
  optional-boss challenge rather than require it for descent.
- **Wendigo:** its authored Fire vulnerability, Ice/Poison immunity,
  Regen, Terrify, Berserk, and Crushing Blow present competing damage and
  sustain requirements. The tactical group reduced median remaining HP
  from 100% in the prepared/default group to 87.3%, still without a win.
  Prioritize this required encounter: validate damage, recovery suppression,
  fear counterplay and access to appropriate tools for non-casters and
  casters. Avoid adding mandatory optional content solely to boost levels.
- **Liora:** 9/10 tactical successes with the restored combat-state entry
  and below-10% threshold support retaining the grief/wail narrative and
  encounter design as-is for now. The single near-threshold loss warrants
  manual validation, not an automatic reduction in HP or wail damage.
- **Domingo:** at levels 33–34 player maximum HP was 340–460 versus
  1,545 enemy HP. All ten tactical losses ended in Photon Sphere (eight)
  or Doublecast (two recorded final actions). Median opportunity count
  was 7.5 and best remaining enemy HP 87.8%. Photon Sphere is a four-hit
  non-elemental spell; Boost and Mana Shield complicate counterplay.
  The 0.25-rarity Dharma Pendant is outside public town stock's 0.4 floor,
  and death immunity would not solve Photon Sphere. Review survivability,
  telegraphing, defensive windows and class-viable counters before changing
  coefficients. Do not globally nerf shared player spells based on this boss.

The evidence supports a focused, separately reviewed mandatory-boss tuning
slice (Wendigo first, Domingo second), with optional Cockatrice
counterplay reviewed separately. Test the resulting encounters under
both skip-expansion and combined routes, retain story and promotion gates,
and then repeat with truly carried equipment, gold, HP/MP, supplies,
retreat and retries. Later promotion/endgame work remains pending.

## Encounter-specific balance and counterplay

PR #135's results supported a narrow balance decision rather than increasing
global player damage or removing challenge. The
[encounter tuning contract](COMBAT_BALANCE_DESIGN_GATES.md#approved-encounter-specific-tuning--floor-threefour)
records exact constructor values, one-time charge windows, and shared-mechanic
boundaries for Wendigo, Domingo and optional Cockatrice. Liora is unchanged.

Replayed the five representative terminal paths (Ninja, Templar, Wizard,
Beast Master, Grandmaster of Arms) at the same actual rooms, seeds 1337/42,
earned-XP levels and three preparation/policy modes used in PR #135. All
120 route/mode/encounter/seed keys and battle seeds match. Starting gear,
supplies, gold and XP match on 108 rows; the seed-42 Footpad projection's
XP/gross gold differs on 12 rows, with the same levels and prepared gear/
supplies but different control equipment. Interpret this as a matched screen
rather than an exact paired experiment on all 120 initial snapshots.
The tactical policy now Defends on a pending guardable opening and skips
ineffective Reflect setup in the two required boss fights. Thus the comparison
measures changed encounter mechanics plus their intended response, not a
pure coefficient ablation.

| Encounter | Level | Control | Prepared/default | Prepared/tactical | PR #135 tactical |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cockatrice (optional) | 26 | 3/10 | 4/10 | 7/10 | 0/10 |
| Wendigo (required) | 28–29 | 7/10 | 7/10 | 8/10 | 0/10 |
| Mad Waitress (required) | 31–32 | 6/10 | 6/10 | 9/10 | 9/10 |
| Domingo (required) | 33–34 | 5/10 | 8/10 | 10/10 | 0/10 |

Residual tactical losses: the base Mage lost both Cockatrice probes
(406/476 and 255/476 enemy HP left); seed-42 Pathfinder lost with 32/476 HP
left. Seed-1337 Footpad and Pathfinder lost Wendigo with 327/461 and 138/461
HP left. Liora's sole matched tactical loss is the same seed-42 Sorcerer,
at 59/500 HP versus the below-50-HP surrender threshold. Domingo tactical
median fight length was 58 actor opportunities; the prepared/default group
had one cap and control had three. All four of those timed-out Domingo
fights had 774/774 enemy HP remaining, not a victory; basic policies still
struggle on some builds. Desoul remains a low-HP, single-attempt threat.

Two further checks use the same preparation rules and tactical policy:

| Encounter | Holdout combined route, seed 2026 | Named-only, seeds 1337/42 | Named-only level |
| --- | ---: | ---: | ---: |
| Cockatrice | 4/5 | Skipped by design | — |
| Wendigo | 5/5 | 1/10 | 15 |
| Mad Waitress | 4/5 | 3/10 | 21 |
| Domingo | 5/5 | 5/10 | 23 |

The holdout Mage lost Cockatrice; the holdout Sorcerer narrowly lost Liora
(44/500 HP remaining was observed when defeat occurred before scripted
settlement). The named-only Healer/seed-1337 reached the 200-opportunity
cap with Domingo at 22/774 HP and the player at 215 HP. All **170** probes
had zero invalid intents; there were five total timeouts, all counted as
non-wins. The named-only route deliberately excludes even normal
exploration encounters, not merely the watchpost and grotto, so these results
cannot establish the difficulty of ordinary traversal without optional
instances. They do demonstrate that named objectives alone still do not
provide sufficient readiness across the representative class paths.

The [170-row evidence](../reports/campaign_progression/2026-12-23-encounter-counterplay.csv)
retains outcomes, terminal resources, earned budgets, legal shopping,
purchased and earned supplies, usage counts and the last eight action labels
(with synthetic encounter IDs normalized). Charge initiation/continuation/
release each emit skill-use events; the usage count is not the number of
separate charged attacks.

The generous independent purchase replay still shows every matched prepared
path in deficit by Wendigo (242–16,003 gold), and 36,448–63,701 by Domingo.
This is not an estimate of minimum necessary cost. Neither a rested win
nor a holdout win proves that the player can afford the selected builds,
survive ordinary exploration, or chain victories. The next priority is a
linked resource and progression verification: retain prior equipment,
consumables, HP and MP, use affordable upgrades, model actual travel and
retreat/recovery, and compare routes with and without optional instances
but with ordinary exploration. Address remaining pacing or accessible
preparation before second-promotion/endgame tuning. Do not make optional
bosses or story detours mandatory to disguise the XP gap.

Reproduce the screens:

```bash
./.venv/bin/python -m tools.combat_readiness --profile spring-grotto --seed 1337 --seed 42 --output tmp/counterplay/matched.json
./.venv/bin/python -m tools.combat_readiness --profile named --seed 1337 --seed 42 --mode prepared-tactical --output tmp/counterplay/named.json
./.venv/bin/python -m tools.combat_readiness --profile spring-grotto --seed 2026 --mode prepared-tactical --output tmp/counterplay/holdout.json
```

## Continuous campaign resource verification

**2026-12-24, post-PR #136.** The earlier projections and rested probes cannot
establish a playable sequence. The checkout-only `tools.campaign_resources`
screen starts a real Human character at level one and carries the same player,
world, quests, equipment, HP/MP, points, storage, inventory and gold through
travel, actual engine combat, town visits and subsequent encounters. It does
not call the assumed-success `credit_enemy` or `credit_quest` projections.

### Itinerary and policy

- Compare **ordinary** (no optional instances) against **instances**
  (Abandoned Watchpost and Rootbound Grotto), with the same seed and early
  route. Pseudodragon, Cockatrice, Spring, funhouse and Cambion excursions are
  not required or silently credited. Explore each early floor before its
  named encounter; stop at Luna and the actual Domingo reward claim.
- Three early exploration policies: **weak-first** visits up to 24 additional
  distinct entry-band tiles before the Minotaur, returns to town, then
  attempts the boss; **broad** includes up to 24 additional floor-one ordinary
  tiles before the boss and another resupply; **contracts** also accepts
  eligible Rat Trap, Where's the Beef?, Spores in the Dark, Ticket to Ride
  and A Candle for the Descent at town boundaries, visits up to nine more
  entry-band tiles, and claims only genuinely completed contracts. Each
  policy explores up to 24 additional ordinary floor-one tiles before
  Barghest, and up to 32 on each of floors two and three. Incidental traversal
  can visit more tiles than the target counts, and revisits can encounter
  new enemies. This is a bounded known-route benchmark, not deliberate
  repeat-farming to a target level.
- Travel follows authored enterable map tiles using the real player movement
  and stairs methods and fixed instance passage transitions. The route
  planner excludes unneeded undefeated boss rooms, avoids fire terrain, and
  prefers corridors over doors. Real door keys or lockpick durability are
  consumed; adjacent unlocked/affordable locked chests award their seeded
  contents only after any actual mimic fight is won. Ordinary CavePath
  entry invokes its real trap, encounter-rate and enemy selection logic,
  including live quest targeting and runtime encounter rosters. Retreat and
  town return traverse the same map; they are not free teleports.
- Town entry legitimately restores HP and MP without charge. Retrieve
  starting locker supplies once; spend only owned gold at real public-shop
  prices and eligibility, using legal equip and earned progression APIs.
  Sell ordinary disposable material/reagent loot at the real sell-row price,
  retaining active collecting-contract supplies. Reserve existing gear and
  keys. The shared tactical policy selects real legal actions; field
  recovery uses actual owned potions. The benchmark permits one
  discretionary retreat per waypoint (at most 12 per run), at low HP or
  caster MP, and caps travel at 2,500 entries and combat at 200 actor
  opportunities. A defeat, non-win, invalid intent, exhausted bound or
  inaccessible waypoint stops the run. Death penalties are settled by the
  engine, but a lost battle never finances a later battle; no automatic
  resurrection retry or artificial resource refresh is granted.
- Named quest acceptance is an explicit itinerary boundary; named rewards
  require genuine completion and use the shipped quest turn-in manager with
  presentation adapters only. Relics use the real collection service.
  The resource itinerary tests Joffrey's recovery, Liora's actual surrender
  and combat settlement, Tavin's Brass Key turn-in and the locker award.
  The separately verified narrative scene timing is not replayed here.
  The map path to the fourth-floor pens requires the Iron Golem's descent
  in this itinerary and traverses floor five back to floor four; the
  older reward-only projection placed the Iron Golem after Domingo. This
  is a correction to the verification route, not a gameplay or story
  change.

The geometry planner knows traversable hidden passages and target locations.
It does not replay UI-facing discovery, every authored dialogue/offer
delay, all chest/door presentation flows, optional class mechanics,
bounties, specialized tool/gear markets, all early rescue/collection quests,
or player-specific exploration spell decisions. It uses one deterministic
build/shopping and combat policy, not an optimal player. In particular the
contract route is a sampled collection-oriented route, not an exhaustive
opening quest audit. The results are conservative in some ways (no
retry, no other quest income), optimistic in others (known routes and
scripted milestone acceptance). They do not prove a boss is impossible
or demonstrate a complete game.

### Reproduction

```bash
./.venv/bin/python -m tools.campaign_resources \
  --exploration weak-first --exploration broad --exploration contracts \
  --seed 1337 --seed 42 \
  --output tmp/continuous-resources/run.json \
  --summary tmp/continuous-resources/summary.csv \
  --ledger tmp/continuous-resources/ledger.csv
```

The JSON retains full before/after resource snapshots for every event.
The summary and compact resource ledger retain matched route identities,
outcomes, actual XP/gold changes, equipment, loot, consumable and storage
changes, prices, and terminal resources. Travel rows without a resource
change are omitted from the compact ledger, not from the JSON. The lazy
item rarity and collection-drop target caches are warmed in their own seed
context to prevent first-run initialization from altering a matched
travel/combat draw.

### Results and next priority

The [60-run summary](../reports/campaign_progression/2026-12-24-continuous-resources.csv)
and [compact resource ledger](../reports/campaign_progression/2026-12-24-continuous-resource-ledger.csv)
cover five terminal class targets (Grandmaster of Arms, Ninja, Templar,
Wizard and Beast Master), seeds 1337 and 42, three exploration policies and
two instance profiles. Every paired profile is identical through its
terminal failure: **no sampled fresh character reached floor two**.
These are 30 distinct opening paths duplicated across the two instance
profiles, not 60 independent trials and not evidence of optional-instance
necessity or benefit.

| Early policy (10 distinct paths each) | Reached Minotaur | Defeated Minotaur | Defeated in ordinary combat before Minotaur | Terminal level range |
| --- | ---: | ---: | ---: | ---: |
| Weak-first | 7 | 0 | 3 | 1–3 |
| Broad | 1 | 0 | 9 | 1–5 |
| Contracts | 2 | 0 | 8 | 1–6 |

In the weak-first sample, all seven Minotaur challengers are level three
with 74–89 of the Minotaur's 100 HP remaining when defeated. The broader
route increases encounter exposure more rapidly than readiness: five
distinct paths end at Battle Toad, three at Scarecrow, one at Twisted Dwarf,
and one at Minotaur (level five, 100 enemy HP remaining). The contract
route genuinely settles Ticket to Ride (175 XP and 1,000 gold) in five
of ten distinct paths. Two reach Minotaur at level six; Healer/seed 1337
starts the fight at 102/102 HP and 77/77 MP and leaves 26 enemy HP, while
Warrior/seed 42 starts at 84/84 HP and 70/70 MP and leaves 35 enemy HP.
Both lose. Mage/seed 42 loses to Giant Spider with just one enemy HP
remaining after its contract reward. The contracts demonstrably improve
preparation for some paths, but are not a substitute for verifying the
opening progression curve. A public-shop cross-check on the Human Mage
finds a 100-gold Health Potion at levels one and three, but no purchasable
Mana Potion until level five (250 gold); the level-three Magic Shop opens
with a 250-gold Quarterstaff among its legal weapon rows. The blacksmith
opens at level five. Confirm the intended early caster and martial
preparation opportunities before adjusting enemy statistics.

Across the **60** linked ledgers (including paired duplicates), 464 battles
settle with 404 wins and 60 defeats, no timeouts and **zero invalid intents**.
There are 144 chest awards, 134 town recoveries and shop entries, 28 sales,
10 actual contract turn-ins, and 86 field consumable uses. Every consecutive
event's after/before state matches and no transaction overdraws gold. No
sample reaches an authored door requiring a key or selects a paired
random roster; regression fixtures separately cover real key consumption,
failed mimics, and runtime roster preservation. No resources from a later
encounter or optional reward were granted to a failed run.

The optional routes remain **unreached**, not combat failures at Nightmare,
Wendigo, Liora or Domingo. A deliberately overleveled level-65 Grandmaster
of Arms-target fixture (100,000 gold, 30 ordinary keys and 30 old keys;
random encounter rolls disabled, real traps/mimics and actual boss
combat/settlement retained) completes the itinerary in both instance
profiles with real relic collection, Liora rescue, locker reward and
Domingo's warp authorization. This is a route/settlement regression only;
it is not part of the fresh-character statistics. It verifies that later
harness branches do not merely remain unexecuted because of the early
balance blocker.

**Next:** prioritize opening-floor survival, starting-class preparation,
and first-boss counterplay/pacing. Reproduce the early failures in manual
play and extend the ordinary contracts/build comparison (including
accessible equipment and alternative tactics) before making numeric
changes. The base-route test must reliably reach and defeat Minotaur,
then Barghest, before the floor-two/floor-three instance investment can
be evaluated as a continuous route. Do not lower Minotaur automatically,
raise mandatory rewards blindly, or require the optional instances.
No conclusions about second promotion or endgame resource viability
can be drawn from these stopped routes.

## Opening-floor progression and combat balance

The current manual pass awards 750 XP for A Lantern Kept Lit and 19,100 XP
for The Broken Patrol Line at level 10. The combined patrol budget remains
19,850 XP. Pending saves use the current reward when turned in. Levels
already earned remain intact.

For two seeds across the five Human base classes, the randomized layout
and 750 XP put all ten first-chest arrivals at level 7. Eight cleared
Minotaur at levels 8–9, compared with seven on the earlier 1,000 XP layout.
Four continued directly through Barghest. The other four Minotaur clears
needed more exploration to reach the level-10 patrol offer. The two losses
were Mage against a Giant Spider and an Imp. The itinerary enters higher
encounter areas before exhausting the starter quests, so this comparison
does not establish readiness after a full level-zero sweep.

Under the previous 1,000 XP split, matched continuous opening routes across the five base classes and seeds 42
and 1337 moved the first chest from level 10 to levels 7–8. Seven of ten
routes defeated the Minotaur with the revised split, compared with eight
of ten at the old split. The other revised routes lost ordinary encounters
before the boss. The continuous comparison uses the contract itinerary,
with the optional basement excluded from its XP budget.


The owner directed this slice after merging PR #137. The target is a playable
start with meaningful preparation and readable first-boss pressure; no
change to story order, optional instances, global XP curve, later boss
rewards or shared combat cadence. The exact authored adjustments are in the
[combat gate](COMBAT_BALANCE_DESIGN_GATES.md#opening-floor-progression-and-combat-balance--december-24-2026),
[starter economy gate](EQUIPMENT_ITEMS_ECONOMY_DESIGN_GATES.md#opening-floor-starter-access--december-2026),
and world/quest-access contracts.

### Independent opening encounter diagnosis

Before choosing coefficients, compare real fights at explicitly assigned
levels, against the same encounter and seed. Five Human class routes, seeds
42 and 1337, real character creation, earned-point allocation from assigned
XP, actual public stock, and independent rested HP/MP are used. Additional
gold is assigned, not earned: 0/300/600/1,200/1,500 at levels 1/3/5/6/8.
These **110 matched observations per revision are not linked campaign wins**.

| Opponent | Level | Baseline wins | Revised wins |
| --- | ---: | ---: | ---: |
| Scarecrow | 1 | 9/10 | 9/10 |
| Battle Toad | 3 | 0/10 | 10/10 |
| Twisted Dwarf | 3 | 10/10 | 9/10 |
| Minotaur | 3 | 0/10 | 2/10 |
| Minotaur | 5 | 0/10 | 9/10 |
| Minotaur | 6 | 0/10 (one invalid capped run) | 9/10 |
| Barghest | 6 | 0/10 | 5/10 |
| Barghest | 8 | 0/10 | 9/10 |

Full paired [rested probe rows](../reports/campaign_progression/2026-12-24-opening-floor-rested.csv)
include the assigned budget, remaining enemy HP, incoming damage and turns.
The first-boss revision aims at a prepared level-five character, not a
guaranteed level-three victory. Barghest retains 153 HP and its original
forms and rewards; the original level-15 damage inputs and transformed
weapon spikes were inappropriate for actual opening-floor arrival.

```bash
./.venv/bin/python -m tools.opening_floor_readiness --output tmp/opening-rested.json
./.venv/bin/python -m tools.campaign_resources \
  --profile ordinary --profile instances \
  --exploration weak-first --exploration broad --exploration contracts \
  --output tmp/opening-linked.json --summary tmp/opening-linked.csv
```

Two latent verification limitations became visible after longer progression:

- A cancelled weapon charge is a forfeited opportunity in the Pygame combat
  manager. The prior simulator submitted a new invalid `Cancelled` intent
  and could repeat indefinitely; it now follows the existing production
  behavior and records the cancelled opportunity without committing an
  action or granting another turn. The #137 baseline had zero invalid
  intents, so it did not exercise that blocker. One of the old independent
  level-six Minotaur probes did: it was capped after repeated cancellations,
  and is retained as an invalid non-win rather than a combat defeat.
- A defeated player can face a transformed Barghest. Named encounters now
  log the pre-battle defeat-credit identity and original roster, plus the
  terminal form rather than mislabeling the guardian as a Direwolf. The
  route now also retrieves the existing one-time barracks milestone supplies
  through the real BarracksManager grant logic after eligible quest
  settlement. Neither correction grants fabricated win credit, XP, gold
  or supplies. The #137 routes did not defeat Minotaur or settle The Butcher.

### Continuous opening-floor comparison

Repeat the same 60 routes from #137 (five Human starting classes, two seeds,
three exploration policies and two later itinerary profiles). The two
profiles have identical opening-floor paths; report both the full matched
matrix and the 30 distinct ordinary routes. Purchases still use earned gold;
no assigned probe budget, free refills, granted quest XP or forced victories
are used here.

| Milestone | #137 baseline (60) | Revised (60) |
| --- | ---: | ---: |
| Minotaur attempts | 20 | 50 |
| Minotaur victories | 0 | 44 |
| Barghest attempts | 0 | 30 |
| Barghest victories | 0 | 20 |
| Reached floor two | 0 | 16 |
| Nightmare attempts / victories | 0 / 0 | 3 / 0 |
| Reached floor three | 0 | 0 |
| Battle victories / total | 404 / 464 | 2,121 / 2,181 |

All revised routes terminated in defeat, with no invalid combat intents or
timeouts. The actual one-time Butcher locker supplies were retrieved in 44
runs. Four routes won Barghest but died before reaching floor two; eight
instance-profile routes entered the floor-two watchpost. None reached the
grotto. These are matched two-seed observations, not difficulty or win-rate
estimates for the broader player population.

| Ordinary opening policy (10 routes each) | Minotaur wins | Barghest wins | Entered floor two |
| --- | ---: | ---: | ---: |
| Weak-first | 7 | 2 | 1 |
| Broad | 6 | 2 | 2 |
| Contracts | 9 | 6 | 5 |
| Total | 22 | 10 | 8 |

All five class routes have at least one Barghest victory, but only four
reach floor two in this sample (Ninja-target routes do not). Preparation
through ordinary contracts is materially beneficial; do not make optional
instances a requirement. The first-floor return path and floor-two pressure
are now measurable bottlenecks. The floor-two Nightmare and later campaign
through Luna still lack a successful fresh-character linked route.

- [Matched route summaries](../reports/campaign_progression/2026-12-24-opening-floor-linked.csv)
- [Named encounters, instance events, terminal battles and settlements](../reports/campaign_progression/2026-12-24-opening-floor-milestones.csv)

**Next:** examine attrition approaching and returning from Barghest,
the first floor-two expedition, and actual Nightmare arrival conditions.
Compare earned gold, equipment, class tactics and recovery opportunities
before further tuning; keep the existing optional content and storyline.
Continue the same linked matrix after that work. Independent rested wins
are not completion evidence, and the manual playtest remains outstanding.

## Early campaign attrition and floor-two readiness

Starting from PR #138, retain the owner's two difficulty tiers per dungeon
floor without importing the next floor's enemies. Both CavePath2 and full
Red Alert use the local catalog, with an instance-local 20% maximum HP,
10% weapon/offhand/spell rating and 25% XP bonus (integer HP and XP round up).
Red Alert retains initiative and partial/full disarm behavior. Ordinary
paths, bosses, other alerts and the existing protected approach remain
unchanged. This replaces the temporary first-floor danger subset and
next-floor bands. The world gate documents the separate future
[perception and tile identification improvement](DUNGEON_WORLD_ENCOUNTER_DESIGN_GATES.md#future-improvement-perception-and-tile-identification);
current perception and disarm thresholds are unchanged.

### Linked comparison

Five established class paths, two seeds, three exploration policies, two
later itinerary profiles (30 distinct opening paths per 60-route matrix).
The original PR #138 report is the baseline; both new runs use production
combat, earned XP/gold, real loot and town transactions. No fixture budgets,
free heals, forced outcomes or new equipment are added. The experimental
expedition policy independently explores known-map calmer paths, earlier
field recovery/retreat, modestly larger purchased stocks, and disarm/mana
tactics; it has no knowledge of hidden traps or future random outcomes.

| Milestone | PR #138 | Local danger, original policy | Local danger, expedition policy |
| --- | ---: | ---: | ---: |
| Minotaur victories / attempts | 44 / 50 | 44 / 50 | 40 / 50 |
| Barghest victories / attempts | 20 / 30 | 20 / 30 | 18 / 26 |
| Floor two arrivals | 16 | 14 | 10 |
| Watchpost entries | 8 | 7 | 4 |
| Nightmare victories / attempts | 0 / 3 | 0 / 10 | 0 / 9 |
| Floor three arrivals | 0 | 0 | 0 |
| Battle victories / total | 2,121 / 2,181 | 2,087 / 2,147 | 1,960 / 2,020 |
| Field / combat consumables | 594 / 598 | 609 / 597 | 1,005 / 371 |
| Invalid intents / timeouts | 0 / 0 | 0 / 0 | 0 / 0 |

All 180 terminal states are defeats, not campaign completions; the matched
route comparison validates ledger continuity and nonnegative gold. Full
results are in the [route evidence](../reports/campaign_progression/2026-12-24-early-attrition-routes.csv).
The same-floor change removes six terminal Direbear deaths and three
Disciple deaths from the linked distribution and reduces losses on floor
two before Nightmare from 13 to four. It does not improve first-floor
survival: six victors die returning from Barghest versus four in PR #138.
Templar-target routes reach floor two eight times versus six, Grandmaster
four in both, Wizard twice versus four, Beast Master zero versus two, and
Ninja zero in both. This is a small, paired two-seed investigation, not
a general player win-rate estimate; changed RNG trajectories do not imply
that every changed outcome was caused directly by a single enemy buff.

The lower-tier encounter catalog also reduces some projected ordinary XP:
the seed-1337 Warrior assumed-success watchpost projection now reaches
floor three at 25,747 XP (level 21), versus 14,256 XP (level 18) without
the watchpost. The historical 26,890 XP reference remains a pacing goal,
not a runtime gate. The regression verifies increased arrival level and
the unchanged exact 11,200 XP one-time quest settlement, rather than
asserting an absolute total based on superseded encounter bands. Revisit
the broader optional-content projections after linked floor-three access
is demonstrated; do not silently raise quest rewards to offset this.
For the same seed/route, floor-four arrival is level 27 (56,375 XP) with
watchpost only, level 29 (65,620 XP) with Spring, and level 29 (68,274 XP)
with Spring and Grotto. None reaches the level-30 promotion gate yet;
the earlier 48/48 projection is historical, not current proof. The Spring
regression now verifies the exact 9,450 quest XP, the level improvement
and the real promotion condition, rather than unconditional promotion.

The expedition experiment moves more consumable use out of combat but
does not improve the overall campaign. Four fewer Minotaur wins and four
fewer floor-two arrivals make it inappropriate as a new default. Retain
the ordinary policy for continuity; isolate preparation variables in
subsequent experiments rather than treating the combined policy as a
successful game-balance change.

### Independent rested probes (not earned campaign resources)

Five class paths and two seeds per cell, with independently assigned
additional shopping budgets of 700 gold at level 7, 1,000 at level 10,
1,500 at level 13 and 3,000 at level 19. The first-floor pair and floor-two
ordinary/empowered probes use the same budget/build policy and base species.

| Enemy | Level | Ordinary wins | Empowered wins |
| --- | ---: | ---: | ---: |
| Satyr | 7 | 10/10 | 10/10 |
| Quasit | 7 | 10/10 | 10/10 |
| Direwolf | 10 | 6/10 | 5/10 |
| Gnoll | 10 | 6/10 | 5/10 |
| Steel Predator | 13 | 9/10 | 7/10 |

The separate PR #138 ceiling probes found Direbear 0/10 at level 13 and
1/10 at level 19; Disciple 7/10 and 9/10 respectively. Neither is now
drawn from floor two. Nightmare remains an authored encounter, unchanged
by the local empowerment; it won all 20 rested probes at levels 13 and
19. Thirteen of those retained all 432 enemy HP at defeat. These findings
established the underleveled baseline; the owner has since clarified
the intended first-promotion readiness target (see below). All 190 rested rows have zero invalid intents and
timeouts; see the [individual results](../reports/campaign_progression/2026-12-24-floor-two-rested.csv).

Reproduction (the PR #138 comparison requires its original report):

```bash
./.venv/bin/python -m tools.floor_two_readiness --output tmp/floor-two-rested.json
./.venv/bin/python -m tools.floor_two_readiness --compare-local --output tmp/local-rested.json
./.venv/bin/python -m tools.campaign_resources \
  --profile ordinary --profile instances \
  --exploration weak-first --exploration broad --exploration contracts \
  --output tmp/local-linked.json --summary tmp/local-linked.csv
./.venv/bin/python -m tools.campaign_resources \
  --profile ordinary --profile instances \
  --exploration weak-first --exploration broad --exploration contracts \
  --preparation expedition --output tmp/expedition-linked.json --summary tmp/expedition-linked.csv
./.venv/bin/python -m tools.campaign_attrition \
  --run pr138 tmp/pr138-linked.json --run same-floor tmp/local-linked.json \
  --run expedition tmp/expedition-linked.json --output tmp/attrition-routes.csv
```

**Next (superseded by owner decision below):** the initial recommendation
was to investigate Nightmare's counterplay. The priority is now establishing
a normal route to first promotion before Nightmare, and only then evaluating
the intended combat tier. No manual playtest or successful linked
floor-three/campaign finish has yet been demonstrated.

## Pre-Nightmare promotion target

The owner confirmed Nightmare is a tier-three boss and should be faced
by an already first-promoted character (level 30 eligibility, 71,587
cumulative XP). Its actual position is the Quadrata route on dungeon floor
two. The normal campaign path must provide the opportunity to promote
before entering the encounter; optional authored zones accelerate the
route rather than being necessary to bridge it. Do not require bounties,
repetitive combat, or a new level gate.

The existing #139 same-floor linked run provides this pre-encounter
baseline (not rewards after victory):

| Checkpoint | Arrivals/attempts | Level range | Earned XP range |
| --- | ---: | ---: | ---: |
| Minotaur | 50 | 4–7 | 192–932 |
| Barghest | 30 | 9–10 | 1,499–2,768 |
| Floor two arrival | 14 | 11–12 | 3,379–4,780 |
| Nightmare (ordinary profile) | 4 | 12–14 | 4,308–6,483 |
| Nightmare (instance profile) | 6 | 18–19 | 15,978–17,767 |

### Owner readiness reference curve

Prior manual playtesting normally needed level 10+ for Minotaur (hence the
original level-10 quest offer; current tuning may no longer require it),
around level 20 for Barghest, level 25 for Pseudodragon, and level 30 for
Nightmare. Use this as the current progression design reference, not as a
hard level gate. The lower-level #138/#139 automated wins are baseline
observations under changed balance, not confirmation that the intended
curve should be compressed.

| Boss | Approximate readiness level | Cumulative XP | Current #139 pre-encounter earned XP | Gap to reference |
| --- | ---: | ---: | ---: | ---: |
| Minotaur | 10 (historical; reassess) | 2,100 | 192–932 | 1,168–1,908 |
| Barghest | 20 | 19,850 | 1,499–2,768 | 17,082–18,351 |
| Pseudodragon (optional) | 25 | 40,321 | Not attempted in linked itineraries | Not measured |
| Nightmare (ordinary) | 30 | 71,587 | 4,308–6,483 | 65,104–67,279 |

The assumed-success Warrior one-sweep exploration projection before
Pseudodragon (seeds 42 and 1337) has 4,276–5,219 XP without Watchpost,
15,584–16,441 with it; those are projected reward totals, not actual
attempts. Allocate XP to close the earlier gaps progressively rather
than awarding the entire Nightmare shortfall immediately before the
fight. Do not require Pseudodragon or Watchpost solely for the XP budget.
Retest the recent Minotaur/Barghest changes at the intended preparation
levels for both excessive difficulty and triviality; do not modify the
bosses in this documentation clarification. Later boss readiness levels
remain to be confirmed.

The ordinary sample is 65,104–67,279 XP short of level 30. Even with a
completed Watchpost the observed gap is 53,820–55,609 XP. Counting the
Nightmare or Quadrata reward before their actual settlement would
incorrectly hide this gap. In the separate assumed-success projection for
Warrior/Weapon Master/Grandmaster of Arms, the named-only seed-42 and
seed-1337 routes reach Nightmare at 2,025 XP (69,562 short), and a one-sweep
exploration route with the Watchpost at 19,347–20,910 XP. These projections
include the authored optional Pseudodragon before Nightmare when applicable;
the linked ordinary and instance itineraries do not require it.

This is a content/pacing gap, not proof that Nightmare's tier is incorrect.
The approved strategy is earlier chapter XP (redistributed from the late
500,000-XP aggregate settlement) plus new authored early quests and
locations. Plan rewards against the lowest ordinary-path earned XP and
real mandatory milestones, not just a fully explored or maximum-level
fixture. See the [execution plan](exec-plans/active/2026-12-24-pre-nightmare-progression.md).

### Intended-tier rested diagnostic (not campaign income)

To avoid making assumptions about Nightmare at its intended player tier,
the same five representative class paths and two seeds were also tested at
first-promotion levels using the existing real character/ability/shop
fixture. These are independent rests and assigned additional gold, not
newly earned progression or a proof of victory with the proposed content.

| Character level | Additional gold | Victories / attempts |
| --- | ---: | ---: |
| 30 | 3,000 | 2 / 10 |
| 35 | 3,000 | 3 / 10 |
| 30 | 10,000 | 4 / 10 |

All 30 runs had zero invalid intents or timeouts. Cleric wins both seeds
in each group, while the other paths vary; promotion alone is not a
guarantee of readiness, and the sample still depends on its particular
shop and tactical policy. This reinforces the need to plan earned
equipment, recovery, and abilities along with XP. It does not authorize
changing the boss's coefficients before actual promoted progression is
verified. [Probe rows](../reports/campaign_progression/2026-12-24-nightmare-promoted-rested.csv).

Reproduce from the existing diagnostic functions with:

```python
from tools import campaign_progression as campaign, combat_readiness as readiness
from tools.opening_floor_readiness import measure

rows = [
    measure(route, level, gold, "Nightmare", seed)
    for route in campaign.class_routes()
    if route[-1] in readiness.ROUTES
    for level, gold in ((30, 3000), (35, 3000), (30, 10000))
    for seed in (42, 1337)
]
```

## Authored early patrol progression

Following PR #140 and the owner's approval of two investigations on each
opening floor, Caedmon offers four staged reports. The normal route may
complete them without the Watchpost, Spring, Grotto, Pseudodragon or bounties.
They are optional to accept in the sense that they do not add level gates or
lock existing campaign access. The readiness route assumes they are completed.

| Report | Settlement timing | XP | Gold | Transferred XP |
| --- | --- | ---: | ---: | ---: |
| A Lantern Kept Lit | Before Minotaur | 2,100 | 600 | 0 |
| The Broken Patrol Line | Before Barghest | 17,750 | 1,500 | 12,000 |
| Uncertain Reports (existing) | Triangulus report | 8,500 | unchanged | 8,000 |
| A Place to Rest | Before optional Pseudodragon | 11,000 | 2,500 | 8,000 |
| The Scorched Survey | Before Nightmare | 31,200 | 3,500 | 20,000 |
| The Holy Relics (existing) | All six relics, as before | 452,000 | unchanged | -48,000 |

Four new reports grant 62,050 XP and 8,100 gold. Of their XP, 40,000
is transferred from the final reward; another 8,000 is transferred to
Uncertain Reports. The net new content XP is 22,050. Combined XP of
the six settlements changes from 500,500 to 522,550. The late projection
and its final threshold remain covered by the campaign progression tests.

The [named-only budget](../reports/campaign_progression/2026-12-24-early-boss-budget.csv)
contains 576 checkpoint rows (24 terminal paths, two seeds, three profiles,
four checkpoints). No randomized encounters or bounty rewards are counted.
The Pseudodragon row is a readiness reference even on routes that skip it.

| Encounter | Level target | Ordinary XP | Alternate first-relic XP | Optional Pseudodragon XP |
| --- | ---: | ---: | ---: | ---: |
| Minotaur | 10 | 2,100 | 2,100 | 2,100 |
| Barghest | 20 | 20,325 | 19,850 | 20,325 |
| Pseudodragon | 25 | 40,875 | 40,400 | 40,875 |
| Nightmare | 30 | 72,075 | 71,600 | 74,955 |

All modeled paths reach the corresponding targets and can choose the
first promotion by Nightmare. The alternate-key budget deliberately omits
Minotaur/Butcher rewards; this is a conservative accounting control, not a
claim that the alternate-key travel route or subsequent descent was replayed.
The optional Pseudodragon victory contributes only to later checkpoints.

The [rested intended-level matrix](../reports/campaign_progression/2026-12-24-intended-early-boss-readiness.csv)
assigns the target level and stated additional gold independently to each
of 48 route/seed combinations per encounter:

| Encounter | Additional fixture gold | Victories | Median winning turns |
| --- | ---: | ---: | ---: |
| Minotaur | 600 | 45/48 | 16 |
| Barghest | 1,500 | 48/48 | 8 |
| Pseudodragon | 3,000 | 35/48 | 27 |
| Nightmare | 3,000 | 8/48 | 74 |

No rested probe timed out or submitted invalid intents. The Barghest
result warrants a check for triviality; Nightmare remains a material
challenge even at its intended tier. These assigned budgets are not linked
income, and the simulator does not establish player skill limits.

The [linked patrol evidence](../reports/campaign_progression/2026-12-24-linked-patrol-readiness.csv)
uses an optional-free known-map itinerary, actual paid preparation and
real quest manager settlement, resource continuity and ability-tree choices.
Ten fresh characters (five paths, two seeds, weak-first exploration,
expedition preparation) reached Minotaur at level 10; eight won, eight reached
and defeated Barghest at level 20, and eight arrived at Nightmare at level
30 with the selected first promotion. One Ranger won and continued into
floor three before losing to Storm Myrmidon. Both Footpad runs failed at
Minotaur; seven of eight Nightmare attempts did not win (one timeout).
Two additional optional probes (Warrior and Mage, seed 42) reached
Pseudodragon at level 25 and lost. Neither had to win to fund Nightmare.
There was no invalid intent in these named encounters. The opening ledger
is established as a fixture; this is a known-route combat/resource run, not
a full natural UI replay. The dedicated patrol-report runtime scenario
independently verifies stepping onto records, automatic reading, stage
advancement, dismissing the popup and resuming navigation.

Reproduce with fresh output paths:

```bash
./.venv/bin/python -m tools.early_campaign_budget --output tmp/progression/early-boss-budget.csv
./.venv/bin/python -m tools.opening_floor_readiness --profile intended --output tmp/progression/intended.json --csv tmp/progression/intended.csv
./.venv/bin/python -m tools.campaign_resources --pacing patrols --profile ordinary --exploration weak-first --preparation expedition --seed 42 --seed 1337 --output tmp/progression/patrols.json
./.venv/bin/python -m tools.campaign_resources --pacing patrols-pseudodragon --profile ordinary --exploration weak-first --preparation expedition --seed 42 --route Wizard --route "Grandmaster of Arms" --output tmp/progression/patrols-optional.json
./.venv/bin/python -m tools.runtime_session --scenario patrol-report --output-dir tmp/runtime-sessions/patrol-report
```

The historic itinerary remains available; it uses current catalogs and
maps and is not a byte-for-byte replay of PR #139. No encounter coefficients
changed. Next, review Footpad preparation/counterplay, Barghest's difficulty,
and the promoted Nightmare and optional Pseudodragon fights, then repeat
continuous routes across wider exploration policies and class choices.
Manual acceptance is still needed for narrative pacing, the substantial
report XP awards, environmental distinctiveness and town-return frequency.

## Intended-tier encounter review

The owner-approved level benchmarks remain 10/20/25/30. This slice uses
matched rested probes and fresh, earned-resource linked routes, not new XP
or gold grants. The opt-in review policy rejects ineffective airborne Earth
attacks and immune Cripple/Maim disarms, accounts for physical resistance,
and slightly favors Ice against an Ice weakness. Historical policies remain
available. Minotaur's runtime stats are unchanged.

| Rested comparison | Player wins | Median winning turns |
| --- | ---: | ---: |
| Minotaur, historical → reviewed policy | 45 → 48 / 48 | — |
| Barghest, original form AI/153 HP | 48/48 | 8 |
| Barghest, corrected form AI/153 HP | 48/48 | 8 |
| Barghest, corrected form AI/285 HP | 48/48 | 15 |
| Pseudodragon, reviewed → one Gold Toss | 32 → 35 / 48 | 24 → 26 |
| Nightmare, reviewed → flight phases | 8 → 28 / 48 | 74 → 37.5 |
| Nightmare, staged ability acquisition → flight phases | 10 → 38 / 48 | — → 35.5 |

Barghest uses the active form's actions (and reverts on suppressed
shapeshifting); its rewards, identity and three forms remain intact.
Pseudodragon can spend its own loot on one Gold Toss per encounter; no
claw nerf. Nightmare consumes an active enemy opportunity to land or
take off, with advance warnings; two attacks airborne and three grounded
between transitions. Grounded physical resistance decreases from 50% to
25%; ground-only Earth attacks become viable. Sleep/Nightmare Fuel are
airborne-only and Stomp is grounded-only. No global spell, damage or
status nerf. Quest descriptions communicate counterplay.

The 768 rested trials had no timeouts or invalid intents. Staged builds
simulate acquisition at levels 10, 20, 25 and 30 using legal ability points;
they still use assigned rested gold, not earned inventory. Counterfactuals
are not additional shipped gameplay variants. The compact CSV omits raw
action/status histograms (the tool can regenerate them).

| Fresh linked profile (five lineages × two seeds) | Minotaur | Barghest | Pseudodragon | Nightmare | Floor 3 reached | Wendigo | Relic 3 acquired |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Ordinary, weak-first | 10/10 | 10/10 | skipped | 8/10 | 8 | 7/7 | 7 |
| Ordinary, broad | 10/10 | 10/10 | skipped | 8/10 | 8 | 7/7 | 7 |
| Ordinary, contracts | 10/10 | 10/10 | skipped | 9/10 | 8 | 6/6 | 6 |
| Optional Pseudodragon, weak-first | 10/10 | 10/10 | 7/10 | 7/7 | 7 | 6/7 | 6 |

These are 40 linked routes, 32/37 Nightmare victories and 31 floor-three
arrivals. All ten optional-free weak-first runs arrived at Nightmare
promoted at level 30. Across the 40, Iron Golem wins against every one
of its 17 challengers; ordinary enemies, and one unmodeled floor-four
path, also block continuation. No complete campaign is established.
The optional Pseudodragon remains risky; Mage/Sorcerer Nightmare
readiness still varies by seed. These deterministic policies and seeds
do not establish population win rates or substitute for manual play.

Evidence: [rested rows](../reports/campaign_progression/2026-12-24-encounter-review-rested.csv),
[linked boss rows](../reports/campaign_progression/2026-12-24-encounter-review-linked-bosses.csv),
[linked route rows](../reports/campaign_progression/2026-12-24-encounter-review-linked-routes.csv).
See the [review tool](../tools/encounter_balance_review.py) and
[manual queue](playtest/CURRENT.md).

## Floor-three intended-tier and XP-curve investigation

The owner supplied later target levels 35 Cockatrice, 40 Wendigo, 45
Jester, 50 Iron Golem, 60 second promotion/Domingo/Red Dragon/Merzhin,
70 Cerberus and about 80 Vesperion. Optional exploration should matter
increasingly at depth. A possible level-90–95 empowered final with
ultimate equipment remains a design proposal; see the [owner targets](QUEST_STORY_INTEGRATION_DESIGN.md#campaign-level-and-optional-progression-targets).

### Earned and assumed-success income

The earlier 40 linked runs reached Wendigo at levels 31–32 and Iron
Golem at 33–34, far below the newly supplied references. The 384-row
named settlement budget (24 Human routes, two profiles, two seeds,
four checkpoints) continues the PR 141 ordinary patrol ledger. It
credits only preceding boss XP and contract settlements; optional
profile includes Spring's Reflection, A Breath Between Stones, Naivete,
Water Finds a Way, Cockatrice/Lapidation and Jester/No Laughing Matter
when completed. It assumes successful objectives and does not fund a
boss using its own rewards. No random combat income or gear purchases
are modeled in this ledger.

| Checkpoint | Target XP | Ordinary XP | Optional XP | Ordinary gap | Optional gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cockatrice (35) | 115,945 | 78,475 | 90,425 | 37,470 | 25,520 |
| Wendigo (40) | 175,688 | 78,475 | 97,275 | 97,213 | 78,413 |
| Jester (45) | 253,114 | 91,075 | 109,875 | 162,039 | 143,239 |
| Iron Golem (50) | 350,520 | 91,075 | 149,075 | 259,445 | 201,445 |

Cockatrice/Jester rows are readiness references on the ordinary path,
not battles assumed in its rewards. In PR 142's ordinary Wendigo-winning
routes, 15–49 floor-three ordinary combat victories (including return
travel) yielded 4,593–14,097 XP. This is a structural pacing gap rather
than justification for requiring hundreds of additional random fights.

### Rested intended-level control and sensitivity

An isolated staged legal build uses actual point purchases from levels
10/20/25/30 onward, current boss stats, and current shop prices.
The 5,000 and 15,000 extra starting-gold allowances are assigned, not
earned equipment. The larger allowance and encounter-local counterfactuals
test sensitivity, not shipped changes.

| Boss / level | 5,000 gold wins | Median winning turns | 15,000 gold wins |
| --- | ---: | ---: | ---: |
| Cockatrice 35 | 48/48 | 23 | — |
| Wendigo 32 (observed control) | 35/48 | 18 | — |
| Wendigo 40 | 36/48 | 14.5 | — |
| Jester 45 | 5/48 | 68 | 11/48 |
| Iron Golem 34 (observed control) | 0/48 | — | 0/48 |
| Iron Golem 50 | 4/48 | 115 | 10/48 |

Jester's form changes, silence, mana drain and repeated Gold Toss make
the encounter demanding. Restricting Gold Toss to one use worsened or
failed to improve wins (3/48 and 10/48 with the two allowances); do not
copy the Pseudodragon solution. Retain the forms and investigate their
telegraphs, durations and form-specific opportunities at attainable gear.

Iron Golem is underleveled on the linked route **and** difficult in the
intended-tier probes. Its 1,250 HP, 50% physical resistance, 100% fire
immunity, force field, Laser, Triple Strike and Goad create high
pressure; Water, Electric and Ice are weaknesses. Disabling its one-time
recovery phase for the diagnostic raises wins to 10/48 and 15/48,
insufficient on its own. Retain the actual encounter pending a targeted
counterplay proposal; most failures leave substantial enemy HP. Review
separate attack/defensive windows and economy rather than a blanket nerf.
The 624 retained unique rested cases had seven turn caps, zero invalid
intents (repeated baseline runs deduplicated).

One initial Cockatrice trial exposed a real engine defect: Monk Delayed
Reaction's owner damage log was parsed as a Crusader shield explosion,
also damaging the opponent and leaving no valid target. Status recovery
now emits the actual transient shield-expiry amount; pre-turn consumes
it once and stops requesting actions after the last opponent dies. Poison,
bleed and other owner-damage messages no longer affect the opponent.
This is a correctness fix, not intentional balance tuning. Historical
results remain historical; the results above are after the fix.

### Fresh continuous routes and floor-four key regression

Five lineages, two seeds each, weak-first normal and optional Cockatrice
routes, using the same character/resource history and review policy:

| Route | Nightmare | Floor 3 | Cockatrice | Wendigo | Floor 4 | Iron Golem |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ordinary (10) | 8/10 | 8 | skipped | 7/7 | 7 | 0/5 |
| Optional Cockatrice (10) | 8/10 | 8 | 6/7 | 5/5 | 5 | 0/5 |

Normal Wendigo attempts are level 31 (85,653–86,383 XP); optional
Cockatrice attempts are level 31 (86,271–87,210 XP); optional Wendigo
attempts are level 32 (94,216–94,840 XP). All Iron Golem attempts are
level 33–34. Ordinary monsters still cause some defeats, and one optional
route capped at Xorn. The ordinary route has 7 relic-three settlements,
5 Iron Golem failures, 2 Nightmare failures and 3 ordinary-enemy failures.
Neither route establishes campaign completion. The optional study does
not yet walk the Funhouse or Cambion.

Recreated the PR 142 Templar seed-42 contracts route: its one remaining
Old Key was spent at (7,19,3), leaving the required (10,0,3) door locked.
A geometry-only key-budget check proves the known ascent-to-descent path
requires both unopened doors; no modeled path with one key exists given
the prior open doors. Added one guaranteed Old Key in the existing
quartermaster locker after **The Power of Elysia Compels You!** settles,
with explicit priest guidance. It is a one-time milestone, independent
of random loot; retrieve it before descending and reserve both keys.
No legacy migration, repeated key deposits, door removals or new save
fields. The exact Templar regression now opens both doors and reaches
Iron Golem (defeat); the 21st linked route records that result. Spending
keys on optional routes is still a player choice, and the key supply is
not renewable. A geometric budget option now lets the tool identify
future multi-door shortages without changing historical route choices.

### Compare XP scale before adding large quest rewards

Current per-level XP increments grow quadratically; cumulative XP is
roughly cubic. The candidate curves leave levels 1–30 (XP 71,587 at
promotion) exactly unchanged. They multiply **marginal** XP, not total
XP, for levels after 30. The staged example uses 35% of the current
increment to level 60, 75% from 60 to 80 and 100% thereafter. This is a
counterfactual, not a changed runtime curve.

| Target | Current XP | Half after 30 | 35% after 30 | Staged |
| --- | ---: | ---: | ---: | ---: |
| 35 | 115,945 | 93,765 | 87,113 | 87,113 |
| 40 | 175,688 | 123,636 | 108,023 | 108,023 |
| 45 | 253,114 | 162,349 | 135,122 | 135,122 |
| 50 | 350,520 | 211,052 | 169,213 | 169,213 |
| 60 | 614,458 | 343,020 | 261,590 | 261,590 |
| 70 | 985,877 | 528,729 | 391,587 | 540,154 |
| 80 | 1,483,143 | 777,361 | 565,630 | 913,105 |
| 90 | 2,124,633 | 1,098,108 | 790,152 | 1,554,595 |
| 95 | 2,505,204 | 1,288,392 | 923,353 | 1,935,166 |

The 35% middle-game candidate yields optional named levels 35/37/40/47
at Cockatrice/Wendigo/Jester/Iron Golem, versus the desired 35/40/45/50.
Remaining gaps (0 / 10,748 / 25,247 / 20,138 XP) are far more practical
for exploration, contracts and authored content. Ordinary-only gaps
remain larger (29,548 before Wendigo, 78,138 before Iron Golem), consistent
with optional exploration becoming more relevant. These are not earned
linked runs with a new curve.

A later illustrative ledger starts with each pre-Iron budget, adds Iron
Golem/Joffrey/Liora settlements, optionally assumes Incubus, Chalice and
Merzhin before Domingo, then Domingo, four Polaris golems, Red Dragon,
Cerberus and the current 452,000 Holy Relics XP. The optional sequence
needs full accessibility and real combat verification; Merzhin's own
reward is excluded before his level-60 reference. At the existing curve,
ordinary/optional final XP totals of 1,083,075/1,328,075 imply level
72/77 before unmodeled exploration. A flat 35% curve would cap both at
100, while the staged candidate implies 82/86. Thus do not compress
the entire late curve without retuning or redistributing Holy Relics
and other major rewards. The staged middle-game curve is worth a
matched continuous test, with late progression designed separately.
No curve or later boss tuning is applied in this PR.

Evidence: [budget](../reports/campaign_progression/2026-12-24-floor-three-review-budget.csv),
[rested](../reports/campaign_progression/2026-12-24-floor-three-review-rested.csv),
[linked routes](../reports/campaign_progression/2026-12-24-floor-three-review-linked-routes.csv),
[linked bosses](../reports/campaign_progression/2026-12-24-floor-three-review-linked-bosses.csv),
[curve](../reports/campaign_progression/2026-12-24-floor-three-review-curve.csv).
Reproduce via [tool guide](../tools/README.md#floor-three-intended-tier-and-xp-curve-review).

## Post-promotion XP curve and reward pacing

PR 143 is the baseline. The owner requested implementation of the next phase,
retaining early progression and valuing optional exploration more at depth.
The runtime now implements the previously compared staged **marginal** curve.
The original rounded cost for each advance from levels 30–59 is multiplied
by 0.35, from 60–79 by 0.75, and from 80–99 by 1.0, then rounded.
All advances through level 30 remain exactly unchanged. These are intentional
pace changes at promotion/endgame boundaries, not a smooth global multiplier.

| Level | Pre-revision cumulative XP | Live XP |
| --- | ---: | ---: |
| 30 | 71,587 | 71,587 |
| 35 | 115,945 | 87,113 |
| 40 | 175,688 | 108,023 |
| 45 | 253,114 | 135,122 |
| 50 | 350,520 | 169,213 |
| 60 | 614,458 | 261,590 |
| 70 | 985,877 | 540,154 |
| 80 | 1,483,143 | 913,105 |
| 90 | 2,124,633 | 1,554,595 |
| 95 | 2,505,204 | 1,935,166 |

The cap, individual growth rolls, points, actual promotion purchases and
prerequisites remain unchanged. Existing saved quest definitions and XP
may reflect the previous economy; start a new campaign to evaluate this
revision. No compatibility curve or save migration has been introduced.

### Existing one-time quest rewards

| Settlement | Previous XP | Revised XP | Purpose |
| --- | ---: | ---: | --- |
| Ignis Equus | 4,200 | 8,200 | After Nightmare, before floor three |
| Lapidation | 3,000 | 10,000 | Optional Cockatrice before Wendigo |
| The Power of Elysia Compels You! | 6,000 | 22,000 | After Wendigo, before floor four |
| Immovable Object | 20,000 | 45,000 | After Iron Golem, toward second promotion |
| A Bad Dream | 3,500 | 13,500 | After Joffrey's discovery |
| Something to Cry About | 5,000 | 20,000 | Liora/Tavin rescue settled before Domingo |
| In the Day of Our Lord | 50,000 | 15,000 | Reduce excess after Domingo |
| Dracarys | 25,000 | 60,000 | Shift toward Cerberus readiness |
| Hotter Than Hades | 150,000 | 100,000 | Reduce late concentration |
| The Wizard's Folly | 50,000 | 25,000 | Optional Merzhin still has substantial boss XP |
| The Holy Relics | 452,000 | 165,000 | Retain major reward at sixth-relic settlement |

The changed quest package is 483,700 XP, down from 768,700 XP;
this is a redistribution **and** a deliberate scale contraction, not a
zero-sum transfer. All four patrol reports and Uncertain Reports retain
their original rewards, all enemy XP is unchanged, and no quest,
item, gold or narrative requirement has changed. The Jester's own
22,000 XP and 15,000-XP settlement remain distinct optional rewards.

### Named-budget projection

The ordinary profile skips optional rewards altogether. The optional
profile assumes the existing Spring quests and Grotto, Cockatrice,
Jester, Incubus and Golden Chalice. Merzhin is either skipped, attempted
before Domingo or deferred until after Red Dragon. No boss's own victory
or settlement funds its pre-fight checkpoint; no random fighting,
assigned XP, or new quest content is counted. The ordinary projection
now places Iron Golem before Joffrey/Liora/Domingo to match the actual
linked itinerary. The Funhouse teleporter at (11,0,4) is geometrically
reachable from (10,0,4) without crossing Iron Golem, but its tokens,
keys and fights are not modeled by this ledger. The Chalice/Cambion
route remains conditional on actual accessibility.

All 24 Human class routes × two seeds give identical XP amounts in the
2,016 checkpoint rows (including skipped/empowered references).

| Pre-fight checkpoint | Target | Ordinary XP / level | Optional XP / level (skip Merzhin) |
| --- | ---: | --- | --- |
| Cockatrice | 35 | Skipped | 94,425 / 36 |
| Wendigo | 40 | 82,475 / 33 | 108,275 / 40 |
| Jester | 45 | Skipped | 136,875 / 45 |
| Iron Golem | 50 | 111,075 / 40 | 176,075 / 50 |
| Domingo | 60 | 204,075 / 54 | 316,075 / 62 |
| Red Dragon | 60 | 291,075 / 61 | 403,075 / 65 |
| Cerberus | 70 | 431,075 / 66 | 543,075 / 70 |
| Vesperion reference | 80 | 816,075 / 77 | 928,075 / 80 |

Merzhin first is level 62 (316,075 XP), then Domingo 66, Red Dragon 69,
Cerberus 73 and Vesperion 82 (1,043,075 XP).
If Merzhin is instead deferred until after Red Dragon, its approach is
already level 70; the final XP is the same. This is ordering sensitivity,
not a prescribed itinerary. Prefer verifying an accessible Cambion/Chalice
approach around the second promotion, not requiring Merzhin as a gate.
The sparse ordinary route requires about 25,548 further XP for Wendigo,
58,138 for Iron Golem, 57,515 for Domingo, 109,079 for Cerberus and
97,030 for Vesperion; expansion and ordinary encounters should address
these gaps without requiring a specific optional boss. The empowered
90–95 final remains unimplemented. Full optional named XP leaves
511,520 / 892,091 XP to those levels; no existing reward grants that
power automatically.

### Fresh continuous routes

Same five representative Human lineages, two seeds, weak-first exploration
and review preparation as PR 143. The third profile explores the existing
Watchpost and Rootbound Grotto as well as optional Cockatrice. It does
not include the Spring settlements or Funhouse. No XP was granted outside
real earned kills/rewards; the itinerary still models known quest
acceptance/dialogue boundaries rather than a manual run.

| Route | Minotaur | Barghest | Nightmare | Cockatrice | Wendigo | Iron Golem |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ordinary (10) | 10/10 | 10/10 | 7/10 | skipped | 5/6 | 0/5 |
| Cockatrice (10) | 10/10 | 10/10 | 7/10 | 6/6 | 5/5 | 0/5 |
| Instances + Cockatrice (10) | 10/10 | 10/10 | 10/10 | 8/8 | 7/7 | 0/7 |

Observed levels before Wendigo: ordinary 35, Cockatrice 39,
instances 42; Iron Golem: ordinary 42–43, Cockatrice 45, instances 47.
The linked XP gaps to level 50 are 44,582–46,933, 31,961–32,929, and
17,983–19,356 respectively, a practical budget for alternative authored
progression opportunities rather than six-figure reward inflation.
Compared with PR 143, the original two routes now approach Iron Golem
about 9–12 levels higher but still win none. Three Iron Golem attempts
time out, with zero invalid intents across all runs. One additional
Templar seed-42 contracts replay reaches Wendigo at level 35 and loses;
it does not reproduce the prior key recovery at Iron Golem. Existing
key regression tests remain the evidence for that fix.
Optional exploration is consequential and does not guarantee victory.
Do not interpret these results as complete campaign verification:
the Jester, Iron Golem and later real route require subsequent work.

Evidence: [budget](../reports/campaign_progression/2026-12-24-post-promotion-budget.csv),
[curve](../reports/campaign_progression/2026-12-24-post-promotion-curve.csv),
[pacing](../reports/campaign_progression/2026-12-24-post-promotion-pacing.csv),
[linked routes](../reports/campaign_progression/2026-12-24-post-promotion-linked-routes.csv),
[linked bosses](../reports/campaign_progression/2026-12-24-post-promotion-linked-bosses.csv).
Reproduce via the [tool guide](../tools/README.md#post-promotion-xp-pacing).

## Middle-floor optional expansion

The owner approved Hollow Conservatory (floor three) and Silent Foundry
(floor four) after PR 144. The two one-time quest settlements total
30,500 XP, two Great Health Potions and one Elixir; local guard kills add
normal combat XP and loot. The XP curve, existing quest rewards, enemy
stats and main campaign gates are unchanged. Neither instance requires
the Funhouse, a key or a level gate.

### Named-budget projection

The 24 Human class routes and seeds 42/1337 contribute 576 rows across
three expansion profiles and four milestones. Named-only income and
assumed-success rewards are not combat wins.

| Profile | Wendigo level | Iron Golem level |
| --- | ---: | ---: |
| Ordinary + both new instances | 36 | 46 |
| Existing optional budget + both new instances, no Jester | 42 | 49–50 |
| Existing optional budget + both new instances, with Jester | 42 | 54 |

The no-Jester optional projection is at level 50 in 21/48 snapshots; the
remaining 27 are within 213 XP of the threshold. Sparse ordinary named
income is still below the intended benchmarks, as expected when deeper
optional exploration matters. Normal corridor combat can close part of
that gap, as in the linked runs.

### Fresh linked routes

Same five representative Human lineages, two seeds, review preparation
and weak-first exploration as PR 144. All new runs visit the two new
instances if reached. The third also visits Watchpost, Grotto and
Cockatrice. None visits the Funhouse or claims Spring-specific rewards.
The resource harness ends at the actual Domingo settlement; its
completion status does not mean the game has been beaten.

| Profile (10 routes each) | Nightmare | Wendigo | Iron Golem | Domingo settlement |
| --- | ---: | ---: | ---: | ---: |
| Both new instances only | 7/10 | 6/6 | 1/6 | 0 |
| Both + Cockatrice | 7/10 | 5/5 | 3/5 | 1 |
| All four instances + Cockatrice | 10/10 | 8/8 | 5/8 | 2 |

All 30 defeat Minotaur and Barghest. Before Wendigo the three groups
arrive at level 38, 41–42 and 44; before Iron Golem, 48–49, 50 and
51–52 (previously 42–43, 45 and 47 with no victories). All 20 reached
Conservatory routes settle its report once; all 19 reached Foundry routes
settle its report once. All four local encounters are won whenever
attempted. There are two timeouts and zero invalid intents. Three routes
complete the itinerary: Templar seed 1337 (level 63), Beast Master seed
42 (level 64) and Grandmaster of Arms seed 42 (level 64). The latter two
reach Domingo at level 61; the Templar reaches him at 60. Ordinary
War Turtle, Antlion, Brain Gorger, Warforged and Xorn remain blockers
for some routes; the successful routes do not establish general readiness.
The first profile was measured before the unrelated Behemoth typed-result
fix; it contained no terminal crash, and the other two use the correction.

The deeper checks uncovered Behemoth's Meteor death-effect incorrectly
concatenating a typed CombatResult to a string; its existing effect now
uses the textual result without changing chance or damage. SDL scripts
exercise the entrance, record, release interaction and return; the
Foundry replay seeds the prior guard/record prerequisites. These are
presentation checks, not standalone combat readiness results.

Evidence: [budget](../reports/campaign_progression/2026-12-24-middle-instances-budget.csv),
[linked routes](../reports/campaign_progression/2026-12-24-middle-instances-linked-routes.csv),
[linked battles](../reports/campaign_progression/2026-12-24-middle-instances-linked-bosses.csv),
[settlements](../reports/campaign_progression/2026-12-24-middle-instances-settlements.csv).
At the end of that expansion, Jester and Iron Golem encounter-specific counterplay, ordinary attrition,
Cambion access and a full linked route through the finale remain outstanding.

## Jester and Iron Golem counterplay

After PR 145 and the owner's large-display merge (PR 146), the latest
master tree was verified before the encounter-specific work. Owner
benchmarks remain optional Jester at 45 and mandatory Iron Golem at 50;
neither is a hard level gate. The XP curve, rewards, story gates, Funhouse
tokens and exit, shared damage coefficients and equipment catalog are
unchanged.

### Fixed-budget rested comparison

Same 24 Human promotion paths, seeds 42/1337, actual public shops,
5,000 assigned additional gold and the unchanged review policy. These are
matched case outcomes, not player win probabilities or earned funding.
The baseline was rerun on master; trial 1 introduced active-owner phases
and locally bounded control/healing; trial 2 additionally reduced Jester's
charisma from 99 to 70 (still high) and limited Regen to once per encounter.

| Encounter / level | Before | Trial 1 | Final | Median remaining enemy HP before → final (all cases) |
| --- | ---: | ---: | ---: | ---: |
| Jester / 45 | 5/48 | 16/48 | 21/48 | 704.5 → 209.5 |
| Iron Golem / 50 | 4/48 | 38/48 | 38/48 | 847 → 0 |
| Iron Golem / 34 (underlevel control) | 0/48 | 4/48 | 4/48 | 1,188 → 548 |

Median **winning** turns were 68 → 90 for Jester and 115 → 74.5 for
Iron Golem. The former includes more previously losing builds, so this
does not show that identical successful fights lengthened by 22 turns.
There were three pre-change level-50 Iron Golem timeouts, none in either
final intended-tier sample, and no invalid intents. Four underlevel
Iron Golem timeouts remain; level 34 is not a design target. The retry
rules and telegraphs are described in
[combat balance design gates](COMBAT_BALANCE_DESIGN_GATES.md#floor-threefour-intended-tier-follow-up).
The diagnostic does not play every class optimally; in particular the
sampled Wizard routes still struggle and several routes win neither
seed. Manual class-specific counterplay remains necessary.

### Earned-resource continuity

Repeat the same five lineages, two seeds, weak-first exploration,
review preparation and three profiles from PR 145. No additional gold,
level or inventory is injected into these linked runs.

| Profile (10 routes each) | Nightmare | Wendigo | Iron Golem before → after | Domingo settlement before → after |
| --- | ---: | ---: | ---: | ---: |
| Both new instances only | 7/10 | 6/6 | 1/6 → 6/6 | 0 → 2 |
| Both + Cockatrice | 7/10 | 5/5 | 3/5 → 5/5 | 1 → 1 |
| All four instances + Cockatrice | 10/10 | 8/8 | 5/8 → 8/8 | 2 → 4 |

All 19 reached Iron Golems were defeated, at the same arrival levels
48–49, 50 and 51–52 respectively. Seven of 30 finish the Domingo
settlement, versus three previously. All 30 still defeat Minotaur and
Barghest. Ordinary enemies including War Turtle, Antlion, Brain Gorger,
Unicorn, Behemoth, Giant, Warforged and Xorn, and some Nightmare fights,
remain stopping points. Two ordinary encounters timed out and no
invalid intents were recorded. No result establishes finale readiness.

The additional `patrols-cockatrice-jester` route now actually visits the
authored teleporter, walks the Funhouse including random encounters and
disorienting walls, fights genuine scaling Mimics, earns four tokens
through unique unopened chests, respects the gate, defeats Jester if
able, uses the real victory exit, and turns in No Laughing Matter before
resuming Iron Golem. No free dungeon rest, tokens, keys, or completion
flags are injected into these runs. The itinerary models known-map
navigation, not blind exploration.

| Funhouse profile | Entered | Mimic victories / attempts inside | Jester victories / attempts | Iron Golem | Domingo settlement |
| --- | ---: | ---: | ---: | ---: | ---: |
| All four instances + Cockatrice (10) | 8 | 21/25 | 3/4 | 3/3 | 1 |
| Watchpost/Grotto + Cockatrice (4, Ninja/Grandmaster) | 3 | 4/7 | 0/0 | 0/0 | 0 |

The first group reached Jester at levels 52–53; the second entered at
47 and every entrant fell to a token Mimic before reaching Jester.
Across both profiles 7 of 11 entrants died to a Mimic, one died to Jester,
and three defeated him and settled the optional quest; all three continued
past Iron Golem. The losing Jester attempt started at 107/583 HP. This
makes Funhouse-specific attrition and scaling Mimic counterplay a separate
priority; do not infer that level 45 is currently sufficient for an
earned full Funhouse clear from the rested probe. There were no injected
tokens or direct boss-room fixtures in these linked results. The isolated
high-level test fixture separately exercises the complete token/exit/quest
contract without treating its artificially strong character as readiness
evidence.

### Reproduction and evidence

```bash
./.venv/bin/python -m tools.floor_three_readiness --enemy Jester --enemy "Iron Golem" --allowance 5000 --workers 4 --output-dir tmp/jester-iron/rested
./.venv/bin/python -m tools.campaign_resources --profile expanded-instances --pacing patrols-cockatrice-jester --preparation review --route Ninja --route Templar --route Wizard --route "Beast Master" --route "Grandmaster of Arms" --output tmp/jester-iron/funhouse.json --summary tmp/jester-iron/funhouse.csv
```

The SDL `jester-masks` and `iron-golem-vents` fixtures verify actual combat
input, warning and phase transition. The Jester sprite changes and both
bosses receive persistent current-phase labels without changing their
canonical enemy names. Iron Golem uses its existing shield-bearing art;
the label/log, not an altered image, describe when the field is disabled.
These artificial high-HP fixtures verify presentation, not balance.

Evidence: [rested](../reports/campaign_progression/2026-12-24-jester-iron-rested.csv),
[linked routes](../reports/campaign_progression/2026-12-24-jester-iron-linked-routes.csv),
[battle receipts](../reports/campaign_progression/2026-12-24-jester-iron-linked-bosses.csv),
[token, exit and quest receipts](../reports/campaign_progression/2026-12-24-jester-iron-settlements.csv).
Next investigate Funhouse Mimic and ordinary floor-three/five attrition,
then extend the linked route through Cambion, second promotion and the
remaining campaign. The optional empowered finale remains deferred.

## Funhouse token Mimic attrition and ordinary encounter diagnosis

Baseline: PR 147, `63e6d3d08bc39da51d05ff1134ef6ba24fc53f39`.
The token-chest variant now has a floor-four minimum, tier-five maximum,
one attempt at each special, and bounded Lick/Slot Machine pair effects
(see the [combat contract](COMBAT_BALANCE_DESIGN_GATES.md#funhouse-token-mimics)).
The token is guaranteed on a genuine victory even if random chest loot is
empty. The four distinct chests, gate, navigation, no-free-rest requirement,
Jester's mechanics, rewards and progression targets are unchanged.

### Matched results

Rested probes stage each of the 24 three-class paths at levels 45 and 52
with the same 5,000-gold shopping allowance and preparation, actual
Funhouse location, and two battle seeds (42 and 1337); only the Mimic
profile changes. This is an isolated fight, not an earned build or a
complete Funhouse clear.

| Level | Former token profile | New token profile |
| --- | ---: | ---: |
| 45 | 31/48 | 46/48 |
| 52 | 28/48 | 46/48 |

The linked comparison instead uses the same 44 itineraries, review
policy, route seeds, real inventory/XP/reward settlement and actual
dungeon geometry as the PR 147 repeat: Ninja, Templar, Wizard, Beast
Master, Grandmaster of Arms; two seeds; three non-Funhouse profiles;
ten all-instances Funhouse cases and four early-instances Funhouse
cases (Ninja/Grandmaster). No injected resources, free dungeon healing,
boss completion, or diagnostic wins can advance the original run.

| Optional profile | Entered (before / after) | Mimic wins / attempts (before → after) | Jester wins / attempts (before → after) | Iron Golem wins (before → after) | Domingo settlements (before → after) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Expanded instances | 8 / 8 | 21/25 → 32/32 | 3/4 → 6/8 | 3 → 6 | 1 → 3 |
| Early instances | 3 / 3 | 4/7 → 12/12 | 0/0 → 0/3 | 0 → 0 | 0 → 0 |
| Total | 11 / 11 | 25/32 → 44/44 | 3/4 → 6/11 | 3 → 6 | 1 → 3 |

All 30 non-Funhouse route summary records are identical across the two
runs, including XP/gold/level, settlement, final resource state fields,
wins, failure, invalid intents and timeouts. Overall Domingo settlements
increase from 8/44 to 10/44. All eleven entrants earn four tokens and
reach Jester; only six defeat him. The early-instances group reaches
Jester at level 48 and all three lose, so a level-45 full-detour victory
is **not** established. No benchmark, mandatory progression XP or
ordinary enemy profile was retuned. There is no evidence yet for the
ordinary ending, nor for all classes in the linked detour.

### Matched ordinary failures

For selected terminal ordinary fights, the original prebattle build,
equipment, inventory, enemy and battle seed are copied. Restore only HP
and MP in the rested replay; independently probe legal, owned status cures
and learned Cleanse. A separate action-economy policy avoids reflected
spells when practical, prices charged attacks by turn cost, compares
weapon-scaled spells using weapon damage, and considers dispelling or
waiting out Ice Block. These are opt-in diagnostics, not the production
enemy AI or linked-route policy. An informed prebattle gear sensitivity
uses only class-legal carried alternatives against immunity/absorption
or petrifying gaze. It is not evidence that the player can swap gear
midfight or that the linked preparation policy discovers the counter.

| Ordinary terminal enemy | Full-HP/MP wins / sampled failures |
| --- | ---: |
| Antlion | 2/2 |
| Behemoth | 1/1 |
| Beholder | 0/2 |
| Brain Gorger | 0/7 |
| Giant | 1/1 |
| Lich | 0/1 |
| Unicorn | 1/1 |
| War Turtle | 4/4 |
| Warforged | 1/1 |
| Xorn | 0/2 |
| Earth Myrmidon (separate tactical repeat) | 0/1 |

Status telemetry reflects recorded effects, not a complete audit of every
status tick. These are **observations**, not independent samples: route forks may
repeat the same encounter/build/seed. Ten of the 22 original failure
observations turn into victories with HP/MP alone. Cures alone do not
resolve the terminal failures. In representative exact-resource repeats:

- Wizard, War Turtle: the action-economy policy wins without additional
  resources, principally by avoiding reflected spells. Resting also wins
  with the original policy; both resource and decision limitations matter.
- Grandmaster, Xorn: Earth Hammer versus Earth immunity stalls even
  rested. Equipping the already-owned Spike Maul before the copied
  battle wins, with 517/517 HP. Templar, Earth Myrmidon: Earth Hammer
  versus Earth absorption stalls; owned Mace wins with 844/920 HP.
  Do not reduce these enemies' elemental identity to fix gear selection.
- Templar, Warforged and Wizard, Antlion: rested review wins, but the
  exact-resource tactical replay does not. This is evidence for examining
  expedition preparation/attrition, not proof that the enemy needs a nerf.
- Beast Master, Beholder: owned Gorgon Pendant does not resolve the
  defeat (enemy has 12 HP left). Templar also loses when rested.
  Brain Gorger remains a blocker across seven linked observations; a
  Grandmaster action-economy replay reduces its remaining HP from 443
  to 248 without winning. Lich resists the single rested replay.
  These warrant targeted broader rested/earned tests and counterplay
  investigation, not a blanket HP/damage reduction.

### Reproduction and evidence

```bash
./.venv/bin/python -m tools.mid_campaign_readiness --workers 4 --output-dir tmp/mid/rested
./.venv/bin/python -m tools.mid_campaign_readiness --linked --workers 4 --output-dir tmp/mid/linked
./.venv/bin/python -m tools.mid_campaign_readiness --tactical-subset --workers 4 --output-dir tmp/mid/tactics
./.venv/bin/python -m tools.mid_campaign_readiness --gear-subset --workers 3 --output-dir tmp/mid/gear
```

Baseline linked evidence was reproduced on PR 147 runtime with diagnostic
instrumentation only, before the token profile was changed; the rested
control uses the original ordinary Mimic profile. The candidate's
44-case comparison was captured before adding the optional action-economy
and gear replays; these were measured in separate selected repeat runs
and never feed rewards back into any linked run. JSON reports contain
full receipts and traces; the compact committed evidence includes
[rested](../reports/campaign_progression/2026-12-24-funhouse-mimic-rested.csv),
[linked routes](../reports/campaign_progression/2026-12-24-funhouse-mimic-linked-routes.csv),
[linked battles](../reports/campaign_progression/2026-12-24-funhouse-mimic-linked-battles.csv),
[token and settlement receipts](../reports/campaign_progression/2026-12-24-funhouse-mimic-settlements.csv),
and [copied-battle replays](../reports/campaign_progression/2026-12-24-funhouse-mimic-matched-replays.csv).
Next: improve review-policy gear/counterplay preparation through earned
routes, then investigate Brain Gorger, Beholder and Lich against broader
class/seed coverage. Extend the linked itinerary through Cambion, second
promotion and the ordinary ending. Manual Funhouse playtest remains open.

## Earned mid-campaign equipment and tactical preparation

Baseline: merged PR 148, master `3825c06`. The freshly reproduced 44
historical review itineraries match every field in the previously
committed route summaries. The same initial class paths, seeds,
travel budgets, settlement rules, optional profiles and benchmarks
are retained. No levels, XP rewards, ordinary enemy health/damage,
Funhouse tokens, keys, or recovery were injected into the linked run.

### Preparation policy and scope

The previous review mode remains the comparison policy. The new modes
are intentionally **opt-in**, not production player automation:

- `tactical`: after actual Nightmare victory, ordinary random encounters
  use the prepared review policy. Named encounters, instances and chest
  battles keep their historical action policy.
- `equipment`: retains historical actions, using carried class-legal
  regional fallbacks before a travel step in known mixed regions. The
  floor-two Xorn makes Earth risky; floors four and five have the six
  elemental Myrmidons. The gear selection does not see the next random
  enemy or exploit its seed. For a known authored encounter the carried
  town loadout may be restored when legal and not element-immune. Caster
  spell-rating equipment is preserved by the existing caster rubric.
  Town preparation for ordinary exploration can prefer affordable
  non-risky weapon configurations.
- `prepared`: both of the above plus one each of useful visible
  status cures and (where appropriate and affordable) a Dispel Scroll
  from real public stock. Additional spending is capped at 20% of
  remaining earned gold after normal preparation; no dungeon purchases
  or forced rest.

The new tactical policy retains the previous reflection, charge-cost,
weapon-spell, Dispel and Ice Block diagnostic decisions, accounts for
elemental weapon immunity/absorption separately from physical resistance,
prioritizes an openly guardable attack except an imminent Doom countdown,
and may use an already-owned Dispel Scroll against a visible shield.
The policy selects intents; the game owns all resolution, legal actions,
item charges, rewards and recovery. These scores are heuristics.
An initial pilot activated at character level 30 and across named
battles; it produced regressions (including Nightmare). It was discarded
in favor of the post-Nightmare ordinary-only boundary, not presented as
a readiness improvement.

### Broad rested ordinary encounters

Each of 24 promotion paths is independently staged at levels 55 and
60, using identical fixed 5,000-gold additional shopping allowances,
legal build and equipment, an actual floor-five ordinary tile, and
seeds 42 and 1337. Only the action policy changes within each pair.
These are **fixed-budget probes**, not continuous earned builds. Neither
mode's copied rewards or consumables enter linked routes.

| Enemy | Level | Historical review | Prepared review |
| --- | ---: | ---: | ---: |
| Brain Gorger | 55 | 10/48 | 11/48 |
| Brain Gorger | 60 | 20/48 | 21/48 |
| Beholder | 55 | 10/48 | 9/48 |
| Beholder | 60 | 17/48 | 16/48 |
| Lich | 55 | 11/48 | 11/48 |
| Lich | 60 | 17/48 | 17/48 |
| All | | 85/288 | 85/288 |

All 576 primary probes record zero invalid intents. Shared seeds correlate
the paths strongly: every Beholder probe at seed 42 (24 paths × two
levels, per policy) ends before the player can act, with the enemy's
first Disintegrate. Full-health/MP preparation and a better action
heuristic cannot intervene before that action. Disintegrate's existing
instant-death contest bypasses Reflect and Mana Shield; Death resistance
protects against the instant-death portion, not the fallback damage.
Dharma Pendant is below the 0.4 rarity floor of public stock (see the
earlier equipment/quest investigation); it cannot be assumed available
through ordinary shopping. This is not a recommendation to inject it.
Gorgon Pendant targets Stone, not instant death.

For Brain Gorger, all 64 prepared-policy losses record Fear and the
median remaining enemy HP on losses is 66% at level 55 and 58.8% at
level 60. Fear forfeits player opportunities, and Brain Gorge plus
Mana Shield adds pressure. For Lich, all 68 prepared-policy losses
record Fear and 57 record Ice Block; the historical and prepared
policies both fail all 48 seed-1337 Lich fights. These are correlated
observations, not independent probabilities. Action traces and recorded effects do not by themselves establish the
cause of every death.
This supports investigating control cadence and meaningful counterplay,
not indiscriminately reducing health/damage.

The supplementary study uses four preselected additional seeds (7,
17, 101, 2026), two levels, the five linked class paths and all three
enemies. Review wins 45/120; prepared review wins 41/120. Thus the
new action heuristic is not a general win-rate improvement. It remains
an opt-in screen to test concrete policy limitations.

### Combat lifecycle defect discovered by the earned pilot

The first and narrowed linked pilots reached an unhandled
`RuntimeError: Actor cycle has no valid actors` at post-turn advancement.
A focused reproduction verifies two independent correctness failures:
Behemoth's death Meteor was evaluated twice (generic post-action
special and explicit death-special paths), and simultaneous terminal
death could still ask the scheduler for a new opportunity. Both
regressions fail on master and pass with the correction. The late-death
path still receives its one death reaction. The 60% chance and authored
damage remain unchanged; no victory rewards are granted on defeat.
The empty-actors invariant still raises in a live battle. Pygame's
singleton direct-lethal branch can bypass post-turn processing entirely;
that parity issue is tracked separately in the manual queue, not
claimed resolved by the headless correction.


### Continuous earned-resource comparison

The 44-case prepared run uses the corrected core, with zero invalid
intents. For attribution, replayed the 14 historical itineraries
which fought Behemoth; the other 30 retain their original control
results (no Behemoth reaction or terminal scheduler failure). This
combined corrected-review benchmark is not a fresh 44-case core-only
run. Four of those 14 change their stopping point, but aggregate
milestone, timeout and completion counts remain the same.

| Metric | PR 148 control | Combined corrected review | Prepared |
| --- | ---: | ---: | ---: |
| Nightmare wins | 38 | 38 | 38 |
| Wendigo wins | 30 | 30 | 32 |
| Iron Golem wins | 25 | 25 | 23 |
| Four-token Mimic wins | 44 | 44 | 48 |
| Jester reaches / wins | 11 / 6 | 11 / 6 | 12 / 4 |
| Domingo settlements | 10 | 10 | 12 |
| Timeouts | 4 | 4 | 1 |
| Invalid intents | 0 | 0 | 0 |

The new route policy eliminates the two historical Xorn timeouts.
It also introduces two Wendigo defeats and one Iron Golem defeat;
overall downstream survival is not uniform. All 12 Funhouse entrants
collect four tokens; eight lose to Jester. The Funhouse remains a
challenge, not a mandatory success condition. The 12 settlements
demonstrate progress through Domingo, not completion of the campaign.

To isolate the gear contribution, the three previously flagged routes
were replayed with historical combat actions and earned equipment only:

| Path / seed / itinerary | Combined corrected review | Equipment only |
| --- | --- | --- |
| Grandmaster of Arms / 42 / expanded Cockatrice | Xorn timeout | Lich defeat |
| Templar / 42 / expanded-instances Funhouse | Earth Myrmidon timeout | Brain Gorger defeat |
| Beast Master / 1337 / expanded-instances Funhouse | Beholder defeat | Beholder defeat |

The first two use a carried Spike Maul and Mace respectively in place
of the Earth Hammer before exposed travel; receipts show no change in
gold or XP at the equipment switch. These are demonstrated loadout
limitations, not justification for weakening Xorn or Earth Myrmidon.
The combined preparation run changes the Templar route earlier (Wendigo
defeat), so the equipment-only result matters for attribution.

Copied, rested exact-context replays with the prepared policy defeat
the terminal War Turtle (2/2), Antlion (2/2), Behemoth (2/2) and Giant
(1/1) from prepared routes. Brain Gorger (0/7) and Beholder (0/1)
remain failures. Such replays isolate resource pressure but cannot
establish human solvability. Together with the broad probes, they
support a next slice of encounter-specific counterplay for Brain
Gorger, Beholder and Lich (first-action lethality and repeated control),
not a wholesale enemy-stat or XP change. Preserve the equipment-only
mode as a distinct experimental control; do not promote the combined
policy to the default on this mixed evidence.

### Evidence and reproduction

The [route summaries](../reports/campaign_progression/2026-12-24-earned-preparation-linked-routes.csv),
[selected battle receipts](../reports/campaign_progression/2026-12-24-earned-preparation-linked-battles.csv),
[gear ledger](../reports/campaign_progression/2026-12-24-earned-preparation-gear-ledger.csv),
[copied replays](../reports/campaign_progression/2026-12-24-earned-preparation-replays.csv),
[primary rested matrix](../reports/campaign_progression/2026-12-24-earned-preparation-rested.csv)
and [supplementary rested matrix](../reports/campaign_progression/2026-12-24-earned-preparation-rested-additional.csv)
contain comparison cohorts, seeds and outcomes. Selected battle
receipts omit action/status counts for non-target victories to limit
report size; raw runner JSON retains full events.

```bash
# Reproduce the historical control on master 3825c06.
./.venv/bin/python -m tools.mid_campaign_readiness --linked --workers 5 --output-dir tmp/earned/control
# On the revised checkout:
./.venv/bin/python -m tools.mid_campaign_readiness --behemoth-subset --preparation review --workers 4 --output-dir tmp/earned/core-only
./.venv/bin/python -m tools.mid_campaign_readiness --linked --preparation prepared --workers 6 --output-dir tmp/earned/final
./.venv/bin/python -m tools.mid_campaign_readiness --gear-subset --preparation equipment --workers 3 --output-dir tmp/earned/equipment
./.venv/bin/python -m tools.mid_campaign_readiness --ordinary-rested --workers 5 --output-dir tmp/earned/rested
./.venv/bin/python -m tools.mid_campaign_readiness --ordinary-rested --ordinary-route Ninja --ordinary-route Templar --ordinary-route Wizard --ordinary-route "Beast Master" --ordinary-route "Grandmaster of Arms" --ordinary-seed 7 --ordinary-seed 17 --ordinary-seed 101 --ordinary-seed 2026 --workers 4 --output-dir tmp/earned/rested-more
```

Validation: 191 focused integration/analytics/tool tests and all 38
extended gameplay verification scenarios passed. The full coverage
suite and manual player acceptance remain outstanding.

## Mid-campaign encounter-specific counterplay

The control is merged PR 149 (`5d146a6`): all 44 repeated historical review
route summaries match the prior composite of 14 corrected-core and 30
unchanged historical cases, including outcomes, resource receipts, travel,
XP and gold. Keep the existing 44 itineraries, seeds, exploration, authored
rewards, progression thresholds and preparation modes. No additional gold,
XP, equipment or HP/MP is injected into linked routes. In particular, the
four-token Funhouse remains optional.

### Correctness and authored changes

A positive Fear duration was never decremented by the status lifecycle.
This made one successful application capable of permanently denying owner
actions for the rest of combat. The first commit (`e45d371`) independently corrects
expiration: the last active owner tick still forfeits the action; expiration
uses the normal status event, including when Fear arises during start-of-turn
processing. Indefinite Fear remains indefinite. This shared fix affects other
enemies and player-applied Fear; do not attribute changes in earlier battles
solely to the three floor-five profiles.

- **Brain Gorger:** one Terrify attempt, set to two owner ticks instead of the shared one-tick-plus-critical
  duration, no critical extension or refresh of an existing Fear; one Mana Shield
  attempt. Dispel or mana depletion permanently removes this ward for
  the current fight. Its Brain Gorge, ordinary attacks, Weaken Mind,
  elemental resistance, mana pool and shield redirection remain intact.
- **Beholder:** replace its immediate 65-MP Disintegrate with a one-attempt
  Focused Disintegrate (same cost). It commits, locks a target and warns,
  then advances on two later active enemy opportunities. A legal interrupt
  can cancel it; the scheduler interleaves player owner opportunities
  before release even against a faster Beholder. Fear can still consume
  those opportunities; see the residual linked cases below. Defend prevents the death contest and
  halves fallback damage; the blast can still kill a vulnerable character.
  Unguarded death resistance, luck and the original contest remain.
  Terrify is likewise finite; the normal Disintegrate and Terrify factories
  are unchanged for other users.
- **Lich:** one two-tick Terrify and one Ice Block recovery attempt. Ice
  Block requires HP below 35% or MP below 15%, high priority below 10%,
  and caps restoration to 15% of maximum HP and MP per owner tick (before
  the usual healing-received modifier). The persistent Reforming countdown
  signals the window. Limit Desoul to one low-priority desperation attempt
  below 35% HP; it is still an untelegraphed ordinary death contest.
  Preserve ice resistance, Phylactery, stats and reward.
- A first prepared linked repeat exposed an existing contextual-skill
  dispatch mismatch: a CombatResult was concatenated as text, aborting
  the run. Normalize the return presentation to text while preserving the
  structured result. Regression tests exercise Disruption and Upsurge;
  the aborted matrix is discarded, and the full prepared matrix is rerun.
  Neither correction is a change to automated combat-policy decisions.

### Matched rested probes

Both policies use 24 class paths, seeds 42 and 1337 and levels 55/60.
Identical staged legal builds, 5,000 added gold, purchases, gear, HP/MP
and fixed-budget setup across the three revisions are verified row by row.
This is an isolated readiness experiment, not earned-resource proof.
Each cell is victories out of 48 at that level; total per policy is 288.

| Encounter / level | Master review | Fear-only review | Candidate review | Master prepared | Fear-only prepared | Candidate prepared |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Brain Gorger 55 | 10 | 40 | 45 | 11 | 37 | 43 |
| Brain Gorger 60 | 20 | 47 | 48 | 21 | 45 | 47 |
| Beholder 55 | 10 | 16 | 47 | 9 | 14 | 47 |
| Beholder 60 | 17 | 18 | 46 | 16 | 17 | 46 |
| Lich 55 | 11 | 26 | 34 | 11 | 18 | 33 |
| Lich 60 | 17 | 39 | 41 | 17 | 39 | 41 |
| **Total / 288** | **85** | **186** | **261** | **85** | **170** | **257** |

The isolated lifetime fix materially improves Brain Gorger and Lich;
Beholder remains a clear mechanical blocker until its dedicated ray
counterplay. Five familiar class paths at four supplementary seeds
(7, 17, 101, 2026), at both levels, give 120 cases per policy:

| Encounter / 40 per policy | Master review | Candidate review | Master prepared | Candidate prepared |
| --- | ---: | ---: | ---: | ---: |
| Brain Gorger | 18 | 37 | 16 | 38 |
| Beholder | 11 | 40 | 10 | 40 |
| Lich | 16 | 33 | 15 | 34 |
| Total / 120 | 45 | 110 | 41 | 112 |

To avoid interpreting Beholder's high victory rate as proof the fight is
trivial, repeat its 96 primary ordinary review probes with only one
decision changed: Attack when that policy would Defend an active ray,
when legal. This is not a candidate default policy. All 96 setup rows
match; the review repeat matches all original outcomes and action counts
(one terminal HP differs by one point).

| Response | Level 55 / 48 | Level 60 / 48 | Total / 96 |
| --- | ---: | ---: | ---: |
| Historical warning-aware review | 47 | 46 | 93 |
| Attack through the ray | 19 | 26 | 45 |

There are no invalid intents. The review policy Defends 166 times in the
repeat and the attack-through sensitivity never Defends. The focused ray
reaches its third use (release) in 90 review and 74 attack-through fights;
early victory, interrupted charge and death can prevent release. This
demonstrates the importance of responding to the mechanic, not proof of
human ease or universal class readiness.

### Continuous earned-route repeat

Compare the fresh repeated 44 review control and the 44 prepared
results recorded for PR 149 separately; the prepared mode remains opt-in. Receipts record entry level / actual HP/MP,
gear, earned funds and actual outcomes. All victories in the ordinary
encounter table are battle receipts, not distinct characters or independent
trials; different survival changes later exposure.

| Encounter | Master review | Candidate review | Master prepared | Candidate prepared |
| --- | ---: | ---: | ---: | ---: |
| Brain Gorger | 15/23 | 26/27 | 15/22 | 28/28 |
| Beholder | 11/13 | 24/26 | 9/10 | 26/27 |
| Lich | 6/7 | 8/9 | 8/8 | 9/9 |
| Nightmare | 38/44 | 38/44 | 38/44 | 38/44 |
| Wendigo | 30/30 | 30/30 | 32/34 | 34/34 |
| Jester (optional) | 6/11 | 10/11 | 4/12 | 10/13 |
| Iron Golem | 25/25 | 29/29 | 23/24 | 30/31 |
| Domingo settlements | 10 | 20 | 12 | 21 |
| Completed itinerary (including return) | 10 | 19 | 12 | 20 |
| Timeouts | 4 | 3 | 1 | 0 |
| Invalid intents | 0 | 0 | 0 | 0 |

All 11 historical/candidate review and all 13 candidate prepared Funhouse
entrants collect exactly four tokens; three prepared encounters still lose
to Jester. One route per candidate cohort settles Domingo but exhausts the
travel budget on the return, distinct from combat defeat. Nine review
itineraries newly complete with no lost completions; nine prepared routes
newly complete, one former completion stops after Domingo. Domingo
arrival levels remain 60–63, Iron Golem 48–57, Jester 47–52 (review
48–52), Wendigo 38–44 and Nightmare 30–34. There is no XP or
level-curve change; these ranges describe reached routes, not proof that
all paths arrive at the ideal benchmark.

Terminal stops:

| Stop | Master review | Candidate review | Master prepared | Candidate prepared |
| --- | ---: | ---: | ---: | ---: |
| Brain Gorger | 8 | 1 | 7 | 0 |
| Beholder | 2 | 2 | 1 | 1 |
| Lich | 1 | 1 | 0 | 0 |
| Nightmare | 6 | 6 | 6 | 6 |
| Jester | 5 | 1 | 8 | 3 |
| Wendigo | 0 | 0 | 2 | 0 |
| Iron Golem | 0 | 0 | 1 | 1 |
| War Turtle | 4 | 4 | 2 | 2 |
| Antlion | 2 | 2 | 2 | 2 |
| Behemoth | 1 | 3 | 2 | 4 |
| Warforged (including timeout) | 2 | 1 | 0 | 3 |
| Xorn (timeout) | 2 | 2 | 0 | 0 |
| Earth Myrmidon (including timeout) | 1 | 1 | 0 | 1 |
| Giant | 0 | 0 | 1 | 0 |
| Travel budget exhausted after Domingo | 0 | 1 | 0 | 1 |

Copied, rested terminal-battle replays (no gear changes) using the actual
route's policy all defeat War Turtle (4/4 review, 2/2 prepared), Antlion
(2/2 each) and Behemoth (3/3 review, 4/4 prepared). They also defeat the
one review Brain Gorger and Lich. Beholder remains 0/2 review and 0/1
prepared, prepared Warforged 1/3, and Earth Myrmidon 0/1 each. Review Xorn
remains 0/2. These copied fights do not advance the route or grant rewards.
All three remaining linked Beholder defeats are Templar cases at the same
battle seed (3528940623), including the same itinerary under two policies.
The action traces contain Terrify, then all three ray actions, with no
intervening successful player action: Fear can consume the scheduled
response opportunities. An alternate already-owned Gorgon Pendant defeats
the two Cockatrice-route copies without restoring HP/MP (also when
rested); they kill the enemy before the ray, not by guarding it. The
remaining copy has no such eligible equipment switch. This is evidence
of a correlated control/preparation interaction, not the policy deliberately
ignoring a warning or a guarantee of an actionable response under Fear.
The three remaining primary rested Beholder losses per policy are all
Lycan paths; Lich also has class-specific outliers. Retain those cases for
targeted manual assessment instead of another general stat reduction.
Resource exhaustion, actual death-reaction mechanics and available weapon
choices must be separated from AI limitations before altering remaining
enemies. The additional Behemoth exposure occurs on deeper-travel routes without
an authored Behemoth change. Separate Pygame singleton lethal-turn parity
remains open.

### Verification and reproducibility

- [Primary rested matrix](../reports/campaign_progression/2026-12-24-mid-campaign-counterplay-rested.csv),
  including master, Fear-only and candidate.
- [Additional-seed rested matrix](../reports/campaign_progression/2026-12-24-mid-campaign-counterplay-rested-additional.csv)
  and [Beholder response sensitivity](../reports/campaign_progression/2026-12-24-mid-campaign-counterplay-ray-response.csv).
- [Linked routes](../reports/campaign_progression/2026-12-24-mid-campaign-counterplay-linked-routes.csv)
  include the original prepared cohort; [selected candidate and repeated
  control battle receipts](../reports/campaign_progression/2026-12-24-mid-campaign-counterplay-linked-battles.csv)
  and [terminal copied replays](../reports/campaign_progression/2026-12-24-mid-campaign-counterplay-linked-replays.csv)
  contain earned levels/resources and results. Original prepared receipts
  are in the prior phase's linked-battles CSV. Action counts are condensed
  to encounter-specific actions in rested rows, and omitted for most
  linked victories; raw runner files retain the full events. Only diagnostic
  battles record their replay seed directly.

```bash
# Run the primary probes on master 5d146a6, the first commit of this
# counterplay PR (Fear-only), and then the full candidate.
./.venv/bin/python -m tools.mid_campaign_readiness --ordinary-rested --workers 5 --output-dir tmp/counterplay/rested
# On full candidate, repeat the original supplementary seeds and sensitivity:
./.venv/bin/python -m tools.mid_campaign_readiness --ordinary-rested --ordinary-route Ninja --ordinary-route Templar --ordinary-route Wizard --ordinary-route "Beast Master" --ordinary-route "Grandmaster of Arms" --ordinary-seed 7 --ordinary-seed 17 --ordinary-seed 101 --ordinary-seed 2026 --workers 4 --output-dir tmp/counterplay/rested-more
./.venv/bin/python -m tools.mid_campaign_readiness --beholder-response --workers 5 --output-dir tmp/counterplay/ray
# On master and full candidate, matched earned routes:
./.venv/bin/python -m tools.mid_campaign_readiness --linked --preparation review --workers 5 --output-dir tmp/counterplay/review
./.venv/bin/python -m tools.mid_campaign_readiness --linked --preparation prepared --workers 5 --output-dir tmp/counterplay/prepared
./.venv/bin/python -m tools.runtime_session --scenario beholder-ray --output-dir tmp/counterplay/runtime
```

The last command replays the actual Pygame combat screen using real input.
In the controlled fixture the release log says the guard prevented
disintegration; the high-HP player survives with 3,490/4,000 HP.
This confirms warning, phase, scheduler opportunity and guarded release
presentation, not ordinary-level survivability. All quantitative results
are automated and correlated; manual acceptance and the campaign after
Domingo remain unverified.

All 39 extended gameplay scenarios pass, including the focused-ray
runtime script. The source-wide formatting, import-order, Ruff,
architecture, asset-budget, taxonomy, deterministic-contact, documentation
and strict-typing checks pass.

The full 4,822-test coverage run reached **85.58%** (80% gate), with
4,818 passing and four generated-catalog assertions initially failing
after the added typed ability. Regenerate the source catalog CSVs and
deterministic 730-portrait icon atlas and update the exact façade export
count; all four exact failed tests then pass on the final tree. All
seven catalog/export tests, eleven icon-manager tests and 27 final focused
counterplay/UI/runtime regressions pass. The complete coverage run was
not repeated after these snapshot corrections; independent PR CI is
required for a clean full-suite run. The asset budget passes after atlas
regeneration.

## Continuous endgame verification (PR 150 follow-up)

This is the first linked extension past Domingo. The normal route carries the
same player, inventory, quests, earned XP, legal builds, travel RNG and two
existing policy modes through four distinct fifth-floor Golem rooms, Polaris,
Red Dragon, Dracarys settlement, Cerberus, Infinitas and the final approach.
The ordinary finale adapter then drives the authored first Vesperion
confrontation, Liminal guide, six Guardian trials, Seventh Seat, Acolyte,
Reflection, return anchor, true-final Vesperion and tavern epilogue. No
empowered finale, altered encounter statistics, free dungeon rest, optional
Funhouse changes or modified progression benchmarks are included.

The historic runner still terminates after Luna's town return with its
2,500-entry bound; the extended runner has its own 6,500-entry bound. Its
headless presentation picks the first authored choice (and leaves the optional
Liminal guide menus); the courtyard route review remains a presentation
boundary with the real trigger, as in the continuity harness. New town offers
are checked with authored eligibility and real reward settlements. The first
Vesperion encounter is a scripted non-victory transition at the actual
threshold, not ordinary loot or death. Trial and Reflection losses retain the
authored hub-return semantics, but the measured route stops at the first
failure rather than retrying indefinitely.

Reproduce the 44 review / 44 prepared matched routes and the separate two-pair
optional Cambion-access pilot:

```bash
./.venv/bin/python -m tools.campaign_endgame --workers 7 --output-dir tmp/endgame/matched
./.venv/bin/python -m tools.campaign_endgame --workers 2 --limit 2 --cambion --output-dir tmp/endgame/cambion
./.venv/bin/python -m tools.campaign_endgame_benchmarks --workers 2 --output tmp/endgame/benchmarks.csv
./.venv/bin/python -m tools.campaign_endgame_report \
  --matched tmp/endgame/matched --optional tmp/endgame/cambion \
  --prior reports/campaign_progression/2026-12-24-mid-campaign-counterplay-linked-routes.csv \
  --output-dir tmp/endgame/reduced --prefix 2026-12-25-continuous-endgame
```

### Earned-resource outcomes (pre-Golem-key-drop baseline)

| Milestone or encounter | Review (44 routes) | Prepared (44 routes) |
|---|---:|---:|
| Domingo defeated and Luna settled/returned | 20 | 21 |
| Four distinct Golem rooms defeated | 15 | 17 |
| Polaris recovered | 14 | 17 |
| Golem fights won / attempted | 75/76 | 80/80 |
| Red Dragon fights won / attempted | 8/13 | 8/15 |
| Cerberus fights won / attempted | 1/8 | 0/8 |
| Infinitas recovered | 1 | 0 |
| Holy Relics settled, final threshold reached, ending completed | 0 | 0 |
| Invalid combat intents | 0 | 0 |

All 88 Domingo defeat/settlement outcomes match the PR 150 candidate cohort.
For the 86 directly comparable historical endpoints, level, XP and gold
also match, with exploration steps matching at completed Luna returns.
The two prior post-Domingo travel-budget stops now advance to genuine later
failures: the review Templar to an Old Key constrained Golem approach, and
the prepared Ninja to Red Dragon. The largest actual travel count was 3,169;
no run exhausted the new travel cap. All 41 advancing characters were in
their intended second-promotion class at the Luna return (levels 63–65).
Golem fights occurred at 63–66, Red Dragon at 65–67 (later than the approximate
level-60 target), and Cerberus at 70–72 (close to the level-70 target).
The single review Grandmaster recovery of Infinitas was at level 75; its
Archvile defeat on the return prevented Holy Relics settlement. This does
not establish level-80 ending readiness.

Six routes (three per policy) defeated earlier Golems but could not reach the
fourth room at (17,14,5) with their held resources. All six had zero Old Keys
and no Master Key in the last battle receipt. The known-map route from (15,10,5) can reach that room with one Old Key
via the preceding floor's ladder network and the unopened door at (16,13,4);
with zero keys the same geometry fixture has no path. This is a real
key-budget/route-planning problem, not proof that the map is disconnected.
The approved one-time replenishment is documented below. Golem combat itself
is not a priority: its only defeat wins with a copied rested build.

Twelve Red Dragon attempts fail (including two timeouts); only one recovers
with the same rested review policy. All 15 Cerberus defeats remain defeats
under the same-policy copied rested replay, and also under the status-review
replays in this sample. These are the strongest new encounter-specific
counterplay candidates, not proof of human balance. Preserve their encounter
identities and the level targets. The ordinary Earth Myrmidon timeout at full
HP/MP becomes a win with a carried legal alternative weapon plus the action
economy policy. Displacer Beast and Archvile failures reverse with the same
rested review policy (the former started with full health but 103/660 MP).
Four Basilisk defeats have mixed results: the one review failure reverses
when rested; one of three prepared failures reverses under the same rested
prepared policy; the other two reverse only under rested review. Retain the
policy/attrition distinction instead of blanket nerfs.

The authored endgame fixtures cover the real story gate, scripted false-final
transition (including a stop exactly at the simulation cap), trial defeat
settlement, all Guardian scenes, Reflection, return and epilogue. The
story-flow test forces combat outcomes only, so it is explicitly **not**
combat readiness or a linked completion. Live Liminal Guardian and Reflection
tiles previously inherited an empty combat action list; they now share the
existing non-fleeing fixed-room actions while fighting, without changes to
damage, abilities, resources or rewards.

### Separate optional Cambion-access branch

The two matched Ninja pairs pursue spring/Fuath, Excaliper, Nimue, Incubus,
Oedipal settlement and the real Hooded Figure/Sergeant/adventurer-map
progression before returning to the mandatory route. Two of four runs cannot
reach Incubus with zero Old Keys; the other pair defeats Incubus, settles the
real Oedipal reward and reveals the Chalice map, then stops in fifth-floor
Golem access/combat. No earned run picks up the Chalice or enters Cambion.
A separate entry fixture verifies that an accepted Wizard's Folly and real
Nimue interaction enter the realm with the MP Lock active and no clues.

The pilot uncovered two existing catalog errors: MagicPendant and Excalibur
were unresolved reward strings instead of their existing item classes. The
catalog now resolves those two authored items. The Holy Grail of Quests
still specifies an undefined `AbilityUpgrade` reward; the new verifier
reports this before turn-in instead of treating a string as an item or
inventing a replacement. A human decision on that reward is required before
a legitimate Chalice settlement/earned Cambion entry can be verified.
Merzhin's maze, portal traversal, override clues and earned settlement are
not covered by this access slice.

Separate fixed-budget, fully rested target-level probes (existing staged
build and +5,000-gold preparation convention) use the actual Merzhin room at
60 with a **fixture-disabled** MP Lock, and ordinary true-final Vesperion at
80 with six **fixture-supplied** Guardian clues and phase pressure. Both
produce 0/10 wins, zero invalid intents and no timeout. The Wizard path
remains Sorcerer in these deliberately constrained fixtures; they are not
optimal builds, earned routes, or proof for increasing the level targets.
Keep ordinary and empowered finale work separate.

### Evidence and follow-up

- [88 linked route receipts](../reports/campaign_progression/2026-12-25-continuous-endgame-routes.csv)
- [207 later encounter receipts](../reports/campaign_progression/2026-12-25-continuous-endgame-late-battles.csv)
- [124 copied failure replays](../reports/campaign_progression/2026-12-25-continuous-endgame-late-replays.csv)
- [Four optional access receipts](../reports/campaign_progression/2026-12-25-continuous-endgame-cambion-access.csv)
- [20 independent rested benchmarks](../reports/campaign_progression/2026-12-25-continuous-endgame-rested-benchmarks.csv)

### Approved Golem key recovery

Each fifth-floor Golem now guarantees one Old Key through the existing boss
loot settlement. The Iron Golem still grants exactly one. Four distinct
guardian victories therefore return four keys; defeated rooms cannot be
farmed, and chest-only Keys, locks, encounter statistics, XP and level
benchmarks are unchanged.

Reproduce the eight matched cases (four unique affected itineraries, each
with review/prepared policy) against the pre-drop receipts:

```bash
./.venv/bin/python -m tools.campaign_endgame --golem-key-subset --workers 8 --output-dir tmp/endgame/golem-key-recovery
```

All six previously blocked cases advance past the key-budget stop; five
defeat all four Golems and recover Polaris. The remaining review Ninja
loses to a Basilisk after three Golems with three keys still held. Across
the eight reruns, all 23 Golem victories add exactly one Old Key to the
actual inventory; zero invalid intents occur. The two matched controls
retain their pre-Domingo stops. Three routes newly reach Cerberus; all
three lose, including the copied rested review/status replays. The review
Templar times out against Red Dragon even when rested. Both Ninja Basilisk
defeats reverse under rested review (and the prepared loss reverses under
rested prepared). This supports separating attrition from boss counterplay.

- [Eight matched Golem key recovery receipts](../reports/campaign_progression/2026-12-25-golem-key-recovery.csv)

The 88-route table above is the **pre-drop** baseline, not a second full
candidate run. The focused reruns do not establish key sufficiency for
all itineraries or earned ending readiness. The regression uses real
victory settlement, repeat-settlement idempotence, revisiting all four
defeated rooms, and retention through supply sales; combat outcomes are
forced only in that fixture.

The next phase should prioritize Red Dragon and Cerberus encounter counterplay
and the Chalice reward decision; rerun the full matched cohorts before
interpreting Liminal or final combat as earned readiness. The earlier
Behemoth lethal-turn parity issue and manual acceptance remain open.

## Red Dragon and Cerberus counterplay (post-PR 151)

Starting from merged master `97eb156590d2df013610327916388741bd787fbc`,
the focused cohort repeats 11 representative earned itineraries under both
review and prepared policies (22 matched cases, including all four key
recovery itineraries and an upstream Wizard control). The independent rested
screen stages five class routes at the intended levels 60 and 70, seeds 1337
and 42 and both policies, with the same legal shop budget and equipment per
pair. The Wizard fixture remains a Sorcerer because it has not earned the
second promotion prerequisites. This is not a claim of Wizard readiness.

Both fights formerly had zero wins at intended levels. Red Dragon could
front-load lethal attacks and sustain breath/healing; Cerberus combined
repeated Regen, Shell, Trip, Triple Strike, armor and reactive fire.
Red Dragon now announces its interruptible, guardable two-opportunity breath
and lands after release or interruption; five grounded active opportunities
expose its defenses and ice/water weakness. Cerberus announces an interruptible,
guardable Three-Headed Maul; five recovery opportunities cool the hide, reduce
defenses and expose ice/holy weaknesses. Each has bounded encounter-only
healing and control. Boss-only base HP, damage and defense were tuned;
the Dragoon transformation and shared abilities are unchanged. Rewards, key
economy, level targets, promotions and the optional Funhouse are unchanged.

| Screen | Master | Candidate |
|---|---:|---:|
| Red Dragon rested, level 60 | 0/20 | 16/20 |
| Cerberus rested, level 70 | 0/20 | 12/20 |
| Red Dragon earned (level 65–67) | 7/14 | 13/14 |
| Cerberus earned (level 70–72) | 0/7 | 9/11 |
| Liminal Gap entered | 0/22 | 8/22 |

All 14 matched Dragon entry snapshots are identical, and the eight upstream
stops are unchanged. No invalid intents in either screen. Rested timeouts
fall from four per boss to zero; earned Dragon timeouts fall from three to
one. The rested Sorcerer loses all eight probes; Ninja and Beast Master each
win two of four Cerberus probes, while Templar and Grandmaster win all four.
This is evidence of improved encounter balance, not universal class
readiness or proof of human-play difficulty.

The nine earned Cerberus wins expose later blockers: one Archvile loss and
eight Liminal Gap arrivals. Three Triangulus Echo fights time out; five end
with the Echo defeated but the trial not recorded complete. The latter is a
story-settlement issue to isolate, not an enemy-health tuning target:
the trial flow holds a story-state reference across combat, while story
normalization replaces the dictionary. Two routes stop at Lich before
Cerberus, and three upstream Basilisk defeats persist. No ordinary ending is
claimed. Keep the Chalice reward decision and Behemoth runtime parity open.

Run the same probe on the baseline and candidate checkouts (copy the new
verification module into the baseline worktree without changing gameplay):

```bash
python -m tools.late_boss_readiness --mode rested --workers 8 --output-dir tmp/late-boss/rested
python -m tools.late_boss_readiness --mode linked --workers 8 --output-dir tmp/late-boss/linked
python -m tools.late_boss_report --baseline-rested tmp/baseline/rested \
  --candidate-rested tmp/candidate/rested --baseline-linked tmp/baseline/linked \
  --candidate-linked tmp/candidate/linked --output-dir tmp/late-boss/compare
```

- [40 matched rested receipts](../reports/campaign_progression/2026-12-25-late-boss-rested.csv)
- [22 matched earned route receipts](../reports/campaign_progression/2026-12-25-late-boss-linked.csv)
- [33 paired late battle receipts and failure replays](../reports/campaign_progression/2026-12-25-late-boss-battles.csv)

Real-input headless runtime scenes verify charge warnings, guard release and
exposed phase presentation with deliberately high-HP fixtures. Manual
acceptance at earned gear and level remains outstanding. The targeted cohort
does not replace the full 88-route verification.

## Guardian trial settlement and Triangulus counterplay (post-PR 152)

Baseline: merged master `23869bc16e8ff9314d5d4410d3b9ebd44414d432`.
The prior 22-route cohort had eight Liminal arrivals, five Echo victories
with no trial completion and three combat timeouts.

### Production settlement

A Guardian gate holds the live story mapping over its suspended combat
child. A health potion invokes `CharacterUtilityMixin.modify_inventory`,
which calls `quest_access.refresh_access` before subtracting the item.
That refresh normalizes story state via `main_story.ensure_state` and
previously replaced the dictionary. The gate then committed the choice,
vignette, completion and clue to the detached object, marked the gate
read and applied its one-time consequence to the player. The harness
uses the same production gate and combat settlement functions; this was
not an analytics-only bug. Reflection also normalizes in its combat
settlement handler, so retaining the live mapping protects its
continuation without changing its authored rules.

Both Triangulus and Infinitas regressions failed before the fix and
passed after it. The tests consume a real potion, force only the
combat's terminal outcome, call production combat settlement and resume
the gate flow. They verify resource consumption, no XP/gold reward,
all five recorded story fields, the gate read flag, full player/world
serializer round-trip and no second combat or consequence on revisit.
A separate defeat fixture verifies hub return, no clue, persistence
and an alternate answer on retry. No save schema or migration changes;
an already-lost completion cannot be inferred safely from the old
read flag alone, so affected saves can retry the incomplete gate.

### Matched independent rested probes

Same staged character level 80, five class routes, seeds 1337/42,
review/prepared legal action policies, +5,000-gold shop budget and
identical purchases/gear per pair. The Wizard-target fixture remains
Sorcerer; this is not proof of completed Wizard promotion. The
encounter uses the actual Liminal tile legal actions and core engine;
these isolated combat probes use standard readiness settlement, not
earned Guardian story completion.

| Screen | Settlement-only baseline | Candidate |
|---|---:|---:|
| Triangulus rested victories | 1/20 | 20/20 |
| Triangulus rested timeouts | 8/20 | 0/20 |
| Infinitas rested victories | 2/20 | 2/20 |
| Infinitas rested timeouts | 7/20 | 7/20 |
| Invalid intents, either target | 0 | 0 |

Unchanged Infinitas provides a paired control. Triangulus's original
38 proficiency multiplies magic rating; its sustained defenses and
repeated Ruin provide no readable opening. Lower encounter proficiency
to 7; use two active fixed opportunities, one transition, five active
fractured opportunities and one return transition, with lower exposed
physical/magic defenses and all non-poison resistances. Ruin is limited
to one use, rather than altered globally. HP/MP, profile answers,
immunities, zero gold/XP, and all previous bosses stay unchanged.
Candidate victories range from 9 to 54 actor opportunities; the fastest
martial cases remain a manual difficulty concern rather than evidence
of universal balance. [Matched rested receipts](../reports/campaign_progression/2026-12-25-guardian-rested.csv).

The continuous route now checks not only completion but also the clue,
answer, vignette, start and gate read state, plus Seventh Seat and Acolyte
settlement. The comparison report can include every Guardian outcome
and downstream finale combat, and rejects mismatched Echo entry
snapshots in the two continuous cohorts.

Commands (separate output directories; baseline uses the settlement
fix but not the encounter changes):

```bash
python -m tools.late_boss_readiness --mode guardian-rested --workers 8 --output-dir tmp/guardian/rested
python -m tools.late_boss_readiness --mode linked --workers 8 --output-dir tmp/guardian/linked
python -m tools.late_boss_report --guardian --baseline-rested tmp/baseline/rested \
  --candidate-rested tmp/candidate/rested --baseline-linked tmp/baseline/linked \
  --candidate-linked tmp/candidate/linked --output-dir tmp/guardian/compare
```

### Continuous earned-resource evidence

Both 22-route cohorts preserve the PR 152 Liminal arrival identities and
the 14 pre-Liminal failure labels. All 14 Red Dragon and all eight
Triangulus entry snapshots match exactly; Red Dragon remains 13/14 and
Cerberus 9/11 in both cohorts. No invalid intents. The settlement-only
run is the corrected mechanical baseline, without encounter stat changes.

| Continuous milestone | PR 152 | Settlement-only | Candidate |
|---|---:|---:|---:|
| Liminal Gap arrivals | 8/22 | 8/22 | 8/22 |
| Triangulus Echo won | 5/8 | 5/8 | 8/8 |
| Triangulus settled | 0/8 | 5/8 | 8/8 |
| Each other dialogue trial settled | 0/8 | 5/8 | 8/8 |
| Infinitas won and settled | 0 attempts | 0/5 | 1/8 |
| All six clues and Voluntas revealed | 0 | 0 | 1 |
| Reflection reached | 0 | 0 | 1 |
| Ordinary ending complete | 0/22 | 0/22 | 0/22 |

The five previously unregistered victories now each complete the first
five trials with no fight tuning. The candidate's eight earned Triangulus
wins take 11–18 opportunities compared with 85–143 for the five prior
wins. All eight settle Triangulus, Quadrata, Hexagonum, Luna and Polaris.
Infinitas is the next blocker: five defeats, two timeouts and one win.
The Grandmaster review route (expanded, seed 42, patrols) wins Infinitas
in 121 opportunities, completes the Seventh Seat and Acolyte, and reaches
Reflection. Reflection times out after 200 opportunities with player
603 HP/844 MP and enemy 907 HP; even fully rested and status-aware matched
replays time out. This is an observed subsequent blocker, not evidence
of a settled true finale. No earned route unlocks the return or reaches
true Vesperion; the earlier isolated true-final and Cambion concerns
remain open.

The stronger verifier settlement assertions were added while the full
cohort was already running; the stored story receipts were checked
afterward for each completed trial's start, choice, clue and vignette.
The separate full-flow fixture exercises the additional gate-read and
Seventh Seat/Acolyte assertions. Neither fixture nor rested evidence is
counted as earned completion.

- [22 matched earned route receipts](../reports/campaign_progression/2026-12-25-guardian-linked.csv)
- [50 matched late encounter receipts](../reports/campaign_progression/2026-12-25-guardian-battles.csv)

The next slice should address Infinitas and then Reflection, repeating
rested and earned probes without changing the level curve or awarding
resources. The full 88-route matrix and human difficulty/visual acceptance
remain open.


## Infinitas, Reflection and ordinary finale counterplay (post-PR 153)

Baseline master `500a2a542f9d19001efe18980bc17e3ae215e3d9`.
Keep the established 60/70/80 milestones, promotion pacing, optional
Funhouse and Golem keys. No new rewards, XP, shared combat coefficient,
first-confrontation or optional Cambion changes.

### Independent rested combat

The same five class trajectories, two seeds (42/1337) and review/prepared
policies build up to level 80 using 5,000 extra shop gold, matched gear
and promotion attempts. The Wizard-target fixture is still Sorcerer,
not an earned Wizard promotion. Infinitas is an isolated Endure trial;
Reflection mirrors the staged character, and Vesperion uses the actual
final room, the six fixture-completed counters and true-final settlement.
These are not earned route completions.

| Encounter | Baseline wins | Final candidate wins | Baseline timeouts | Candidate timeouts |
|---|---:|---:|---:|---:|
| Infinitas Echo | 1/20 | 20/20 | 4/20 | 0 |
| Reflection Psychopomp | 0/20 | 20/20 | 4/20 | 0 |
| Vesperion (ordinary) | 0/20 | 16/20 | 0 | 4/20 |

There were zero invalid intents and identical stated purchase/gear setups
in the 60 matched pairs. The guardian/Reflection benchmark uses the
finale settlement scenario rather than PR 153's generic readiness
settlement, so the new baseline is the matched comparison (1/20, rather
than the earlier 2/20 Infinitas result). Candidate wins span 9–50,
10–41, and 55–155 actor opportunities respectively.

Infinitas's original 38 proficiency and sustained defenses left no
meaningful response window. Reflection's 40 proficiency, high minimum
defenses, and raw 75% mirroring compounded that problem. Vesperion's 99
proficiency and 165/170 raw defenses were even more severe. The local
counterplay rules are recorded in [combat gates](COMBAT_BALANCE_DESIGN_GATES.md#infinitas-reflection-and-ordinary-true-final-vesperion-post-pr-153).
No HP/MP reduction or reward was required.

The first candidate won 16/20 Vesperion probes, with four Sorcerer
timeouts. The ordinary Silence spell had indefinite duration even though
it was used once, leaving those probes with substantial MP but using
basic attacks. Bound Silence locally in the Reflection and rematch to
three target ticks, retaining the shared indefinite spell and false
fight. Restoring spellcasting alone left 2,816–2,969 enemy HP at the
timeout; the final exposed Wisdom/Charisma and magic-defense adjustment
improved this to 812–1,639 HP. All four still timed out while casting
Firebolt. Do not call this an all-class balance pass or lower the finale
HP to accommodate the unpromoted fixture: a real Wizard route and its
appropriate spell kit need separate progression verification.

[60 matched final rested receipts](../reports/campaign_progression/2026-12-25-finale-rested.csv).

### Continuous earned-resource comparison

The initial encounter candidate replayed all 22 PR 153 itineraries:
all 14 upstream failure labels, all 14 Red Dragon entry snapshots,
and all eight Triangulus and Infinitas entry snapshots match baseline.
All eight Liminal arrivals completed the first five trials, Infinitas,
Reflection, ordinary true Vesperion and the tavern epilogue. No invalid
intents or injected resources. The separate hardened replay of those
eight full itineraries, with the rematch action menu and epilogue
serializer verification, also completed all eight with save round-trips.
These two intermediate cohorts preceded the finite Silence/exposed-will
changes. The matched prefix receipts are available. The separate hardened
replay receipt is unavailable: the CSV previously linked here duplicated the
final matched route CSV byte for byte.

- [22 matched prefix receipts](../reports/campaign_progression/2026-12-25-finale-prefix.csv)

The strengthened verifier requires true-final defeat, story completion,
recorded epilogue choice, normal town state and exactly one requested save.
The save payload is deserialized and its story and earned-resource snapshot
checked. Existing three epilogue choices remain unchanged. A victory save
with no choice can resume the epilogue at the completed final chamber;
after any choice is stored, revisiting cannot re-award or restart combat
or replay the choice. All three recovered answers have serializer coverage.

Commands (use the same probe on the detached PR 153 baseline with the
new benchmark module copied into it, and fresh isolated writable state):

```bash
python -m tools.campaign_endgame_benchmarks --finale --workers 4 --output tmp/finale/rested.csv
python -m tools.late_boss_readiness --mode linked --workers 8 --output-dir tmp/finale/prefix
python -m tools.late_boss_readiness --mode linked --finale-subset --workers 8 --output-dir tmp/finale/linked
python -m tools.late_boss_report --finale --baseline-rested tmp/baseline/rested.csv \
  --candidate-rested tmp/finale/rested.csv --baseline-linked tmp/baseline/prefix \
  --candidate-linked tmp/finale/linked --prefix-linked tmp/intermediate/prefix \
  --output-dir tmp/finale/compare
```

The final finite-control/exposed-will candidate retained exact entry
snapshots for Red Dragon, Triangulus and Infinitas in all eight targeted
replays. Every route reached the ordinary ending at level 80 or 81,
with zero invalid intents, the authored false-final transition, all
six Guardian trials/clues, the Seventh Seat, Acolyte, Reflection victory,
return gate, true-final victory, town return and one successful
serializer round-trip after the epilogue choice.

| Earned finale milestone | Baseline | Final candidate |
|---|---:|---:|
| Infinitas victory and settlement | 1/8 | 8/8 |
| Reflection victory and unlock | 0/8 | 8/8 |
| True Vesperion victory | 0/8 | 8/8 |
| Epilogue choice and town return | 0/8 | 8/8 |
| Epilogue save round-trip | 0/8 | 8/8 |

Candidate opportunities span 12–29 for Infinitas, 11–27 for Reflection
and 65–113 for Vesperion; Vesperion wins leave 640–1,320 HP at the
combat boundary. The known-route presenter selects chair, so all three
choices are separately tested as recovery fixtures, not counted as
different earned route completions.

- [8 final matched earned routes](../reports/campaign_progression/2026-12-25-finale-linked.csv)
- [56 matched battle receipts](../reports/campaign_progression/2026-12-25-finale-battles.csv)

The full 88-route campaign, fully promoted Wizard, remaining early/ordinary
attrition, optional Cambion/Chalice and Behemoth runtime parity, and manual
gameplay acceptance remain separate.

## Full 88-route readiness and optional Cambion progression (post-PR 154)

Baseline: master merge `26a10824164d71a1399f0241297b349d9a0c5012`
(tree identical to PR 154's head). All 88 normal continuous earned-resource
cases ran, 44 review and 44 prepared, without the optional Chalice or
new readiness policy. The following are intended promotion paths, not
claims that their final classes were actually acquired.

| Intended path | Routes | Ending completed | Actual final promotion reached |
| --- | ---: | ---: | ---: |
| Assassin / Ninja | 20 | 1 | 14 |
| Cleric / Templar | 16 | 1 | 7 |
| Sorcerer / Wizard | 16 | 0 | 0 |
| Ranger / Beast Master | 16 | 3 | 6 |
| Weapon Master / Grandmaster of Arms | 20 | 15 | 16 |
| Total | 88 | 20 | 43 |

Eleven review and nine prepared cases complete the ordinary epilogue and
save round-trip. Twenty-one routes reach the true final; twenty settle it.
All 88 have zero invalid intents. Forty-seven stop in the Domingo prefix,
eight at Polaris guardians, two in the Red Dragon segment, ten in the
Cerberus segment, one at true Vesperion. These are stage labels, not
necessarily the enemy that defeated the player.

Top terminal encounters: Nightmare (12), Basilisk (8), Behemoth (7),
War Turtle (6), Antlion/Jester/Warforged/Cerberus (4 each). The existing
matched copied rested failure diagnostics win at least once for all
eight Basilisk, seven Behemoth and six War Turtle failures. Four Ninja
War Turtle failures enter around 20% HP / 34% MP; three Ninja Basilisk
failures enter at 16–21% MP despite high HP. One Templar Behemoth failure
enters at 2% MP. Conversely, all twelve Nightmare failures start at
84–99% HP and 84–95% MP; eight are Sorcerer-path and four Ranger-path.
That is evidence to prioritize early class toolkit/counterplay separately
from upstream attrition rather than applying a global enemy-stat cut.

### Class-specific preparedness

The opt-in `--class-ready` policy purchases up to two half-or-better
health and mana potions per type using at most 20% of gold remaining
after the normal shopping budget, at real shop prices. It uses existing
PreparedReviewPolicy for ordinary midcampaign battles and Sorcerer/Wizard
actions. This is a diagnostic, not a runtime change or a free rest.
Twenty matched cases (indices 0, 2, 10, 12, 18, 20, 22, 24, 26, 28 and
their prepared counterparts +44) were replayed. Three advance to a
later campaign stage (0, 12, 70); other stop stages are unchanged.
None completes the campaign. Case 20 clears its original War Turtle
stop but reaches Iron Golem instead; several terminal opponents change
within the same stage. All twenty stop before the finale. The harness
driver was corrected during the investigation; those outcomes precede
its affected finale presentation code and are not evidence of finale parity.

All sixteen ordinary intended Wizard routes stop as Sorcerers, not
Wizards. A separate staged level-80 fixture records 15 simulated
successful fire casts through the affinity hook before promoting; no
earned progression is claimed. With the real Wizard class, twelve
probes (two seeds, two policies, three enemies) yield 4/4 Infinitas,
4/4 Reflection, and 2/4 ordinary Vesperion (both seed-1337 policies).
The seed-42 copies time out at the 150-action limit. The passive
Counterspell entry was erroneously eligible as a spell to cast; the
real runtime now excludes passive/non-castable entries. The staged
training events do not replace the promotion requirement. Real earned
affinity progression, resource-aware cast selection and seed-42 final
damage throughput remain follow-ups.

### Optional Cambion, separate from the ordinary ending

The authorized Chalice reward is one permanent, chosen family, +10%
qualifying ability damage before standard mitigation (integer rounding).
Choose Physical offensive skills, Divine (Holy), Arcane, or one of Fire,
Ice, Electric, Water, Earth and Wind. The selection is irrevocable after
settlement; declining defers turn-in without XP or reward. No ability is
learned or promotion bypassed. The chosen family is persisted as part
of the existing quest record; legacy outstanding `AbilityUpgrade`
records are accepted and converted to the new reward when settled.
The 15,000 XP and optional Cambion access are unchanged. Basic attacks,
healing, consumables and independently acting companions do not inherit
the blessing. Direct common damage/weapon/missile and selected bespoke
physical effect paths are covered. Unclassified bespoke damage,
percentage drains and periodic effects have not been comprehensively
audited and are not claimed as boosted.

Nimue's synchronous QuestManager was receiving coroutine renderers from
the spring interactions: it could discard dialogue and fail to accept
quest offers. The spring now uses the synchronous compatibility
callbacks via a LegacyCallState, outside the active screen stack. The
harness driver executes this state. The Cambion map also had a disconnected
portal sector: the second clue and Merzhin could not be reached. One
existing corridor tile at (16,5,8) now joins that sector; portal pairs,
rotators, traps, lock code, and maze identity are preserved.

Six optional pilot routes, before the corridor repair, produced two
real Chalice settlements/entries, two no-modeled-path stops to Incubus
(with no Old Keys), and two Polaris guardian failures. The two matched
Grandmaster seed-1337 runs (indices 36 and 80) were replayed after the
map repair: both reach all four clues, disable MP Lock without alarms,
and arrive at Merzhin at level 72 using earned supplies. Both die on
the first action, immediate Disintegrate, including all their matched
rested copies. Merzhin now uses existing Focused Disintegrate, with two
charge turns and a single attempt; a visible phase label and the established
Defend/interrupt/Death-resistance response rule apply. The ordinary
Disintegrate spell and Beholder mechanics are unchanged. No Merzhin
stat, reward, promotion pacing, Golem key, Funhouse token or normal
finale changes. Saving in Cambion retains discovered clue state, lock,
alarms and the return location; old saves without return metadata fall
back to the spring.

Receipts:
- [88 ordinary baseline rows](../reports/campaign_progression/2026-12-25-full-88-route-baseline.csv)
- [20 matched readiness rows](../reports/campaign_progression/2026-12-25-class-readiness-linked.csv)
- [12 staged trained Wizard probes](../reports/campaign_progression/2026-12-25-trained-wizard-rested.csv)
- [Optional Cambion pilot and matched comparisons](../reports/campaign_progression/2026-12-25-cambion-linked.csv)

Reproduction (unique output paths; run the baseline on PR 154):
```sh
python -m tools.campaign_endgame --workers 8 --output-dir tmp/full-88
python -m tools.campaign_endgame --class-ready --workers 8 \
  --case-index 0 --case-index 2 --case-index 10 --case-index 12 \
  --case-index 18 --case-index 20 --case-index 22 --case-index 24 \
  --case-index 26 --case-index 28 --case-index 44 --case-index 46 \
  --case-index 54 --case-index 56 --case-index 62 --case-index 64 \
  --case-index 66 --case-index 68 --case-index 70 --case-index 72 \
  --output-dir tmp/class-ready
python -m tools.campaign_endgame --cambion --workers 2 \
  --case-index 36 --case-index 80 --output-dir tmp/cambion
python -m tools.campaign_endgame_benchmarks --finale --trained-wizard \
  --workers 4 --output tmp/trained-wizard.csv
```

Replaying both earned indices with the focused Merzhin variant clears the
optional branch 2/2: both Defend twice while the ray charges, defeat Merzhin
in 82 (review) and 56 (prepared) actions, return to the spring, settle
The Wizard's Folly, and round-trip the blessing and quest state. Both
finish at level 76, with zero invalid intents. The pre/post Merzhin
arrival snapshots are matched; the readiness policy, route and stage
are unchanged. Later direct physical effect coverage was expanded; the
recorded player actions do not exercise the newly covered bespoke
effects. These are two matched Grandmaster routes, not proof of other
class readiness or the optional route's level-60 target.

Manual acceptance remains open; neither this sample nor staged fixtures
prove all classes can complete the campaign. Merzhin is optional and
should not become an ordinary ending prerequisite.

## Nightmare class-specific readiness (post-PR 155)

### Reproduction and rejected alternatives

The twelve baseline Nightmare failures comprise three distinct earned-entry
states repeated across downstream optional variants and review/prepared
policies. These are not twelve independent samples. At the intended first
promotion benchmark, all have ample entry HP/MP, but the historical review
policy spends several turns healing while the enemy continues to attack.

| Actual class / seed | Level | Entry HP | Entry MP | Baseline earned (HP left / enemy HP) | Baseline rested (HP left / enemy HP) |
| --- | ---: | ---: | ---: | --- | --- |
| Sorcerer / 1337 | 31 | 301/320 | 440/484 | 0 / 189 | 125 / 0 |
| Sorcerer / 42 | 30 | 261/310 | 440/464 | 0 / 47 | 0 / 187 |
| Ranger / 42 | 30 | 339/343 | 286/341 | 0 / 88 | 0 / 88 |

PreparedReviewPolicy produces the same three earned results. A separate
legal purchase sensitivity experiment reserved up to two Great Health Potions
at the last level-29+ Nightmare town visit, before the normal gear allocation.
The public price was 581 gold each; the pre-gear budgets were 5,101, 4,913
and 5,183 respectively. Each earned replay still failed (34, 94 and 103
enemy HP left respectively). The equipment opportunity cost matters: a reserve
is not a free addition. This exploratory variant is not promoted to the
linked policy. Removing grounded Fireball or True Strike, or limiting either
to one attempt, also produced mixed results; no enemy change was adopted.

### Class tactics, not runtime balance

The existing ordinary dual-wield Attack resolves the main-hand and offhand
weapon slots; DataDrivenSkill defaults to main hand only, including
Piercing Strike. The review heuristic had compared a skill to only the
main-hand basic-attack rating. For the actual Ranger at Nightmare, the
opt-in policy adds the owned offhand rating with the current physical
resistance factor and demands a skill exceed the combined rating. It does
not disable skills, manufacture a weapon, or grant Tame a new target.

Sorcerer can already cast Shock, which has a real chance to stun and deny
an active enemy opportunity; Ice Lance is not the only viable response to
the ice weakness. The candidate scoring weights Shock's control value by
1.65 when the target is not incapacitated or stun-immune. It postpones
ordinary HP potion use from 57% to 40% HP, trading safety for fewer
low-throughput heal turns. These are verification heuristics, not changes
to damage, stun chance, potion effectiveness or player guidance thresholds.

A first broad policy experiment regressed the otherwise successful level-34
Sorcerer seed-42 Watchpost entry (cases 24/25), which had won under the
original control with 35 HP. The final opt-in restricts the Sorcerer
tactic to level 31 or below; the higher-level optional route keeps its
existing policy. The cutoff is an intended-tier diagnostic boundary chosen
from this sample, not a player level gate or a claim of optimal strategy.

The policy is selected only for the real named Nightmare and actual
Sorcerer/Ranger class, never based on the intended final promotion, known
RNG or a future encounter. All original baseline cohorts are unchanged.
The runtime Nightmare's flight cycle, elemental and physical resistances,
attack choices, stats, rewards, pacing, and other encounters remain unchanged.
Copied diagnostics cannot return rewards, healed resources, gear or story
flags to the linked character. The original character must win its own fight.

### Matched results and continuous follow-through

The final 88-case prefix replays every original traversal through actual
Nightmare victory (not the full ending). The original failure entries match
the baseline HP/MP exactly, and their complete entry snapshots and action
traces also match the corresponding full continuation receipts.

| Actual first-promotion class | Routes | Copied baseline earned wins | Unrestricted copied candidate earned wins | Final linked wins |
| --- | ---: | ---: | ---: | ---: |
| Assassin | 20 | 20 | 20 | 20 |
| Cleric | 16 | 16 | 16 | 16 |
| Sorcerer | 16 | 8 | 12 | 16 |
| Ranger | 16 | 12 | 16 | 16 |
| Weapon Master | 20 | 20 | 20 | 20 |
| **Total** | **88** | **76** | **84** | **88** |

The restricted class policy is crucial: the four unrestricted candidate
Sorcerer regressions are kept only as counterfactual diagnostics, not as live
choices. All 88 linked prefixes have zero invalid intents, no timeouts, and
actual first-promoted levels 30–34. The former failure states now settle as
follows; each row represents four matching route cases:

| Actual class / seed | Linked victory HP | Actions/opportunities | Matched candidate rested victory HP |
| --- | ---: | ---: | --- |
| Sorcerer / 1337 | 4 | 37 | 23 |
| Sorcerer / 42 | 43 | 36 | Defeat; 32 enemy HP left |
| Ranger / 42 | 199 | 28 | 203 |

Full recovery can change combat RNG consumption and is not guaranteed to
dominate the earned copy. These are fixed-seed results, not a win-rate
estimate over independent random draws. The independent seed-2027 four-case
cohort (two classes, normal and optional Watchpost profiles) also settles all
four with zero invalid intents. All four copied baseline cases won as well;
the independent cohort is a non-regression check, not evidence of further
rescued failures.

Continuing the twelve formerly stopped routes under the same scoped policy
produces three ordinary **ending** completions including epilogue persistence
(case 30, 31, 75), all real Beast Masters at level 80. The other nine stop
later, with zero invalid intents:

| Next terminal blocker | Routes | Evidence |
| --- | ---: | --- |
| Orc | 4 | Seed-42 Sorcerer return path on floor two: 10/320 HP, no health supplies, 1 opportunity. |
| War Turtle | 3 | Two seed-1337 Sorcerers enter at 309/360 HP and lose despite six normal potions; one prepared copy enters at 8/470 HP. All copied rested controls win. |
| Iron Golem | 1 | Level-50 Sorcerer enters at 462/510 HP and retains 642 enemy HP on defeat. |
| Basilisk | 1 | Level-74 Beast Master enters at 585/913 HP and 715/825 MP; copied rested control wins. |

The Orc failures are exposed on the mandatory *return* from Nightmare,
not on floor three. Three Ranger routes reach and complete the finale; the remaining Ranger
stops at Basilisk in the Cerberus stage before reaching it. All eight
Sorcerer builds still stop before actual Wizard promotion. The earlier
global 88-route final completion count (20/88) is not recomputed by
adding the three newly completed cases: other surviving routes could
change downstream resource use. A new full-ending matrix after recovery
and readiness changes remains necessary.

### Reproduce

Use disposable data directories, dummy SDL, and the pinned Python runtime.
The two original cohorts have unchanged case indices. The final prefix,
former-failure follow-through, and independent-seed receipts are committed
under `reports/campaign_progression/2026-12-25-nightmare-readiness-*.csv`.

```sh
.venv/bin/python -m tools.campaign_endgame --nightmare-ready --nightmare-prefix \
  --workers 6 --output-dir tmp/nightmare-prefix-88
.venv/bin/python -m tools.campaign_endgame --nightmare-ready --workers 4 \
  --case-index 18 --case-index 19 --case-index 22 --case-index 23 \
  --case-index 30 --case-index 31 --case-index 62 --case-index 63 \
  --case-index 66 --case-index 67 --case-index 74 --case-index 75 \
  --output-dir tmp/nightmare-followthrough
.venv/bin/python -m tools.campaign_endgame --nightmare-ready --nightmare-prefix \
  --seed 2027 --case-index 18 --case-index 20 --case-index 26 --case-index 28 \
  --workers 2 --output-dir tmp/nightmare-independent
.venv/bin/python -m tools.nightmare_readiness_report \
  --baseline reports/campaign_progression/2026-12-25-full-88-route-baseline.csv \
  --prefix-runs tmp/nightmare-prefix-88 --followthrough tmp/nightmare-followthrough \
  --independent tmp/nightmare-independent --output-dir reports/campaign_progression \
  --prefix 2026-12-25-nightmare-readiness
```

### Remaining priorities

Treat survival after a tight victory as part of the next earned-resource
phase. Diagnose the exposed return corridor, pre-step retreat timing,
legal supply allocation at town visits and MP recovery: compare Orc, War
Turtle, Behemoth and Basilisk separately, using the actual earned route.
Then investigate intended Wizard affinity progression and the Iron Golem
Sorcerer blocker without bypassing promotion requirements or changing
approved benchmark levels. Optional Cambion access and its lower-level
non-Grandmaster cohorts remain separate. Manual playtesting should compare
using the actual dual-dagger Attack vs single-hit skills and use of Shock
vs Ice Lance at Nightmare, then attempt the exposed return with remaining
supplies. No source gameplay, art, or ability data changes require regenerated
runtime assets or spreadsheet exports in this slice.

## Earned-resource continuity, Wizard progression and Cambion (post-PR 156)

### Scope and mechanism

The ordinary route remains separate from optional Nimue/Cambion access.
The opt-in continuity runner changes the verification player's legal
decisions, not the production starting inventory, XP curve, promotion gates,
encounter rewards, key drops, optional encounter identities or Funhouse
token rules. The initial experiment stocking multiple normal potions before
Nightmare was rejected: the Sorcerer spent them during the encounter and
three probes regressed. Instead the runner buys **one** affordable normal
potion after regular equipment at the intended Sorcerer tier and retains
the final one during Nightmare for the exposed return. Subsequent town
visits allocate at most one third of remaining gold after regular gear to
up to three health-pool equivalents and two mana-pool equivalents of legal
potions. The route checks recovery before the next exposed step and respects
the existing retreat bound; all retreat movement and rest are real. It
budgets actually owned Old Keys before choosing a path. This may correctly
report an inaccessible optional path earlier, not grant a key.

For Sorcerers, the ordinary-fight policy favors legal damage-dealing Fire
spells until the existing Fire affinity threshold of 30 is reached. It
never writes affinity, awards training XP, bypasses tree nodes or grants a
promotion. The subsequent legal build spends earned points. The observed
affinity history distinguishes this from the explicitly staged Wizard
fixture.

### Complete matched 88-route verification

This cohort covers all original case identities, review and prepared
policies, both original seeds and the original known-route profiles.
The baseline is the complete PR 155-era screen; PR 156 established the
88 Nightmare victories separately and only followed through its 12
earlier failures. This is a new complete ending denominator, not an
extrapolation of those 12 cases.

| Measure | Original full baseline | Continuity policy |
| --- | ---: | ---: |
| Terminal route receipts | 88 | 88 |
| Ordinary endings (including persisted epilogue) | 20 | 33 |
| Actual second promotions | 43 | 63 |
| Nightmare victories | 76 | 88 |
| Invalid combat intents | 0 | 0 |

| Lineage | Cases | Original endings | Endings now | Original second promotions | Second promotions now |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ninja | 20 | 1 | 7 | 14 | 20 |
| Templar | 16 | 1 | 0 | 7 | 7 |
| Wizard | 16 | 0 | 0 | 0 | 2 |
| Beast Master | 16 | 3 | 10 | 6 | 16 |
| Grandmaster of Arms | 20 | 15 | 16 | 16 | 18 |

Fifteen cases newly end (1, 4, 8, 29, 30, 31, 46, 47, 48, 73, 74,
75, 76, 81, 87); two formerly completed routes now stop: Templar case
13 times out at Earth Myrmidon with an Earth Hammer (see below), and
Grandmaster case 78 loses to Archvile at 242/978 HP with no earned copied
win but all rested copies winning. These are regressions in the new
opt-in verification policy, not changes to the ordinary production
enemies or historical runner. A net improvement does not establish
universal class readiness.

All 33 routes reaching the Liminal Gap settle all six Guardian trials,
unlock the true final, defeat Vesperion and persist the epilogue. The other
55 terminate upstream: 27 during the Domingo prefix, three at Polaris,
two at the Red Dragon stage and 23 during the Cerberus stage. Cerberus
is the largest individual terminal blocker (12), and only two of those
12 have any winning rested copied outcome. Basilisk (7) is distinct:
all seven have a winning rested copy but no earned-resource copied
victory. Archvile (5), Antlion (4), Earth Myrmidon defeats (4) and
Warforged (3 defeats, 2 timeouts) also remain. Xorn and the mixed-region
weapon immunity timeouts need legal loadout/policy investigation, not
blanket enemy reductions. The other terminal receipts and matched
copied wins/counts are in the route CSV. The policy performs 63 actual
retreats across the cohort, at most three in any individual itinerary.

The observed named-entry levels preserve the exact Minotaur 10 and
Barghest 20 benchmarks. Nightmare is 30–34, Wendigo 38–44, Iron Golem
48–57, Red Dragon 64–67, Cerberus 70–72, and true Vesperion 80–81.
Cockatrice (38–41), optional Jester (47–52), and Red Dragon remain above
their intended approximate early targets on some itineraries; the
existing XP and promotion pacing is not changed to conceal this.
Per-case levels, classes, entry resources and outcomes for the named
checkpoints are recorded separately in the benchmark CSV.

Recommended next slice: distinguish the Cerberus rested class-readiness
gap from Basilisk and Archvile attrition; review real region-level
physical fallback for Cleric/Templar; and examine Sorcerer Antlion and
Iron Golem readiness, plus optional Incubus key access and Cambion
post-terminal attrition. Do not modify Guardian settlement again without
a new failure receipt.


### Matched ordinary review-policy half

The first 44 review-policy cases have 16 endings, versus 11 in the same
baseline identities, and 31 real second promotions versus 21. Every
Nightmare encounter settles. Six new route endings (1, 4, 8, 29, 30, 31)
are offset by one lost prior ending (13). Case 13 is a Templar who enters
the Earth Myrmidon encounter at full HP/MP with an Earth Hammer and times
out; the copied earned-resource counterplay fight wins with an already
owned Spike Maul. The same pattern is observed at Sandworm (cases
11–12, Pernach) and Earth Myrmidon (case 17, Mace). This is not evidence
that those enemies need more health or damage reductions; a legal
region-level physical fallback with no encounter foreknowledge needs
separate linked validation.

Case 21 earns real Wizard promotion at level 61 at the existing town
ability-tree boundary and subsequently reaches the Cerberus fight at
level 72. Several other Sorcerers reaching the upper 50s meet the Fire affinity
requirement and unlock the requisite authored nodes but die before the
level-60 promotion boundary; earlier failures never reach the node-level
gates. Their rested copied outcomes often win, distinguishing attrition
from a missing promotion implementation.

### PR 156's twelve formerly failed Nightmare routes

All twelve again settle Nightmare. Four finish the ordinary story
(cases 30, 31, 74, 75); PR 156's scoped follow-through finished three.
The immediate return-corridor Orc losses and War Turtle losses no
longer terminate these specific routes. The next terminal blockers
shift downstream rather than disappearing.

| Outcome | PR 156 follow-through | Continuity policy |
| --- | ---: | ---: |
| Ordinary ending | 3 | 4 |
| Orc | 4 | 0 |
| War Turtle | 3 | 0 |
| Iron Golem | 1 | 2 |
| Basilisk | 1 | 0 |
| Behemoth | 0 | 1 |
| Brain Gorger | 0 | 1 |
| Earth Myrmidon | 0 | 4 |

The main authored level, promotion, key-drop and optional encounter
contracts remain unchanged. This is a route-policy result; no claim
is made that the upstream enemies themselves have been universally
balanced.

### All sixteen Sorcerer lineages

Compared with zero actual Wizards in the full baseline, cases 21 and
65 reach the real Wizard promotion at level 61 (review and prepared
variants of the same seed/itinerary) and then die to Cerberus at level
72. Every one of the 16 Sorcerer paths earns the requisite Fire affinity
threshold; the remaining routes are terminated by combat before legal
promotion. All eight previously stopped at Nightmare now settle that
encounter, with subsequent failures rather than granting early
progression. The terminal blockers are Antlion (4, level 38), Iron
Golem (2, level 48), Behemoth (2, levels 57–58), Brain Gorger (2, levels
57–59), Earth Myrmidon (4, levels 57–59), and Cerberus (2, level 72).
No Sorcerer-lineage ending is yet verified. The two actual promotions
are matched variants of one route, not independent class-wide acceptance.

### Merzhin at the level-60 benchmark

A matched independent level-60 cohort uses the ordinary two readiness
policies, the same character, equipment, seed, resource setup and real
Merzhin encounter. The Wizard fixtures explicitly stage the existing
completed-cast hook (not an earned journey). In an initial exploratory
sensitivity probe, bounding only the defensive recasts produced 3/20 wins
and including Photon Sphere produced 8/20; the final production candidate
and exact pre-cadence control were rerun with `PYTHONHASHSEED=0`.
Each cell below is wins out of four (two seeds × two policies).

| Actual class | Pre-cadence | Bounded cadence |
| --- | ---: | ---: |
| Ninja | 0 | 4 |
| Templar | 0 | 3 |
| Wizard | 0 | 0 |
| Beast Master | 0 | 0 |
| Grandmaster of Arms | 2 | 3 |
| **Total** | **2/20** | **10/20** |

Timeouts fell from four to one. Both original victories survive.
Production Merzhin now has one attempt each at Boost, Mirror Image, Mana
Shield and Photon Sphere, in addition to his already bounded Focused
Disintegrate. This retains the charge, defend and interrupt response,
all existing abilities, repeatable Magic Missile/Ruin/Attack, stats and
rewards. It does not modify other spell users or the anti-magic field.
Rested Wizard and Beast Master still fail at 60, so the intended level
benchmark is not universally achieved. These are encounter-specific,
fixed-seed samples rather than independent statistical win-rate estimates.

The staged matched CSV is
`reports/campaign_progression/2026-12-25-merzhin-cadence.csv`. Reproduce:

```sh
export PYTHONHASHSEED=0 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy
.venv/bin/python -m tools.campaign_endgame_benchmarks --merzhin --merzhin-control \
  --workers 2 --output tmp/merzhin-control.csv
.venv/bin/python -m tools.campaign_endgame_benchmarks --merzhin \
  --workers 2 --output tmp/merzhin-candidate.csv
```

### Optional Cambion pre-entry resupply

The first 13 linked optional cases are a continuity-policy control with the
pre-cadence Merzhin configuration. Four successfully settle the real quest
(two Grandmasters and two Beast Masters). Three more enter the realm but
are defeated before the terminal can be unlocked (two Ninja Lich defeats,
one Templar Archvile defeat). Three are blocked before the Chalice by
insufficient Old Keys; the other three fail in upstream combat. The maze
and anti-magic field are real: no synthetic clue discovery, terminal
bypass, teleport or free rest is used.

The candidate makes a further actual town visit immediately before
pursuing the Golden Chalice, selecting the optional Merzhin loadout and
allocating at most half of remaining gold after normal gear to health
reserves of six maximum health pools and mana reserves of two maximum
mana pools. This applies only to the optional branch, because there is no
normal retreat from the anti-magic maze. The mandatory route retains the
one-third budget and normal target quantities. The seven initial cases
that reached the Golden Chalice stage require a fresh linked recheck of
this change and the Merzhin cadence.

All seven rechecks exactly match the full pre-intervention Red Dragon
entry snapshot (including inventory, equipment, gold and travel). They
all reach the terminal and disable the MP Lock,
compared with four before the additional resupply. All four existing
settlements persist and the former Templar clue failure now settles the
quest. The other two Ninja cases reach the Merzhin approach but die to
ordinary enemies before entering his boss room.

| Case | Class | Initial result | Final result | Merzhin entry level |
| --- | --- | --- | --- | ---: |
| 3 | Ninja | Lich before terminal | Behemoth after terminal | — |
| 13 | Templar | Archvile during clues | Settled / persistence verified | 74 |
| 32 | Beast Master | Settled | Settled / persistence verified | 72 |
| 36 | Grandmaster | Settled | Settled / persistence verified | 72 |
| 47 | Ninja | Lich before terminal | Lich after terminal | — |
| 75 | Beast Master | Settled | Settled / persistence verified | 72 |
| 80 | Grandmaster | Settled | Settled / persistence verified | 72 |

The final optional composition is five settlements out of 13 (all five
reaching the boss, all with the Chalice blessing and quest preserved after
reload), two post-terminal attrition failures, three pre-Chalice combat
failures, and three zero-Old-Key Incubus approaches (30, 39, 83). The last
three have already spent their final key to reach Nimue. Their remaining
gold (2,787–4,009) is well below the nominal 50,000-value Old Key sold
only at the dungeon Secret Shop. No key grant or price change is made.
The optional earned Merzhin entries are 72–74, so neither the optional
access timing nor the level-60 performance target is accepted as resolved.
All 13 have zero invalid intents.

### Reproduce the linked cohorts

Use the disposable-data and dummy SDL setup described above. The normal
cohort retains all original case indices. The optional branch uses the
13 previously selected class/access controls and problem routes; it is
not part of the ordinary denominator.

```sh
.venv/bin/python -m tools.campaign_endgame --continuity-ready --workers 8 \
  --output-dir tmp/continuity-88
.venv/bin/python -m tools.campaign_endgame --continuity-ready --cambion --cambion-control --workers 4 \
  --case-index 3 --case-index 13 --case-index 18 --case-index 20 \
  --case-index 30 --case-index 32 --case-index 36 --case-index 39 \
  --case-index 47 --case-index 57 --case-index 75 --case-index 80 \
  --case-index 83 --output-dir tmp/continuity-cambion-control
```

The latter command uses an explicit verifier-only control to reproduce
the initial optional configuration (pre-entry resupply absent and old
Merzhin cadence); production is untouched. For the exact matched recheck
subset (all seven initial Golden Chalice arrivals), omit that control flag:

```sh
.venv/bin/python -m tools.campaign_endgame --continuity-ready --cambion --workers 4 \
  --case-index 3 --case-index 13 --case-index 32 --case-index 36 \
  --case-index 47 --case-index 75 --case-index 80 \
  --output-dir tmp/continuity-cambion-rechecked
.venv/bin/python -m tools.continuity_report \
  --baseline reports/campaign_progression/2026-12-25-full-88-route-baseline.csv \
  --linked tmp/continuity-88 --optional tmp/continuity-cambion-control \
  --optional-recheck tmp/continuity-cambion-rechecked \
  --output-dir reports/campaign_progression --prefix 2026-12-25-earned-continuity
```

The report rejects wrong identities or incomplete full-cohort evidence.
It separately records the control, rechecked cases and final optional
union; pre-Chalice failures are unchanged in scope by the candidate. The
full baseline is the PR 155-era 88 routes, rather than extrapolating
PR 156's twelve former Nightmare failures to all 88. No art, map,
ability-data or spreadsheet changes are required by the Merzhin cadence
or verification-only policy changes.

### Manual acceptance still required

- At Nightmare, preserve one earned health potion for the actual exposed
  return, then check that recovery is an available player decision rather
  than automatic production healing.
- Review actual Sorcerer Fire casts and ability-tree display in the upper
  50s, then the real town promotion at the existing gate.
- In the level-60 Merzhin encounter, survive or dispel the one-time
  defenses and Photon Sphere, then observe continued Magic Missile,
  Ruin and Attack; check the unchanged Focused Disintegrate warning,
  Defend response and interrupt. Confirm the once-per-encounter attempts
  reset after the encounter rather than eliminating an ability permanently.
- Enter Cambion with earned supplies, collect the real four clues, disable
  the MP Lock, traverse the remaining encounters, settle Merzhin with Nimue
  and verify the chosen blessing and quest on reload. The benchmark is
  known-route headless evidence, not an exploration-interface acceptance
  or a statistically sampled win rate.

## Cerberus class-specific readiness (post-PR 157)

The PR 157 earned 88-route receipt records 54 actual Cerberus entries,
42 wins and 12 defeats. The defeated entrants were six Ninjas, two actual
Wizards and four Beast Masters, at levels 70–72. This is not evidence of
a universal boss imbalance: the Grandmaster and Templar controls already
have successful routes.

The new optional `--continuity-ready --cerberus-ready` diagnostic uses
the same route, seed, preparation, travel, earned XP, promotions, shop
purchases, encounter seeds and production settlement as the PR 157
control. Only a named Cerberus fight for one of the three actual classes
uses the candidate policy. The ordinary policy, the preceding prefix,
Cambion access and all production enemy ratings, equipment, resistances,
rewards, maul telegraph, cooled recovery, promotion levels and quest
conditions are unchanged. The existing continuity invocation is still
the historical control and the candidate is not an unconditional
replacement.

- **Ninja:** score both actual weapon slots for ordinary attacks; account
  for all three authored Triple Strike hits during the cooled window,
  instead of treating it as one 90% strike. Preserve disabling and
  armor-ignoring actions when the hot hide is retaliating or the target
  is incapacitated. Never supply an unlearned hit or override contact.
- **Wizard:** use learned Ice Lance against the phase-dependent Ice
  weakness, recognize the upgraded Mirror Image II and use Ice Block
  as an affordable emergency recovery/charge response. Otherwise the
  normal Defend response remains. The production Ice Block effect, cost,
  self-targeting, pause and recovery are not changed. This observes the
  actual Wizard promotion; an unpromoted Sorcerer is not a Wizard.
- **Beast Master:** test existing Natural Attunement in the hot window
  and a lower health-item threshold, then prioritize offense while cooled.
  The two-handed linked builds do not have an offhand and the ordinary
  route policy has never intentionally tamed an animal. Consequently
  these are companion-less readiness experiments, not a demonstration of
  the full Beast Master identity.

The independent fixed-budget level-70 comparison uses three seeds
(1337, 42, 2718) per class. The Wizard entry explicitly advances the real
completed-cast affinity hook in a staged training fixture (not earned
campaign casts). Both policies share the same gear and supply purchase
budget. Grandmaster and Templar run the existing policy only. See
`reports/campaign_progression/2026-12-25-cerberus-staged.csv`.

| Actual class | Existing policy | Candidate |
| --- | ---: | ---: |
| Ninja | 1/3 | 2/3 |
| Wizard | 0/3 | 3/3 |
| Beast Master | 2/3 | 3/3 |
| Grandmaster of Arms | 3/3 | unchanged |
| Templar | 3/3 | unchanged |

The staged Ninja seed 42 regresses from victory to defeat. The staged
results are sensitivity tests, not grounds for claiming universal
readiness or directly changing global combat coefficients.

### Reproduce

Use the disposable-data and dummy SDL setup described above. The matched
linked selection includes every original defeat, five previous Cerberus
victories (including an unaffected Grandmaster) and one upstream Templar
control. The exporter rejects incomplete cohorts, mismatched identities,
non-reproducing failure entry resources (level, class, weapon, HP and MP),
different control terminal results, and live/copy mismatches. Copied
rested fights refill HP/MP only; neither copied fight returns rewards or
supplies to the live route.

```sh
.venv/bin/python -m tools.cerberus_readiness --workers 2 \
  --output tmp/cerberus-staged.csv
.venv/bin/python -m tools.campaign_endgame --continuity-ready --cerberus-ready --workers 8 \
  --case-index 0 --case-index 3 --case-index 5 --case-index 7 --case-index 9 \
  --case-index 13 --case-index 21 --case-index 26 --case-index 28 --case-index 29 \
  --case-index 33 --case-index 36 --case-index 45 --case-index 49 --case-index 51 \
  --case-index 65 --case-index 70 --case-index 72 --output-dir tmp/cerberus-linked
.venv/bin/python -m tools.cerberus_readiness --linked-dir tmp/cerberus-linked \
  --baseline reports/campaign_progression/2026-12-25-earned-continuity-routes.csv \
  --output tmp/cerberus-linked.csv
```

No assets, data-driven abilities, map content or exports other than the
readiness receipts are affected.

### Separate earned companion sensitivity

All four Beast Master defeats were also rerun with
`--companion-ready` (in addition to the two ordinary continuity flags).
After Nightmare, an eligible ordinary animal can be tamed by a Ranger or
Beast Master who actually knows Tame, has no living tamed companion, is
at least 60% healthy and has a legal Tame action. The policy attempts
at most twice in a battle and uses the actual contested roll and
production settlement (no kill XP, gold or item rewards). It otherwise
uses the corresponding original review/prepared policy. Boss and
optional-instance animals are excluded. This changes the upstream
itinerary's combat outcomes and resource consumption; it is **not** an
identical-entry Cerberus comparison and is excluded from the 18-case
matched cohort.

| Case | Earned tame | Companion at Cerberus | Cerberus result | Subsequent blocker |
| --- | --- | --- | --- | --- |
| 26 | Battle Toad | None (lost) | Won, 696 HP | Archvile |
| 28 | Battle Toad | None (lost) | Won, 697 HP | Archvile |
| 70 | Battle Toad | None (lost) | Won, 602 HP | Archvile |
| 72 | Battle Toad | None (lost) | Won, 213 HP | Archvile |

All four original failures reach and defeat Cerberus at level 70 after
this changed prefix. Each tames exactly one Battle Toad, loses it to an
ordinary opponent along the way and obtains no gold or XP from the tame.
No route reaches the epilogue; all subsequently die to Archvile. This is
evidence that earned class choices can improve expedition readiness,
not evidence that a living Beast Master companion is balanced against
Cerberus. Companion survival, commands, replacement and late exploration
attrition remain open. Preserve the original matched control rather than
silently replacing it with this sensitivity.

```sh
.venv/bin/python -m tools.campaign_endgame --continuity-ready --cerberus-ready \
  --companion-ready --workers 2 --case-index 26 --case-index 28 \
  --case-index 70 --case-index 72 --output-dir tmp/cerberus-companions
.venv/bin/python -m tools.cerberus_readiness --linked-dir tmp/cerberus-companions \
  --companion-cohort --baseline reports/campaign_progression/2026-12-25-earned-continuity-routes.csv \
  --output tmp/cerberus-companions.csv
```

The separate export `2026-12-25-cerberus-companions.csv` validates all
four route identities, tame events and absence of kill rewards.

### Wizard persistence blocker

A newly successful Wizard (case 65) reached the epilogue but its first
save failed with `SaveValidationError: quest_dict.Side: unknown authored
quest: 'The Light Beyond Domingo'`. The worker pool also masked this
message when attempting to reconstruct the typed exception. Both
Wizard research quests are authored by witnessing boss abilities instead
of a static quest giver, so the save identity registry derived only from
the quest-giver JSON omitted them. That is a production persistence bug,
not a combat balance issue. Register both research quest names as
canonical identities, share their names in a dependency-neutral module,
and retain strict rejection of unknown quest identities. No schema
version, quest requirements, rewards or research access changed.
Regression coverage saves/reloads both quests when newly discovered,
partially evidenced and turned in, including spell unlocks and
non-repeatability of rewards.

The campaign worker now serializes unexpected exceptions as a readable
traceback, writes a per-case error receipt, continues collecting the
other cases, and exits nonzero if any case fails unexpectedly. The
original result collection therefore does not confuse an exception with
a combat defeat or discard other workers' receipts.

### Final matched outcomes

The complete 18-case linked export
(`2026-12-25-cerberus-linked.csv`) validates the twelve original failure
entry snapshots and exact control terminal outcomes, all live/candidate
copy outcomes, all five prior Cerberus victories, and the unchanged
upstream Earth Myrmidon timeout. No route or replay submitted an invalid
intent.

| Former Cerberus defeats | Earned control | Earned candidate | Rested control | Rested candidate |
| --- | ---: | ---: | ---: | ---: |
| Ninja (6) | 0/6 | 6/6 | 0/6 | 6/6 |
| Wizard (2) | 0/2 | 2/2 | 0/2 | 2/2 |
| Beast Master (4) | 0/4 | 0/4 | 2/4 | 0/4 |
| Total (12) | 0/12 | 8/12 | 2/12 | 8/12 |

The two-handed Beast Master policy is not accepted as an earned-resource
improvement on its own: all four still fail and two previously winning
rested copies regress. The separate earned-taming cohort improves all
four but is a changed upstream prefix rather than an isolated fix.
Do not aggregate these two experiments as a single uniform winning
control or extrapolate to a full 88-route rerun.

In the matched 18-case cohort, actual Cerberus wins increase from 5 to 13
(out of 17 entries). Completed epilogues increase from four to six,
including all six save/load round trips. The five prior boss victories
remain victories, but the previously completed Ninja case 3 dies to
Archvile after Cerberus in the candidate, while case 0 now completes the
ending (formerly an Archvile defeat). Of the eight recovered original
boss defeats, cases 9 (Ninja) and 65 (Wizard) finish the campaign; four
Ninjas die to Basilisk, one Ninja and one Wizard to Archvile. The four
earned-taming variants also die to Archvile after the boss. The case 65
Wizard entered Cerberus at 113/730 HP (level 72), survived, settled both
combat Guardians, the other four trials, Reflection, true Vesperion and
the epilogue, then passed the production save-serializer round trip
after the identity repair.

Next prioritize the post-Cerberus route to the final approach, including
earned recovery and the Archvile/Basilisk encounters; separately inspect
companion survival and legal replacement in the Ranger/Beast Master
progression. Then rerun all 88 with a justified selected policy, rather
than declaring this targeted experiment universal campaign acceptance.

## Post-Cerberus ordinary attrition and companion survival (PR 158 follow-up)

The merged PR 158 tree reproduced five selected linked defeats exactly:
cases 3, 21 and 45 died to Archvile, and cases 5 and 49 to Basilisk.
All five had defeated Cerberus. The failed entries had 302–546 HP
(36–66% of maximum) and no remaining shop health potion stacks;
their gold balances exceeded 100,000. Four had a winning diagnostic
rested copy, while the case 45 Ninja lost even when rested. Case 49
actually died after the immediate Petrify; cases 5 and 49 were not
identical failure mechanisms. This is production combat and earned
resource attrition, not a trial-settlement failure.

### Encounter-local changes

- Basilisk retains poison, Slam, Bad Breath, rewards, resistance and
  Stone immunity. Its instant-death spell is replaced on that enemy
  only by the existing guardable, interruptible Petrifying Gaze
  (one opening per fight, original 50 MP cost). The underlying
  player spell, Cockatrice cost and shared spell effects are unchanged.
- Archvile retains its offensive/control arsenal, elemental resistance,
  parry and rewards. It cycles two active opportunities with retaliatory
  Demon Armor and four with depleted ordinary Demon Armor (including
  the transition opportunity). The nameplate and combat messages reveal
  the opening; control pauses the cycle. No global armor coefficient
  is changed.
- Archvile's original Demon Armor returns Shadow damage to successful
  attackers, including the auto-attacking tamed Battle Toad. The
  intermediate candidate allowed all four earned toads to reach Cerberus
  alive and all four routes to complete the epilogue and save round-trip,
  but all four toads then died to Cerberus's existing heated hide. The
  second intermediate candidate therefore also withheld automatic companion melee
  during that existing dangerous phase, but all four companions still died.
  This exposed a production defect: the cooled hide set `special = False`,
  while `CerberusHide.special_effect` ignored the flag and continued to
  inflict its original 50-point fire retaliation. The final candidate
  honors the existing disabled flag, rather than changing the authored
  phase, hot hide or equipment catalog. Explicit learned commands are
  not suppressed; no health, resurrection, or free replacement is granted.
- Separate `--post-cerberus-ready` verification policy purchases an
  enlarged late expedition health reserve (six total pool equivalents,
  up to half of remaining gold instead of three/one-third). It starts
  only with the real town departure for Cerberus and leaves the earlier
  policy intact. Shop pricing, legal inventory, travel and recovery remain
  production paths. It is a sensitivity, not a runtime economy change.

The report `2026-12-25-post-cerberus-linked.csv` distinguishes the
reproduced controls, encounter-only candidate, reserve sensitivity and
intermediate/final companion candidates, with the final cooled-hide
fix separated from the intermediate results. The encounter changes can affect
ordinary enemies before Cerberus, so linked results are matched route
definitions and seeds, not identical later encounter snapshots.

Reproduction (same existing 88-case ordering):

```bash
python -m tools.campaign_endgame --continuity-ready --cerberus-ready \
  --case-index 0 --case-index 3 --case-index 5 --case-index 7 \
  --case-index 9 --case-index 21 --case-index 45 --case-index 49 \
  --case-index 51 --case-index 65 --workers 5 --output-dir /tmp/post-candidate
python -m tools.campaign_endgame --continuity-ready --cerberus-ready \
  --post-cerberus-ready --case-index 3 --case-index 5 --case-index 21 \
  --case-index 45 --case-index 49 --workers 5 --output-dir /tmp/post-reserve
python -m tools.campaign_endgame --continuity-ready --cerberus-ready \
  --companion-ready --case-index 26 --case-index 28 --case-index 70 \
  --case-index 72 --workers 4 --output-dir /tmp/post-companions
```

PR 158 controls use the same commands without the new reserve
flag and without the production changes. The current report is a targeted
cohort, not full 88-route acceptance; manual playtesting remains
necessary. Existing compact companion state does not persist exact
current HP across reconstruction, so the survival measurement deliberately
uses the linked route without a mid-journey reload; do not infer companion
attrition persistence from the ending story save check.

### Linked results and residual finale readiness

The three cohorts use real combat, actual purchased inventory, normal
progression, production relic/quest settlement and the ending serializer.
The targeted results are not an independent-seed balance sample.

- The ten ordinary route definitions selected from PR 158 include three
  previously successful endings (0, 9, 65) and seven post-Cerberus failures.
  Before the cooled-hide bug fix the encounter-only candidate completed
  five of ten (all three previous winners plus 7 and 51); all ten defeated
  Cerberus. Cases 3, 5, 21, 49 still failed to the targeted enemies, and
  case 45 reached Brain Gorger instead.
- The five reproduced failures with the intermediate paid-reserve
  sensitivity completed four of five. Case 45 entered Brain Gorger
  at 42/825 HP and lost; its rested review replay won at 771 HP.
  There is no evidence in that comparison that Brain Gorger requires
  a nerf.
- With the actual cooled-hide fix and paid reserve, all five reproduced
  failures (3, 5, 21, 45, 49) completed the epilogue and save/load
  round-trip. Their Cerberus entry levels remained 70–72 and final
  levels 80–81. Their Cerberus-departure health purchases cost
  642–14,994 gold, using actual owned gold and shop pricing.
- Each of the four earned-companion routes (26, 28, 70, 72) tamed a real
  Battle Toad and arrived at Cerberus alive with bond 87–95. All four
  defeated Cerberus, without any logged companion loss on the ordinary
  and named battles (the separate scripted finale battles do not record
  companion health). All six Guardian trials settled on every route.
  Two reached the epilogue and save round-trip; cases 28 and 72 reached
  true Vesperion and died following Silence and Oblivion, both in six
  turns despite entering at 987/1011 and 988/1011 HP. In case 72 an
  owned Echo Screen used by StatusReviewPolicy changed both earned
  and rested copies to victories; in case 28 no such cure was owned
  and even the rested status-aware copy lost. This is a candidate
  for targeted finale-readiness work, not a reason to reduce Vesperion
  globally or remove the surviving companion.

The first two companion iterations had four ending completions each
but all toads died at Cerberus; the final fix trades changed downstream
combat trajectories for actual companion survival. Do not conflate
these cohorts. The current save check establishes story completion
persistence, not precise companion-health persistence.

The final paid-reserve candidate also replayed five additional route
definitions (0, 7, 9, 51, 65). Four completed the ending; case 65
(previously an ending success) regressed to Archvile on the return
at 68/760 HP, with no shop health potion or elixir remaining.
Its rested copies also lost (65 enemy HP remaining). Across all ten
ordinary routes, the final paid-reserve cohort therefore has nine
endings (versus three in PR 158), ten Cerberus victories and no
invalid intents. Do not treat the aggregate improvement as preservation
of every individual route. The remaining Wizard is a distinct
class-specific Archvile readiness concern.

The separately replayed final-source case 65 **without** the larger
reserve flag completed the ending (Cerberus entered at 663 HP and
finished at 441 HP). This isolates the observed regression to the
changed linked trajectory of the reserve experiment, rather than
establishing that the production counterplay prevents the route from
finishing. The final report records 43 receipts, including this single
no-reserve comparison; all reported invalid-intent counts are zero.
The ten ordinary route definitions have a winning result across the
two policies, but **the uniform larger-reserve policy is 9/10**, not
10/10. Do not select a post-hoc policy per route and advertise it as an
unbiased 88-case result.

```bash
python -m tools.campaign_endgame --continuity-ready --cerberus-ready \
  --case-index 65 --workers 1 --output-dir /tmp/post-wizard-no-extra-reserve
```

Next investigate the two Beast Master true-final failures with legal
status-specific supplies and earned tactics, and then run the full
88-route campaign matrix with a prospectively selected policy. The
broader companion-health persistence/recovery design and manual
campaign acceptance remain independent concerns.

## Finale readiness and companion persistence (PR 159 follow-up)

The PR 159 targeted receipts establish two distinct issues. Cases 28 and 72
(Beast Master) reached the true Vesperion fight with their earned animal
surviving the Cerberus expedition, but died within six turns after Silence
and Oblivion despite entering above 97% hero HP. Case 72's owned Echo Screen
changed both its earned and hero-rested copied fight to wins when the existing
status-aware policy used it; case 28 had no cure and even the rested copy lost.
The prepared Wizard case 65 had previously completed on the normal reserve
but regressed to Archvile when the larger late reserve was used. The review
Wizard case 21 improved with the larger reserve. This evidence does not
justify reducing Vesperion, Archvile or shared spell coefficients again.

### Production companion recovery

The compact roster previously reconstructed a fresh, full-health familiar
on load or when renaming/selecting a companion. This was a real
runtime attrition discrepancy, not merely a verification artifact. Each
held entry now stores current and maximum HP and MP when its active live
animal is captured. Reconstruction restores those bounded values after
applying the existing bond-derived base growth; absent resource records in
legacy saves retain the previous full-resource migration behavior. Explicit
zero HP remains zero. Save capture is non-mutating and clears the serialized legacy
pending-command field, as does selecting another animal or capturing a
defeated one. Runtime commands retain their existing combat lifecycle. Retaming an
already held species increases its bond without replacing its nickname,
base identity, or resources. A defeated animal cannot trigger a special on
retaliation. A real town rest restores the entire held roster, including
defeated animals, preserving bond and identity. Town rest is the authorized
recovery, not save, load, switch, rename or retame. Existing living-animal
healing abilities remain unchanged.

Resource maxima are bounded by the natural rebuilt maximum, preserving the
previous live maximum rather than granting a reload-based refill. Town rest
reconstructs at the currently earned bond. The inherited conservative bond
scaling and class commands are not globally rebalanced. The Class tab
shows injured or downed condition without introducing a technical stat
sheet. Non-tamed Warlock familiars retain their existing independent
persistence.

### Prospective matched policy and full cohort

`--continuity-ready --cerberus-ready --finale-ready` retains the existing
known-route preparation and Cerberus response. It adds earned ordinary
taming where the real class permits it; no companion is injected at class
selection. The earlier reserve stays at one-third gold and three HP-pool
equivalents. From the real Cerberus departure, the previously tested larger
reserve applies except that an actual Wizard using the prepared contract
retains the normal reserve. This is a prospective class/preparation rule,
not a case-index or seed exception. Prepared Wizards already invest in
gear and counterplay provisions. This is a headless supply sensitivity,
not a production shop price or balance change.

At the real Vesperion town visit Beast Masters buy at most one missing
Echo Screen at the visible shop price, subject to earned gold, before the
additional expedition reserve. The existing status-aware policy is selected
only for true Vesperion in that class. It does not supply unknown abilities
or free items. Guardian and false-final policy remain unchanged. The
scripted battles now record live companion resources before and after, and
the epilogue save check compares the entire companion roster in addition to
story and hero resources. Ordinary battle companion evidence also records
actual survival and damage, including failure entries. Diagnostic rested
copies restore only the hero's resources, not the companion, and cannot
transfer items or rewards back into the linked campaign.

Reproduction:

```bash
python -m tools.campaign_endgame --continuity-ready --cerberus-ready \
  --finale-ready --workers 8 --output-dir /tmp/finale-readiness
python -m tools.finale_readiness_report \
  --baseline reports/campaign_progression/2026-12-25-earned-continuity-routes.csv \
  --linked /tmp/finale-readiness --output-dir reports/campaign_progression \
  --prefix 2026-12-26-finale-readiness
```

The report requires all 88 matched case identities and the selected policy;
it rejects execution-error receipts and incomplete cohorts. Combat defeats
and timeouts remain legitimate terminal receipts. The 33/88 ending count
from the PR 157 earned continuity run is the last complete matched-cohort
comparison, not an extrapolation of PR 158 or PR 159 targeted wins.

### Targeted linked outcomes

The four named PR 159 targets were resolved without a new enemy balance
change. Case 28's real Vesperion shop visit bought the missing Echo Screen
for 916 gold. Case 72's existing prepared counterplay purchases already
included a finale Echo Screen at the same price, so the new hook did not
duplicate it. Both used one in true Vesperion.

| Case | Prior targeted outcome | Current earned result | Cerberus entry level | True Vesperion entry HP | True Vesperion remaining HP | Ending level |
|---|---|---|---:|---:|---:|---:|
| 21 review Wizard | Larger reserve succeeds | Ending and save round-trip | 72 | 708/820 | 527 | 81 |
| 28 review Beast Master | True Vesperion defeat, 6 turns | Ending and save round-trip, 47 turns in true final | 70 | 988/1011 | 806 | 81 |
| 65 prepared Wizard | Larger reserve regresses to Archvile; normal reserve succeeds | Ending and save round-trip | 72 | 706/820 | 516 | 81 |
| 72 prepared Beast Master | True Vesperion defeat, 6 turns | Ending and save round-trip, 55 turns in true final | 70 | 988/1011 | 1011 | 81 |

The case 21 review Wizard spent 14,704 earned gold on additional
Cerberus-departure health reserve; the case 65 prepared Wizard's
normal reserve cost 5,812 gold, reproducing the respective successful
PR 159 reserve receipts instead of case 65's unsuccessful 15,111-gold
larger reserve. The case 28 and 72 Battle Toad companions each entered and
exited true Vesperion at 25/25 HP and 16/16 MP and retained bond 90 on the
ending save round-trip.

The selected policy combines paid resource preparation and approved
companion town recovery; the linked comparison is not a causal isolation
of cure use alone or a statistically independent seed test. The prior
matched copies justify the status response rather than another Vesperion
nerf.

### Completed 88-route evidence

The complete eight-worker run returned **88/88 original route identities**
and exited successfully, with no execution-error receipts and zero invalid
linked combat intents. **56/88 (63.6%) completed the epilogue and verified
its save/load transaction**, compared with 33/88 (37.5%) in the last full
PR 157 earned-continuity cohort: 23 newly successful route definitions, no
previous successful route regressed, and a 26.1-percentage-point increase.
This comparison spans the intervening PR 158/159 encounter changes and the
new policy; it does not attribute all improvement to one isolated change.

| Intended class path | Prior full cohort | Prospective full cohort | Review | Prepared |
|---|---:|---:|---:|---:|
| Ninja | 7/20 | 20/20 | 10/10 | 10/10 |
| Templar | 0/16 | 0/16 | 0/8 | 0/8 |
| Wizard | 0/16 | 2/16 | 1/8 | 1/8 |
| Beast Master | 10/16 | 16/16 | 8/8 | 8/8 |
| Grandmaster of Arms | 16/20 | 18/20 | 8/10 | 10/10 |
| **Total** | **33/88** | **56/88** | **27/44** | **29/44** |

All **56 actual Cerberus entries** won and then settled all six Guardian
trials, the Reflection, true Vesperion, and the epilogue save round-trip.
No route that defeated Cerberus failed the return or finale in this cohort.
The 32 terminal failures instead occurred before the actual Cerberus fight
(27 in the Domingo prefix, two after reaching Polaris guardians, two in
the Red Dragon stage, and one ordinary encounter on the Cerberus approach).
Ten were battle-turn timeouts and 22 ordinary/encounter defeats; none was
a harness execution exception or invalid action.

All 16 Beast Master routes earned one real tame (eight Battle Toads and
eight Direwolves), retained a living animal at and after Cerberus, used one
owned Echo Screen in true Vesperion, and saved the complete companion roster
at the ending. The ending animal HP was 25–28, with bond 90–100. There were
zero living-to-downed transitions in the recorded linked ordinary and
scripted battles. That survival result does not by itself verify the
downed recovery branch: separate deterministic injured/downed tests,
including an actual temporary on-disk save slot, verify that branch. Legacy
saves without resource fields cannot reconstruct historical injuries and
therefore migrate at full resources.

Observed entry levels from the 911 benchmark battle receipts remain
consistent with the same authored itinerary: Minotaur 10; Barghest 20;
Nightmare 30–34; Cockatrice 38–41; Wendigo 38–44; Jester 47–52; Iron
Golem 48–57; Red Dragon 64–67; Cerberus 70–72; Guardian combat trials,
Reflection and true Vesperion 80–81. The optional-heavy routes are
not intended-tier fixtures for every boss. No XP, promotion gate or
encounter reward was modified, and Pseudodragon and the separate optional
Cambion route are not measured in this ordinary cohort.

The checked-in compact, reproducible evidence is:

- [88 route receipts](../reports/campaign_progression/2026-12-26-finale-readiness-routes.csv)
- [911 benchmark battle receipts](../reports/campaign_progression/2026-12-26-finale-readiness-benchmarks.csv)
- [96 Cerberus and companion finale battle receipts](../reports/campaign_progression/2026-12-26-finale-readiness-companion-finale.csv)
- [166 failure diagnostic replay receipts](../reports/campaign_progression/2026-12-26-finale-readiness-failed-replays.csv)

### Remaining blockers and next matched phase

The remaining 32 failures are not evidence of a finale problem: 14
ended as actual Sorcerers, nine as Clerics, seven as Templars and two as
Weapon Masters. The two routes that actually attained Wizard and arrived
at Cerberus both completed the ending. All 16 intended Templar routes
failed upstream, with the largest repeated blockers Earth Myrmidon,
Warforged, Beholder, Sandworm and Basilisk across the affected class
paths. Antlion and the repeated Earth Myrmidon/Brain Gorger/Behemoth
cases remain particularly relevant to the prospective Wizard paths.
The two review Grandmaster Xorn timeouts also have winning same-earned
diagnostic copies.

Across failures, 36 of 103 hero-rested copies and seven of 63 earned
copies won (some encounters use multiple diagnostic policies; these are
not independent trials). For Templar paths, five failures had at least
one winning earned copy and four others only a winning rested copy.
This supports class- and encounter-specific action economy and
earned-resource preparation work before changing shared damage ratings.
The known-route cohort uses two existing seeds and five class paths;
manual exploration, other classes, independent seeds, and the separate
optional Cambion branch remain outside this new full ordinary cohort.

### Runtime replay correction

The concurrent workflow-equivalent runtime sweep initially returned
21/23 passing scenes. Jester and Iron Golem had already advanced to
amber/venting when the script tried to capture the prior warning; both
passed individual replays, but the first full coverage suite reproduced
the Jester warning race. Traces show the warning was already available at
the player decision following the first action, and the next action could
advance the phase within its key-release frame. The corrected scripts now
capture the warning at that stable decision and only then advance to and
capture the new phase. The respective real runtime tests assert the
warning is on the player decision screen. Both corrected scripts pass,
including under the concurrent campaign workload. No runtime boss phase,
timing coefficient, enemy stat, or campaign route policy changed.

The campaign run began with the selected gameplay and route policy fixed.
Later changes were the defensive companion attribute lookup for test/UI
objects, condition rendering, evidence export, tests/docs and the
independent runtime replay ordering correction. Those do not modify the
actual linked campaign actions, RNG, resource or settlement rules.

### Local verification gates

- Final-source workflow-equivalent runtime sweep: 23/23 passed in one
  run after the replay ordering correction. Final-source extended gameplay
  verification: 41/41 passed. The earlier sweep's 21/23 initial result and
  individual reruns are retained above rather than reported as a clean run.
- Agent-context, dependency inventory, Black, isort, Ruff, asset budget,
  complete ability taxonomy, deterministic contact fit, strict mypy
  baseline and syntax checks all pass. Catalog exports were regenerated
  with no tracked differences: no authored art, map or runtime catalog
  data changed. The clean frozen distribution and out-of-checkout startup
  smoke test passed.
- The first full coverage attempt returned 4,930 passes and two failures
  at 85.77% coverage. In addition to the Jester replay race, the explicit
  split-module façade count needed to increase from 107 to 109 to include
  the two new exported companion functions. The façade test now verifies
  both names and all implementations. Targeted final-source verification
  passed the 11 contract/persistence/report tests and all four selected
  built-in/connected Jester and Iron Golem replay tests.
  The final full-suite result is recorded in the
  [phase execution plan](exec-plans/active/2026-12-26-finale-readiness.md).

## Templar, Sorcerer and diverse class/race progression (PR 160 follow-up)

The merged PR 160 full Human cohort (56/88 endings) is preserved, not
overwritten by a smaller targeted study. Its 32 intended Templar/Wizard
cases form the matched follow-up (original indices 10–25 and 54–69).
Their prior endpoints were 0/16 Templar and 2/16 Wizard. The remaining
54 original definitions are not rerun in this slice.

### Production encounter correction and isolated controls

The prior five Warforged failures (including timeouts) exposed an
encounter-local indefinite repair cycle: below 10% health the construct
could repeatedly adopt +99 armour and restore 25% maximum health on each
pulse, without a total budget. Linked failure traces also record a single
Silence followed by weapon-only actions; its unmodified spell duration was
-1 (permanent until cured). Preserve the construct's identity and ordinary
stats, but limit its emergency repair reserve to two pulses, releasing the
armoured stance when exhausted, and allow one attempted three-status-tick
Silence. Do not change the shared Silence ability, global combat
coefficients, or other encounter scripts.

Two production-only earned route controls use the PR 160 preparation on
the corrected runtime (same actual class, itinerary, seed, preparation
and recorded entry HP/MP; current entry weapon shown):

| Original case | First Warforged entry HP/MP | Old outcome | New outcome | Terminal |
| --- | --- | --- | --- | --- |
| 14 | 828/491, Serpent Staff | Defeat | Win, 28 turns | Cerberus timeout |
| 16 | 798/666, Serpent Staff | Timeout | Win, 18 turns | Earth Myrmidon timeout |

Both routes won every subsequent Warforged they encountered (five
Warforged victories total). Case 14 reached actual Templar and Cerberus
at level 70. The controls do not separate the two simultaneous encounter
corrections or show that every class path now handles Warforged.

### Prospective preparation and benchmark expansion

The separate opt-in progression sensitivity applies a defense-adjusted
damage estimate and correct hybrid Smite/multi-missile valuation to
ordinary combat after Nightmare for actual Cleric, Templar and Sorcerer.
It prefers a strong owned health potion to repeated weaker healing,
retains guard and status cure priority, and tests Relic Aegis with sufficient
Devotion, a shield and no active ward. In real town, actual Templar prefers
an affordable shield/one-handed configuration, Cleric retains the
existing legal caster ranking, and both may buy a missing Echo Screen.
Actual Sorcerers reserve up to five health pools and two mana pools with
half remaining gold; the promoted Wizard policy and opening are unchanged.
A tactics-only sensitivity and an initial forced-Cleric-shield sensitivity
were interrupted rather than reported as full cohorts. The final
candidate is not automatically enabled in the existing linked runner;
no core class damage, XP, gates, or equipment rules change.

The new diverse cohort fixes one legal representative for each of the 24
current terminal class routes across Human, Elf, Half Elf, Half Giant,
Gnome, Dwarf and Half Orc, alternating new seeds 2027/8675309 and
review/prepared mode. It adds Human counterparts for the Dwarf Templar
and Elf Wizard on the same itinerary, seed and preparation. These are
a screening design, not independent factorial estimates of the racial
effects: seed and preparation are paired with chosen routes outside the
two matched comparisons. The real first-promotion eligibility rule
allows second promoters to inherit their lineage. No fixtures grant
levels, rewards, skills or promotions.

The cohort driver/strict exporter is `tools.campaign_diversity`. Its CLI
collects linked receipts by default. Add `--diagnostics` when generating
receipts for a reproduction that uses copied combat replays. See
[the execution plan](exec-plans/active/2026-12-26-progression-diversity.md)
for commands, exact results and limitations.

### Targeted preparation sensitivity verdict

All 32 candidate case identities completed without execution errors or
invalid intents. Templar promotion attainment rose from 7/16 to 11/16,
and Wizard attainment from 2/16 to 4/16. However, endings fell from 2/32
to 1/32: prepared Wizard case 65 now fails at Basilisk, while case 21
still reaches the ending. Six intended Templar routes stop at Basilisk
after Domingo, five at Shadow Serpent, two at Beholder, two at Jester and
one at Iron Golem. Other Sorcerer-path failures include Brain Gorger,
Behemoth, Iron Golem and Lich. One newly promoted Wizard dies in
exploration. These are useful diagnostics, not improved overall readiness.
Do not enable the prospective class preparation by default. The two
initial encounter-only controls warranted completing the entire targeted
matrix using the previous preparation on the corrected production runtime
to isolate the effect of the production change.

### Verification harness transformation handling

The new Human Druid/Lycan route exposed two previously untested runner
assumptions: promotion lookup used the temporary Panther class instead of
its permanent tree, and town gear preparation tried to equip normal items
while transformed. The production progression/equipment services already
implement their form restrictions; the defect was in the verifier. Use
permanent class identity for the promotion and spare-point lookup, retain the
active form in snapshots, and request a legal (not forced) dismissal at the
promotion level gate or before town gear preparation. If dismissal is blocked
(e.g. Lycan frenzy), no gear is purchased/equipped; legal consumables and
other progression remain available. Regression tests check the permanent tree,
no forced frenzy dismissal, paid purchases, and preserved health deficit.
Original exceptions were excluded from balance outcomes and the affected case
was replayed from the same start. All non-transformed cases use the same code
path and policies as their already recorded runs.

### Full matched production-only control

The complete 32 PR 160 identities, using the corrected encounter and previous
preparation, preserve both prior Wizard endings (cases 21 and 65, each level
81, both with their epilogue save round-trip) and increase actual Templar
promotion from 7 to 12 of 16. Wizard attainment stays at 2/16. The Templar
routes now stop at Domingo prefix (10), Polaris (2), Red Dragon stage (2),
or Cerberus stage (2), with no ending; a stage is not a boss victory.
All 25 recorded Warforged attempts across the control won (19 Templar-path,
6 Wizard-path), with zero invalid intents. The two earlier isolated controls
are included in the 32; do not add their five Warforged wins again.

| Measure | PR 160 | Production only | Prospective preparation |
| --- | --- | --- | --- |
| Templar attained | 7/16 | 12/16 | 11/16 |
| Wizard attained | 2/16 | 2/16 | 4/16 |
| Templar endings | 0/16 | 0/16 | 0/16 |
| Wizard endings | 2/16 | 2/16 | 1/16 |

In the production-only cohort, Templar losses/timeouts concentrate on Earth
Myrmidon (4), Shadow Serpent (3), Beholder (3), Sandworm (2), Basilisk (2),
Jester (1), and Cerberus (1). Unpromoted Sorcerer stops are Earth Myrmidon
(4), Antlion (4), Iron Golem (2), Brain Gorger (2) and Behemoth (2).
Matched copied battles (not extra earned attempts) yielded 12/53 rested
wins and 0/53 earned-copy wins under the control. Both copies for each of
the four Antlion stops fail even rested (0/8); all four rested Brain Gorger
copies win (4/4). Rested Earth Myrmidon wins 4/16 versus 0/16 earned copies.
These distinct signals warrant a separate Antlion/action-economy and elemental
loadout review, rather than a global damage bonus or general resource increase.
The experimental candidate removes Antlion and Earth Myrmidon terminal stops
but pushes deaths to other encounters and regresses a successful ending.

Compact receipts: [production routes](../reports/campaign_progression/2026-12-26-progression-production-control-routes.csv),
[production benchmarks](../reports/campaign_progression/2026-12-26-progression-production-control-benchmarks.csv),
[production replays](../reports/campaign_progression/2026-12-26-progression-production-control-replays.csv),
[ordinary encounter focus](../reports/campaign_progression/2026-12-26-progression-production-control-ordinary-focus.csv),
[candidate routes](../reports/campaign_progression/2026-12-26-progression-targeted-routes.csv),
[candidate replays](../reports/campaign_progression/2026-12-26-progression-targeted-replays.csv).

### Diverse class/race screen

All 26 identities completed with valid receipts (25 original successes or
gameplay stops, plus the corrected Lycan replay). No invalid intents; 22/26
attained the intended terminal class, and 15/26 completed the ordinary
ending with a verified epilogue save round-trip. This is 13/24 endings among
the distinct class representatives, plus two successful Human counterparts.
All 39 observed Warforged attempts won. This cohort uses the **experimental**
preparation, which only changes the actual Cleric/Templar/Sorcerer paths; do
not combine its success rate with the production-only control or the old 88.
The new Human Lycan reached the ordinary ending at level 81 after the
harness corrections, without force-dismissing forms or granting resources.

| Matched pair (seed 2027, review, expanded instances) | Actual terminal class | Result |
| --- | --- | --- |
| Dwarf Templar / Human Templar | Templar / Templar | Red Dragon timeout level 66 / ending level 81 |
| Elf Wizard / Human Wizard | Sorcerer / Wizard | Giant Owl defeat level 39 / ending level 81 |

The completed representatives: Half Orc Ninja, Demonologist, Soulcatcher,
Berserker; Half Giant Seeker, Master Monk, Beast Master, Stalwart Defender;
Elf Rogue and Astromancer; Half Elf Dragoon; Dwarf Grandmaster of Arms; Human
Lycan. The Gnome Arcane Trickster and Dwarf Crusader reached true Vesperion
but lost at level 81. Gnome Archbishop and Half Elf Archdruid stopped on
Red Dragon (timeout and defeat respectively). Additional early/ordinary
failures: Elf Thaumaturgist (Mage level 10, Minotaur), Half Elf Troubadour
(Bard level 34, Nightmare), Dwarf Hierophant (Cleric level 51, Mimic),
Half Elf Knight Enchanter (level 60, Wyvern) and Gnome Shadowcaster
(level 60, Sandworm). Race contributions cannot be isolated for those
unmatched screens; even the paired results are single-seed observations.

The observed level ranges (including unsuccessful attempts) remain
Minotaur 10, Barghest 20, Nightmare 34, Cockatrice 41, Wendigo 43–44,
Jester 50–52, Iron Golem 55–56, Red Dragon 65–67, Cerberus 69–71, and
Vesperion 79–81. Retain the established benchmarks and XP curve; this
particular expanded itinerary runs somewhat above several early/middle
targets due to optional earned content, not new progression rewards.
Pseudodragon and Merzhin were not represented by distinct benchmark rows
in this itinerary. Optional Cambion was not rerun in this phase.

Compact receipts: [diverse routes](../reports/campaign_progression/2026-12-26-progression-diverse-routes.csv),
[benchmarks](../reports/campaign_progression/2026-12-26-progression-diverse-benchmarks.csv),
[ordinary focus](../reports/campaign_progression/2026-12-26-progression-diverse-ordinary-focus.csv),
[matched failure replays](../reports/campaign_progression/2026-12-26-progression-diverse-replays.csv).
Next choose matched controls for the ordinary Antlion/Earth Myrmidon and
Templar Sandworm/Shadow Serpent attrition in the existing Human cases, and
use repeated seed/race comparisons for the most severe new class blockers
before adjusting production class balance. Keep manual acceptance separate.

## Elemental weapon mitigation (PR 161 follow-up)

Five fixed PR 161 Human controls were rerun before implementation: 11 and
13 (level 68/71 Templar), 23 and 24 (Sorcerer), and 58 (Templar). Each
reproduced its prior terminal boundary. Sandworm and Earth Myrmidon had
respectively 261 and 124 HP remaining after 200 turns of Earth Hammer-only
contact damage. All four copied replays of each stopped at the same timeout,
including the rested versions. This is a production formula defect, not
only a policy or equipment-choice problem: the old weapon reduction
multiplied the entire hit by both (1 - Physical resistance) and
(1 - elemental resistance), clamping the result to zero.

The user approved splitting the two components. The implementation chooses
75% physical / 25% elemental from the existing strike budget, with separate
resistance factors and shared contact armor/remaining mitigations. A 100%
elemental resistance or absorption cancels the rider, not the base.
Weakness magnifies only the corresponding component. Untyped contact,
separate spell/special riders, equipment identities, XP, promotion gates,
encounter scripts and loot are not rebalanced. The target-aware policy and
owned-gear diagnostic now estimate mixed resistance instead of treating the
entire weapon as immune. This is therefore a matched **runtime plus
resistance-estimator alignment** comparison, not a pure policy-ablation
experiment.

| Case | Prior terminal | New observed result |
| --- | --- | --- |
| 11 | Sandworm timeout, 200 turns, 261 HP | Same earned entry (1074 HP / 571 MP), Earth Hammer wins in 11 turns; ordinary ending at level 80 |
| 13 | Earth Myrmidon timeout, 200 turns, 124 HP | Preceding Sandworm with identical earned entry (877 HP / 612 MP) wins in 8 rather than 9 turns; subsequent random itinerary diverges; ordinary ending at level 81 |
| 23 | Earth Myrmidon defeat on first tick | Same defeat without any player action |
| 24 | Antlion defeat | Same defeat, enemy untouched |
| 58 | Shadow Serpent defeat | Same defeat, enemy untouched |

The two endings include all six Guardian settlements, ordinary Vesperion,
and the epilogue save round-trip. Case 13 does not replay the identical
terminal Earth Myrmidon in the linked itinerary because the prior fight
consumed different RNG; the real weapon-resolver regression separately
verifies Earth Hammer deals physical contact damage to Earth Myrmidon.
Case 11 is an exact matched earned-entry improvement, rather than a
rested-only success. No invalid intents were observed in these five cases.

A temporary pre-turn trace on case 23 identifies its actual cause:
Polydipsia at 32 accumulated turns causes organ failure on the first
Earth Myrmidon tick, including the rested copies. The existing Church of
Elysia offers Cure Curses; the benchmark's town recovery is not equivalent
to exercising that service. This is a separate readiness/attrition problem,
not evidence that the new weapon split fails. Do not weaken Polydipsia or
the Earth Myrmidon unconditionally. The case 24 Antlion trace shows Boost,
enemy Double Strike bursts and four stuns, with no offensive player
action; case 58 repeatedly uses Cleanse against Shadow Serpent's poison
pressure. Investigate these independently with earned openings and curse
recovery, rather than folding new encounter coefficients or policies into
the mixed weapon change.

The [reproduced entry and endpoint receipts](../reports/campaign_progression/2026-12-26-elemental-weapon-reproduction.csv)
record the five baseline/corrected identities, copied replay counts and
ending-save verification. A blank battle seed on an ordinary successful
fight means that the existing receipt did not retain its diagnostic seed.

### Full targeted follow-through and race anchors

All 32 matched Human PR 161 production-control identities completed with
valid receipts (219 benchmark attempts and 95 copied failure replays).
The 32 new trajectories retain review/prepared town preparation, with no
experimental progression-policy adoption. The prior production-control CSV
is the comparison baseline.

| Intended class | Prior actual final class | Current actual final class | Prior endings | Current endings |
| --- | ---: | ---: | ---: | ---: |
| Templar (16) | 12 | 12 | 0 | 3 |
| Wizard (16) | 2 | 2 | 2 | 2 |
| Total (32) | 14 | 14 | 2 | 5 |

Both prior Wizard endings were retained; all five endings have epilogue
save receipts. The two prior Sandworm timeouts and four Earth Myrmidon
timeouts no longer occur. The six affected routes now yield three endings,
two Brain Gorger defeats and one Earth Myrmidon defeat (case 17). Case 17
entered a different Earth Myrmidon fight at level 62 instead of 61 with
846/940 HP and 790/812 MP, ending in six turns with enemy HP 107; all four
copied replays (including rested) also lose. A repeated diagnostic pre-turn
trace confirms organ failure at 34 accumulated Polydipsia turns, with 753
HP still remaining (847 in the rested copy) immediately before the lethal
tick. The new result is a persistent-affliction loss, not a zero-damage
weapon stalemate. This is a changed but still unsuccessful route, not a
successful encounter clear. Case 14 progressed
from Cerberus timeout to true Vesperion timeout. The other routes retained
their earlier terminal enemy/outcome. No invalid intents.

The four matched PR 161 diverse race anchors (with the same experimental
progression policy used in that previous screen) also completed with valid
receipts: Dwarf Templar still times out at Red Dragon at level 66; Elf
Sorcerer still loses to Giant Owl at level 39; both Human counterparts
attain their intended final class and retain level-81 endings and verified
saves. These are repeat observations of one seed, not causal estimates of
racial balance. No new conclusion about all 24 classes, the full 88 Human
routes or Cambion is justified from this subset.

The next evidence-led priorities are persistent curse readiness (including
real Church service and exploration ticks), Sorcerer early control and
earned offensive openings (Antlion), Templar over-cleansing (Shadow
Serpent), and Brain Gorger/Basilisk/finale readiness. Do not infer those
need global HP/MP, XP or promotion changes from these receipts.

Reproducible exports: [32 control routes](../reports/campaign_progression/2026-12-26-elemental-weapon-control-routes.csv),
[benchmarks](../reports/campaign_progression/2026-12-26-elemental-weapon-control-benchmarks.csv),
[ordinary focus](../reports/campaign_progression/2026-12-26-elemental-weapon-control-ordinary-focus.csv),
[replays](../reports/campaign_progression/2026-12-26-elemental-weapon-control-replays.csv),
[race anchors](../reports/campaign_progression/2026-12-26-elemental-weapon-race-pairs-routes.csv),
[race benchmark attempts](../reports/campaign_progression/2026-12-26-elemental-weapon-race-pairs-benchmarks.csv),
[race ordinary focus](../reports/campaign_progression/2026-12-26-elemental-weapon-race-pairs-ordinary-focus.csv),
and [race replays](../reports/campaign_progression/2026-12-26-elemental-weapon-race-pairs-replays.csv).

The new receipts are generated by `tools.campaign_diversity`:
run the `--cohort targeted --control --diagnostics` matrix, then repeat with
`--export-dir reports/campaign_progression --baseline
reports/campaign_progression/2026-12-26-progression-production-control-routes.csv`
and the control prefix above. The race anchors use `--cohort diverse --diagnostics
--case-index 6 --case-index 10 --case-index 24 --case-index 25` without
`--control`, retaining their existing candidate preparation.

## Persistent curse and ordinary encounter counterplay (PR 162 follow-up)

Merged control: `995f53819a870b708f40cd3274ab24f519114941`.
The initial five replays reproduced cases 17/23 (Earth Myrmidon while
cursed), 24 (Antlion) and 58/59 (Shadow Serpent). Three independent
interventions were staged rather than adjusting global class ratings.

**Persistent curse.** Exploration already advanced Polydipsia every ten
actual walking steps, but the fractional clock lived in a transient player
attribute. It now belongs to the saved curse record; missing fields in older
saves mean zero accumulated steps. Actual combat ticks, the water hold,
thresholds 11/21/31/41 and lethal organ failure are unchanged. Cure/reinfection
cannot retain a stale exploration fraction. A newly afflicted character gets
explicit water/Church guidance. Town entry alone still does not cure anything;
the production Church and the verifier share the explicit free cure service.
Verification performs a real exposed return with the existing route/retreat
budget and drinks water only if owned, charged and usable. This is neither
free dungeon recovery nor a guarantee that a distant return will survive.

Cases 17 and 23 defeat their former Earth Myrmidon stop in both the policy-only
and final implementations. Case 17 retreats with one accumulated tick,
reaches town at tick 21 (plus five steps), receives the Church cure, and
completes the ending/save at level 81. Case 23 receives two Church cures
(at ticks 24 and 14) and progresses to Red Dragon, where it loses.

**Antlion.** At the matched level-38 case 24 entry (322/390 HP, 472/625 MP,
Kris and Elemental Primer), the merged control opens with Boost, loses in 36
turns with Antlion at 77 HP, and fails both copied continuous and rested
control replays. Immediate Fireball alone still loses at the same entry:
five Double Strikes and four Stun applications leave no sustained attack
opportunity; rested focused policy wins in ten turns. Limit Double Strike
to one application per Antlion encounter via the existing AI history/reset.
Keep both pincers, ordinary attacks, Tunnel/Surface, armor, resistance and
rewards; other enemies and the player skill are unchanged. The actual same
entry now wins in 12 turns with 209 HP; the old policy on the modified
continuous entry wins in 58 turns (82 HP); focused rested wins in ten turns.
The linked route reaches the Polaris Guardian sequence and loses to Golem.

**Shadow Serpent.** At the recorded prepared entries in cases 58/59, the
historical policy fails both rested and continuous copies, spending many
actions on repeated Cleanse and defensive upkeep. The scoped Templar
policy uses the already-learned Smite against the existing Holy weakness.
Both policy-only linked entries win in one turn, as do their focused
continuous and rested copies. No Serpent, Smite, Poison, Holy, healing,
or equipment coefficient is changed. The focused policy prioritizes
immediate legal offensive actions over minor upkeep only for the
two class/enemy pairs after Nightmare, retains disabling-status cure
priority, and spends owned recovery items when necessary. It is a bounded
readiness heuristic, not an optimal policy for severe poison or every
encounter.

**Regression isolation.** One prior ending (case 11) becomes a Beholder
defeat when the runtime Antlion change is included; with curse and
focused policy only it still completes. The change affects the linked
upstream resource trajectory, not Beholder's authored behavior. Case 18
now loses to Iron Golem rather than Behemoth even without the Antlion
limit; focused offensive spend changes the carried-resource/progression
trajectory. These regressions are retained in the evidence, not erased
by selecting different seeds or granting resources.

The targeted matrix uses fixed original Human case IDs 10–25 and 54–69,
not a new race sample or the full 88-route corpus. Reproduce the final run:

```sh
python -m tools.campaign_diversity --cohort targeted --control --counterplay \
  --diagnostics --workers 4 --output-dir tmp/curse-counterplay
python -m tools.campaign_diversity --cohort targeted --control --counterplay \
  --output-dir tmp/curse-counterplay --export-dir reports/campaign_progression \
  --prefix 2026-12-27-counterplay \
  --baseline reports/campaign_progression/2026-12-26-elemental-weapon-control-routes.csv
```

The policy-only receipts were measured before the Antlion AI limit.
The matched copied entry replays isolate policy effects within a single
runtime revision; linked route changes reflect all resulting travel,
resource, and combat outcomes, not a direct global difficulty estimate.
See [five-case isolation](../reports/campaign_progression/2026-12-27-counterplay-isolation.csv)
and [regression isolation](../reports/campaign_progression/2026-12-27-counterplay-regression-isolation.csv).

### Completed matched matrix

All 32 receipts, 258 benchmark attempts and 498 copied-battle replays
completed with zero invalid intents. All eight completed endings include
the serialized epilogue round trip. This is a net gain of three endings
(5/32 to 8/32): Templar 3/16 to 6/16, Wizard 2/16 unchanged. Cases
14–17 newly complete (case 14 formerly timed out at true Vesperion);
case 11 loses its prior ending. No terminal combat timeouts remain in
this targeted cohort. The two prior Earth Myrmidon defeats unrelated
to the reproduced curse cases still stop there.

All four former Antlion terminal failures advance (24/67 to Golem in
the Polaris sequence, 25 to ordinary true Vesperion, 68 to Lich and 69
to Archvile). All three former Shadow Serpent terminal failures advance
to Basilisk. In copied final-runtime focused replays, all 34 Sorcerer
Antlion entries and all eight Templar Shadow Serpent entries win with
their actual carried resources and also when rested. These counts
include repeat encounters along a route, not independent character seeds.
Fifteen routes receive 20 actual Church cures; three curse-driven or
curse-present retreat events are recorded. No exploration Water Bladder
sip is used by this sample, so its timing is regression-tested rather
than demonstrated by the campaign receipts.

Of the remaining 24 route stops, six occur at Basilisk, four each at
Beholder and Iron Golem, two each at Earth Myrmidon, Brain Gorger and
ordinary Golem; one each at Red Dragon, Lich, Archvile and true Vesperion.
Cases 18 and 62 stop earlier at Iron Golem than in the prior matrix.
These are regression/readiness priorities, not evidence to change XP,
promotion, all-scope control rules, or global class damage. Minotaur
and Barghest remain level 10 and 20 on all 32 routes; Nightmare is
level 30–34; Cerberus is level 70–72 on ten attempts. Remaining
benchmark variation reflects actual earned routes and settlement, rather
than changed progression coefficients. A fresh 88-route and diverse
race/Cambion screen remains necessary before broader balance claims.

Evidence: [routes](../reports/campaign_progression/2026-12-27-counterplay-routes.csv),
[benchmark attempts](../reports/campaign_progression/2026-12-27-counterplay-benchmarks.csv),
[ordinary focus](../reports/campaign_progression/2026-12-27-counterplay-ordinary-focus.csv),
[copied replays](../reports/campaign_progression/2026-12-27-counterplay-replays.csv),
and [Church/curse ledger](../reports/campaign_progression/2026-12-27-counterplay-curses.csv).
The earlier five-case isolation and two regression-isolation CSVs retain
the intermediate no-Antlion-limit outcomes.

Validation: 193 focused tests plus the additional action-economy regression
passed; all 23 runtime smoke and 41 extended gameplay scenarios passed.
Formatting, import order, Ruff, context, dependency, asset budget, taxonomy,
strict typing, compile and deterministic contact-fit checks passed. Catalog
exports regenerated without tracked changes; all three spreadsheet-export
tests passed. Full source coverage and hosted CI are separate review gates.

## Campaign duration and PR 164 validation

The merged PR 164 control (`6443a06e`) reproduces all 32 PR 163 itineraries,
8 endings, 258 benchmark attempts, and 498 copied replays. The opt-in
immediate-offense experiment finishes 18 of those 32 routes, including all
eight control completions. The ten new endings were the four Cleric Beholder
stops and the six Templar Basilisk stops. Every ending includes the epilogue
save round-trip. Both cohorts recorded zero invalid intents.

| Linked encounters | Control | Immediate offense |
| --- | ---: | ---: |
| Total | 4,991 | 5,453 |
| Victories | 4,958 | 5,420 |
| Losses | 24 | 14 |
| Scripted transitions | 9 | 19 |
| Ordinary victory turns (min / median / p90 / max) | 1 / 4 / 13 / 125 | 1 / 4 / 15 / 114 |
| Named victory turns (min / median / p90 / max) | 7 / 29 / 90 / 191 | 7 / 33.5 / 94 / 184 |
| Linked turns, median among completed routes | 2,419 | 2,422 |

The two victory distributions include different downstream encounters because
more candidate routes continue. The matching unit for tactical claims is
the copied earned entry with the same enemy, seed, equipment, build,
inventory and afflictions. The rested copy refills HP and MP. Later recovery,
loot, and route draws can differ after a linked tactic changes.

### Matched counterplay findings

- **Templar and Basilisk.** Cases 56–61 lost in 27–170 turns, with four
  leaving the Basilisk at its full 350 HP. The control repeatedly cast
  Cleanse after new Poison applications. All six entered curse-free.
  The candidate guards the gaze and spends safe opportunities on
  Smite. All six first blocking fights become wins in 9–37 turns, five
  within 12. Across all 32 candidate-entry Basilisk copies the candidate
  wins every earned and rested replay, with a 12-turn median in both.
  The prepared control wins 7/16 earned and 8/16 rested on its matched
  entries. The review control wins all 16 of its matched entries, with
  victory medians of 23 earned and 20.5 rested.
- **Cleric and Beholder.** In cases 10, 11, 54 and 55, the control opens
  with Divine Protection and lands two Smites before Fear and enemy damage
  end the 14-turn fights with 7–16 enemy HP. The same build wins in seven
  turns with three immediate Smites in all four cases, earned and rested.
  The later guarded Beholder fights take 18 turns. The Pygame ray fixture
  passes its telegraph and guard assertions. The control failure is
  sensitive to action order, so the encounter keeps its burst and control.
- **Sorcerer and Iron Golem.** The scoped tactic prioritizes Shock or Ice
  Lance around the construct's existing defense phases. On 16 identical
  copied entries, wins rise from 12 to 14 earned and 14 to 16 rested.
  Winning medians move from 93.5 to 35 earned and 92 to 40 rested. Cases 18
  and 62 advance past the Golem in 35 turns and stop at Behemoth and Earth
  Myrmidon. Case 22 loses in 24 turns with 708 HP left after Goad forced
  six attacks. Case 66 loses in 62 turns with two HP left and wins its
  rested copy. Both entered with 558 MP. Earlier potion use and an opening
  Mirror Image can win both earned copies in exploratory replays. Those
  choices also lose some matched rested copies and exceed 40 turns. Keep
  these experiments opt-in while testing Goad, potion timing and recovery
  on independent builds and seeds.

### Production correction and remaining outliers

Snake Fang's poison rider used a legacy immunity list and bypassed
equipped protection. The fixed rider checks the canonical Poison
protection rule before its existing contest. The Antidote Pendant,
Ribbon Pendant, and innate Poison immunity now block that rider. The
ordinary unprotected roll, direct damage, and Basilisk's gaze are retained.
Cases 56–61 entered with Ruby or Sapphire Lockets. The tactic comparison
above uses the merged baseline before the fix.

To isolate the production rule, copy the case 56 and 58 entry states,
equip the Antidote Pendant in both copies, and replay with the same enemy
seed under the merged and fixed Snake Fang handlers. This is a prepared
equipment fixture. With the existing prepared policy on both versions,
case 56 changes from a loss at 84 turns earned and 86 rested to a win at
9 turns in both. Case 58 changes from a 194-turn earned loss to a 30-turn
win. Its rested copy wins in 17 turns on the merged handler and 27 on the
fixed handler. The losing baseline copies cast Cleanse 23–61 times.
The fixed earned copies cast it zero times.

Five ordinary attempts reach 100 turns in each targeted cohort. Control
includes a 170-turn Basilisk loss. Victories still include Archvile and
Behemoth outliers. Matched Archvile copies on cases 13 and 17 demonstrate
the cost of repeated Charge and upkeep against retaliatory armor and Regen.
An exploratory immediate-offense replay keeps all six wins and moves the
earned range from 44–114 to 10–47 turns, with lower remaining HP. This
supports a tactical-policy diagnosis with a resource tradeoff. Case 56's
106-turn Behemoth win includes 19 basic attacks, nine Devotional Rebukes and
three enemy Berserk casts. The Cleric finishes with 741 MP after entering
with 509 and spending an Elixir and a Great Health Potion. Compare control
and action selection on the same entry before changing its reaction or
damage rules. Among candidate victories, the median is 71 for Jester,
123.5 for Red Dragon, 107 for Cerberus, and 110 for true Vesperion. Assess
the time inside meaningful phase windows before choosing boss tuning.

Minotaur and Barghest arrivals remain level 10 and 20. Nightmare arrives at
30–34, Iron Golem at 48–57, Red Dragon at 65–67, Cerberus at 70–72, and
Vesperion at 80–82 across the two targeted cohorts. Jester appears at 52
and Red Dragon above the approximate level-60 benchmark. Track those
deviations against route progression and promotion timing independently
of the battle-duration diagnosis.

The [campaign pacing plan](exec-plans/active/2026-12-27-campaign-pacing.md)
records the commands and the [Pygame acceptance queue](playtest/CURRENT.md#campaign-duration-and-class-counterplay)
contains the manual scenarios and log template.

### Expanded verification and receipts

- The 88-route Human control reaches 61 endings with verified epilogues.
  It records 15,610 linked attempts, including 62 scripted transitions
  and 27 losses. All 88 reach Nightmare with the first promotion, and all
  67 Red Dragon arrivals have the second promotion. Six ordinary attempts
  last at least 100 turns.
- The 26-route diverse control reaches 15 endings across seven races and
  all 24 terminal class paths. It has 11 stops, including one true-finale
  timeout. The six matched race/seed sensitivity routes keep their control
  endpoints under the scoped tactic and fixed runtime.
- The seven-route earned Cambion recheck settles six routes and preserves
  their blessings through save/load. Case 47 stops at Merzhin. All seven
  earn the Chalice and enter Cambion.
- Fourteen targeted cases were replayed after the production fix under
  each policy. Both 14-case repeats match their pre-fix route endpoints,
  final resources and completed encounters. The prepared Pendant study
  above isolates the runtime behavior change.

Route and duration CSVs are checked in for the
[targeted control](../reports/campaign_progression/2026-12-27-pacing-control-routes.csv),
[targeted experiment](../reports/campaign_progression/2026-12-27-pacing-candidate-routes.csv),
[full Human cohort](../reports/campaign_progression/2026-12-27-pacing-full-routes.csv),
[diverse cohort](../reports/campaign_progression/2026-12-27-pacing-diverse-routes.csv),
and [Cambion recheck](../reports/campaign_progression/2026-12-27-pacing-cambion.csv).
Regenerate per-encounter and copied-replay CSVs from the raw cohorts using
the canonical exporter documented in the plan.

## Sorcerer recovery and long-fight follow-up

The [follow-up plan](exec-plans/active/2026-12-27-campaign-retreat-and-long-fights.md)
uses PR 165's immediate offense as the linked control. Copied fights hold the
entry, enemy and battle seed fixed. Rested copies refill HP and MP.

### Sorcerer combat recovery and the return to the Church

| Eight original Sorcerer routes | Iron Golem wins | Endings |
| --- | ---: | ---: |
| Control | 6 | 2 |
| Earlier combat recovery only | 7 | 2 |
| Timed owned drinks only | 6 | 2 |
| Both | 7 | 3 |

The earlier recovery policy won cases 22 and 66 in 59 and 53 turns and
regressed case 69 to an 86-turn defeat. In copies it raised earned wins
from 6/8 to 7/8 and lowered rested wins from 8/8 to 6/8. Earned winning
medians rose from 35 to 51 turns and from three to six consumables. The
original failures did not reach the travel experiment with the
drink-only flag. Earlier recovery alone left both routes exposed to
lethal Polydipsia during the return. With both flags, each used four
owned Mana Potions while mana was below full and a thirst tick was
imminent. Both reached the Church and received its real cure. Case 22
completed the ending and case 66 reached Behemoth.

On seed 2027, the combined policy regressed one of two reached Iron Golems.
On seed 8675309 the same two entrants won with either policy, and the
candidate added two and ten turns without changing their first blockers.
A separate experiment
that spent the extra recovery only during sealed armor kept case 69's
Golem win and lost both original failing entries. Keep these recovery
choices as sensitivity tests. A viable rule needs to preserve winning
entries and their return supplies as well as clearing the Golem.

### Long ordinary fights

On 14 matched Templar Archvile entries, immediate offense retained all
wins and moved the earned median from 72 to 41 turns. The rested median
moved from 70.5 to 41. On six matched Cleric Behemoth entries, the earned
median moved from 54 to 25 and the rested median from 70 to 23.5. All six
copies won under both policies. Both candidates had lower median remaining
health across their matched inputs. Wizard Archvile copies had the
same earned win count and longer winning fights, so the evidence is
specific to the Templar and Cleric patterns.

Across eight linked routes, ordinary-only tactics removed all five
100-turn ordinary attempts and reduced endings from seven to five.
Case 54 ran out of Old Keys with no modeled path and case 56 timed out
against Cerberus. The three-case combined ordinary and late-window check
retained all three endings across the same 580 linked encounters,
removed four 100-turn ordinary attempts, and reduced total turns from
7,651 to 6,763. Use these receipts for matched follow-through before
promoting ordinary changes to a default tactic.

### Late bosses and Oblivion

Templar immediate offense reduced the earned Cerberus median from 94 to
48 turns on seven winning pairs and Red Dragon from 125 to 74 on seven
winning pairs. True Vesperion's median among wins fell from 103 to 61,
with one of seven victories becoming a loss. Immediate offense also lost
one Wizard Cerberus entry. The phase-window comparison kept all three
Wizard Cerberus wins and all seven Templar Cerberus wins, with earned
medians of 84 and 44 turns respectively. Grandmaster true-finale wins
fell from a 91.5-turn median to 47.5 on two pairs. Across 14 linked
routes the window policy kept 12 of 13 control completions. The remaining
loss was Templar case 13 in the true finale.

In case 13, Oblivion ended the immediate-offense fight at turn 15
with Vesperion at 3,666 HP. A deterministic hit fixture reproduced
Oblivion's instant-kill roll bypassing the Dharma and Ribbon Pendants.
The production fix uses the shared Death protection check after damage.
On a copy of the exact case 13 entry with a staged Dharma Pendant in both
versions, the old handler still lost in 15 turns. The fixed handler won
in 72 earned and 78 rested turns. The earned case carried neither
pendant. This equipment fixture isolates the rule, while the linked
comparisons show the still-open readiness issue.

The forecast-based guard study used the visible charge countdown and
projected turn order. Across six matched Templar entries it kept every
Red Dragon and Cerberus win, with earned medians of 56.5 and 44.5 turns
versus 123.5 and 145. Rested winning medians moved from 109 to 51 and
114.5 to 46. Five linked routes completed. Case 13 still stopped at the
true finale. Four of the six Red Dragon candidate wins are above 50 turns.

Two encounter-rule probes help bound the remaining tuning. Extending
Red Dragon's grounded window from five to seven opportunities shortened
some Templar wins, but changed a winning Wizard entry into a loss under
both resource conditions. Increasing Vesperion's exposed vulnerability
from 10% to 25% kept six of seven wins in each condition, with the earned
winning median moving from 72.5 to 67. A Grandmaster's 83-turn win grew to
90, while another fell from 100 to 74. These are sensitivity receipts.
Keep the authored phase windows and coefficients for human comparison.

Evidence is checked in as [linked routes](../reports/campaign_progression/2026-12-27-retreat-and-long-fights-routes.csv),
[matched combat copies](../reports/campaign_progression/2026-12-27-retreat-and-long-fights-matched.csv),
and [encounter-rule and equipment probes](../reports/campaign_progression/2026-12-27-retreat-and-long-fights-probes.csv).

## Sorcerer, Wizard and earned finale protection

The [readiness plan](exec-plans/active/2026-12-27-sorcerer-wizard-finale-readiness.md)
compares the merged PR 166 policy with changes to earned recovery, the
Church return, Wizard survival and protection for true Vesperion.
The [linked route receipts](../reports/campaign_progression/2026-12-27-sorcerer-wizard-finale-routes.csv)
include purchases, cures, duration and first blockers. The
[matched copies](../reports/campaign_progression/2026-12-27-sorcerer-wizard-finale-matched.csv)
use the same combat seed and earned build, with a second copy at full HP and MP.

### Sorcerer recovery and the Church return

| Eight original Sorcerer routes | Iron Golem wins | Verified endings |
| --- | ---: | ---: |
| Merged control | 6/8 | 2/8 |
| Earlier recovery and the original mana-only retreat | 8/8 | 1/8 |
| Earlier recovery, shorter Church return, Wizard Ice Block and paid pendant | 8/8 | 4/8 |
| Shock priority with the same return and finale preparation | 8/8 | 1/8 |

Earlier recovery uses owned healing at 60% HP, up from 45% in the control.
It wins 12/14 earned and 12/14 rested copies, compared with 10/14 earned
and 12/14 rested in the control. Both original Iron Golem losses clear.
Case 22 takes 72 turns. With the original return it still dies at 31
Polydipsia turns, with full mana and three Health Potions. On the shorter
legal return it uses three Mana and four Health Potions across two cursed
legs and reaches the Church at 25 and 28 curse turns. It completes the
ending. Case 66 wins in 74 turns and reaches Lich. Case 18's first
blocker moves from Behemoth to Earth Myrmidon at an earlier point.

The independent seed 2718 adds two Golem losses for both the control and
earlier recovery. Prioritizing learned Shock and using Elixir when health
is low and mana is below 95% wins all 14 earned and all 14 rested
copies. Its winning medians are 43 and 35 turns respectively. Both
linked 2718 Golems fall in 43 turns, then both routes stop at Displacer
Beast. Applying Shock priority to the eight original itineraries changes
an ending in case 65 to a Basilisk defeat and stops cases 22 and 69
before the finale. Keep it available for targeted comparison.

### Wizard Archvile and the finale

Case 69's learned Ice Block changes the exact low-health Archvile copy
from a 27-turn defeat to a 40-turn win with 378 HP. The approach clears
all eight earned and all eight rested copies. The control clears seven in
each condition. On linked routes, the Wizard-only tactic preserves the
endings in cases 21 and 65. Case 69 gets past Archvile and loses at
true Vesperion. With earned Death protection in the combined study,
case 69 wins the true finale in 68 turns and verifies its ending save.

### Buying Death protection

Sergeant Varr's Holy Relics turn-in now directs players to the Jeweler's
Dharma Pendant. A character who has turned in the quest and holds all
six relics can buy it at the displayed Charisma-adjusted price. The
study sets aside that amount before other town purchases and chooses
the pendant for true Vesperion.

Across seven linked finale cases with the late-window tactics, verified
endings increase from six to seven. The original Templar case 13
reproduces the turn-15 Oblivion defeat in the control. The candidate
buys Dharma for 24,218 of 108,113 earned gold, wears it for the true
fight and wins in 81 turns with 983 HP. The ending save reloads with
the pendant equipped. All seven routes reach the true fight with zero
invalid intents.

The results support trying these tactics and the shop route in manual
play. The [playtest queue](playtest/CURRENT.md#campaign-duration-and-class-counterplay)
covers the actual Jeweler visit, Archvile survival and the Church return.

### Next campaign gameplay targets

1. Follow Sorcerer into Earth Myrmidon, Behemoth and Lich on the original
   routes, and Displacer Beast, Warforged and Wyvern on the holdouts.
   Compare the inventory that survives Iron Golem and the actual return
   path before changing enemy numbers.
2. Remove the remaining 100-turn ordinary outliers in linked play. The
   paid-pendant cohort still has three Templar Archvile fights at
   114–116 turns and a 106-turn Cleric Behemoth. Recheck immediate
   offense through the subsequent keys, town trips and full ending.
3. Bring Red Dragon and Cerberus closer to 40–50 turns, and true
   Vesperion toward 50–60. The four Wizard endings in the recovery
   cohort have 62–87 turn Red Dragons and 56–104 turn Cerberus fights.
   The six protected Templar finales finish in 73–91 turns. Compare
   forecast timing and earned equipment before adjusting phase windows.
4. Recheck earned Jeweler affordability and protection in additional
   classes and races, and verify the Pygame Behemoth lethal-turn parity
   case during the same acceptance pass.

## Post-Golem attrition, combat duration and finale access

The [execution plan](exec-plans/active/2026-12-27-campaign-attrition-pacing-and-finale-access.md)
records the study flags. The [linked receipts](../reports/campaign_progression/2026-12-27-campaign-attrition-routes.csv)
track first blockers, turn counts, paid stock and verified endings.
The [matched receipts](../reports/campaign_progression/2026-12-27-campaign-attrition-matched.csv)
hold the earned build, enemy and seed fixed, then repeat with full HP and MP.

### Post-Golem Sorcerer progression

| Blocker | Earned entry evidence | Immediate-offense copy |
| --- | --- | --- |
| Earth Myrmidon | Cases 18 and 19 spend their openings on Mirror Image and Boost. Goad and repeated Shield Slam or Tremor leave both enemies at 148 HP. | Both win on the first opportunity. |
| Behemoth | Case 62 arrives with 281/570 HP and no healing potions. The lethal hit kills Behemoth and the linked route still falls. | Wins in 7 turns. |
| Lich | Case 66 dies in 21 turns with the enemy still at 232 HP and Health Potions still carried. | Wins in 14 turns. |
| Displacer Beast and Wyvern | On independent seeds, upkeep and potion use delay attacks even with ample mana. | All five copies win. |
| Warforged | Seed 2027 case 66 arrives with 34/603 HP and dies before its first action. | Both policies lose earned. Immediate offense wins the rested copy. |

Immediate offense recovers nine of ten earned losses in copies. In the
linked comparisons, both seed 2718 cases progress from Displacer Beast
defeats to verified endings. The original eight gain progress past
Earth Myrmidon, Behemoth and Lich, with three endings versus four in the
control. Cases 22 and 66 fall on cursed returns at 28 and 33 Polydipsia
turns respectively, both with full mana and no health potions. The 2027
Warforged route gets past that leg and stops at Archvile. Both 8675309
routes get past Wyvern and stop at Wyrm or Wind Myrmidon. These linked
outcomes keep general post-Golem pressure an opt-in comparison.

### Ordinary fights and the late bosses

Immediate offense removes all four reproduced 100-turn fights but
leaves case 54 without a legal route once its Old Keys run out.
The sustained-fight policy keeps the usual opening and uses immediate
offense once at least 14 scheduled opportunities have passed and the
enemy still has more than half its HP. In the seven-route comparison
it preserves all seven endings. On the same positions and battle seeds,
the three Templar Archvile fights go from 116/114/114 to 30/38/44
turns and the Cleric Behemoth goes from 106 to 51. Total linked combat
turns fall from 16,498 to 15,674.

| Linked comparison | Endings | Red Dragon winning median | Cerberus winning median | True Vesperion winning median |
| --- | ---: | ---: | ---: | ---: |
| Templar control | 6/6 | 74 | 49 | 80 |
| Templar forecast guard and sustained ordinary pressure | 6/6 | 56.5 | 43 | 72.5 |
| Wizard control | 4/4 | 79 | 81.5 | 62 |
| Wizard forecast guard on Red Dragon only | 4/4 | 37.5 | 87 | 68 |
| Wizard forecast guard across all three fights | 3/4 | 37.5 | 36 | 41 |

Wizard late pressure retains all four earned and rested matched
Cerberus victories, but case 65 loses its actual linked Cerberus with
either immediate pressure or the phase-window policy after the faster
Dragon. Keeping the established Cerberus tactic preserves the ending
and takes 121 turns on that route. Templar Red Dragon and true
Vesperion still exceed their targets in most linked runs. Preserve the
existing phase rules while comparing Wizard defense and resources
between the Dragon and Cerberus, and Templar offense during exposed
Vesperion turns.

### Jeweler affordability and headless Pygame

In the 26-route diverse cohort, all 18 Jeweler arrivals across all seven
races could buy Dharma. Listed prices ranged from 20,652 to 26,923 gold.
The lowest pre-purchase balance was 105,397. Six control characters had
less than the pendant's price after their usual purchases, so
prioritizing the pendant still matters. Verified endings rise from
13/26 to 17/26. Arcane Trickster, both Templars and Crusader now finish.
Archdruid reaches the 200-turn timeout with or without the pendant.
Keep the current price and unlock.

In the seed-2 Pygame replay the merged baseline settles victory after
a lethal True Strike on Behemoth. The patched screen logs one Meteor
and settles defeat with no XP or loot. Separate headless fixture checks
drive the Church menu after a potion holds a thirst tick, select learned
Ice Block against Archvile, and force contact and the kill roll on
Oblivion. The Dharma wearer survives while the Shadow damage and stat
drain still appear in the combat log. Hands-on timing and clarity
checks remain in the [playtest queue](playtest/CURRENT.md#campaign-duration-and-class-counterplay).

## Diverse campaign balance audit after PR 168

The [audit plan](exec-plans/active/2026-12-28-diverse-campaign-balance.md)
records the seeds, policies, and export commands. Each race on a class
path uses that path's same starting seed, optional itinerary and
preparation. The standard cohort has 26 cases. The extended grid
includes all 106 legal race/class combinations across the 24 paths.

### Effect of the merge and the opt-in tactics

The 26 canonical rows from the PR 167 and PR 168 merges agree on linked
combat, resources, story and route outcomes under the same policy
(`windows` and `death-protection`). Both yield 17 verified endings,
3,982 linked encounters, and 31,809 scheduled turns. The Behemoth
lethal-turn correction belongs to Pygame. Its runtime replay verifies
the Meteor separately from these headless campaigns.

| Same 26 diverse cases | Verified endings | Linked turns | Red Dragon median | Cerberus median | True Vesperion median |
| --- | ---: | ---: | ---: | ---: | ---: |
| Merged control | 17 | 31,809 | 54 | 56 | 70 |
| Scoped tactics | 17 | 31,785 | 58 | 56.5 | 85 |
| Stacked tactics | 17 | 31,749 | 58 | 56.5 | 70 |

Only Dwarf and Human Templars change in the canonical cohort. The
scoped Dwarf route takes 60 → 71 turns on Red Dragon and 46 → 55 on
Cerberus. The Human takes 39 → 61 on Red Dragon, 42 → 39 on Cerberus,
and 70 → 85 on true Vesperion. The stacked approach brings the two
true finales to 50 and 58 turns, respectively. These net totals are
small beside the changes to individual fights. The
[canonical comparison CSV](../reports/campaign_progression/2026-12-28-diverse-balance-canonical.csv)
retains all four modes.

### All legal race/class pairings

Both policies produce the same 63 verified endings out of 106 starts,
with 41 gameplay stops and two execution errors. Six routes differ in
their linked fights. Across 15,504 encounters per policy, scheduled
turns move from 113,642 to 113,459. Winning boss medians move from
47 to 45.5 for Red Dragon, 52.5 to 54 for Cerberus, and 83 to 84 for
true Vesperion. The [race grid CSV](../reports/campaign_progression/2026-12-28-diverse-balance-grid.csv)
records all outcomes, including technical stops.

| Matched case | Earlier policy | Scoped policy | Stacked policy |
| --- | --- | --- | --- |
| Half Elf Wizard | Red Dragon 103, Cerberus 38, Vesperion 35 | 23, 38, 35 | 23, 94, 53 |
| Half Orc Wizard | 59, 74, 42 | 40, 57, 42 | 40, 94, 41 |
| Half Elf Templar | 48, 44, 87 | 27, 65, 84 | 27, 65, 78 |
| Gnome Templar | Red Dragon 61, Cerberus 42, defeat to Mind Flayer | 63, 74, same first blocker | 63, 74, same first blocker |

The Wizard Dragon-only tactic helps both Wizard finishers. Applying
the whole stack costs both of them turns at Cerberus. The broader
Templar and Wizard stack keeps five of nine endings in that subset,
the same five as both grid policies.

### Difficulty to prioritize

| Path | Scoped endings | Evidence |
| --- | ---: | --- |
| Hierophant | 0/4 | Every race loses to the Funhouse Mimic. On seed 314159, Human times out at Jester and Dwarf times out at an ordinary Basilisk with 483 HP and the enemy at 312 HP after 60 Cleanse casts. |
| Knight Enchanter | 0/5 | Human and Gnome reach Cerberus and time out at 200 turns with 626 and 724 HP left. The other three lose before second promotion. |
| Archdruid | 0/3 | Half Elf times out at Vesperion with 896 HP and the boss at 227 HP after 68 Bolt casts. Human falls to Archvile and Elf to Jester. Half Elf and Elf both fall to Jester on the holdout. |
| Seeker | 1/6 | Half Orc finishes. Human, Elf, Half Elf and Gnome die at Nightmare, and Half Giant dies at Behemoth. Human finishes on the holdout while Half Giant falls to Mind Flayer. |
| Thaumaturgist | 0/4 | Elf and Gnome lose to Minotaur. Human and Half Elf encounter the Conjurer action dispatch error. |

The Funhouse accounts for 11 first stops at the Mimic and five at
Jester. Removing only that optional detour on the primary Hierophant
itinerary lets Human and Dwarf complete the ending. Half Elf and Gnome
then time out at Unicorn as Clerics. Nightmare accounts for eight first
stops across the grid. The timeout examples with hundreds of HP remaining
point to damage or action selection. The earned character still has to
survive the preceding route to reach those fights.

Conjurer learns Nightmare Fuel into `Spells`, but the ability
factory returns a skill with `use()`. Human and Half Elf hit the
missing `cast()` error on the main seed, and Gnome hits it on the
holdout. Both main-seed cases reproduce the same crash on the PR 167
merge against Brown Slime at (1, 5) on floor four. An isolated probe
places the already learned ability in
`Skills` after training. Human then finishes, Half Elf loses to
Wyrm, and Gnome loses to Cerberus. The probe outcomes are recorded
separately from the merged grid.

### Where the bosses may be too easy

The low-pressure screen requires a win below the lower turn target
(40 for Red Dragon and Cerberus, 50 for true Vesperion), at least 75%
HP remaining, and zero combat consumables. Fourteen scoped grid routes
have at least one such fight.

- **Human Lycan gives the strongest repeat signal.** Red Dragon takes
  14 and 17 turns at 95% and 83% HP on the two seeds, with no consumables.
  The holdout Cerberus also takes 21 turns with 78% HP and no consumables.
  Mortal Strike accounts for most attacks in each of these fights.
- **Rogue merits encounter-specific review.** All five races finish,
  and Red Dragon takes 19–26 turns with zero consumables and at least
  83% HP in the primary grid. Elf and Gnome both spend 30 turns on
  Cerberus without recorded damage. Stumble Upon repeatedly leaves the
  bosses prone. Elf Cerberus takes 79 turns on the holdout, and its
  Archvile and true finale take 120 and 128.
- **Dwarf Grandmaster of Arms beats Red Dragon in 31 turns on both
  seeds and Cerberus in 37 and 34, with zero consumables in these four
  fights.** True Vesperion takes 55 and 57 turns and uses consumables.
- **Half Orc Ninja is seed-sensitive.** It wins the primary Red Dragon
  in 17 turns with 84% HP and no consumables. On the holdout it falls
  to Mind Flayer, while Human Ninja reverses the matchup and finishes.

Beast Master and Berserker each finish on all six legal races, and
Arcane Trickster and Rogue finish on all five. The strongest raw
completion counts include Half Orc at 13/15 and Dwarf at 7/8. Elf
finishes four of 15 starts. Those race totals span different legal
lineages. The matched class rows and holdouts carry more weight for
balance decisions.

The [holdout and diagnostic CSV](../reports/campaign_progression/2026-12-28-diverse-balance-holdout.csv)
records seven endings from 19 selected starts, with 11 gameplay stops
and one execution error, followed by the separate routing and Funhouse
comparisons. The holdout also catches the 120-turn Elf
Rogue Archvile and 200-turn Dwarf Hierophant Basilisk. There are no
100-turn ordinary fights in the primary grid. Hands-on validation
should compare the easy boss openings and these ordinary sustain
loops before changing shared skills or enemy coefficients.

### Conjurer Nightmare Fuel dispatch repair

The learned Nightmare Fuel node now places the existing ability in
Skills, where the battle engine invokes its `use()` implementation.
Save loading moves the old spellbook entry to Skills. The shortcut's
`nightmare_fuel` reference still resolves to that one learned ability.

| Audit case | Seed | Result after the dispatch repair |
| --- | ---: | --- |
| 57 Human Thaumaturgist | 8675309 | Ending and save round-trip verified |
| 58 Half Elf Thaumaturgist | 8675309 | Defeat at Wyrm |
| 59 Gnome Thaumaturgist | 314159 | Defeat at Cerberus |

All three former crash cases completed the campaign verifier with
zero invalid intents. The focused regression trains through the real
tree, loads both current and old spellbook placement, resolves the
saved shortcut and deals damage to a sleeping target for 20 MP.
A headless Pygame check on the old save also displayed and executed
the corrected skill shortcut through the combat menu.

To reproduce, use `tools.campaign_diversity --cohort race-grid
--linked-only --control --counterplay --pacing --study windows
--study death-protection --study ordinary-pressure --study guard
--study wizard-dragon-pressure` with a new output directory. Select
cases 57 and 58 with repeated `--case-index` flags. In a separate run
select case 59 and pass `--seed 314159`.

## Cleric and Hierophant attrition

The comparison reran the four legal Hierophant paths on the PR 170 merge.
Each pair retained the race, seed, earned preparation, expanded instances,
patrols, Cockatrice and the Funhouse trap. The test policy uses an available
cure for Doom, prioritizes offense and earlier HP recovery against the
token Mimics, and retrieves a disarmed weapon against Jester. It uses
non-Holy offense against Unicorn and guards Basilisk's forecast gaze
without repeatedly curing brief or survivable effects. It retains existing
combat rules and resources.

| Seed | Race | Control through the Funhouse | Scoped tactics through the Funhouse |
| --- | --- | --- | --- |
| 8675309 | Dwarf | First Mimic defeat | Ending and save round-trip verified |
| 8675309 | Human | First Mimic defeat | Ending and save round-trip verified |
| 8675309 | Half Elf | First Mimic defeat | Ending and save round-trip verified |
| 8675309 | Gnome | First Mimic defeat | Ending and save round-trip verified |
| 314159 | Dwarf | First Basilisk timeout | Red Dragon timeout, 647 enemy HP left |
| 314159 | Human | Jester timeout | Red Dragon timeout, 66 enemy HP left |
| 314159 | Half Elf | Third Mimic defeat | Ending and save round-trip verified |
| 314159 | Gnome | Third Mimic defeat | Ending and save round-trip verified |

The study yielded six verified endings out of eight, up from zero with the
same route through the trap. Every candidate collected four tokens and
defeated Jester. All 16 runs recorded zero invalid intents.

- **Funhouse.** On 8675309 the four first Mimics took 16–22 turns with one
  Cleanse cast each. Jester took 33–118 turns across both seeds. Human's
  holdout went from a 200-turn Jester timeout to a win in 80.
- **Unicorn.** The Half Elf and Gnome controls with an alternate benchmark
  itinerary that skipped the trap had previously timed out after 200 turns
  and spent 43 and 42 casts on Smite respectively. Through the trap with
  the scoped tactics, each won its first two Unicorns in 13 and 7 turns.
  The encounters downstream of different itineraries carry different gear,
  XP and supplies.
- **Basilisk.** The Dwarf holdout used Cleanse 60 times and dealt zero
  damage in the 200-turn control. With the candidate, it won in 24 turns
  with zero Cleanse casts. Across the four holdout candidates, the first
  Basilisk took 21–28 turns. The Gnome cleared three on the linked route.
- **Red Dragon.** All eight candidates reached the dragon. On the holdout,
  the Dwarf and Human timed out with 1,058 and 848 HP left, respectively.
  The Gnome won in 198 turns. These results leave a late-fight pacing
  problem to address separately.

Copied fights on the Dwarf holdout's earned entry builds confirmed the result.
The third Mimic went from a 26-turn defeat to a 14-turn victory at carried
HP/MP. At full HP/MP, the control won in 23 turns and the candidate in 14.
The first Basilisk timed out under the control in both conditions. The
candidate won in 24 turns at carried resources and 22 at full HP/MP.

### Reproduce the attrition comparison

Run from the repository root. Omit `--study cleric-attrition` for the matched
control and repeat with seed 314159. Use a new output directory for each run.
Replace `--linked-only` with `--diagnostics` to collect copied encounter comparisons.

```bash
export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy
export FORSAKEN_TENET_DATA_DIR="$(mktemp -d)"
./.venv/bin/python -m tools.campaign_diversity --cohort race-grid \
  --control --counterplay --pacing --linked-only \
  --study windows --study death-protection --study ordinary-pressure \
  --study guard --study wizard-dragon-pressure --study cleric-attrition \
  --case-index 5 --case-index 46 --case-index 47 --case-index 48 \
  --seed 8675309 --workers 4 --output-dir /tmp/cleric-trap-8675309
```

Combat display regressions cover what Cleanse removes, continuing to allow
the action, and the absorption label under Sight. SDL replays exercise
the Cleanse menu and Unicorn label in the active dungeon combat display. The
[playtest queue](playtest/CURRENT.md#funhouse-attrition-and-ordinary-blocker-acceptance)
tracks hands-on acceptance.

## Four-class campaign balance

The matched comparison starts from the PR 171 merge. It pairs the same
18 legal race/class routes on seeds 8675309 and 314159. Both arms retain
the prepared expanded-instance itinerary, Cockatrice, the automatic
Funhouse trap, and the PR 171 Cleric/Hierophant policy. The candidate
uses only learned actions, owned gear and supplies bought with earned
gold. The selective study flags control the benchmark decisions.
Earlier Surge training and duplicate replacement at the Harmony cap
are gameplay changes.

- **Knight Enchanter.** Hold Defend for the threatening Maul or breath
  opportunity. Use the remaining turns for offense, including the cooled
  or grounded window. For Spellblade at Jester, spend turns on damage,
  recovery and retrieving a disarmed weapon.
- **Archdruid.** Use Regrowth before acute damage can overwhelm recovery
  and avoid melee into Archvile's active shadow armor. At level 75, the
  earned study trains Storm Memory and Fourfold Surge. An incoming distinct
  aspect can replace a duplicate at full Harmony, so repeating a spell
  can no longer fill the meter in a way that blocks a second aspect.
  The candidate uses offensive Surge during an exposed phase.
- **Hierophant.** Use the visible timeline to Defend for Red Dragon's breath
  release and apply offensive pressure in the other turns.
- **Seeker.** Fund a small Great Health Potion reserve from the post-Watchpost
  purse, prioritize recovery in Nightmare's airborne phase, and press the
  grounded target. The Knight Enchanter route also buys that reserve, with
  its earlier caster continuing to use Ice Lance where effective. At Cerberus,
  use the Maul's forecast and the cooled window; at Behemoth, press when able
  and use available recovery. The Meteor reaction and damage rules carry through.

### Results

| Path | Seed 8675309 control → candidate | Seed 314159 control → candidate | Total |
| --- | --- | --- | --- |
| Knight Enchanter | 0/5 → 4/5 | 1/5 → 3/5 | 1/10 → 7/10 |
| Archdruid | 0/3 → 3/3 | 0/3 → 1/3 | 0/6 → 4/6 |
| Hierophant | 4/4 → 4/4 | 2/4 → 4/4 | 6/8 → 8/8 |
| Seeker | 1/6 → 4/6 | 3/6 → 4/6 | 4/12 → 8/12 |
| **Total** | **5/18 → 15/18** | **6/18 → 12/18** | **11/36 → 27/36** |

All 72 runs had zero invalid intents. The exporter checked each completed
ending for an epilogue save round-trip. Every control completion was retained.
The [route receipts](../reports/campaign_progression/2026-12-28-four-class-balance-routes.csv)
retain the per-race failures and the stage and level where each one stopped.

The Copycat fix from the reliable-class follow-up prompted a rerun of all
36 candidates. The `post-copycat` receipts retain all 27 endings and add a
Human Archdruid holdout ending, for 28 total. The Human won true Vesperion in
191 turns. Excluding exploration abilities from the copy pool can change
ordinary encounter outcomes and resources carried later in the route.

- **Knight Enchanter.** Human and Gnome turned 200-turn Cerberus timeouts
  into wins in 47 and 45 turns on the primary seed and both finished.
  Half Elf still fell at Nightmare on that seed. Elf and Gnome stopped
  at Basilisk as Spellblades on the holdout.
- **Archdruid.** Half Elf's primary true finale went from a 200-turn
  timeout to a 146-turn win with seven Surges. The candidate's exposed
  windows and earlier training helped Elf and Human complete on the same
  seed. On the holdout, Half Elf went from defeat at Jester to a 157-turn
  true-finale win with nine Surges. Human still timed out with 479 enemy
  HP left, and Elf stopped at Warforged.
- **Hierophant.** Dwarf and Human cleared their holdout Red Dragon in
  55 and 70 turns after timing out at 200. Both verified the ending.
- **Seeker.** Human and Half Elf cleared their primary Nightmare failures.
  Half Giant got past Behemoth and finished on the primary seed. Gnome
  finished on the holdout. Elf and Gnome still fell at Nightmare on the
  primary seed. Elf still fell to a Funhouse Mimic and Half Giant to
  Mind Flayer on the holdout.

Copied fights on the primary candidate's earned builds separated tactics
from recovery. Gnome Knight Enchanter's Cerberus went from 153 to 45
turns at carried HP/MP and from a timeout to a 45-turn win at full HP/MP.
Human Seeker's Nightmare went from a 61-turn defeat to a
60-turn win at carried HP/MP, and from 41 to 35 turns at full HP/MP.
Dwarf Hierophant's Red Dragon went from 194 to 61 turns at carried HP/MP
and from a timeout to a 53-turn win at full HP/MP. Half Elf Archdruid's
true Vesperion went from a timeout to a 146-turn win at carried HP/MP,
and from 184 to 120 turns at full HP/MP. These comparisons reuse the
same gear, training, enemy and seed within each copied pair.

The SDL replays exercise the Nightmare and Red Dragon flight cycles
and Behemoth's actual Meteor reaction. The
[playtest queue](playtest/CURRENT.md#campaign-duration-and-class-counterplay)
records hands-on checks for the new choices.

### Reproduction

Run from the repository root, changing the output directory and seed for
each run. Omit `--study four-class-balance --study archdruid-surge` for the
policy control. To reproduce the pre-change production control, use the
PR 171 merge revision. Replace `--linked-only` with `--diagnostics` and select a small subset
for copied comparisons at carried and full HP/MP.

```bash
export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy
export FORSAKEN_TENET_DATA_DIR="$(mktemp -d)"
./.venv/bin/python -m tools.campaign_diversity --cohort race-grid \
  --control --counterplay --pacing --linked-only \
  --study windows --study death-protection --study ordinary-pressure \
  --study guard --study wizard-dragon-pressure --study cleric-attrition \
  --study four-class-balance --study archdruid-surge \
  --case-index 1 --case-index 5 --case-index 11 --case-index 15 \
  --case-index 30 --case-index 31 --case-index 32 --case-index 33 \
  --case-index 34 --case-index 46 --case-index 47 --case-index 48 \
  --case-index 63 --case-index 64 --case-index 65 --case-index 66 \
  --case-index 78 --case-index 79 --seed 8675309 --workers 4 \
  --output-dir /tmp/four-class-8675309
```

## Reliable class balance audit

This pass separates finishing the campaign reliably from winning a specific
boss with little pressure. It replays all 31 legal race routes for Arcane
Trickster, Beast Master, Berserker, Grandmaster of Arms, Lycan and Rogue
on each route's primary seed and on 314159. A third seed, 271828, screens
15 selected routes that previously finished or showed low boss pressure.
The original preparation and the automatic Funhouse trap apply to each run.
The third-seed subset is targeted, so its aggregate should be compared
within the selected cases.

A low-pressure result uses the existing screen: fewer than 40 turns at
Red Dragon or Cerberus, or 50 at true Vesperion, while retaining at least
75% HP and spending zero combat consumables. For the class-level view,
ending verification takes precedence, with ordinary fight duration, supplies
and retreats recorded alongside the boss results.

The third seed reproduced a distinct failure in the Funhouse Copycat on
Half Giant, Dwarf and Half Orc on the Beast Master path. The enemy copied an
exploration-only Detect spell, and its combat dispatch raised a TypeError.
The copy pool now accepts combat abilities only. The fault is tracked as an
execution failure in the pre-fix runs, and the post-fix cohort determines
balance outcomes.

### Campaign results

| Class | Original seed | Holdout 314159 | Targeted 271828 | Total endings | Median consumables on completed routes |
| --- | --- | --- | --- | --- | --- |
| Berserker | 6/6 | 6/6 | 2/2 | 14/14 | 6 |
| Grandmaster of Arms | 5/6 | 6/6 | 3/3 | 14/15 | 14.5 |
| Beast Master | 6/6 | 5/6 | 3/3 | 14/15 | 19 |
| Arcane Trickster | 5/5 | 2/5 | — | 7/10 | 18 |
| Rogue | 5/5 | 3/5 | 2/4 | 10/14 | 19 |
| Lycan | 2/3 | 2/3 | 2/3 | 6/9 | 10.5 |
| **Total** | **29/31** | **24/31** | **12/15** | **65/77** | — |

The [route and boss receipts](../reports/campaign_progression/2026-12-28-reliable-class-audit-routes.csv)
retain every first blocker. All 77 route receipts had zero invalid
intents. All three post-fix Beast Master cases at 271828 finished.

- Berserker was the only undefeated class in the tested sample. Few of
  those wins met the low-pressure screen. Grandmaster of Arms lost a
  Half Giant at the Funhouse Mimic on the original seed. Beast Master
  lost a Half Elf at Basilisk on 314159.
- Arcane Trickster had no low-pressure late boss receipts. Gnome fell
  at a Mimic and Elf and Half Elf fell at Mind Flayer on 314159.
- Rogue met the low-pressure screen in seven Red Dragon wins, but Elf
  and Gnome never reached that fight on 271828 because of Archvile.
  Human and Half Orc finished both holdouts.
- Human Lycan finished on all three seeds and met the low-pressure
  screen at Red Dragon in 14, 17 and 19 turns with zero consumables.
  Half Elf also had three low-pressure Red Dragon wins, yet lost at the
  true finale on the original seed. Elf died to a different ordinary
  enemy on each holdout.

### Reproduction

Use the four-class campaign command above, preserving the study flags and
selecting these case indices. Each run needs a fresh output directory.

| Seed | Case indices |
| --- | --- |
| 2027 | 2, 16, 22, 35–38, 80, 81, 96–100 |
| 8675309 | 3, 17, 23, 39–42, 82–86, 101–105 |
| 314159 | All 31 indices in the first two rows |
| 271828 | 3, 16, 17, 22, 23, 39, 41, 42, 80, 81, 85, 86, 100, 101, 105 |

The copied fight controls reuse the linked entrant and battle seed with both
carried HP/MP and full HP/MP. To test an alternative action, the comparator
returns zero for the named attack in the existing policy's damage score, then
lets that policy select among the other learned actions. For the Prone
sensitivity, the comparator adds Prone protection to the copied boss while
leaving Stumble Upon available with its normal hit and damage.

### What reduces boss pressure

**Rogue's repeatable Prone is the clearest lever.** On the primary seed, Elf
and Gnome Rogue each finished Red Dragon in 19 turns and Cerberus in 30
with zero recorded Cerberus damage. Giving the copied bosses Prone protection
while leaving Stumble Upon available took Red Dragon to 80 and 81 turns and
Cerberus to 85 turns for both races. In the holdout Elf fight, the same change
took Red Dragon from 31 to 80 and Cerberus from 79 to 105. All of these copied
fights still ended in victory. Test a limited repeat-control response in
these encounters before touching the Rogue's ordinary fights. The Prone
protection is a diagnostic probe.

**Human Lycan's Red Dragon remains quick with basic attacks.** The copied
carried-resource Red Dragon fights take 14 and 17 turns on seeds 2027 and
314159. Suppressing Mortal Strike in the policy takes those wins to 17
and 19 turns. At Cerberus, the same test takes a 47-turn win to a timeout
on 2027 and a 21-turn win to a 39-turn win on 314159. The early Dragon
advantage is wider than Mortal Strike, while Cerberus is substantially
more sensitive to that move.

**Dwarf Grandmaster of Arms and Berserker merit different reads.** Dwarf
Grandmaster clears Red Dragon in 31 turns on the first two seeds and
Cerberus in 37 and 34, all without combat consumables. On 271828 the
same path takes 52 and 60 turns with one consumable in each fight, then
wins true Vesperion in 32 turns with two consumables. Several Berserker
Cerberus wins meet the screen, but ordinary route reliability and late-boss
pressure should be monitored separately. Charge is common to the fast
Warrior-line wins, so the receipts support comparing its contribution
in the named encounters before changing a class-wide coefficient.
