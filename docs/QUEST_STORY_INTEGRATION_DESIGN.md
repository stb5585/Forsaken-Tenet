# Quest Story Integration Design

Status: `Opening Story And Access-Based Quest Offers Implemented; Campaign Playtest Pending`

This document owns quest-system changes whose purpose is to stage story
information, preserve mystery, and keep quest guidance aligned with the
Forsaken Tenet canon. It complements `STORY_AND_ENDGAME_DESIGN.md`, which owns
the late-game Vesperion, Voluntas, Liminal Gap, and true-final route.

## Holy Relics Staged Mystery Chain

The level-1 main quest no longer tells the player to collect all six Holy
Relics immediately. That framing is mechanically useful but narratively too
certain: early NPCs should not understand the ultimate goal, the relic pattern,
or the identities behind the conflict.

The shipped chain starts with Sergeant-led uncertainty:

1. `Uncertain Reports` introduces patrol losses, sealed rooms, old symbols, and
   contradictory witness accounts.
2. `Cry Havoc!` points at the Barghest as a dangerous lead near one sealed
   chamber, not as the confirmed first guardian of six relics.
3. Finding the first relic updates `Uncertain Reports` to a report-back stage.
4. Turning in `Uncertain Reports` starts a 20-step exploration gap, after which
   the Sergeant offers `The Holy Relics` for explicit acceptance.
5. `The Holy Relics` then preserves the existing six-relic collection and final
   threshold gating behavior.

The exact opening sequence, copy, saved choices, migration behavior, and
verified runtime anchors are owned by
[`PROLOGUE_TRIANGULUS_PRODUCTION_PACKET.md`](PROLOGUE_TRIANGULUS_PRODUCTION_PACKET.md).

Early-game copy must not name Vesperion, Voluntas, the busboy identity, the
Hooded Figure truth, or true-final route mechanics. It may hint at old
principles, relic-light, sealed chambers, and incomplete reports.

## Accepted Campaign Quest Classification

The campaign audit assigns the fourteen formerly authored Main entries and the
owner-approved promotion of Something to Cry About to their accepted roles:

| Current quest | Accepted category | Campaign role |
| --- | --- | --- |
| `Uncertain Reports` | Main | Chapters 1-2 investigation. |
| `The Butcher` | Progression | Opens the first descent; its reward normally supplies the Old Keys for the Barghest route. |
| `Cry Havoc!` | Main | Chapter 2 Barghest confrontation. |
| `The Holy Relics` | Main | Chapters 2-8 aggregate campaign spine. |
| `Payback` | Side | Chapter 3 supporting threat. |
| `Ignis Equus` | Main | Chapter 3 Quadrata route. |
| `Lapidation` | Side | Chapter 4 supporting survivor arc. |
| `The Power of Elysia Compels You!` | Main | Chapter 4 Hexagonum route. |
| `Immovable Object` | Progression | Chapter 5 floor gate. |
| `A Bad Dream` | Main | Chapter 5 discovery of Joffrey's death. |
| `Something to Cry About` | Main | Chapter 5 Mad Waitress confrontation, Tavin’s key manipulation and Liora’s recovery. |
| `In the Day of Our Lord` | Main | Chapter 5 Domingo confrontation. |
| `Dracarys` | Main | Chapter 6 post-Polaris barrier. |
| `No Laughing Matter` | Side | Chapter 6 supporting false-guidance arc. |
| `Hotter Than Hades` | Main | Chapter 7 Infinitas route. |

`Main` is reserved for causal story progression. Every Main quest uses
explicit story-state prerequisites; the campaign spine now has no minimum
character level. Its existing level buckets are pacing references only. `Progression` is a distinct authored category for required
mechanical gates that do not advance the central narrative. `Side` remains
the runtime category for optional supporting content and may receive chapter
role metadata. `Bounty` remains outside the authored campaign route.

The runtime supports `Main`, `Progression`, `Side`, and `Bounty`. All approved
categories in the table are now authored and used at runtime: ten Main, two
Progression, and thirty Side quests (42 distinct authored quests). The
duplicate Busboy food contract is removed; no quest-category save migration is
supported under schema 3.

The Minotaur guards the first descent. Defeating it opens the second-floor
route; turning in The Butcher supplies the first Old Keys. Cry Havoc! requires
accepted Uncertain Reports, the reviewed ledger, and permanent evidence of a
way through the Barghest door: acquiring an Old Key, holding a Master Key,
Master Lockpick with a usable kit, or an already opened route. Alternate access
does not require Minotaur victory. Reporting Triangulus never closes an
unclaimed contract; prior boss evidence still receives credit. `Requires`
continues to mean turn-in, so Cry Havoc! must not require turning in Uncertain
Reports, which would put its offer after the first relic report.

`The Holy Relics` remains the aggregate six-relic quest. Polaris is represented
as one of its staged milestones, and `Dracarys` unlocks only after that
milestone. No separate Polaris quest is required.

`A Bad Dream` retains its rewards but is unavailable until
Joffrey's four living scenes and the preceding relic states are complete.
Domingo kills Joffrey after Vesperion's distorted evidence draws him onto the
fatal route. `In the Day of Our Lord` unlocks only after `A Bad Dream` is
completed.

## Story-Driven Eligibility — Runtime Contract

All authored Main, Progression, and Side definitions declare `"Level Gated": false`;
their numeric buckets remain recommended pacing levels and do not suppress
offers, hints, completion checks, or turn-ins. Bounty generation and town-service
opening levels retain their own rules.
Accepted quests remain visible even below their authored bucket, including
completed quests awaiting rewards. Current-schema saves retain their accepted
progress; older campaign saves are rejected rather than migrated.

