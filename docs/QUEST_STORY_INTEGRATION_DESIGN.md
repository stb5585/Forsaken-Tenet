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

The campaign audit assigns each of the fourteen entries currently authored
under `Main` to one accepted role:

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

The runtime supports `Main`, `Progression`, `Side`, and `Bounty`. `The Butcher`
is already authored under Progression; `Immovable Object` remains in its legacy
Main bucket. Completing the remaining category audit is separate from this
story-eligibility change.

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
completed quests awaiting rewards. Existing saves need no reset or migration:
offer eligibility reads the current catalog, while saved progress is retained.

| Main quest | Required story milestone |
| --- | --- |
| `Uncertain Reports` | Opening investigation offer; available from the start. |
| `Cry Havoc!` | Accepted `Uncertain Reports`, reviewed opening ledgers, and established Barghest-route access. Remains claimable after the investigation is turned in; existing Barghest kill/room evidence receives credit. |
| `The Holy Relics` | `Uncertain Reports` turned in, followed by 20 exploration steps; accept from the Sergeant. |
| `Ignis Equus` | First relic report turned in, 20 exploration steps afterward, and Triangulus recovered. |
| `The Power of Elysia Compels You!` | Quadrata recovered. |
| `A Bad Dream` | Joffrey has departed after his living scenes and prior relic reports. |
| `In the Day of Our Lord` | `A Bad Dream` completed. |
| `Dracarys` | Polaris recovered, including the aggregate quest's persisted milestone. |
| `Hotter Than Hades` | Polaris recovered, opening the final relic leg. |

`Requires` continues to mean a turned-in quest; `Requires Relic` names a
recovered relic. Shared core eligibility owns these rules and the special
story-state checks. High character level cannot bypass a missing milestone.
The usual Barghest approach uses The Butcher reward; alternate unlocking methods remain valid. Authored Side and remaining boss
quests now use the exploration-driven offers below. Rewards, world gates,
and runtime categories remain intact; this change does not recategorize quests.

## Accepted Side-Quest Audit

The audit covers all twenty-nine entries currently authored under `Side` plus
the three entries moving from `Main`, for a post-migration total of thirty-two
authored Side quests. `Bounty` entries remain contract-style hunting content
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
| `Something to Cry About` | Revise | Preserve the floor-2 crying trail and anguished-scream battle, but replace Liora with a fellow survivor of the failed expedition behind `Rookie Mistake`, mourning a companion who died there. |
| `A Candle for the Descent` | Preserve | Opening memorial and descent texture. Separate tutorial instruction from character voice where the production copy requires it. |
| `Bring Him Home` | Preserve | Chapter 1 human rescue supporting the opening crisis. |
| `Where's the Beef?` | Revise | Liora remains the sole owner. The provisions are for her and Joffrey's wedding feast. After Joffrey's death, an unfinished collection changes purpose to a church donation for people in need. Preserve accepted progress and rewards; remove the duplicate Busboy-authored entry and transfer logic. |
| `Spores in the Dark` | Preserve | Early environmental texture and optional dungeon work. |
| `Ticket to Ride` | Preserve | Optional town/economy texture; naturalize copy during the supporting-content pass. |
| `An Honest Introduction` | Preserve | Early character and system introduction. Keep tutorial directions distinct from in-world dialogue. |
| `Rookie Mistake` | Revised | Chapter 1 body recovery and burial. Returning through Silvana's gate with the body now triggers Caedmon's courtyard reception and a Priest-led graveyard burial before the body is consumed or rewards settle. The revised `Something to Cry About` uses the expedition's sole survivor mourning a different dead companion. |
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

No audited Side quest becomes required merely because it supports a campaign
chapter. References and puns remain welcome as background texture, but grief,
Guardian revelations, and causal handoffs use direct language.

## Quest-Change Consequence Register

Quest edits must be implemented as world, state, presentation, and save changes
rather than treated as isolated JSON copy edits.

### Joffrey, the Floor-2 Corpse, and `Something to Cry About`

- The current `DeadBody` tile at level 2, coordinate `(11, 9)`, remains on
  floor 2 and becomes the dead member of the `Rookie Mistake` expedition. It
  anchors `Something to Cry About` and its proximity-based crying.
- Joffrey receives a distinct `JoffreyBody` world asset on level 4 near the
  Domingo route. The exact coordinate belongs to the Chapter 5 production
  packet and must not be inferred during this audit.
- Joffrey's body remains hidden or absent until his fatal departure and the
  corresponding story state. Interacting with it advances `A Bad Dream`;
  the generic corpse interaction must no longer own Joffrey's quest logic.
- The current floor-2 random-cry check uses an obsolete approximate coordinate
  `(18, 12)`. It must use the actual corpse position or, preferably, query the
  relevant tile rather than duplicate coordinates.
- `Something to Cry About` keeps its escalating crying and anguished-scream
  battle. Its opponent is the sole survivor of the failed expedition, grieving
  a different companion whose floor-2 corpse anchors the encounter. The Rookie
  remains dead and is recovered separately on floor 1. The text must make the
  relationship legible without making either quest mandatory.
- Remove canonical Mad Waitress triggers from corpse interaction, enemy-defeat
  quest advancement, and Chapter 5 aftermath. Existing enemy, sprite, and audio
  data may remain for compatibility or later repurposing, but must be
  unreachable from the accepted story route.

