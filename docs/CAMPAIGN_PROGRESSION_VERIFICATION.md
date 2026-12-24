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
