# Execution plan: first promotion before Nightmare

Status: Authored progression implemented after PR #140; linked combat acceptance remains open

## Goal and scope

- Establish the owner's intended early boss readiness progression: historically
  about level 10 or higher for Minotaur (reassess after the recent changes),
  about 20 for Barghest, 25 for optional Pseudodragon, and 30 (71,587 total XP)
  and first promotion for Nightmare. The ordinary first-time main campaign
  must support this pacing; optional content can accelerate it. Preserve
  Nightmare's authored tier-three identity, combat coefficients and
  Quadrata location. These are approximate player-readiness targets, not
  reinstated quest level gates or a requirement that every victory occur
  at exactly that level.
- Expand early authored quests and instance-like settings in the opening
  floors. Redistribute part of the late 500,000-XP Holy Relics reward among
  earlier chapter milestones. Do not require the Watchpost, Pseudodragon,
  other optional locations, bounty grinding, or repeated random battles.
- Preserve the existing six-relic aggregate quest, final threshold, story
  knowledge limits, later Liora/Tavin sequence and progression-tree ownership.
  Players choose a promotion; no automatic promotion or new boss level gate.
- Owners: [quest story integration](../../QUEST_STORY_INTEGRATION_DESIGN.md#pre-nightmare-promotion-pacing),
  [progression evidence](../../history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#pre-nightmare-promotion-target),
  [world encounter rules](../../DUNGEON_WORLD_ENCOUNTER_DESIGN_GATES.md),
  and [class kit gates](../../CLASS_KIT_DESIGN_GATES.md).

## Evidence and budget

The #139 linked ordinary Nightmare arrivals have only 4,308–6,483 XP
(levels 12–14); instance arrivals have 15,978–17,767 XP (levels 18–19).
The modeled named-only route reaches Nightmare at 2,025 XP. Budget roughly
70,000 additional *pre-encounter* required-path XP as a starting planning
envelope against the named control, then refine against the authored
minimum legal routes and actual completion/settlement order. This is
not an approved flat award or XP multiplier.

The owner clarified these milestones from prior manual playtesting; in
particular the former Minotaur quest level-10 offer was selected when
the encounter generally required that level. The original playtest and
the recent automated low-level victories occurred under different
combat balance. Do not treat the latter as an approved replacement
readiness curve or automatically revert recent changes.

| Reference encounter | Approximate character level | Cumulative XP at level | XP between reference levels |
| --- | ---: | ---: | ---: |
| Minotaur | 10 (historical; reassess) | 2,100 | 2,100 from creation |
| Barghest | 20 | 19,850 | 17,750 |
| Pseudodragon (optional) | 25 | 40,321 | 20,471 |
| Nightmare | 30 | 71,587 | 31,266 |

The last column is the progression envelope between reference levels,
not suggested individual quest payouts. Pseudodragon is optional, so a
player skipping it must still have access to adequate required-path XP
before Nightmare. Later boss reference levels have not yet been specified.

Stagger the rewards so upgrades help players survive the route earning
them, not just the final fight. Candidate checkpoints:

| Window | Candidate content / source | Readiness intent |
| --- | --- | --- |
| Opening, before Minotaur | Existing town errands and a short required patrol investigation accessible in safer opening corridors | Support the historical level-10 readiness reference; verify current difficulty before deciding whether earlier preparation is sufficient |
| Between Minotaur and Triangulus | An authored patrol or sealed-chamber investigation and chapter-two settlement | Gradual progression toward level 20 for Barghest, with enough resources for deeper floor-one travel |
| Triangulus report / follow-up | Transfer a measured share of aggregate Holy Relics XP into the existing story settlement and later chapter reports | Reward the actual first relic; begin floor two around the early twenties, not a single level-30 jump |
| Floor two, Pseudodragon approach | Required-path investigations and access to a distinctive optional encounter | Make level-25 readiness achievable for challengers without requiring Pseudodragon's victory or reward |
| Floor two before Quadrata | Required connected investigation with new distinct dungeon spaces, escalating encounters, early clues, and timely turn-ins | Progress through the twenties; reach 71,587 XP and gain the real prerequisites/points for promotion before Nightmare |
| Optional branches | Existing Watchpost and new side investigations | Earlier promotion or additional earned resources, never prerequisites for the normal campaign route |

These are planning windows, not finalized quests, coordinates, or reward
numbers. Size the required early budget first; preserve current optional
settlements. Separate XP transferred from the aggregate payout (matching
debit) from genuinely new content XP and budget gold/equipment against
earned expedition costs. The old final 500,000 award is not extra retained
XP to add on top of the transferred amount. Reproject the second
promotion and post-relic finale to avoid creating a new late-game gap.

## Milestones and acceptance

- [x] Diagnose the pre-encounter gap; obtain owner approval for normal-path
  promotion, authored expansion and chapter XP redistribution.
- [x] Establish quantitative checkpoint budgets across all 24 promotion
  paths/two seeds, including alternative first-relic access, the existing
  offer delay, optional-free normal route, and earlier survival.
- [x] Draft concrete early quest/story/map packet, including names, offers,
  repeat-safe objective and settlement rules, accessibility, and reward
  transfer ledger. Confirm any new narrative locations and gates before
  implementation.
- [x] Implement staged story rewards and authored early-content slices on
  a feature branch; validate one-time grants after save/load, out-of-order
  discovery and repeat interactions, no legacy migration or fabricated XP.
- [ ] Exercise actual paid preparation and chosen first promotions before
  Nightmare with a fresh-character linked route across classes. Compare
  optional-free and exploration runs, return/supply attrition, actual
  promotion gates and offered abilities, and no-grind pace. Keep the
  historical and experimental policies distinct.
- [ ] Reassess Minotaur, Barghest, optional Pseudodragon and Nightmare at
  their intended readiness levels with attainable earned equipment. Recent
  opening-boss reductions were calibrated against underleveled arrivals,
  so check for triviality as well as attrition. Adjust specific encounters
  only if the intended-level results justify it; retain telegraphs and
  counterplay. Verify subsequent relic/quest progression and revised late
  XP supply. Establish later boss targets with the owner before tuning.

Manual playtest remains required: check coherent early story, meaningful
level pacing and choices, clear promotion availability, and visible
progression on both the normal and optional exploration routes.


## Implemented slice and outstanding acceptance

See the [reward ledger and measured evidence](../../history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#authored-early-patrol-progression).
The four investigations and transfer are implemented with no new hard gate;
all 24 paths meet the quantitative budget for both seeds. Eight of ten
linked optional-free paths reached Nightmare at level 30 and promoted;
one of eight won. Footpad and optional Pseudodragon failures remain,
and Barghest's 48/48 rested victories warrant review. Broader linked
exploration policies, encounter tuning, subsequent resource progression
and manual narrative acceptance remain open. Existing maps use ten safe
record tiles; separate instance art and layout expansion remain possible.

The subsequent [intended-tier review](2026-12-24-intended-tier-encounter-review.md)
addresses the encounter and broader linked exploration checks above;
floor-three and later readiness and manual narrative acceptance remain open.
