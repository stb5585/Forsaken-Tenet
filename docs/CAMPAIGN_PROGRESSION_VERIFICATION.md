# Campaign Progression Verification

This guide documents reproducible progression checks and linked campaign evidence.
The [current playtest queue](playtest/CURRENT.md) tracks hands-on acceptance.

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

## Earlier campaign evidence

The [December 23–26 campaign evidence](history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md)
retains the original projections, matched routes, and reproduction commands.
Use the [current playtest queue](playtest/CURRENT.md) for outstanding hands-on
acceptance.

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
