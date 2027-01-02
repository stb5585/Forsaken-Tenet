# Comprehensive Playtest Queue

Status: `Ready — Foundational Baseline Established`

The foundational gameplay refactor is complete. Broad evidence collection now
uses the committed baseline: typed ability slugs and version-3 saves,
one-roll fitted contact, virtual-readiness timing, core concealment/targeting,
the shortcut and All Actions interface, and a singleton ordinary encounter
catalog. The post-refactor seed-1337 reports are committed at:

- `reports/balance_baselines/multi_enemy_foundation_singleton.txt`
- `reports/balance_baselines/multi_enemy_pilot3_foundation_floor3.txt`
- `reports/balance_baselines/multi_enemy_pilot3_foundation_floor4.txt`

Pilot 3 qualified no ordinary pairs. `DUNGEON_PILOT3_ROLLOUT` remains a
default-on kill switch for a future evidence-qualified pair, but the qualified
catalog is currently empty and normal generation is singleton.

Record results against this baseline. Do not alter combat numbers merely to
resolve an observation; promote a reproducible defect to a focused regression
or a proposed, separately approved tuning slice.

## Terminal playtest acceptance

Owner report after PR 186: terminal game launched in tmux; some capabilities
were checked without issues. Exact client/size, detach/reconnect and mobile
qualification were not reported.

Use the [terminal playtest instructions](../TERMINAL_PLAYTEST.md). In a tmux
session, create a Human Warrior, spend its point, choose floor one, select a
Green Slime, attack, inspect the combat log and inspect earned XP/inventory.
Repeat with a copied current Mage save and choose an ability and consumable.
Detach at an action prompt, reconnect from a different terminal size, and
verify the same actor opportunity and HP/MP are retained; try a small pane,
resize, and abandon a fight. Verify the original save remains unchanged.
Record terminal client, size, TERM and results. Automated PTY smoke evidence
does not establish actual tmux or mobile client acceptance.

From a copied save with an Old Key at (12, 18, 1), face west. Move forward
against the locked door, Interact and cancel, then confirm; verify one key
is consumed and entry succeeds. Face an ordinary chest, cancel/confirm its
Key prompt, inspect loot/Chest Lock and interact again to confirm no duplicate.
Test a mimic encounter (victory opens; flee does not), enter the stairs at
(3, 0, 1) both directions and use the paired ladders at (0, 19, 2).
Compare trap warning/disarm, Red Alert entry, fire damage and specialist
harvest in PyGame and terminal. Verify unavailable scripted landings remain
blocked, and no source save write occurs.

Using copied saves near each fixed passage, enter and return from the
Watchpost, Grotto, Conservatory, Foundry and Survey Station. Verify coordinates
and facing, no extra depth/cache reward, and automatic versus explicit record
updates. Inspect the grotto channel and foundry release before and after their
authored prerequisites; compare quest progress and repeat interactions in
both frontends. Flee a local guard, verify retreat and retry, defeat the
guard, then cross the cleared room without a second reward. From a copied
basement save, cancel/confirm the breach and return via its fixed exit and
basement stairs; verify genuine town recovery and service access.

Cancel Triangulus's identity choice and then collect the relic once; compare
resource restoration and quest progress with PyGame. Test unauthorized warp,
cancel and confirm, conditional boulder rewards, vault ore once before
stepping onto its tile, and gated Joffrey recovery. Verify live campaign
bosses, the Liora battle, underground spring and scripted realm transitions
remain blocked. These are disposable playtests; NPC quest turn-in and campaign
save/export remain unported.

Using copied promoted-class saves, cancel then commit Weapon Swap, Call
Contract (read every term), Runic Boost, Repertoire, Steal As Well and a
stolen scroll. Compare resources and turn results with PyGame. Confirm a
Calling once, exercise a live Xenid's attack, owner support item/skill and
Recall; check cancellation and support opportunity accounting. Compare a
Beast Master companion command, tame naming and Slot Machine result log;
for a paired encounter, switch focus without taking a turn and target each
revealed enemy. Open a gated promotion preview, cancel its confirmation and
class choice, then commit; compare points, class, equipment returns, Paladin
vow, Warlock familiar/name and permanent Xenid choice with PyGame. Close the
terminal session and verify the source save is unchanged. Repeat on a short
SSH/tmux pane; verify full contract and promotion text can be scrolled.

From a new town character, inspect the locker before withdrawing the starting
care package. Buy/sell a stack with cancellation and confirmation; compare
prices, stock tiers, guild discount and inventory cap with PyGame. Store and
retrieve differently charged packs and inspect their actual charges. Confirm
no repeated quartermaster deposits for the same turned-in report. Inspect a
gear replacement and its stat difference, equip/unequip it, and test a full
return stack. Switch between injured/downed tamed companions before returning
to town; real town arrival should recover them. Inspect and toggle unlocked
Jump modifications; verify incompatible or over-limit selections are rejected.
From appropriately gated copied saves, exercise Church cures, a missing vow,
Demonologist contracts/ring awakening, Grove rituals and class crafting.
Check the basement quest gate; return by authored stairs, and verify no
campaign save or quest offer/turn-in has been created.

## Campaign continuity acceptance

Start a new character (schema-2 saves are intentionally incompatible). Follow
the Campaign Objective in the quest journal throughout the six-relic route.
Review the ledgers and courtyard scene; accept and turn in Uncertain Reports,
wait for the 20-step follow-up, accept The Holy Relics and visit the tavern.
Return for the key and relic reports. Confirm the floor-two memorial cannot
trigger Liora or yield Joffrey's locket. Obtain the floor-four locket exactly
once and return it to Liora. Accept Tavin’s required quest, follow the
increasing wails to the cairn, test Widow’s Wail in combat, and verify that
Liora survives. Return the key to Tavin first, then unlock Joffrey’s locker
once and visit the recovering Liora before continuing with the remaining
relics. At the sixth-floor threshold,
verify missing scene/reward guidance and the ability to retreat. Claim the
165,000 XP reward, watch the final tavern gathering, descend again and verify
the gate opens. Save/reload between visits and test the journal after resize.
Finish the Liminal Gap, true final and epilogue. Record any mandatory objective
that cannot be followed or any optional detour that appears required.
The synthetic checkpoint harness covers transitions, not a complete
manual travel/combat playthrough.


## Shop and display follow-up acceptance

- On a level-one character, enter all five public counters and browse starter
  stock. Verify the Guild backroom still checks membership. Gain levels without
  advancing the story, then return after the Minotaur turn-in and after the
  relic checkpoints. Check the Great and Super potion reveals and verify stock
  after reloading an older save.
- Check Mara's introduction before and after reaching the outer paths, and the
  Jeweler's quest before and after reaching its elemental material route.
- At 800×600 and 3840×2160, open the Patrol Ledgers choice and a longer response
  menu. Check centered labels, wrapped text, footer clearance, and selection by
  mouse, keyboard, and wheel. Check the six Character Created attributes, the
  centered Character workspace options, and the learned and available symbols.
- Approach the patrol crate and slate head-on and from a side opening. Check
  that their contact shadows rest inside the floor tile and remain readable.

## Early patrol progression acceptance

- After the opening ledger, accept A Lantern Kept Lit and find the supply
  crate and lantern slate across the starter branches. Confirm the 750 XP
  reward. Check a second new character for different sites and a reload for
  unchanged sites. Confirm an existing save can use the original clues.
  On a fresh character,
  record the level at the first chest and after exploring the level-zero
  encounter area and settling the early quests. At level 10, accept The
  Broken Patrol Line and return all three records before Barghest.
- Report Triangulus, follow the existing dialogue delay, and enter floor
  two. Read the refuge records in A Place to Rest, return to town, and
  check level-25 readiness before optional Pseudodragon. Finish The
  Scorched Survey and return before Nightmare; check level-30 eligibility,
  actual first promotion choice, shop resources and unspent ability points.
- Verify markers and popup dismissal, repeat reading with O, out-of-order
  discovery, save/load and repeated Sergeant visits. No reading alone
  should grant XP or repeat a settled reward. Skip all optional instances
  on one path and compare with a path that explores them.