| Main quest | Required story milestone |
| --- | --- |
| `Uncertain Reports` | Opening investigation offer; available from the start. |
| `Cry Havoc!` | Accepted `Uncertain Reports`, reviewed opening ledgers, and established Barghest-route access. Remains claimable after the investigation is turned in; existing Barghest kill/room evidence receives credit. |
| `The Holy Relics` | `Uncertain Reports` turned in, followed by 20 exploration steps; accept from the Sergeant. |
| `Ignis Equus` | First relic report turned in, 20 exploration steps afterward, and Triangulus recovered. |
| `The Power of Elysia Compels You!` | Quadrata recovered. |
| `A Bad Dream` | Joffrey has departed after his living scenes and prior relic reports. |
| `Something to Cry About` | A Bad Dream turned in; Liora has heard the truth and fled. Rescue her at the level-four cairn, return the wrong key to Tavin, open Joffrey’s locker, then witness her recovery. |
| `In the Day of Our Lord` | Joffrey departed, recovered on floor four, and `A Bad Dream` completed. |
| `Dracarys` | Polaris recovered and held in special inventory. |
| `Hotter Than Hades` | Polaris recovered, opening the final relic leg. |

`Requires` continues to mean a turned-in quest; `Requires Relic` names a
recovered relic. Shared core eligibility owns these rules and the special
story-state checks. High character level cannot bypass a missing milestone.
The usual Barghest approach uses The Butcher reward; alternate unlocking methods remain valid. Authored Side and remaining boss
quests now use the exploration-driven offers below. Rewards, world gates,
remain intact under the approved recategorized contract.

## Accepted Side-Quest Audit

The audit covers all twenty-nine entries currently authored under `Side` plus
the three entries moved from `Main`. Removal of the duplicate Busboy food
contract and owner-approved promotion of Something to Cry About leave thirty distinct authored Side quests. `Bounty` entries remain contract-style hunting content
and do not require individual campaign classification.

`Preserve` means that the quest's current function, target, and reward remain
valid. `Revise` means that the identifier and useful mechanics remain, but its
copy, ownership, prerequisite, or aftermath must change to fit the accepted
campaign. Chapter-role metadata is descriptive and must not itself become a
completion trigger.

| Side quest | Disposition | Accepted story role or required revision |
| --- | --- | --- |
| `Pandora's Box` | Revise | Chapter 6 supporting mystery. Preserve its objective and reward; rewrite Hooded Figure framing so it supports uncertain guidance without premature certainty. |
| `Rat Trap` | Preserve | Opening town-and-dungeon texture. Keep it optional and outside the campaign chain. |
| `A Candle for the Descent` | Preserve | Opening memorial and descent texture. Separate tutorial instruction from character voice where the production copy requires it. |
| `Bring Him Home` | Preserve | Chapter 1 human rescue supporting the opening crisis. |
| `Where's the Beef?` | Revise | Liora remains the sole owner. The provisions are for her and Joffrey's wedding feast. After Joffrey's death, an unfinished collection changes purpose to a church donation for people in need. Preserve accepted progress and rewards; remove the duplicate Busboy-authored entry and transfer logic. |
| `Spores in the Dark` | Preserve | Early environmental texture and optional dungeon work. |
| `Ticket to Ride` | Preserve | Optional town/economy texture; naturalize copy during the supporting-content pass. |
| `An Honest Introduction` | Preserve | Early character and system introduction. Keep tutorial directions distinct from in-world dialogue. |
| `Rookie Mistake` | Revised | Chapter 1 body recovery and burial. Returning through Silvana's gate with the body now triggers Caedmon's courtyard reception and a Priest-led graveyard burial before the body is consumed or rewards settle. |
| `Loose Ends` | Preserve | Chapter 3 supporting Order conflict. |
| `Eight Is Enough` | Preserve | Optional creature-hunt texture; polish tone without promoting it to campaign causality. |
| `The Spring's Reflection` | Preserve | Chapter 4 location and nature support. |
| `I'm Molting!` | Preserve | Optional material/economy texture; retain background humor. |
| `Put A Feather In It` | Preserve | Optional material/economy texture; retain background humor. |
| `A Breath Between Stones` | Preserve | Chapter 4 environmental support and quiet counterpoint. |
| `Metalingus` | Preserve | Guard-facing salvage work requiring eight Scrap Metal; The Iron Ledger uses a separate material. |
| `The Iron Ledger` | Preserve | Guild ledger supplies: collect ten Acorns from Treants for durable ledger ink. |
| `Knock Back a Couple Brewskis` | Preserve | Town-character texture supporting the Drunkard's longer endurance arc. |
| `The Shocker` | Revise | Preserve its class/mechanical role; replace generic "greater evil" framing with a local threat and earned consequence. |
| `Naivete` | Preserve | Chapter 4 nature and judgment support; polish copy as needed. |
| `Earth, Wind, and Fire...and Water and...` | Preserve | Optional elemental texture; keep the reference in the background rather than as a critical revelation. |
| `Oedipal Complex` | Preserve | Optional Cambion/underworld and illusion chain. |
| `The Unquiet Thesis` | Preserve | Optional Chapter 6 guidance and interpretation support. |
| `The Holy Grail of Quests` | Preserve | Optional Cambion/underworld and illusion chain; keep its humor outside serious campaign beats. |
| `This Thing's Nuclear` | Preserve | Polaris-supporting optional content. Preserve mechanics and naturalize conspicuously modern phrasing only where it breaks tone. |
| `The Wizard's Folly` | Preserve | Optional Cambion/underworld and illusion chain. |
| `He Ain't Heavy` | Revise | Preserve the late rescue role; replace stale "primal evil" language with the specific danger and survivor stakes. |
| `Payback` | Reclassify and revise | Move from Main to Side as Chapter 3 supporting threat. Preserve target and reward; rewrite Hooded Figure and rival framing to avoid false campaign causality. |
| `Lapidation` | Reclassify and revise | Move from Main to Side as Chapter 4/Pell survivor history. Preserve mechanics and polish continuity copy. |
| `No Laughing Matter` | Reclassify and revise | Move from Main to Side as Chapter 6 false-guidance and illusion support. Preserve mechanics and reward; naturalize the "Agent of Chaos" reference. |