### Liora, Provisions, and Joffrey's Effects

- Liora survives Chapter 5 and remains available for her Chapters 8 and 10
  scenes and the epilogue.
- `Where's the Beef?` remains with Liora and initially collects provisions for
  her and Joffrey's wedding feast. If it remains active after Joffrey's death,
  Liora repurposes the unfinished collection as a church donation to feed
  people in need. Existing progress and rewards survive the text transition.
  Remove the duplicate Busboy quest record and the post-`A Bad Dream`
  ownership transfer.
- The Brass Key, `Joffrey's Letter`, and their useful rewards can no longer
  depend on defeating Liora. Move their handoff into a nonviolent Liora,
  Sergeant, or joint aftermath scene; the Chapter 5 packet will choose the
  exact scene while preserving the items and rewards.
- Rewrite `Joffrey's Key`, `Joffrey's Letter`, and related event text so
  Joffrey acted voluntarily under distorted evidence rather than supernatural
  compulsion. The letter must recall details from the four witnessed living
  scenes.
- Remove or replace the current Busboy event that assumes Liora fled and Tavin
  took over her tables. Grief changes her dialogue and quest purpose without
  removing her from town.

### State, Saves, Presentation, and Validation

- Add explicit story-state prerequisites for `A Bad Dream` and
  `In the Day of Our Lord`; a level check alone cannot reveal Joffrey's body
  or Domingo's resolution early.
- Give the Joffrey body and the floor-2 expedition corpse independent stable
  state. Existing coordinate-keyed world state must migrate so an old floor-2
  read flag neither pre-reads the new Joffrey asset nor creates duplicate
  rewards.
- Preserve completed and accepted quest identifiers wherever possible.
  `Where's the Beef?` changes stage/copy in place; its collected-item progress
  must not reset during the transition.
- Update the body interaction, random-cry, quest-manager handoff, enemy-defeat
  advancement, special-event, dialogue, renderer, map, and save-normalization
  surfaces together.
- Add focused regressions for the level-2 corpse coordinate and crying radius,
  the separate level-4 Joffrey body and visibility gate, the two corpse states
  across save round trips, `A Bad Dream` and Domingo sequence, Liora's
  survival, the provisions-purpose transition, and the absence of duplicate
  Brass Key or letter rewards.
- Audit current body-tile, dungeon-manager, quest-manager, progression, and
  player-helper tests. Mad Waitress combat may retain isolated enemy behavior
  coverage, but it is no longer a canonical route regression.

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

The accepted Progression migration must add the category atomically across
new-player defaults, eligible-quest lookup, defeat/item/locate advancement,
quest menus, save serialization and normalization, and focused regressions.
Until that migration lands, current content remains in its shipped runtime
categories.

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
Shared core eligibility first checks the giver's service opening (Magic Shop at
level 3, Blacksmith at level 5, Jeweler and Guild at level 10), then combines access with existing story, quest-turn-in,
relic, and canonical ability requirements. The first successful evaluation
latches the offer; the current authored access rule and service opening are
rechecked before a cached, unaccepted offer can appear. This corrects old
premature offer caches without resetting accepted progress. Accepted quests
remain available regardless of later changes.

| Quest | Access requirement |
| --- | --- |
| Uncertain Reports, opening rats/meat/ticket/Timmy/spores errands, A Candle for the Descent | Opening-area objectives; their giver must be available (including the level-3 Magic Shop). |
| The Butcher | Leave the intro area and reach the first-floor outer encounter paths; prior Minotaur victory also proves access. |
| An Honest Introduction | Blacksmith opened (level 5), with Mara only approachable when the Guild opens at level 10. |
| Cry Havoc! | Barghest unlocking means plus the opening-story requirements above. |
| Rookie Mistake | First-floor outer encounter paths. |
| Eight Is Enough, Put A Feather In It, Loose Ends | Actual leather and feather sources; Loose Ends requires five recovered Chest Locks from opened locked chests, never ordinary shop keys. |
| Payback, Something to Cry About | Second-floor route: Minotaur defeated, descent reached, or destination evidence. |
| I'm Molting!, Metalingus | Snake-skin/scrap-metal encounter regions, including stronger first-floor paths. |
| The Iron Ledger | Acorn-source access: Treants in stronger second-floor encounter paths, or already acquired Acorns. |
| Lapidation, Naivete, The Spring's Reflection, A Breath Between Stones | Third-floor route: stand on a second-floor descent or reach the destination. |
| Knock Back a Couple Brewskis, The Shocker | Treant/Golden Eagle source regions, including stronger second-floor paths. |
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
count independently of the surrounding floor. Requested collection materials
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

## World Expansion At Leveling Choke Points — Planned Content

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
first. This is a content backlog entry; no new maps or XP-rate changes ship
with the current fixes.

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

The Busboy catalog entry for Where's the Beef? is marked `Continuation Only`,
has no Town Lead, and is available only to an existing quest explicitly owned
by Busboy. It preserves legacy transfers and their collection progress/rewards;
it cannot start a new food quest. The current story keeps Liora as the owner
and changes her accepted wedding provisions to church supplies. If the wedding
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
