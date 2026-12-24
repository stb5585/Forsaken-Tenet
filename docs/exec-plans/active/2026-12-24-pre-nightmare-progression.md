# Execution plan: first promotion before Nightmare

Status: Owner direction approved; design and implementation after PR #139

## Goal and scope

- Establish achievable level-30 first-promotion readiness (71,587 total XP)
  on the ordinary first-time main campaign route before Nightmare, ideally
  earlier for players who complete optional content. Preserve its authored
  tier-three identity, combat coefficients and Quadrata location.
- Expand early authored quests and instance-like settings in the opening
  floors. Redistribute part of the late 500,000-XP Holy Relics reward among
  earlier chapter milestones. Do not require the Watchpost, Pseudodragon,
  other optional locations, bounty grinding, or repeated random battles.
- Preserve the existing six-relic aggregate quest, final threshold, story
  knowledge limits, later Liora/Tavin sequence and progression-tree ownership.
  Players choose a promotion; no automatic promotion or new boss level gate.
- Owners: [quest story integration](../../QUEST_STORY_INTEGRATION_DESIGN.md#pre-nightmare-promotion-pacing),
  [progression evidence](../../CAMPAIGN_PROGRESSION_VERIFICATION.md#pre-nightmare-promotion-target),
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

Stagger the rewards so upgrades help players survive the route earning
them, not just the final fight. Candidate checkpoints:

| Window | Candidate content / source | Readiness intent |
| --- | --- | --- |
| Opening, before Minotaur | Existing town errands and a short required patrol investigation accessible in safer opening corridors | Prepared base class, roughly level 5–7; avoid making the early boss trivial |
| Between Minotaur and Triangulus | An authored patrol or sealed-chamber investigation and chapter-two settlement | Character can sustain deeper floor-one travel and Barghest; approximately level 10–15 |
| Triangulus report / follow-up | Transfer a measured share of aggregate Holy Relics XP into the existing story settlement and later chapter reports | Reward the actual first relic; begin floor two with a substantial advancement, not a single level-30 jump |
| Floor two before Quadrata | Required connected investigation with new distinct dungeon spaces, escalating encounters, early clues, and timely turn-ins | Progress through levels in the twenties; reach 71,587 XP and gain the real prerequisites/points for promotion before Nightmare |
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
- [ ] Establish quantitative checkpoint budgets across all 24 promotion
  paths/two seeds, including alternative first-relic access, the existing
  offer delay, optional-free normal route, and earlier survival.
- [ ] Draft concrete early quest/story/map packet, including names, offers,
  repeat-safe objective and settlement rules, accessibility, and reward
  transfer ledger. Confirm any new narrative locations and gates before
  implementation.
- [ ] Implement staged story rewards and authored early-content slices on
  a feature branch; validate one-time grants after save/load, out-of-order
  discovery and repeat interactions, no legacy migration or fabricated XP.
- [ ] Exercise actual paid preparation and chosen first promotions before
  Nightmare with a fresh-character linked route across classes. Compare
  optional-free and exploration runs, return/supply attrition, actual
  promotion gates and offered abilities, and no-grind pace. Keep the
  historical and experimental policies distinct.
- [ ] Evaluate Nightmare at attained promoted builds with earned equipment;
  adjust encounter-specific counterplay only if those tests justify it.
  Verify subsequent relic/quest progression and revised late XP supply.

Manual playtest remains required: check coherent early story, meaningful
level pacing and choices, clear promotion availability, and visible
progression on both the normal and optional exploration routes.