The first supporting-copy pass updates Chisolm’s rescue, the Hooded Figure’s
phylactery request, and the Priest’s lamp supplies and introduction to Izulu.
All three retain their existing objectives, access, and settlement.

No audited Side quest becomes required merely because it supports a campaign
chapter. References and puns remain welcome as background texture, but grief,
Guardian revelations, and causal handoffs use direct language.

## Quest-Change Consequence Register

Quest edits must be implemented as world, state, presentation, and save changes
rather than treated as isolated JSON copy edits.

### Joffrey, Liora, and Something to Cry About

- The floor-two corpse at (11, 9) is an ambient expedition memorial; it is
  never Joffrey and never grants his locket or hosts a competing cry encounter.
- Joffrey's story-gated body at (15, 15, 4) becomes a cairn after his locket is
  recovered. A Bad Dream settles once at Liora's tavern conversation.
- Owner-approved revision: Liora leaves after receiving the locket. Tavin
  gives her a brass key and subsequently insists the player bring it back.
  Something to Cry About is a mandatory Main quest after A Bad Dream. The
  fourth-floor cries increase in frequency and intensity toward Joffrey's
  cairn, where the Mad Waitress (Liora) uses the original Widow's Wail and
  hag abilities. At combat defeat the grief-stricken form collapses; Liora
  survives and the patrol returns her to Silvana for recovery.
- Rescue grants the Brass Key once. Returning it to Tavin reveals that it is
  not his storeroom key; the key remains in the player's inventory. Only then
  does the barracks unlock Joffrey's locker, granting his letter and five
  Great Health Potions once. The next inn visit witnesses her recovery and
  reunites her with the letter. The existing Luna report and finale scenes
  follow this recovery; Vesperion's reveal recalls his deliberate manipulation.
- While Liora is absent, her accepted wedding-feast supplies retain collected
  progress and are repurposed as a church donation on her eventual return.
  She remains the sole quest owner. No duplicate Busboy food record, ownership
  transfer, old floor-two locket route, or save compatibility path returns.

### State, Saves, Presentation, and Validation

- Add explicit story-state prerequisites for `A Bad Dream` and
  `In the Day of Our Lord`; a level check alone cannot reveal Joffrey's body
  or Domingo's resolution early.
- Give the Joffrey body and the floor-2 expedition corpse independent stable
  state. Earlier saves are incompatible with the new story contract; start a
  new game instead of transferring coordinate-keyed or quest-category flags.
- Preserve completed and accepted quest identifiers wherever possible.
  `Where's the Beef?` changes stage/copy in place; its collected-item progress
  must not reset during the transition.
- Update the body interaction, random-cry, quest-manager handoff, enemy-defeat
  advancement, special-event, dialogue, renderer, map, and save-normalization
  surfaces together.
- Add focused regressions for the level-2 ambient corpse and fourth-floor crying radius,
  the separate level-4 Joffrey body and visibility gate, the two corpse states
  across save round trips, `A Bad Dream` and Domingo sequence, Liora's
  survival, the provisions-purpose transition, and the absence of duplicate
  Brass Key or letter rewards.
- Audit current body-tile, dungeon-manager, quest-manager, progression, and
  player-helper tests. Regressions cover Liora’s canonical encounter, recovery, key manipulation and independent Joffrey recovery.

## Late-Game Quest Continuity Hooks

Late-game quest copy can acknowledge story truths only after the relevant route
has earned them. This document owns quest-facing continuity language; the
larger Vesperion/Voluntas route still belongs to
`STORY_AND_ENDGAME_DESIGN.md`.

### Red Dragon Continuity

The Red Dragon encounter currently feeds ordinary progression, Lancer/Dragoon
Kaelenon restoration, and Thaumaturgist Dragon Calling. Quest text should
separate those meanings without making one route invalidate another.

Allowed copy direction:

- Hooded Figure/Red Dragon progression can describe the boss as a dangerous
  barrier and source of draconic power.
- Lancer/Dragoon `Recover` text can reveal Kaelenon as a trapped or restored
  identity inside the encounter.
- Zahhak unlock text can frame the summon as a draconic echo, spirit, pact, or
  aftermath binding rather than the same restored person.
- Non-Lancer/Dragoon victories remain narratively complete and should not be
  described as failed rescues.

Any copy-only continuity pass must preserve current quest names, boss target,
floor gate, rewards, summon unlock behavior, class unlock behavior, and
boss-room state. Mechanical changes require a promoted class/story spec.

### Postgame Town Dialogue

After `main_story_complete`, selected NPCs may receive lightweight reactive
dialogue about the Busboy's absence, the Waitress/Joffrey tragedy, the changed
town atmosphere, or the hero's return from the final threshold. This should be
local flavor and closure, not a hidden quest chain.

Postgame dialogue must not:

- reopen completed quests;
- create new required objectives;
- remove town services;
- alter bounties, shops, church, inn, barracks, or storage behavior;
- imply that Voluntas erases grief or reverses deaths.

The first slice is implemented for the Barkeep, Waitress, and Soldier. It is
gated only by `main_story_complete`, remains repeat-safe across saves, and uses
the shared reactive-hint path consumed by Pygame.

## Quest System Contract

Quest records may optionally define staged metadata:

- `Stage`: the current stage key saved on the player's accepted quest.
- `Stages`: stage definitions containing display text, objective/help text, and
  trigger identifiers.