- Record whether the reward sizes feel earned, returns to town feel
  natural, and early bosses retain their identities. The four reports
  are existing-map investigations, not fully differentiated instance maps.
  Check Footpad/Minotaur and promoted Nightmare specifically, since
  automated arrival at the benchmark does not establish combat readiness.


## Thirsty Dog basement acceptance

- Bring six Rat Tails to Oren. Confirm the kitchen hand uses the Uneasy
  Patron portrait and the offer follows the scene. Decline once, then accept
  on a later visit.
- Use **Basement** in the tavern and inspect the corner behind the shelves.
  Decline the breach, enter on a second inspection, then retrace the route.
- Verify Giant Rat encounters are limited to the tunnels and look for the
  rare young Wererat in the deeper bends at level 7 or later. Record starting
  HP and resources, turns, damage, and whether retreat was available.
- Defeat the Rat King, verify the head is retained across save and reload,
  and return through the cellar stairs to turn it in to Oren only once.
- From two cells away, check that the Rat King's feet meet the floor.
  Fight a Giant Rat with the Rat King visible down the same corridor
  before combat, then fight the King. Check each fight shows only its
  combatants.
- At 800×600, 1366×768, and 4K, check the shared Created/Load portrait
  panel, starting equipment, opening slides, dungeon entry and return bars,
  and a level-up earned in combat with the HUD visible behind the popup.
- At critical HP, walk and turn on the physical 4K display. Heal past
  the threshold, then repeat the same inputs and compare responsiveness.
  Check that the patrol props read clearly at one and two cells away.

## Authored combat readiness acceptance

- Use a new save and the normal campaign route. Approach Liora by following
  her wails after the required locket/Tavin dialogue. Verify Attack,
  class actions and items actually appear at the cairn, and Widow's Wail
  damages the player. Reduce her HP below 10%; verify the recovery scene,
  the misleading key and the subsequent tavern/locker sequence. Check
  that retreat or defeat does not settle the rescue.
- Equip a Gorgon Pendant and test a later Petrify encounter; equip a Dharma
  Pendant and test a later death contest. Verify explicit immunity without
  deducting HP. Test again without the accessory and record the result.
  Do not assume either accessory is available before its relevant named
  boss in the normal no-bounty route.