Non-staged quests remain valid and ignore these fields. Future authored
entries may also define chapter-role metadata for documentation and
presentation without making that metadata a completion trigger.

The implemented Progression category spans new-player defaults, eligible-quest
lookup, defeat/item/locate advancement, quest menus, save serialization, and
focused regressions. Schema 3 starts with the canonical category definitions.

Shared core quest-progress helpers own story quest synchronization so Pygame
does not duplicate relic or staged-objective rules. The helper is responsible
for:

- syncing staged quest progress after relic pickup;
- syncing aggregate relic collection completion;
- offering `The Holy Relics` after the report turn-in and exploration gap,
  with explicit acceptance through the normal quest menu;
- defensively collapsing obsolete immediate `The Holy Relics` entries when
  encountered; this is normalization, not a compatibility guarantee.

## Persisted Quest Normalization

When the obsolete pre-staging `The Holy Relics` entry is encountered, current
normalization replaces it according to restored relic state:

- `0` relics becomes active `Uncertain Reports`.
- `1-5` relics becomes active staged `The Holy Relics`.
- `6` relics becomes completed staged `The Holy Relics`.
- turned-in relic quests remain turned in after normalization.

Normalization happens after special inventory and quest data are restored, so the
relic count reflects the actual saved inventory.

## Implementation Notes

- The verified implementation contract for the first slice lives in
  `PROLOGUE_TRIANGULUS_PRODUCTION_PACKET.md`.
- Quest content lives in `src/core/data/content/quests.json`.
- Staged relic quest synchronization and missing-field normalization live in
  `src/core/quest_progress.py`.
- Quest-state normalization is called from `src/core/save_system/player.py`
  after special inventory restoration.
- Pygame quest turn-in paths call the shared quest-progress helper.
- Relic discovery copy uses `src/core/map_tiles/rules.py` so presentation and
  core validation share the same mapping and fallback.
- Postgame tavern fallout lives in `src/core/town.py`; Pygame uses the shared
  non-mutating reactive-hint source.

## Automated Campaign Sequences

The [campaign checkpoint harness](CAMPAIGN_CHECKPOINT_HARNESS.md) connects Rat Trap
collection before acceptance, one-time rewards and item consumption, the first
relic/report scene, and the 20-step Holy Relics follow-up across real manager calls
and full-world saves. It also exercises retroactive Butcher credit after a boss
loss and successful retry. These fixtures supplement the regression targets below
and the manual campaign queue; they do not certify every quest branch or route.

## Regression Targets

- A new game offers `Uncertain Reports`, not `The Holy Relics`, at level 1.
- `Uncertain Reports` contains no six-relic, Vesperion, or Voluntas spoiler.
- `Cry Havoc!` remains the Barghest quest and keeps its target and rewards.
  A level-15 early kill can be credited after the first relic report, without
  waiting for level 20 or defeating the boss again.
- Finding Triangulus marks `Uncertain Reports` ready to report without naming
  late-game identities.
- Turning in `Uncertain Reports` does not automatically accept `The Holy Relics`;
  20 exploration steps unlock its offer, including after a save/reload.
- The six-relic count and completion behavior remain correct in Pygame quest
  menus and headless core validation.
- Current quest-state normalization covers 0, 1, 5, 6, completed, and turned-in
  relic states.
- Red Dragon continuity copy distinguishes progression victory, Kaelenon
  restoration, and Zahhak binding without changing quest gates or rewards.
- Postgame town dialogue appears only after `main_story_complete`, is
  repeat-safe, and does not mutate quest/shop/bounty/town service state.

## Access-Driven Authored Quest Offers

All authored Main, Progression, and Side quests declare `Level Gated: false`
and a named `Requires Access` milestone. Numeric buckets remain pacing labels.
Shared core eligibility combines authored access with quest minimums and
existing story, turn-in, relic, and canonical ability requirements. The first
successful evaluation latches the offer. The current authored access rule is
rechecked before a cached, unaccepted offer can appear. Accepted quests
retain their progress. Public shop doors are available from the start.

| Quest | Access requirement |
| --- | --- |
| Uncertain Reports, opening rats/meat/ticket/Timmy/spores errands, A Candle for the Descent | Opening-area objectives. |
| The Butcher | Leave the intro area and reach the first-floor outer encounter paths; prior Minotaur victory also proves access. |
| An Honest Introduction | First-floor outer encounter paths. |
| Cry Havoc! | Barghest unlocking means plus the opening-story requirements above. |
| Rookie Mistake | First-floor outer encounter paths. |
| Eight Is Enough, Put A Feather In It, Loose Ends | Actual leather and feather sources; Loose Ends requires five recovered Chest Locks from opened locked chests, never ordinary shop keys. |
| Payback | Second-floor route: Minotaur defeated, descent reached, or destination evidence. |
| I'm Molting!, Metalingus | Actual snake-skin/scrap-metal encounter regions beginning with floor-two access, or the materials already acquired. Danger tiers do not introduce next-floor sources. |
| The Iron Ledger | Acorn-source access: Treants on floor three or later where authored, or already acquired Acorns. |
| Lapidation, Naivete, The Spring's Reflection, A Breath Between Stones, Water Finds a Way | Third-floor route: stand on a second-floor descent or reach the destination. |
| Knock Back a Couple Brewskis, The Shocker | Treant/Golden Eagle source regions beginning on floor three, or acquired materials. |
| The Watch That Would Not End | Floor-two route; the Sergeant offers the optional watchpost investigation, with prior record visits credited. |
| Oedipal Complex | Nimue revealed at the Spring. |
| The Holy Grail of Quests, The Wizard's Folly | Existing preceding quest turned in; no extra floor prerequisite. |
| Immovable Object, He Ain't Heavy | Fourth-floor route; finding Chisolm's hidden shop is not required. |
| No Laughing Matter | Fourth-floor route plus usable ordinary-door means or opened Funhouse approach; actual Funhouse entry also qualifies. |
| Earth, Wind, and Fire...and Water and... | Myrmidon source regions. |
| This Thing's Nuclear | Fixed Iron Golem route or acquired Power Core; reward still requires second promotion. |
| The Unquiet Thesis, Pandora's Box | Lich source regions; Pandora also requires canonical `ultima`. |
| Ignis Equus, The Holy Relics, The Power of Elysia Compels You!, A Bad Dream, In the Day of Our Lord, Dracarys, Hotter Than Hades | Preserve existing story/relic prerequisites. |