- On representative martial, caster, healer, Footpad and Pathfinder
  builds, record actual post-travel HP/MP, level, equipment, unspent
  points, consumables, shop spending, retreat and retries before the
  Cockatrice, Wendigo, Mad Waitress and Domingo fights. Track resources
  continuously rather than replenishing each checkpoint independently.
  Test skipping optional expansions as well as completing them.
  The [authored probes](../history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#authored-combat-readiness)
  screen potential blockers but are not manual acceptance.

## Continuous campaign resource acceptance

- Start a new Human character in each representative base class. Retrieve
  the five starting health potions. Compare a mostly entry-band exploration
  route, a broader normal-floor route, and a route that actively accepts
  accessible ordinary town contracts (particularly Rat Trap and Ticket to
  Ride). Record the level, HP/MP, actual funds, gear and inventory before
  Minotaur. Record ordinary enemy failures and death penalties as well as
  the boss outcome; do not silently advance failed milestones.
- Return to Silvana when necessary; town healing is free but the walk back
  is not risk-free. Verify keys, chest mimic wins and loot, legal shop
  availability and actual consumption. Try different sensible ability
  selections and tactical policies before proposing adjustments.
- Repeat the later route without the optional watchpost/grotto, and with
  them, only after the opening route is demonstrated. Record whether the
  Iron Golem descent and floor-five transit are required by the chosen
  route to Joffrey's pens. Retain the full wail, rescue, key and recovery
  sequence. The [continuous resource screen](../history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#continuous-campaign-resource-verification)
  is not a UI playthrough or manual acceptance.

## Opening-floor progression and combat acceptance

- Start fresh with Warrior, Footpad, Mage, Healer and Pathfinder. Retrieve
  the five Health and two Mana Potions from the barracks locker. Check that
  the first ordinary entry-band victory grants enough XP to reach level two;
  spend earned points and compare class-appropriate equipment. Verify basic
  potion affordability and the level-three Blacksmith/Magic Shop opening.
- Explore both weak and stronger floor-one paths; an opening full Red Alert
  should still grant the enemy initiative, but neither it nor the danger
  paths should summon unrelated later-floor inhabitants. Check that
  first-floor danger exploration alone does not unlock the floor-two
  snake-skin or scrap-metal quests.
- Minotaur: verify visible Rush warning, one mana payment, guard versus
  unguarded release, one-turn interruption, and legal recovery after Disarm.
  The first boss must remain threatening without repeated burst. After
  turning in The Butcher, retrieve the existing quartermaster supplies once.
- Barghest: fight all three forms with different classes; confirm the full
  153 HP encounter remains an endurance fight rather than a burst wall,
  and that the original quest credit/key and reward settle in all forms.
- Compare ordinary exploration and contract-assisted routes without requiring
  optional content. The matched headless resource runs and rested diagnostics
  are evidence of changed survival, not a completed manual playthrough.

## Encounter-specific counterplay acceptance

- At each authored Cockatrice, Wendigo and Domingo room, verify the first
  eligible enemy action shows a specific warning, with Defend instruction in
  the log before damage/control is applied. Try guarding, not guarding, and
  interrupting (including a one-turn stun). Confirm the forced continuation
  and single release, no second mana charge, and no repeated opening after
  an interruption. After a defeat/retry, check a fresh opening is possible.
- Cockatrice: guard the Petrifying Gaze without a pendant; compare an
  unguarded gaze with Stone protection, and verify the temporary Silence
  expires. Bypass it entirely to verify that descent is still possible.
- Wendigo: use Fire or ordinary weapon attacks, avoid Ice/Poison; brace
  against the crushing blow so its stun is avoided. Verify fear, frailty
  and the brief recovery do not repeat. Confirm there is no free Desoul
  proc and the spring quest/reward remains unchanged.
- Domingo: compare guarded and unguarded four-projectile releases, deplete
  Mana Shield with ordinary attacks, and test its finite mana. Check a
  Wizard witnesses the research trigger even when interrupting. Use
  Knight Enchanter Defensive Release and Sentinel/Stalwart Hold the Line
  while the warning is active without changing their normal class behavior.
- Continue to use actual equipment and remaining consumables on a connected
  route, with and without optional locations. The measured rested-room
  probes are not proof of continuous affordability, route difficulty, or
  manual presentation acceptance.

## Floor-two watchpost acceptance

- On a fresh save, accept The Watch That Would Not End from Sergeant Varr
  when floor two becomes reachable. From the northern stairs, walk south and
  west to the marked alcove; stand on it and use O, then inspect all three
  records and defeat both fixed guards. Verify re-reading and the return
  passage, including retreat after a loss and save/reload inside.
- Complete the same area before talking to Caedmon; both partial and complete
  prior exploration should credit without revisiting. Confirm the one-time
  reward of 11,200 XP / 2,500 gold on turn-in and that skipping the area cannot
  block Quadrata or descent. Confirm Joffrey and Liora retain their original
  campaign sequence.
- Record arrival XP, level, equipment, time, potion use, guard outcomes and
  early floor-three Invisible Stalker outcomes across martial, caster, healer,
  Footpad and Pathfinder builds; do not treat the projection as proof of
  readiness. Inspect the reused props, log hints, location/minimap labels,
  and record text on native display sizes and supported inputs.

## Runtime PNG export acceptance

Review the [export evidence](../exec-plans/active/2026-12-18-runtime-art-export.md)
with source and packaged runs, especially native fullscreen above 1080p.
Use a disposable save; this change makes no gameplay or save changes.

- Inspect equipment, loot, shop and item detail art at 1024 × 768, 1920 × 1080
  and the owner's 4K display. Check fine weapon details, transparency and
  item-art contrast against the existing backdrops.
- Stage player dialogue portraits from several races/sexes (including the
  half-giant identity mapping); compare head/torso scale, mirrored poses,
  listener darkening and overlapping three-person framing.
- Inspect the nine resized combat sprites, particularly Vesperion, both War
  Turtle states, and the tiny polymorph bunny; check outline detail, alpha
  edges, relative stature and the stance transition in combat and dungeon.
- On an existing development checkout with optional dungeon sources, migrate
  them as documented in [Dungeon Tile Art](../DUNGEON_TILE_ART.md) before
  regeneration. Verify the source files stay outside builds and the approved
  root/fungus variants regenerate or remain intact when sources are absent.

## Manual Playtest Fix Acceptance

Automated regressions cover these fixes; visual and balance acceptance still needs
interactive play on the supported display/input configurations:

- With otherwise unchanged equipment and stats, compare weapon and spell
  contact against a Master Monk with neither Evasion bonus, the Evasion Ring
  alone, learned Evasion alone and both. Confirm the ring can be equipped and
  removed normally and the learned skill remains passive. Use repeated attacks
  rather than judging the bonus from one roll; record any balance concern
  without changing the restored modifier coefficients.
- Cast a helper twice: its action is unavailable and spends no MP or turn. With
  one occupied slot, check that another spell names the helper it will replace.
- Buy level-50 Plural Conjuration after Conjure Elixir; summon two different
  helpers. Check independent attacks, damage, targets, expiry, save/reload, and
  oldest replacement on a third spell. Verify both helpers appear in the HUD,
  including beside class resources. Permanent Xenids still have one active slot.
  Record the extra helper's power in class-kit evidence before tuning numbers.
- Watch damage, logs, impacts, player flashes, and slot reveals: effects should
  begin with the result frame, before its hold, including after resizing.
- Revisit the tavern after Joffrey's first introduction. Confirm occasional patrol
  replacement by Duty Soldier, shared quest continuity, distinct flavor, and no
  Liora departure comment while Joffrey is present. Preserve permanent departures.
- Check Yes/No highlights around centered labels at supported sizes and verify
  Mara's embedded backroom note has no redundant yellow speaker heading.
- Open Menu with Esc from town and dungeon: Statistics, Settings, cancel,
  resize, and quit should work. Town has no separate Character Menu, Settings, or
  Statistics rows. Character Menu is available through C, absent from Esc. Normal
  dungeon play has no Save Game option. Town has no Menu location-list entry.
- From main-menu Settings, change resolution/fullscreen repeatedly, cancel back,
  and resize the title screen. Verify title art fills the viewport throughout.
- Compare closely related ability portraits in shortcuts, the ability workspace,
  and the progression tree at supported sizes. Check distinct painted subjects/secondary motifs
  and rank marks, disabled tinting, and unrevealed-node masking.
- Land lethal damage with an ordinary action, a newly summoned helper, and damage
  over time. Damage text precedes defeat, and the death fade plus result hold lasts
  about 1.2 seconds before rewards. Player defeat holds for 900 ms before its
  popup; quit/resize/log scrolling remain responsive.

## Post-Refactor Smoke Coverage

- Create and advance representative base, first-promotion, and
  second-promotion characters through the revised action and progression
  surfaces.
- Verify keyboard, mouse, and controller-supported action selection, target
  selection, cancellation, and unavailable-action feedback.
- Exercise singleton and every supported multi-enemy encounter size.
- Verify invisible, revealed, flying, defeated, transformed, and target-lost
  combatants.
- Verify ordinary, charged, delayed, forced, reaction, companion, summon, Totem,
  item, and flee actions under the revised timing model.
- Verify current-save round trips across every changed gameplay or UI state.

## Class Rings And Kit Evidence

- Review Class Ring wording when absent, inventory-only, stored,
  equipped-dormant, and equipped-awakened.
- Record one martial-meter route in
  [`CLASS_KIT_EVIDENCE_NOTES.md`](../CLASS_KIT_EVIDENCE_NOTES.md).
- Record one caster/support-meter route.
- Record one persistent-progress route.
- Record two awakened-ring preservation cases with different failure modes.
- Recheck meter cadence and action-economy findings after the action interface
  and combat timing are final.

## Progression And Interface

- Verify all five base lineages and representative promotion paths under the
  final progression contract.
- Verify staged spending, permanent closures, promotion previews, retained
  abilities, equipment routing, and current-save ownership.
- Confirm active, passive, reaction, and unavailable abilities appear only on
  their intended final surfaces.
- Confirm class resources remain readable at empty, building, ready, spent,
  preserved, and cleanup states.

## World And Story Regression

The [progression verification baseline](../CAMPAIGN_PROGRESSION_VERIFICATION.md)
measures assumed-success XP/gold supply and class unlocks. Record actual
arrival levels, resource/gear state, and any leveling gaps in the fresh-game
manual route, particularly floor three, Liora, Cerberus, and the second
promotion before the final threshold. Its rested combat probes do not close
these playtests.

The [automated checkpoint harness](../CAMPAIGN_CHECKPOINT_HARNESS.md) covers bounded
quest, promotion, and boss loss/retry sequences with disk reloads. Its synthetic
fixtures do not close any manual playtest item or establish balance and pacing.
The [standalone verification matrix](../GAMEPLAY_VERIFICATION.md) also exercises
last-key cancellation/confirmation and paired-target selection through SDL;
reload after spending the last key, full battle settlement, alternative promotion
branches, and hardware acceptance still require their own evidence.

- Verify the staged relic route from `Uncertain Reports` through Triangulus
  report-back, 20 exploration steps, and explicit acceptance of `The Holy Relics`.
- Verify normal death, special-route defeat, town return, and postgame town
  dialogue.
- On floors 1–6, verify visible gathering-node overlays. Druid/Archdruid should
  identify and explicitly harvest Acorn, Vine Seed, Fungus Spore, and Hemlock
  Root; Assassin should identify and explicitly harvest Deathcap Mushroom.
  Other classes should see unfamiliar growth but receive no harvest action.
- Verify the Vesperion/Voluntas route, Liminal trials, Reflection, true-final
  completion, and ending continuity.

## Version 2.2 Follow-Up Checks

These are manual checks to record, not claims of completed manual testing.

- Confirm a new level-1 character cannot obtain Cry Havoc! from opening dialogue
  alone or The Butcher before reaching outer paths. Check each legitimate key,
  usable-kit, and opened-door route, including spending the last tool and reload.
- Verify unique boss and collection contracts appear before accessible objectives,
  and old accepted/completed quests retain their credit. Check both Acorn-ledger
  and Scrap Metal-guard turn-in orders. See the shop and display checks above
  for arrival access and Guild backroom membership.
- Verify follow-up timing across save/reload, no repeated or closed-giver leads,
  ordinary hints alongside quest leads, the always-available Sergeant Talk option,
  Joffrey patrol absences, and automatic Bring Him Home settlement.
- Defeat the Barghest before visiting the altar: verify the threshold scene,
  solitary choices, Mira trail wording, later tavern resolution, and Figure reply.
- Cast Detect Animal from Abilities; confirm its family/count label, replacement,
  and expiry. Check Resist Shadow in battle, MP Lock/Silence with MP and Resolve
  abilities, Conjure Blade Physical resistance and slash visual, and active Stun
  not refreshing. Check Invisible Stalker pressure and the documented Parry partial/full-deflection branches.
- Check starter/stair hazard exclusions, lethal fire return, flash completion,
  encumbered movement delay, visible keyed-door opening, and critical HP after
  increasing maximum health at level-up.
- Verify tavern portrait dimming and NPC dialogue titles, barracks-backed storage
  item inspection, comparison colors, compact menu sizing/spacing, Blacksmith
  option memory, combat wraparound, and click protection when dismissing modals.
- Type into each quantity digit by keyboard and keypad, including stock limits,
  Backspace, mouse selection, and large existing stacks; ensure the controls stay
  separate. Use a Water Bladder repeatedly through its final charge.
- Trigger War Turtle Retract and break its shell; verify the art changes both ways.

## Version 2.2.1 Follow-Up Checks

- Confirm learned ability boxes are bright white, available boxes gold, and
  blocked boxes soft gray. Check pending purchases and hovered prerequisite paths.
- Summon a helper matching the enemy species: Combat Focus must show its Allied
  name, HP, and duration without XP/MP bars; attack logs must distinguish the ally
  from the hostile. Check the helper name and timer between fights as well.
- Let enemy attacks and typed area spells hit the helper. Verify damage persists,
  status effects affect its follow-up actions, destruction removes it, and the
  player's survival and turn availability remain independent of the helper.
- Conjure Blade must strike on its casting opportunity and last 3–6 player-turn
  opportunities. Check its final strike, Physical mitigation, replacement by
  another helper, and cleanup on victory or fleeing. Incapacity still ages it.
- Save/reload a surviving ordinary helper and a version-2 helper state created
  before HP tracking. Confirm current health or the documented initial HP and
  remaining exploration steps survive without granting permanent summon progress.
- Verify enemies skip Web against Prone targets and stale Web intents spend
  neither MP nor a turn. Web must not extend an existing Prone duration.

## Exit Criteria

The comprehensive readiness pass is complete when:

1. every item above passes or has a reproducible issue;
2. all promoted issues have focused regression coverage;
3. class-kit and combat evidence is recorded against the final ruleset; and
4. the roadmap identifies the next content, tuning, or release-readiness slice.

## Playtesting Notes
- anti-magic field works to prevent ability usage and it did correctly allow the character to select another option
- the new turn stack works to allow faster characters to go twice in a row

## Current Focus — Combat Presentation

- Reconfigure shortcuts by dragging Skill and Spell icons in Character Menu →
  Abilities, then verify keys 1–6, mouse, touch, and controller activation in
  combat. Arrow-key navigation and Enter must skip the shortcut tiles.
- Clear a shortcut and confirm selecting its empty combat slot does not advance
  the turn.
- Confirm the ability bar preserves unavailable-action reasons and All Actions
  remains a read-only catalog.
- Confirm the combined actor/timeline ribbon shows a larger current actor,
  blue player-side and red enemy-side outlines, and no readiness values.
- Win a fight and confirm defeated timeline badges remain through the enemy
  fade, with level and HP/MP changes appearing only after the fade completes.
- Turn in a collection quest and confirm its retained journal entry shows its
  completed count (for example, 6/6), not 0/6.
- Die in the dungeon, return to town, then re-enter it; confirm the first frame
  is freshly rendered rather than a stale dungeon view.
- Inspect Monocane and crossbows, bolts, venoms, and other catalog items to
  confirm each has an item icon.
- Save and reload before and after gathering a resource node. Confirm the node
  remains available before harvest and absent afterward, while existing enemy
  reagent drops and toxin/Plant Seeds use remain unchanged.
- Enter an anti-magic encounter and verify the persistent field badge and its
  one-time combat-entry explanation before selecting an ability.
- Exercise Sleeping Powder or Smoke Screen on an enemy and a familiar without
  an item, then verify player item-gated use still requires its tool.

## Version 2.2.2 Follow-Up Checks

- Verify Wayward Priest reserves Cleanse for removable ailments and does not
  repeat an active ward. Play the floor-3 route with ordinary equipment and
  record Holy II pressure, healing, resource use, and return-to-town needs.
- Check War Turtle against a level-20 Warrior: repeated Reflect is filtered;
  record Headbutt/attack pressure and defensive counterplay.
- Check level-10 Pathfinder/Mage versus Mimic after its gold pool empties and
  level-20 Pathfinder versus Night Hag when Sleep ends.
- Use reachable promotion levels (30/60), gear/loadout and manual observations
  alongside the [AI balance evidence](../COMBAT_BALANCE_DESIGN_GATES.md).
  Numeric tuning remains a separate decision.

## Version 2.2.3 Dungeon Rendering Follow-Up

- Compare exploration movement/turning and combat in windowed and fullscreen
  modes, including resize and an odd window width. Look for a gap or seam at
  the HUD boundary, clipped scenery, stale door/fake-wall state, and incorrect
  popup backgrounds after moving or leaving combat.
- Visit sealed Jester fields from the front and side; confirm their bodies and
  animated arcs remain visible, and their appearance changes when token or
  defeat state changes. Interrupt loading where supported and verify a newly
  visible field still renders through lazy preparation.
- Check animated Warp Points and the low-health vignette during exploration
  and combat; effects should remain live and stay within their intended area.
- Record loading responsiveness separately from warm scenery/frame timings.
  The [headless rendering measurements](../history/DUNGEON_RENDERING_PERFORMANCE_2026_12_15.md)
  exclude HUD, display presentation and input latency; verify real play before
  claiming an end-to-end frame-rate or responsiveness improvement.

## Asset cache audit follow-up

- Resize the title and dungeon viewport repeatedly and return to earlier sizes;
  check title framing, vignette/HUD boundary, and a smooth repeat draw.
- Browse several races, appearance variants, shops and companion/ability art;
  revisit earlier entries after browsing, confirming correct pixels, alpha,
  portrait overlays and stable scrolling.
- Observe real-process memory and frame latency during a long session; the
  [headless cache profile](../history/ASSET_CACHE_AUDIT_2026_12_23.md) measures
  retained surface bytes rather than RSS or input response.

## Version 2.2.3 Combat Reliability Follow-Up

- Check Mana Shield MP redirection/depletion, Water Totem absorption/healing,
  and Nature Shield orb consumption against ordinary physical and spell damage.
- Exercise Fire Inside, Wind Currents and Electrified, plus Mana Rupture,
  Prismatic Cataclysm and Polymorph. Confirm normal damage, duration, MP costs
  and successful/ineffective messages remain consistent.
- Check learned Silent Lucidity while asleep, ordinary Sleep rejection, purge
  immunity and stun recovery, and healing with racial/Lycan modifiers.
- Exercise Retribution Shelter and Oath's Judgment, including a disarmed counter
  and fights without an active Oath effect. Record an unexpected traceback as
  a reproducible defect with the action and build; do not treat a broken rule
  as a successful action or retry a partially applied result automatically.
- Automated fault injection verifies the
  [selected error boundaries](../COMBAT_BALANCE_DESIGN_GATES.md#combat-mechanic-failure-boundaries).
  These are reliability checks, not numeric balance adjustments or manual passes.

## Load And Confirmation Runtime Follow-Up

Automated headless tests cover the selector/modal stack, real-file deletion,
cancellation, failed deletes and invalid-save notices, held input, native touch
translation, conventional controller controls, and display replacement. These
are manual visual/hardware checks still to record:

- Load a valid current save, cancel the selector, decline deletion, confirm a
  deletion, and dismiss an incompatible/corrupt-save notice. Repeated or held
  Enter/click/touch/controller presses must not activate the newly exposed screen.
- Page a long save list with keyboard, wheel, pointer paging controls, and
  controller bumpers. Use Back/Delete/Load without keyboard input.
- Change the native window/display size while a confirmation or information
  dialog is open. Check text scrolling, native hitboxes, parent redraw, and one
  presentation per frame. Confirm Escape/Back/close works during slow text.
- On actual touch hardware, verify normalized finger coordinates, ignore the
  second finger, and confirm that SDL's paired mouse event cannot duplicate a tap.
- With a conventional controller, check hat navigation, buttons 0/1 for
  confirm/back, 2 for deletion confirmation, and 4/5 for paging. Unplug/reconnect
  while holding a button; it must require release before activation.
- Quit while a child modal opens or closes. A queued quit must survive input
  flushing and must never confirm deletion.

Shared-family follow-up also requires these visual/hardware checks:

- Inspect inventory/equipment, quest/bestiary and class/familiar menus; cancel each
  child, decline and accept a drop, use one charged item, and return to its parent.
  Verify cursor/scroll behavior and that each mutation occurs once.
- Select/decline a reward and promotion, revisit a location/tavern patron, switch
  shop tabs (including empty tabs), and browse/transfer storage rows. Check mouse,
  finger and conventional controller navigation, including spatial patron arrows.
- Acknowledge level-up, loot/empty-chest and created-character/detail notices;
  check the loot reveal duration and queued quit behavior.
- Enter quantity/code digits with keyboard/keypad, wheel and controller arrows;
  verify limits, focus, leading zeros, cancellation and resized hitboxes.
- Enter accented/non-Latin names using an actual SDL-supported IME. Check
  composition, space, Backspace, the 20-code-point limit, declined companion-name
  confirmation, portrait/sex controls, and resuming text input after a child.
- Resize while reward, item-action, promotion, naming and illustrated notices are
  open. Check parent redraw, native hitboxes, optional image quality and text.

Analog sticks, remappable controller layouts, dedicated gameplay/workspace states,
and full Android lifecycle/visual acceptance remain outside this slice.

## Dedicated Runtime Follow-Up

Automated lifecycle coverage does not close these manual acceptance items:

- Interrupt story-card, dialogue, and ending fades with resize/window close;
  review history and return without advancing or duplicating the transcript.
- Navigate the spatial town graph by keyboard, pointer, and controller; resize
  before selecting a location and verify hitboxes follow the displayed node.
- Stage progression points, open children and decline discard, then apply once.
  Drag shortcuts, resize during a drag, cancel, and reopen to check assignments.
- Enter the dungeon, open/close the enlarged map, return from character menus,
  and check that a static scene stays idle while flashes and HP cues still update.
- Exercise combat action cancellation, target/focus selection, X/Y/shoulder inputs,
  transformation/death holds, Slot Machine, tame naming, rewards and level-up.
  Close/resize during holds and verify no duplicated action, roll, or reward.
- From the title, cancel creation, load a game, resize in Settings, enter and
  leave a shop, and return from dungeon to town and title. Confirm selection
  guards, audio and display state after each transition. Exercise the remaining
  synchronous town services, shop transactions and core tile callback handoffs
  with keyboard, pointer, controller and window close.

## Continued Manual Findings

- In town, C opens Character Menu directly and returns to the same town selection;
  Esc opens Menu. Check held-key guards and quit from the character workspace.
- Open long-description/multi-reward quests, including Metalingus, at supported
  resolutions. Page/wheel through the details, reach the last reward, resize, and
  switch quests. Nothing should draw outside the details border or over the footer.
- Loose Ends requires five Chest Locks from distinct opened locked chests. Test
  Key, Lockpick Kit, Master Key, safe chests, and mimic outcomes. Revisit a chest
  and save/reload: a claimed lock must not repeat. Existing opened chests allow one
  recovery. Unturned old key progress refreshes; prior turned-in history remains.
- Compare the painted ability portraits against generic artistic nodes. Confirm
  painted secondary motifs and rank badges (no name abbreviations) stay readable in small slots.

### Character appearance and Footpad follow-up

- Create Footpads, verify the starting Buckler and that off-hand weapons cannot
  be equipped until Dual Wield is learned; repeat after promotion and reload.
- Compare all character-creation portraits with dialogue cutouts in game,
  especially the corrected half-giant mappings. Elf male 5, dwarf male 5 and
  dwarf female 5 have no obvious corresponding cutout in the current assets;
  inspect and decide whether replacement art is needed.


## Floor-three Spring quest acceptance

- On a fresh route, retain an Old Key after the floor-two descent; accept
  Naivete, The Spring's Reflection, and A Breath Between Stones at their
  existing unlocked town counters. Visit the strange draft and the Spring;
  collect water with the vial, return and claim the existing rewards.
- Repeat the two Locate quests discovery-first; a revealed but unvisited
  position must not earn credit, and a visited position must complete the
  quest on acceptance. Revisit the Spring after filling the vial; no extra
  sample/reward. Save between discovery and acceptance/turn-in.
- Record actual level, spent attributes, gear, consumables, tactics and
  health against Invisible Stalker, Cockatrice, Wendigo, Liora and Domingo.
  Check first promotion timing without requiring it for access.
- Headless Spring door/water replay and focused quest tests establish
  interaction and settlement behavior, not a continuous playable route.


## Rootbound Grotto acceptance

- With the floor-three route available, speak with Seraphine Voss about
  Water Finds a Way. Approach the root opening south of the locked Spring
  door from either floor-three stair. Enter with O without spending a key.
- Inspect the dry basin and its first-visit story. Walk to the channel;
  simply reaching it must not complete restoration. Press O there; verify
  the restoration narrative and the transition from dry stone to water.
  Revisit the basin, repeat the channel interaction and ensure the
  objective remains complete without duplicate credit.
- Exit via O at the original entry, verify original position, depth-three
  semantics and locked Spring door. Return to town and settle once with
  Seraphine: 2,500 XP and two Great Health Potions.
- Separately discover/restore before accepting, save and reload in the
  grotto, accept afterward, and confirm credit and safe exit. Test skipping
  the grotto entirely through the original story route.
- Compare optional paths with actual class choices, purchased/earned gear,
  consumables and travel time. The projection and replay are not a manual
  continuous playthrough or boss-readiness sign-off.

## Same-floor danger tier and attrition follow-up

- On a regular corridor and a stronger corridor in each ordinary dungeon
  floor, identify the encountered species and verify it belongs to that
  floor. Verify the empowered instance has higher HP and damage ratings,
  rewards its XP premium once, and uses unchanged equipment and drops.
- Trigger a full Red Alert on both corridor types. The summoned local
  enemy should have one empowerment and the first opportunity. Compare
  partial avoidance (local, no empowerment, initiative retained) and full
  avoidance (no encounter). Flee/save/load where available; verify the
  same empowered enemy retains its HP, reward and pressure.
- Verify material contracts for Treant/Golden Eagle and deeper enemies
  stay unavailable until the actual source floor or obtained material.
  Walk to the floor-two Nightmare corridor without requiring the watchpost.
- Manually assess resource consumption and the Barghest return trip for
  each starting class. Nightmare remains a distinct readiness gate.
  The perception/tile-identification redesign is separately deferred;
  current cues and Dexterity-based Find Traps are unchanged.

## Intended-tier encounter review

- At level 10, try Footpad versus Minotaur using non-disarm attacks; the
  original guard and grip immunities remain. Compare survivability without
  buying equipment or supplies unavailable on the actual route.
- At level 20, verify Barghest's 285 live HP, bear/human/hybrid abilities,
  moonlight shifts, reward and fight duration.
- At level 25, optionally attack Pseudodragon; Gold Toss should occur no more
  than once and deduct the thrown gold from loot. Other attacks remain.
- At level 30 after first promotion, observe Nightmare's flight cycle;
  use Tremor during the grounded window, Ice against its weakness, and
  defense/recovery before flight. Check the opportunity cost, incapacitation
  pause and combat log. Verify victory, relic settlement and actual floor-three
  travel without optional content. Compare all five lineages.
- Investigate floor-three attrition, Iron Golem and the floor-four route;
  do not interpret the isolated flight replay as a balance acceptance test.

## Floor-three/four investigation follow-up

- After the required Wendigo quest settles, visit the barracks and retrieve
  the one extra Old Key. Revisit after spending it and save/reload; no
  duplicate should appear. Reserve enough keys for the (7,19,3) and
  (10,0,3) doors if they are still locked. Optional Spring/Funhouse key
  choices remain meaningful.
- Compare Cockatrice at about 35 and Wendigo at about 40 using actual
  experience and supplies; compare Jester at 45 and Iron Golem at 50
  only once those levels are attainable at a reasonable pace.
- Check Delayed Reaction/poison/bleed owner ticks do not apply a second
  instance of damage to the opponent. Verify actual Crusader shield
  expiry damages the current target once, including a finishing blow.
- Plan the optional Spring/Chalice/Cambion route and the actual floor-six
  approach before depending on its rewards for a level-60 second
  promotion. Retain Joffrey, Liora and Tavin continuity.

## Post-promotion pacing acceptance

- Start a fresh character. Check level 30 at 71,587 XP and the faster
  level-31 requirement; the level-60 and level-80 cumulative thresholds
  are 261,590 and 913,105. Level 100 remains the cap. Verify award,
  level-up display, points, and save/reload after both promotions.
- Settle Ignis Equus, Lapidation and the Wendigo report on two routes:
  one with the Spring/Grotto and Cockatrice, the other without those
  detours. Check actual earned levels, strategy, storage/keys and gold.
  Verify a completed quest awards XP once and the new rewards are shown.
- Enter the Funhouse before Iron Golem; verify four token encounters,
  recovery using owned supplies (no free town retreat from inside), the Jester reward and a viable return. Test a path
  without that boss; later optional expansion should supply alternatives.
- Measure actual access and readiness through the Realm of Cambion and
  Golden Chalice before Domingo or Merzhin, second-promotion purchases,
  Red Dragon and Cerberus. Then claim the revised Holy Relics reward and
  observe the normal finale around level 80. The optional empowered
  encounter at 90–95 is not implemented in this slice.

## Optional Chalice and Cambion acceptance

- Claim the Chalice through actual travel; decline the blessing and confirm
  no XP, reward or turn-in, then select one elemental, Arcane, Divine or
  Physical family. Verify qualifying direct combat damage and no bonus
  to basic attacks, unrelated abilities, healing or companions. Reload
  without granting a second blessing or bypassing a promotion.
- Navigate all portal pairs and rotators to four clues; unlock the MP Lock
  at the terminal. Save/load before and after the switch. Test incorrect
  codes and alarm encounters, then reach Merzhin through the connected
  sector. Observe its telegraph; Defend or interrupt, win, and check the
  return to Nimue and final reward exactly once. Try a non-Grandmaster
  route at the intended tier. The ordinary finale must not require it.

## Middle-floor optional expansion acceptance

- Enter Hollow Conservatory from the floor-three root-framed alcove. Inspect
  three records, defeat the two local guards, return and settle the Seraphine
  quest once. Attempt the route before accepting her quest; prior read
  evidence should synchronize. Flee a living guard and verify the far passage
  remains blocked. Save/reload after clearing a guard.
- Enter Silent Foundry via its floor-four maker's crest, even with the
  adjacent chest unopened. Read both ledgers and defeat both local guards.
  Attempt release before clearing prerequisites, then repair/release the
  construct. Revisit and reload; it must remain free. Settle with Griswold.
- Compare travel, resource use and levels with/without both detours and
  Cockatrice; no Funhouse token or key should be needed for either new area.
  Verify Joffrey and Liora's sequence is unchanged. Assess readability and
  environmental variety using the existing art; bespoke art is deferred.
- Test the Iron Golem at 50 with different classes and genuinely earned
  equipment; investigate the remaining ordinary enemy defeats on floors
  three and five. Reaching Domingo does not establish late-game readiness.

## Polaris Survey Station acceptance

- After Iron Golem, follow the first floor-five passage to the marked
  station. Read the ledger and distinguish the obsolete west arrow from
  the paired east marks. Try the marker before reading the ledger. Save
  and reload inside, return the way you entered, and report to Varr once.
- Compare an earned route through Polaris with and without the station.
  Record arrival level, promotion eligibility, supplies, and extra travel
  before accepting the provisional reward budget.

## Funhouse attrition and ordinary blocker acceptance

- Step onto the active floor-four teleporter. Verify the trap triggers
  immediately and presents the entry scene on the Funhouse floor.
- At level 45, prepare using genuinely earned funds and owned healing and
  status cures. Enter the Funhouse, verify the four unique token chests
  and unchanged gate and exit. Compare late entry above level 50: token
  Mimics must not scale beyond tier five. Ordinary chest Mimics must still
  scale with player progression.
- Observe Lick and Slot Machine control expiry, the six-tick Doom warning
  window, and actual status cure usage. Confirm each special is attempted
  at most once per fight, no token on defeat/flee, and no duplicate token
  after revisiting an opened chest. No free recovery inside the detour.
- With martial, caster, healer and companion builds, compare arriving at
  ordinary floor-three/five enemies rested vs after travel on the same
  build, with the same owned consumables. Try appropriate cures, equipment,
  elements and control; record action and status history rather than
  assuming a heuristic failure establishes an overtuned enemy.
- On a Cleric or Hierophant, inspect a Unicorn with Sight and check that
  `Absorb Holy` is visible. Compare Smite with a neutral weapon attack. Against
  Basilisk, Defend during the gaze warning, check Cleanse in All Actions and
  Select Spell with Poison active and after it clears, and use the next
  safe opening to attack. In the Funhouse, check Cleanse while the Mimic's
  Doom countdown is active and use owned healing before opening the next
  chest. Check readability at the smallest supported window size.

## Jester and Iron Golem counterplay acceptance

- At approximately level 45, enter the Funhouse with earned resources;
  open four real Mimic chests, observe the token barrier and return only
  through victory (or death). Fight Jester with physical and spell builds.
  Check all five mask sprites, the next-mask warning, current phase label
  and lost transition opportunity. Use the pause to heal, guard or attack.
  Verify temporary Silence expires, blue protections disappear on departure
  and his gold/loot rewards are awarded once.
- At approximately level 50, verify Iron Golem's sealed/venting labels and
  warnings, use charge/defense/recovery during closed armor and burst
  during exposed core. Try water/electric/physical and fire immunity.
  Force the low-health repair: it must heal at most 187 HP once and expose
  the core; stunning him should delay, not multiply, the repair.
  The existing artwork still depicts the shield; the phase label and log
  describe its actual mechanical state.
- Flee/retry or die/retry where permitted; check phase/attempt reset.
  Observe fast and slow actors (enemy opportunities, not fixed player
  round counts). Test all class paths with genuinely earned preparation;
  the rested probes are heuristic, not manual pass criteria.

### Large-display menu follow-up

- On a 4K monitor, open Settings in fullscreen and switch between fullscreen and
  windowed sizes while the menu is open. Check title, message, options, footer,
  close control, keyboard and mouse selection for overlap and correct placement.
- Open shop and storage buy/sell lists with long names, descriptions, tabs and
  enough items to scroll. Check column separation, descriptions, selection and
  transactions at 1024×768 and 4K.
- Enter the tavern patron room, change window size or fullscreen mode, and
  return from a patron conversation. Check that the room fills the viewport and
  the patron hotspots and Back button still work.
- Exercise confirmation, reward, inventory and equipment popups at 4K; record
  any remaining specialized popup whose text or controls do not fit. Headless
  captures do not establish physical monitor or OS scaling acceptance.

### Dungeon fullscreen follow-up

- At 4K, descend into a dungeon and inspect the character name, class, level,
  XP and resource bars, compass and map for overlap, including with temporary
  status, encumbrance and combat HUD elements. Check minimap interaction.
- Confirm a normal launch starts fullscreen. Press F11 on the title,
  in the dungeon, and with a popup open. In each mode, open Settings >
  Resolution and choose a size. Toggle twice and confirm each mode restores
  its chosen size. Check Dialogue Speed and cancellation in both modes.
- On the affected monitor and computer, compare fullscreen and windowed
  navigation, combat responsiveness and exit-from-fullscreen latency. Note
  resolution, hardware, OS and visible stutter; dummy SDL rendering timings do
  not establish actual presentation or display-mode transition performance.

## Title, creation, and story follow-up

- Compare the title at 800×600, 1366×768, and 3840×2160. Check readability of
  the serif options over the artwork and matching keyboard and pointer focus.
- Navigate race and class details at each size. Confirm all sections remain
  readable. Cycle portraits and switch sex on the name screen while toggling
  fullscreen, then finish character creation. Check that the portrait, arrows,
  sex controls, and name entry reflow together.
- Inspect the opening cards and tavern dialogue at fullscreen. The backing
  should reach the bottom edge. Open an empty and populated Bestiary and
  check separation between the title, summary, and entry panels.
- Rescue Timmy from a cave tile. After discovery dialogue, the return notice
  should appear over the story artwork, followed by loading and then the town
  reunion dialogue. Repeat a different non-stair return with a notice and
  check that the originating view stays in place until dismissal.

## Large-display playtest follow-up

- At windowed and 4K fullscreen sizes, inspect Character actions, the quest
  journal (including the giver), town details, chest loot and locked-chest
  choices. Verify keyboard and mouse selection after resizing.
- Finish a battle at fullscreen and confirm the dim overlay reaches all edges;
  repeat after switching display modes. Check that the Escape menu remains the
  route from town to the main menu.
- Use the [ability icon semantic review](../PRESENTATION_ASSET_DESIGN_GATES.md#ability-icon-semantic-review)
  to record unclear ability subjects and misleading secondary motifs in the
  quick slots and progression tree.
- Open a locked chest before accepting Mara's Loose Ends; the recovered Chest
  Lock should use neutral wording and make the existing quest offer available.
  Confirm that accepting and completing it still works with existing saves.

### Behemoth lethal-hit and death-reaction parity

- Confirm a direct lethal hit on Behemoth in the actual Pygame combat
  loop, then the delayed/companion lethal path. The authored reaction is
  a single 60% Meteor opportunity, not two; a lethal death reaction must
  settle defeat without a scheduler exception or victory reward. The
  headless engine has explicit regressions for both early and late death
  and simultaneous terminal settlement. The singleton Pygame
  direct-lethal branch currently exits before the generic post-turn
  flow; reconcile and validate that execution-path parity separately.
  No player-facing acceptance is claimed for this slice.

### Ordinary floor-five counterplay acceptance

- Approach Brain Gorger at normal floor-five readiness; inspect Fear expiry
  after two forfeited opportunities, including a successful dispel of Mana
  Shield. Confirm its ward does not recur, and that its magic/resource
  pressure remains consequential.
- Observe Beholder's ray warning and persistent countdown; exercise Defend,
  a legal interrupt and an unguarded release in separate fights. Defend
  prevents disintegration but still incurs damage. Verify that one guard
  response remains possible even on a fast enemy turn sequence. The Pygame
  smoke replay confirms the guarded release in the controlled fixture,
  not normal-level player survivability or every interruption.
- Fight Lich with a physical and a magical build; observe the two-tick
  Reforming phase, finite recovery, ice resistance and Desoul's desperation
  window. Desoul remains an untelegraphed death contest, so exercise
  legitimate protection and resource preparation. Verify the Phylactery
  remains available through normal victory settlement.
- Retest Fear duration on earlier enemies and player abilities, including
  the last forfeited owner opportunity. The lifecycle correction is shared.
  Preserve the optional four-token Funhouse, required-path level pacing,
  and manual Behemoth lethal-reaction parity check above.

### Red Dragon and Cerberus counterplay

- At earned level/gear near 60 and 70, confirm the charge warning, Defend
  mitigation and legal interrupt; check the grounded dragon and cooled
  Cerberus labels, vulnerabilities, five active opportunities, warning and
  recovery transition. Check that stun pauses the active opportunity count.
- Verify fire remains dangerous outside the exposed windows, healing and
  control cannot loop, and the Dragoon transformation is unchanged.
- Complete both fights without fixture resources, verify relic/quest
  settlement and then inspect the Guardian trial completion issue separately.
  Automated readiness and isolated runtime scenes are not manual acceptance.

### Guardian trial settlement and Triangulus counterplay

- On a fresh earned Liminal arrival, consume a health/mana potion during
  either combat trial. Win and verify the answer, clue, vignette, gate
  read state and one-time consequence. Save with the Hooded Figure, reload,
  and revisit the gate: no combat replay or repeated reward.
- Lose a combat trial and retry with a different answer. Verify the hub
  return, no death penalty and no premature clue or completion.
- Read the fixed/fractured identity labels in both combat presentations.
  Confirm the two active fixed opportunities, five exposed opportunities,
  transition warnings, pause under stun and physical/magical response window.
  Exercise multiple earned class paths, including the fast martial wins.
- Proceed through the other four dialogue trials, Infinitas, the Seventh
  Seat, Acolyte and Reflection; do not interpret fixture success as earned
  completion of the finale.


### Infinitas, Reflection, Vesperion and epilogue

- From an earned Liminal entry, verify the three-opportunity enduring /
  five-opportunity broken loop, recovery warnings, no automatic refill,
  and pause under stun. Lose and retry; ensure the previous Guardian clues
  persist and the new clue is awarded once.
- In Reflection, verify martial, mystic and hybrid response windows at
  earned equipment and level; confirm the chosen profile and voluntary
  story answer are preserved on retry and save/load.
- Complete all six trials, return from the Liminal Gap, and inspect all
  three Vesperion health bands. Check imposing/exposed nameplates, one
  phase-specific Fate prompt per band, the six Guardian counters, defensive
  and class actions, and no renewed Fate when Regen crosses a threshold.
  Exercise the remaining Sorcerer timeout concern and fully promoted Wizard.
- Complete the epilogue with chair, bread and coat across separate saves;
  verify town return, save result, and no replay of either combat or choice
  on a completed-chamber revisit. Check recovery of an interrupted victory.
- Automated controlled fixtures do not establish visual acceptance,
  enjoyment, or reasonable difficulty across all 24 class paths.

### Post-Cerberus attrition

- Meet an ordinary Basilisk without Stone protection. Confirm there is time
  to Defend or interrupt the visible Petrifying Gaze, and that it cannot
  repeat the lethal contest in the same encounter. Check unguarded risk and
  the Gorgon Pendant separately.
- Fight an Archvile with melee and magic. Observe active Shadow retaliation,
  the depleted-armor melee window, and its return; test the response under
  control effects and after retreat/re-entry.
- Earn an animal companion with Tame, then cross the Archvile region.
  Confirm it waits during active Shadow armor, attacks during the opening,
  and explicit commands remain usable. Check companion health and recovery
  on multiple adjacent encounters without reload.
- Return from Cerberus with earned resources and complete the relic, town
  turn-ins, Guardian trials and ending. Compare reserve purchases, actual
  use and remaining gold; do not interpret a stocked fixture as continuous
  earned survival.


### Beast Master finale preparation and companion persistence

- Tame a real animal, name it, let it take damage, and save in the dungeon.
  Reload, rename and switch between two held animals. Check each animal's
  condition and remaining resources; switching must not grant a heal.
- Allow an animal to be defeated. The roster should show “Downed — rest in
  town”; it must not act, trigger its special or receive a revival from a
  rename, reload or a successful retame of the same held species. Return
  to Silvana and rest, then confirm both animals' HP/MP, bond and nickname.
- At the last real Silvana visit, inspect the Alchemist's Echo Screen, buy
  one with earned gold and bring it through the Guardian trials. During
  true Vesperion use the item when Silence prevents the intended skills.
  Confirm the existing Vesperion phases and epilogue are unchanged.
- For the Wizard compare the normal prepared purse with the larger review
  purse; inspect actual potion purchases, spell choices and remaining health
  before the sixth-floor return. The headless reserve policy is not a
  prescription for every human playthrough.

### Warforged and diverse class progression

- In a floor-five Warforged encounter, observe its one attempted three-tick
  Silence and return of legal casting thereafter. Existing Silence cures
  still work; other enemies and the player Silence spell keep their authored
  behavior.
- At low health, inspect the armoured emergency repair label and log: at most
  two 25%-maximum-health pulses, then armor opens and does not reclose.
  Verify interruption, lethal damage, repeat low-health entry and fresh
  encounters. The existing sprite is unchanged.
- Compare Cleric caster and Templar shield builds, using actual gold,
  purchased cures and recovery opportunities. For Sorcerer, check the
  earned school-affinity path through the second promotion rather than
  granting that promotion at a level fixture.
- Explore the additional legal race/class lineages in the diverse cohort;
  note differences from Human bonuses and untrained class-specific actions.
  These deterministic itineraries are screens, not optimal-build claims.

### Elemental weapon strikes

- Inspect an elemental weapon in inventory and the shop. Confirm the
  75% physical / 25% elemental tooltip is readable without displacing essential
  item information; elemental armor does not receive weapon damage metadata.
- Use Earth Hammer against Sandworm, Xorn and Earth Myrmidon. Confirm a
  damaging contact remains possible, even though their Earth resistance
  suppresses the rider. Compare a neutral weapon of comparable rating.
- Try elemental weakness, physical immunity and combined immunity; verify
  main and offhand hits, criticals, shields, on-hit effects and spell riders.
  Save an equipped elemental weapon and reload; the damage rule and item
  identity must survive without a new save field.


## Persistent curse and ordinary class encounter acceptance

- Acquire Polydipsia from an actual enemy; verify the water/Church warning.
  Track combat turns and ten-step exploration ticks. Save at nine steps
  and reload; the next step must advance the same curse clock. Drink an
  owned Water Bladder sip and confirm exactly one subsequent tick is held.
  Town entry heals but does not cure; visit the Church and explicitly select
  Cure Curses. Reacquire the curse and confirm a fresh clock. A prolonged
  exposed return must remain dangerous.
- On a promoted Sorcerer facing Antlion, record HP/MP and owned supplies.
  Try immediate elemental offense rather than opening with Boost; compare
  rested and travel-worn entries. Verify the Antlion spends Double Strike
  at most once but remains a dual-pincers tunneling enemy.
- On Templar, compare a Shadow Serpent fight prioritizing Smite (Holy
  weakness) with repeated Cleanse. Record poison, damage, mana and actual
  recovery needs. Do not generalize this result to disabling or lethal
  statuses or unrelated encounters. Continue beyond the encounter to check
  downstream Beholder, Brain Gorger, Basilisk and finale readiness.

## Campaign duration and class counterplay

- At Nightmare on Footpad or Inquisitor, confirm the flight phases advance
  without text notifications. Try using owned healing
  during flight, then spend grounded turns on Piercing Strike. Record HP
  and remaining supplies on the return from the boss.
- At Behemoth with Seeker, observe the death reaction when it occurs.
  Enter one fight depleted and one with earned health supplies. Record
  the player's HP just before the finishing blow and after the reaction.
- In the Funhouse, fight a Copycat with a Ranger carrying a Detect spell
  and several combat spells. Verify its copied choices are combat actions
  and that Detect still works when cast during exploration.
- At Cerberus with Knight Enchanter, build Blade Charges with an available
  spell, Defend before the Maul releases, then compare a charged strike and
  Ice Lance during the cooled window. Repeat the timed Defend and grounded
  attack sequence at Red Dragon with Hierophant. Track defensive casts,
  damage during openings and healing used.
- Train Fourfold Surge on a level-75 Archdruid with Storm Memory. Fill
  Harmony using Bolt, then use Regrowth or gain Stone in combat and verify
  that the new aspect replaces a duplicate. Confirm the action becomes
  available with two distinct aspects. Spend during Vesperion's exposed
  phase. At Archvile, try a ranged action while the shadow armor is up
  and melee when it fades.

- On a level-35 Conjurer, train Nightmare Fuel and use it from Skills
  against a sleeping enemy. Repeat using a shortcut carried over from
  an older Conjurer or Thaumaturgist save. Check the skill label,
  the 20 MP charge, and the combat log when the target is awake or asleep.

Launch `FORSAKEN_TENET_DATA_DIR=<disposable-playtest-directory> ./.venv/bin/python game_pygame.py`
from the checkout with a real display and sound device. Use fresh progression
for the opening and continuous tracks. An existing current-schema save copied
into the disposable directory can shorten a targeted session. Record the save
reference and how it was earned.

| Track | Reproduction and observations |
| --- | --- |
| Early dungeon | Start a fresh Human character, follow the patrol reports, and time five ordinary fights and Minotaur. Record level, animation and menu delays, and whether the telegraph changes the chosen action. |
| Templar against Basilisk | Case 56 reaches Basilisk at (13, 0) on floor five with 970 HP and 811 MP. Compare entries with and without owned Stone and Poison protection. After the gaze warning, compare guard followed by Smite against repeated upkeep. Track Stone, Poison, any travel curse, and remaining resources. |
| Cleric against Beholder | Case 10 reaches Beholder at (1, 4) on floor five with 830 HP and 715 MP. Compare opening protection with immediate offense on matched gear. Record whether the focused ray warning and Defend response are clear without reading the code. |
| Sorcerer against Iron Golem | Case 18 reaches Iron Golem at (0, 2) on floor four with 433 HP and 748 MP. Record Shock or Ice Lance, remaining mana, exposure during Goad, early healing, the vent window, and the repair warning. Use the actual spell tree and supplies acquired along the way. |
| Long continuous route | Visit one optional instance, keep an earned companion through an ordinary defeat and real town recovery, and record both promotions, first blockers, town trips, and the ending or Cambion settlement if reached. |

Use `tools.campaign_diversity --cohort targeted --control --counterplay --case-index <ID>`
with the execution plan's output arguments to recover the route's encounter
seed, starting resources, gear and prior battle sequence. The Pygame
`beholder-ray` and `iron-golem-vents` runtime-session scenarios provide short
presentation references. Their fixtures are for inspecting the telegraphs.
The captured Beholder warning shows the countdown and the Defend instruction.
The Iron Golem capture shows the Core exposed label and the force-field
collapse message. The sprite still shows a blue shield during that window.
Check whether players can identify the exposed window from the label and log.

| Build and save | Race, class, level | Route and encounter | Starting HP, MP, supplies and companions | Turns | Elapsed time in seconds | Outcome and counterplay | Issue, severity and reproduction | Recommendation and recheck |
| --- | --- | --- | --- | ---: | ---: | --- | --- | --- |

Human playtest sessions for this round are pending.

For the retreat follow-up, spend an owned Mana Potion while below full mana
with the next Polydipsia tick due. Check that the drink postpones one tick,
consumes the item, and leaves the cure to the Church. Compare an early
Iron Golem potion against a later potion on the same Sorcerer build and
record which supplies remain for the return.

On Sorcerer case 22, compare the usual return with the shorter mapped
return to the Church. Use a Mana Potion with a mana deficit, or a
Health Potion with an HP deficit, just before the next thirst tick.
Record the remaining supplies, encounters on each return and whether
the cure is reachable before organ failure.

On Wizard case 69, keep the earned build and use Ice Block as health
falls during Archvile's repeated Terrify and Regen. Check whether a
player can see when to cast, then record HP, MP and turns after the
fight and during the rest of the return trip.

Check the Jeweler's Pendants tab before and after turning in The Holy
Relics. Confirm that Sergeant Varr mentions the ward and its source,
then buy it at the displayed price and verify the charge and equip
choice. Wear it in true Vesperion and check that the Shadow damage and
stat drain still resolve, that the instant kill is blocked, and that
the ending save reloads with the pendant equipped.

The automated Pygame checks exercise the Church menu, the Ice Block cast,
and Oblivion with and without Dharma on isolated characters. The
`behemoth-meteor` seed-2 replay captures the reaction and defeat on the same
lethal turn. For hands-on acceptance, watch the Behemoth reaction with
enough HP to survive and confirm the normal victory payout. Compare
active turns and elapsed time at Archvile, and repeat the Church and
Jeweler tracks from earned characters. In the revised Sorcerer
routes, note any combat or trap damage before organ failure can start
and record remaining drinks when either pool is full.

The [diverse balance audit](../CAMPAIGN_PROGRESSION_VERIFICATION.md#diverse-campaign-balance-audit-after-pr-168)
adds matched tracks for the Funhouse Mimic on Hierophant, sustained
Basilisk at seed 314159, Cerberus on Human and Gnome Knight Enchanter,
and the half-elf Archdruid finale. For the low-pressure cases, keep the
earned build and time Human Lycan at Red Dragon, Elf and Gnome Rogue at
Cerberus, and Dwarf Grandmaster on the two late named bosses. Record
whether repeated Prone or a strong attack removes meaningful decisions
despite a fast finish. Compare on the holdout before drawing a
conclusion about the class across the campaign.

The [reliable class audit](../CAMPAIGN_PROGRESSION_VERIFICATION.md#reliable-class-balance-audit)
isolates repeated Prone on Red Dragon and Cerberus. With Elf or Gnome
Rogue, compare regular Stumble Upon use with another learned attack.
Record how often the enemy loses an active opportunity. On Human Lycan,
compare normal attacks and Mortal Strike at both bosses. On Berserker,
track whether early pressure or a late boss accounts for the unusually
low consumable use across completed routes.

For the late-boss follow-up, compare guarding from the first warning with
guarding just before the forecasted release. Use a saved Templar or Wizard
to time active turns and real seconds around the grounded and cooled-hide
windows. In the true finale, exercise Oblivion while wearing a Dharma or
Ribbon Pendant, and record the Shadow hit, survival, and stat drain when
they occur. See the [matched follow-up](../CAMPAIGN_PROGRESSION_VERIFICATION.md#sorcerer-recovery-and-long-fight-follow-up).

## Red Alert perception acceptance

- Approach an unresolved Red Alert with current Wisdom just below and at
  the class threshold. Confirm the text appears when facing the trap and
  the exclamation mark is readable on the minimap and enlarged map.
- Turn away and back, reload while facing the hazard, and compare
  recognition to Find Traps and Disarm Traps. Confirm passive recognition
  leaves movement and disarming rules intact and that resolving the trap
  clears the map cue.