Material-source membership is reviewed against enemy inventories; encounter
bands come from the actual random encounter catalog. Visited stronger paths
count independently of the surrounding floor. The opening-floor danger subset
proves outer-path and its own material-source access only, not the full
floor-two band. Requested collection materials
also prove access, including acquired or stored materials. Revealed tiles
across walls do not count. A descent requires standing on its tile, not `near`
visibility. These rules do not introduce physical encounter blockers.

`main_story.quest_access_milestones` and `quest_leads_heard` persist as named
boolean dictionaries within the existing versioned-save boundary. Material
evidence uses registered item IDs; legacy quest target names are adapted only
at the authored-data boundary. Item
acquisition records access before consumption. Existing saves backfill only
from actual evidence: held/stored items, claimed key rewards, opened doors,
visited destinations, boss history, and relic milestones. Unknown historical
items are not guessed. Ordinary unlocking shares the door system's usable
kit requirement; an exhausted kit is insufficient.

The Hooded Figure appears by second-floor access, with an accepted Payback
contract retained for compatibility. Existing patrol and character-specific
story availability remains intact. The Sergeant's Talk option and ordinary
tavern conversations can give at most one unheard contextual lead toward another
eligible giver. It joins the reactive and flavor conversation pool; tavern
conversations also include active quest help after authored dialogue and offers
resolve. The Quests option itself displays only active quest help. Only displayed
leads are recorded; heard leads never repeat, and accepted quests leave the
pool. Referrals between tavern residents are suppressed to avoid directing
someone across the same room with out-of-location wording. Shared shop-opening
checks apply even to old cached offers; unavailable Liora cannot be a referral
target. Mandatory story scenes retain priority.
There are no journal/log announcements, automatic acceptances, or entry popups.
Existing defeated-room and kill-ledger evidence still credits earlier kills;
reward claims follow normal turn-in paths, including authored automatic arrival
settlements. CSV exports include access rules and lead text.

## World Expansion At Leveling Choke Points

Add authored zones where story progress currently runs ahead of comfortable
combat levels, using the Underground Spring on floor 3 as a reference for a
small area with its own identity, encounters, NPCs, and useful rewards.
Candidates to measure in playtests include the first relic / descent toward
Nightmare and Pseudodragon, the transition into floor 3 (including a level-22
Warrior facing Invisible Stalkers), the Hexagonum/Joffrey leg toward floor 4,
and the later Polaris / Red Dragon / final-descent transitions.

Each expansion should supply a short quest arc and meaningful exploration XP,
not require repeated bounties or random battles as its primary progression
path. Optional branches should offer enough experience and equipment to close
an observed readiness gap; any required branch needs a clear story reason and
must unlock before the encounter it prepares the player for. Include an early
quest lead, a return route, and useful rewards for multiple classes. Preserve
safe approaches, existing relic order, and progression ownership.

Before choosing sizes or rewards, measure arrival levels, experience to the
next milestone, encounter difficulty, and time spent grinding across several
classes. Validate a first-time route without bounties, an optional-exploration
route, and low-level early boss victories. New quest offers must appear before
one-time objectives and retain credit if the player discovers an objective
first. The first approved expansion below is implemented; the remaining choke points
are separate planned content slices, not approved global XP-rate changes.


### Pre-Nightmare promotion pacing

Owner decision, December 24, 2026: Nightmare is a tier-three boss on the
Quadrata route (dungeon floor two). The character should already have their
first promotion when challenging it, ideally earlier. The ordinary first-time
campaign path should earn enough XP to meet the level-30 requirement and allow
their chosen promotion branch through the real ability tree. Optional zones
and quests accelerate this progression; none is required solely to close the
XP gap. Bounty farming, repeated random fights, forced promotion, and a new
hard level gate on Nightmare are not the intended solution.

The owner's original manual-playtest readiness reference was Minotaur at
approximately level 10 or higher (the reason its quest originally used a
level-10 offer; reassess given recent tuning), Barghest around level 20,
Pseudodragon around level 25, and Nightmare around level 30. These are
pacing benchmarks for normal first-time progression, not quest offer
requirements or minimum legal entry levels. Pseudodragon remains optional;
provide the XP needed for Nightmare without its reward. Earlier wins by
skilled or well-equipped players are acceptable. Recent lower-level
automated wins do not by themselves establish a new target curve. No
subsequent boss level targets are assumed from this clarification.


Oren's **The Rat King** opens immediately after **Rat Trap** is turned in.
A kitchen hand reports that a larger rat attacked while they fetched flour,
and Oren offers the investigation. The briefing is recorded on Rat Trap so
returning to Oren after a decline or reload retains the offer. Players with
a previously settled Rat Trap can receive the same briefing from Oren.
Accepting the contract opens the basement door at the tavern. Return the Rat
King's head to Oren through the normal collection turn-in.

Expand early authored investigations and instance-like locations, and
redistribute some of the existing 500,000-XP final Holy Relics reward into
earlier chapter milestones. Keep the aggregate six-relic quest and final
threshold intact; distinguish transferred XP from any new content rewards,
pay each milestone only once using durable quest/story evidence, and account
for the reduced final payout. Do not take credit for a boss reward earned
after the encounter when budgeting readiness for that encounter. Preserve
the opening mystery and later Liora/Tavin reveal, and preserve the optional
Watchpost, Spring and Grotto as optional.

The [linked readiness evidence](history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#pre-nightmare-promotion-target)
and [execution plan](exec-plans/active/2026-12-24-pre-nightmare-progression.md)
establish the scale and acceptance criteria. The approved implementation uses four patrol investigations with Caedmon.
After the opening ledger, A Lantern Kept Lit sends the player to find the
supply crate and lantern slate in separate starter branches on floor one.
New characters roll one site per branch from the dungeon seed and keep those
sites across reloads. Existing saves preserve the original locations (6,10
and 6,9), including pending records. The Broken Patrol Line
continues through the damaged checkpoint (3,13; 3,17; 10,18) before the
Barghest door. After Triangulus and access to floor two, A Place to Rest
uses the patrol refuge (3,3; 3,5), followed by The Scorched Survey (2,7;
1,9; 3,12) before Nightmare. Their evidence explores supply shortages,
fractured discipline, shelter and the signs of a dangerous presence without
revealing Joffrey's fate. Each has staged readings and a one-time town
report; revisiting old evidence never pays twice. The crate and slate have
dedicated dungeon props. All ten evidence sites occupy walkable tiles free from ambient
encounters on those exact tiles, not separate instance maps. The reports
do not lock access to bosses or force promotion. The optional expansion
locations retain their independent identity. See the [implemented reward
ledger and verification](history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#authored-early-patrol-progression).

### First slice: Abandoned Watchpost (floor two)

**The Watch That Would Not End** is an optional side investigation offered by
Sergeant Caedmon Varr once the floor-two route is established, irrespective of
character level or the status of the relic quest. Joffrey previously mapped a
forgotten patrol crest; the player reads the watch orders, refuge register and
final report, in three connected rooms. The reports show a once-protective
institution refusing to release its own charges and a guard finally rejecting
that order. Caedmon contrasts the record with the present patrol rules.
This foreshadows Quadrata (Order) without identifying the later antagonist,
changing the disappearance of Joffrey's patrol, or displacing any required
main-story scene.

The alcove at (0, 3, 2) is reached from the northern stairs before the floor-two
bosses. Step into the alcove and press O; the counterpart always returns to the
same alcove. The watchpost is world location 10, **not dungeon floor ten**.
Its three evidence tiles use the standard staged Locate contract; the
explicit `Credit Prior Visits` flag advances only from actual persisted visits,
not map visibility. Records can be seen in either order and are readable again
after discovery or reload. The two fixed early-band encounters gate successive
chambers, not the campaign route. No required quest, relic or final gate
depends on completion. The normal Sergeant turn-in grants 11,200 XP and
2,500 gold exactly once; the existing encounters also use their normal reward
tables. No bounty, randomized objective, respawn or new save migration is
needed. See [world encounter rules](DUNGEON_WORLD_ENCOUNTER_DESIGN_GATES.md)
and [progression comparison](history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#floor-two-watchpost-expansion).

### Second slice: Spring and draft quest contribution (floor three)

The existing Spring and draft side quests can be completed before the
Cockatrice and Wendigo without a new required route. The Spring passage
uses the original Old Key/lock-opening requirement; Naivete still requires
the accepted empty vial and actual water collection. The Spring's Reflection
and A Breath Between Stones now opt into actual prior-visit credit, including
after save/reload. Neither the quests' XP nor other rewards change.
The [floor-three progression evidence](history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#floor-three-to-floor-four-transition)
shows their existing supply brings most watchpost-route characters to their
first promotion by floor-four arrival.

### Third slice: Rootbound Grotto (floor three)

The optional natural refuge complements the Underground Spring without
opening its original door or changing Nimue, the Wendigo, Joffrey, Liora,
or Tavin's critical path. Seraphine Voss's **Water Finds a Way** is available
on the floor-three route.
The player may discover the grotto before accepting the quest.

- Investigate the dry basin: smaller creatures driven into the refuge by
  the Wendigo depend on its living roots and water supply.
- Follow the passage to a blocked channel; stand at the channel and press
  O to shift the loose stones rather than cut the roots. Hunger and the
  player's freedom to respond differently provide thematic contrast.
- Return to Seraphine. Settlement is 2,500 XP and two Great Health Potions,
  once. There are no new combat obligations, gold rewards, or quest gates.

The two Locate stages use `Credit Prior Visits`; the channel additionally
uses `Requires Read`, a declarative requirement that its tile's existing
persisted interaction flag be true. Revealing the map or merely walking
over the channel does not satisfy it. Stages and the current save format
retain their ordinary semantics. The [grotto comparison](history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#rootbound-grotto-expansion)
shows the combined optional quests close the first-promotion timing gap
in the measured route; boss readiness is a separate matter.

### Fourth slice: Hollow Conservatory (floor three)

Seraphine Voss offers **A Place for the Small** after actual floor-three
access. Three local records, separated by
two guarded passages, reveal the naturalists' observations of cooperation
and the displacement caused by the Wendigo. Read the evidence in order
and report to Seraphine for 11,500 XP and two Great Health Potions.
The local Ankheg and Black Slime provide ordinary combat rewards as well.
This is a distinct detour from the Spring and Grotto, without a new
required quest, relic or change to the Wendigo's story.

### Fifth slice: Silent Foundry (floor four)

Griswold offers **The Right to Rest** after floor-four access. Read the maker's register and instruction plate,
clear the two local defenders, then explicitly interact with the release
mechanism to mend its latch and free a damaged construct from compulsory
work. Report to Griswold for 19,000 XP and one Elixir. The Gargoyle and Fire
Myrmidon grant their normal rewards. The quest provides a progression
alternative to the Funhouse without replacing its tokens or boss.
There is no combat ally, special item requirement or change to Joffrey,
Liora, Tavin, the Iron Golem or the required relic path.

Both quests use ordered Locate objectives with Credit Prior Visits and
Requires Read, so discovery before acceptance is legitimate while merely
visiting a tile or revealing it on a map is insufficient. Local guard
defeats and the explicit release are prerequisites; settlement is once
only. No new narrative scenes are required to progress the main campaign.

### Sixth slice: Polaris Survey Station (floor five)

Sergeant Varr offers **A Map With Corrections** after floor-five access.
Read the ledger with O, then inspect the east marker after following the
correction. The worn west arrow is optional evidence. The two required
reads are credited if discovered in order before accepting. Reporting once
pays 2,500 XP and one Great Health Potion. The reward is provisional
pending earned-route and hands-on pacing evidence. The station adds no
relic or promotion gate.

## Military Forms Of Address

Official speaker labels, narration, and quest leads use Sergeant Varr and Scout
Shaw; portrait and staging identity keys remain unchanged. Joffrey has no
authored surname, so official labels use Scout Joffrey. Familiar tavern dialogue
may retain first names where the relationship is established, including Oren
addressing Caedmon and Joffrey's private letter. Player names are never converted
into an NPC title, even if they match an NPC's first name.

The Bounty Board shows Accept Bounty only while an unaccepted posting remains.
It rechecks after restocking and after each board action; completed/active
bounties keep their viewing, turn-in, and abandonment actions.

### Food-Quest Continuations

There is exactly one Where's the Beef? contract, owned by Liora. The obsolete
Busboy continuation entry, offer exception and transfer logic are removed.
The current story keeps Liora as the owner and changes her accepted wedding
provisions to church supplies. If the wedding
quest was never accepted, Joffrey's recovery/Liora's response/search turn-in
closes its fresh offer, including an earlier cached offer. NPC menus and active
hints show the accepted quest only under its current owner. Completed but
unclaimed food quests retain their normal reward claim.

### Ordinary conversation and town arrivals

The Barracks always offers **Talk with Sergeant**, mixing ordinary patrol advice,
reactive story hints, and eligible unheard referrals. **Quests** reserves its
help rotation for accepted quests; mandatory scenes, offers, and normal reward
turn-in retain priority. Tavern patron conversations retain their ordinary
hint rotation. Tavin's early dialogue no longer assumes Liora has left or
Joffrey has died; his patrol comments follow Joffrey's actual story state.

After his introduction, patrol briefing, and route review, Scout Joffrey has a
40% chance of being away on an ordinary patrol each tavern visit. This choice
is stable while navigating that visit. A duty soldier covers the quest counter
while he is away. His authored departure remains permanent, and mandatory
story scenes run before ordinary patron availability is selected.

Rescuing Timmy still returns the player to town. Bring Him Home immediately
plays its reunion and settles through the normal reward path before town
navigation, exactly once, matching the existing automatic rookie reception.

### Tavern room selection and compact location menus

Ordinary location option panels retain their original quarter-screen height,
independent of whether two or four options are available. Rows stay centered
inside that fixed panel. The Barracks base order is Talk with Sergeant, Storage
Locker, Quests, Leave; unlocked ledger/training actions appear before Leave.

The tavern patron list is replaced by a visual room selection. Existing NPC
artwork appears at stable positions only while those patrons are available.
Patrol and story availability continue to use the existing quest/story rules.
A duty soldier occupies Joffrey's place while he is away; Tavin's notes replace
his portrait after his departure. Mouse selection and directional keyboard
navigation use the same room hotspots, with the usual release guard on entry
and return. Selecting a patron opens the existing conversation/quest flow.

The tavern backdrop stretches to fill the viewport without letterbox borders.
Patrons have no nameplates; the highlighted portrait keeps its original
brightness while every other portrait is dimmed. Notes follow the same
selection emphasis. The Back control and navigation instructions remain visible.

### Counted objectives in combat recaps

Combat victory recaps report count changes for accepted Defeat and Collect
objectives alongside bounty progress. This includes An Honest Introduction's
Bandit stage after speaking to Griswold: each victory shows its updated count,
and the final required defeat marks it ready to turn in. Unchanged, completed,
and turned-in objectives do not add progress lines. A stage transition reports
the finished objective without claiming the entire quest is ready for reward.

Location menu rows use the same vertical spacing as shop option menus while
retaining their fixed quarter-screen panels. The Blacksmith retains the selected
main option after quest dialogue, following the same label if options change
and clamping the cursor if that action disappears. Tavern dialogue titles name
the selected NPC; quest headings and dialogue content are retained below them.

### Collection objectives and follow-up pacing

Metalingus continues to consume eight Scrap Metal. The Iron Ledger now consumes
ten Acorns for durable ledger ink; Treants already drop Acorns, and the access
rule follows their actual encounter regions. Existing unclaimed ledger quests
still gathering Scrap Metal migrate to Acorns and count currently held Acorns.
An old ledger quest already completed keeps its earned reward, settles without
consuming the metal again, and leaves those materials available for the guard.
Claimed rewards are unchanged.

Turning in a prerequisite records a saved exploration counter: newly unlocked
follow-up offers require 20 further exploration steps. Revisiting a menu or
reloading does not bypass the gap. Shared eligibility, NPC menus, and referrals
all use that rule. Already accepted quests remain accessible; already available
independent offers remain available. Older saves without turn-in timing do not
receive an invented delay. The Holy Relics is no longer automatically accepted
when reporting the first relic: return to the Sergeant after the gap to accept.

## Loose Ends: Recovered Chest Locks

Mara asks for five Chest Locks recovered from five opened locked dungeon chests,
not ordinary keys available from her shop. The quest becomes available after the
first lock establishes the `material:chest_lock` source milestone. Any supported
unlocking method works: ordinary Key, Lockpick with a kit, or Master Key. Unlocking
without opening, unlocked chests, doors, failed mimic encounters, and repeat visits
to a claimed chest provide no lock. Rewards remain 1,800 gold and 600 experience.

The zero-value quest material is routed to special inventory and consumed on
turn-in; ordinary keys remain untouched. The core locked-chest tile owns recovery.
Its optional `lock_recovered` flag is persisted in version-2 tile state. An older
save with an opened locked chest and no flag can recover its discarded lock once
on revisiting, keeping the revised objective attainable without resetting chests.

Unturned old Loose Ends records, including those marked complete with shop keys,
refresh to the lock objective and recompute progress from held locks. Turned-in
history is preserved. Turn-in revalidates completion after refreshing contracts,
preventing stale completion from awarding a migrated quest early.

Regression coverage: `tests/core/test_chest_locks.py`, quest-access and quest-manager
suites, and real locked-chest interaction tests for all three unlocking methods.


## Critical-path closure

The journal always starts with a derived Campaign Objective, even without an
accepted quest. It points to the earliest unresolved mandatory scene, report,
relic, or reward settlement. It does not mutate or persist another progress
counter. Optional quests are not mandatory to open the final threshold.

The final approach requires the opening ledger, first descent and courtyard
review; the first relic report and Holy Relics assignment; the tavern
aftermath and Figure response; the south gate key, Quadrata and Hexagonum
reports; Joffrey's departure, recovery and Liora's locket resolution; the
Luna report, Polaris advice and Infinitas return; all six relics, the Holy
Relics reward claim, and the Closing Circle gathering. Town scenes remain
one pending beat per relevant visit. The journal tells the player when to
return. The final threshold and direct final-room interaction use the
same prerequisite evaluator, while retreat remains possible. Domingo requires
the actual departure/recovery and completed search, not a cached quest offer;
Red Dragon requires Polaris in inventory. The Liminal Gap and ending
continue to use their authoritative story state, with objective guidance for
the remaining trials, Reflection, return and true final.

## Campaign level and optional progression targets

Owner progression reference (December 24, 2026). These are intended
readiness levels, not new encounter or quest level locks. Levels 10, 20,
25 and 30 retain the early pacing already implemented; first promotion
should be available before Nightmare.

| Encounter | Intended player level | Role |
| --- | ---: | --- |
| Minotaur | 10 | Opening progression |
| Barghest | 20 | Required first relic |
| Pseudodragon | 25 | Optional |
| Nightmare | 30 | Required; first promotion |
| Cockatrice | 35 | Optional survivor arc |
| Wendigo | 40 | Required third relic |
| Jester | 45 | Optional Funhouse |
| Iron Golem | 50 | Floor-five access |
| Domingo, Red Dragon | 60 | Second promotion before either |
| Merzhin | About 60 | Optional Realm of Cambion, comparable to Red Dragon |
| Cerberus | 70 | Sixth relic |
| Vesperion | About 80 | Normal campaign conclusion |
| Empowered final (proposal only) | 90–95 | Possible unlock requiring ultimate equipment |

Optional exploration should become increasingly important in the deeper
dungeon. The early mandatory path remains sufficient for the first
promotion; do not turn every optional quest into a story prerequisite.
For deeper readiness, compare ordinary exploration, optional instances,
and a no-grind alternative; the owner has not selected an exact required
optional route. After Iron Golem, greater enemy difficulty should provide
faster level progression and allow the second promotion by the level-60
encounters. The original design expects exploration of the Realm of
Cambion; validate its actual availability and resources before funding
a required boss with its rewards. The Golden Chalice is on floor six
(2,17,6). Alternate stairs geometrically permit reaching its vicinity
after Iron Golem without defeating Domingo or Red Dragon, but clues,
doors, battles and return travel still need actual verification. Do not
count Merzhin's victory toward readiness for Merzhin himself.

The former Devil is not the current finale. Preserve the authored false
final, Liminal Gap, Reflection, Voluntas, true-final and ending sequence.
The suggested empowered Vesperion encounter is a possible additional
power unlock, not an approved required new ending, gate, equipment
requirement or new canonical truth. Define its narrative trigger,
availability, equipment provenance and balance separately; avoid making
the ordinary conclusion depend on an unapproved level-90 grind.

The owner also raised changing the XP scale where requirements become
excessive. The [floor-three study](history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#floor-three-intended-tier-and-xp-curve-investigation)
compares marginal post-30 compression while preserving early thresholds.
The subsequent approved post-promotion pacing slice applies the staged curve:
preserve every level 1–30 threshold, charge 35% of the original rounded
marginal XP for levels 30–59, 75% for 60–79, and 100% for 80–99.
Promotion eligibility, level cap and points are unchanged. New campaigns
should start with a fresh character; no old-curve save migration is added.

Existing one-time quest XP is redistributed and the overall XP scale reduced.
No quest requirements, item rewards, gold, enemy XP, or narrative outcomes
change. The early reports remain unchanged. In particular, settlement of
The Holy Relics is still required after all six relics; its reward is now
165,000 XP rather than 452,000. See the
[revised XP budget](history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#post-promotion-xp-curve-and-reward-pacing)
for individual values, route evidence, and the remaining optional-world and
combat gaps. The modeled optional route reaches 35–50 benchmarks without
requiring additional late quests and reaches about 60 before Merzhin or
Domingo if Cambion/Chalice rewards are accessible. A minimal named-only
route remains under target; expanded exploration should offer alternatives
to any particular optional boss. No new story gate is introduced.
