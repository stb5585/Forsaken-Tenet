# Equipment, Items, And Economy Design Gates

This document is the durable reference for equipment, item, and economy design
gates. It maps the roadmap section into implementation slices, runtime rules,
and validation targets. Completed work should move to `CHANGELOG.md`; this file
should keep active, deferred, or decision-gated direction.

## Status

Status: `Shop Polish V1 Shipped; Save-Heavy Systems Gated`

The first implementation slice shipped for the existing pygame shop purchase
and equip-now flow because it did not require new economy rules or new item
state.

Save-heavy systems such as durability, identification, item modification, and
equipment active abilities remain deferred until their serializer, UI, economy,
and balance contracts are explicitly promoted.

## Elemental weapon inspection

Weapons with a declared element show the physical/elemental damage split in
item metadata (75%/25%); armor and elemental resistance accessories display
their own modifiers without a strike split. Existing items retain their
catalog identities, rating, prices, drops and save representations. The
combat rule is described in [Combat Balance Design Gates](COMBAT_BALANCE_DESIGN_GATES.md#elemental-weapon-strike-damage).

## Ranger Crossbows And Ammunition

Ranger and Beast Master can equip the seven Crossbow-subtype off-hand items.
The Thieves Guild sells every crossbow and ten-shot pack of every bolt type;
Golden Claw also remains an exceptionally rare ordinary drop. Bolt packs are
not included in random loot.

Crossbows fire after a basic main-hand attack. Repeating Crossbows may fire two
bolts, provided ammunition remains. Wooden and Metal Bolts differ chiefly in
recovery chance; Armor Piercing Bolts bypass armor; Magic Bolts add Arcane
damage only from a Magic Crossbow; Heat-Seeking Bolts improve accuracy except
against Undead, Slimes, and non-Fire Elementals; Napalm damages the active enemy
roster; and Delayed Bolts attach before dealing untyped damage on the target's
next turn. Selected ammunition and remaining pack charges persist in saves.

## Shop Polish V1

Shop Polish V1 improves clarity around the existing pygame buy-then-equip path
without changing prices, stock, inventory, gold, or equip legality.

The shop should make clear:

- which equip actions are available for the purchased item;
- which slots will be replaced;
- what stat comparison applies to the target slot;
- when dual-wield requires two purchased items;
- that cancelling equip keeps the purchased item in inventory;
- that equip failures keep the item in inventory.

The compatibility baseline remains the existing `ShopManager`, `ShopScreen`,
item metadata helpers, `equipment_slots_for_item`, `Player.equip`, and
`Player.equip_diff`.

Shipped coverage includes Pygame prompt copy for replacement slots, stat/no-stat
comparisons, dual-wield copy requirements, cancel behavior, preflight equip
failure, and rollback after partial equip failure.

## Shop Stock Reveal Pacing

### Current Availability Audit — September 2026

Current store doors are level-gated: Magic Shop at 3, Blacksmith at 5, and
Jeweler and Thieves Guild at 10. Once open, each shop filters stock by item
restriction, town rarity rules, and its own category construction; restorative
potions also add stronger tiers at levels 10 and 30. Empty tabs are suppressed
where the shop checks availability before building the tab.

No gate or stock change is approved by this audit. The next economy proposal
should compare starter access, route guidance, and class equipment needs before
choosing between earlier doors, starter stock, or staged stock reveal.

Shop stock reveal pacing remains a future per-character economy polish gate.
This covers slower or staged appearance of newly available shop items without
adding account-wide storage or cross-character stock sharing.

Future work must define:

- which shop families, rarity bands, player levels, or dungeon milestones
  control reveal timing;
- whether basic items remain visible while deeper stock is delayed;
- how unavailable stock is described in Pygame;
- how reveal pacing interacts with existing level, rarity, and secret-shop
  filters;
- tests that prove prices, item ownership, inventory, gold, and equip legality
  are unchanged unless explicitly promoted by the spec.

### Finale Death protection — December 2026

The Jeweler offers the Dharma Pendant after the character turns in
The Holy Relics to Sergeant Varr and holds all six relics. The turn-in
dialogue points the player to the shop. The existing base value of
25,000 gold, Charisma scaling, loot rarity and Secret Shop eligibility
still apply. The character pays the listed price and chooses whether to
equip the pendant in place of their current accessory. This gives
characters on the main route a predictable way to prepare for Oblivion.

The diverse follow-up reached this purchase on 18 routes across all seven
races. Each could afford the displayed price before buying other equipment.
Six matched controls would have had insufficient gold after their usual
purchases. See the [affordability receipts](CAMPAIGN_PROGRESSION_VERIFICATION.md#jeweler-affordability-and-headless-pygame).

### Opening-floor starter access — December 2026

The opening-floor balance slice following PR #137 changes public Blacksmith
access from level 5 to level 3 (Magic Shop remains level 3). The regular town
rarity filter and class restrictions still apply to equipment, with no new
stock or changes to Secret Shop, Jeweler or Guild gates. The basic Mana Potion
is always visible in public town stock; higher potion tiers retain their
existing filters and unlocks.

Basic Health Potion value is 60 rather than 100 and basic Mana Potion value
is 100 rather than 250. The same item values drive purchases and sales, so
there is no buy-only discount/resale arbitrage. Charisma scaling, recovery
amounts, higher-tier prices, drop rarities, quest rewards and ordinary gold
drops remain unchanged. Every new character's existing barracks locker
contains five Health Potions plus two Mana Potions, deposited once at
character creation. The opening slice left quartermaster milestone rewards
unchanged; the later floor-three review adds a one-time Old Key after the
Wendigo report. The linked route models retrieving those eligible one-time supplies.

Further shop stock reveal, class-specific item rebalancing and late-game
economy changes remain deferred. Manual acceptance should check actual
starter budgets, available inventory, and shop opening for all five base
classes.

## Account-Wide Found/Sold Stock

Mordor: Depths of Dejenol-style shared shop stock remains a separate deferred
gate. In that model, basic stock may be visible by default while deeper stock
requires finding and selling items so future characters can buy them.

This is a profile/account-storage feature, not a shop-list timing tweak. Future
work must define profile storage, migration rules, cross-character ownership,
duplication prevention, item identity, shop UI, sell/buyback behavior, and
economy balance before implementation.

## Ultimate Helmet Acquisition

Ultimate helmet acquisition remains a future quest/reward gate using existing
special helmets unless a later spec explicitly adds new helmets.

The future spec must define:

- trigger source;
- armor-class eligibility;
- reward selection rules;
- UI text;
- save flags;
- duplicate prevention;
- tests for class restrictions and passive effects.

Existing special helmets and restrictions are the compatibility baseline:
`Ariadne's Diadem`, `Demon Cowl`, `Helm of Rostam`, and `Kabuto`.

## Durability And Repair

Durability, repair, broken-item state, shatter/loss rules, and durability costs
are deferred. This is a save/economy/combat/UI feature, not a local item tweak.

Future work must define:

- max and current durability fields;
- which actions reduce durability;
- repair sources and costs;
- broken-state behavior;
- shatter or permanent-loss rules;
- display in inventory, equipment, shop, loot, and combat UI;
- current-save defaults and the local-save reset policy.

Any durability fields must round-trip for equipped items, inventory, special
inventory, and storage.

## Item Identification

Item identification is deferred. Future work must define:

- unidentified display names;
- intelligence-based unidentified drop chance;
- identify scrolls or shop services;
- inventory grouping;
- loot popup display;
- shop buy/sell behavior;
- current-save fields and missing-field defaults or an explicit local reset.

Identification must not obscure quest-critical items, relics, class rings, or
other special inventory that the player needs to route progression.

## Usable Equipment Actives

Active abilities granted by equipped weapons, accessories, armor, helmets, and
offhands are deferred.

Future work must define:

- action-menu placement;
- combat-only versus exploration use;
- MP/HP/item/durability costs;
- cooldown or charge state;
- save fields;
- UI text and failure states.

Equipped items do not currently add active-use actions in this gate.

## Armor Mobility

Armor speed and mobility penalties remain deferred. Current weight and
encumbrance behavior is unchanged.

Future armor mobility work needs a separate balance pass covering armor subtype,
class exceptions, dungeon movement, combat turn effects, previews, and tests.

## Rarity Semantics

Future economy work should split rarity language into separate concepts:

- acquisition rarity for drops;
- shop availability;
- generated item quality;
- economic value.

The current rarity buckets and item values remain the compatibility baseline
until a later economy pass promotes a new model.

## Ordinary Drop-Rate Tuning

Ordinary item drop rates remain an evidence-gated economy question. Lowering
baseline drops may improve the value of `Steal`, luck passives, Bestiary hints,
and class-kit loot riders, but it can also starve early consumables and quest
routes.

Future tuning must use `tools/run_remaining_balance_baseline.py` and the
`ordinary_drops` section of `remaining_improvement_tuning_report()` before
changing drop rates, rarity nudges, gold values, or eligible item pools.

The tuning spec must preserve these boundaries:

- quest, special, boss-guaranteed, summon-gated, class-ring, and ultimate item
  sources are not ordinary-drop knobs;
- Steal and luck bonuses should feel useful without becoming mandatory;
- early consumable access should remain playable;
- Bestiary possible-drop hints must continue to describe possible outcomes
  without promising exact odds.

## Dungeon Refreshers

Random healing or mana refresher spots remain deferred until dungeon
interaction rules are promoted from the Dungeon, World, and Encounter gate.

They should not be implemented as ordinary item drops without a dungeon-state
and refresh-rule spec.

## Tome Special Effects

Tome special effects remain a future item-balance pass. The goal is to give
Tomes caster-offhand identity that can compete with Staves without replacing
the current Tome magic bonus.

Future work should define effect themes, trigger timing, class restrictions,
stacking rules, and combat log text.

## Elemental Armor And Item Modification

Elemental armor options and item modification remain deferred until
identification and durability rules exist.

Future modification work must define:

- source materials;
- allowed item types;
- element or resistance behavior;
- UI copy;
- save fields;
- rollback and failure behavior;
- tests for combat resistance, metadata, and serialization.

## Future Item Content

Additional item content requires a one-page decision block per item
before implementation.

Each block must cover:

- catalog placement;
- rarity;
- shop, drop, crafting, or quest source;
- subtype;
- icon/render mapping;
- current-save fields and reset policy;
- tests;
- whether the item is inert reagent-only or actively usable.

## Validation

Focused tests should cover:

- Shop Polish V1: purchase cancel, quantity purchase, equip-now cancel,
  main-hand/offhand/dual-wield equip, replacement inventory behavior,
  restricted equip failure, and stat-comparison display.
- Ultimate helmets: quest trigger, eligible reward by armor class, existing
  special helmet restrictions, save flag persistence, and duplicate prevention.
- Durability/repair: serializer defaults, durability loss triggers, repair
  pricing, broken behavior, shatter/loss rules, and UI display.
- Identification: unidentified loot display, identify services/items, inventory
  grouping, shop sell/buy behavior, missing-field defaults, and identified
  round trip.
- Tome/equipment actives/modification: action availability, costs/cooldowns,
  combat results, item state changes, and save/load.
- Economy content: rarity bucket placement, shop availability, drop eligibility,
  icon/render lookup, and no invalid restricted, ultimate, or generated drops.

## Current Shop, Storage, And Quantity Controls

Storage uses the shop layout, actual item artwork, descriptions, charge counts,
and equipment comparisons over the barracks background. Transfers preserve item
instances and have no purchase filters or prices. Shop comparisons use green for
increases and red for decreases, matching the Character Menu equipment screen.
The Blacksmith retains its selected menu option after nested flows.

Buy, sell, store, and retrieve quantity popups retain separate tens/ones controls.
Number-row or keypad input replaces the highlighted decimal digit without moving
focus. Backspace/Delete clears that digit; arrows, clicking, and wheel controls
remain available. Digits that would exceed the caller's quantity limit are
ignored without altering another digit. Existing hundreds in large stacks are
preserved. Typing does not merge the controls into a single field.

A consumable's use method owns charge consumption and removal. Menus and combat
must not remove a second item after use; a Water Bladder heals on each use and
remains until its charges are exhausted. Food and water survival requirements
remain unimplemented. The Iron Ledger consumes ten Acorns while Metalingus
consumes eight Scrap Metal; the quest owner document defines old-save handling.

## Recovered Chest Lock Material

`ChestLock` has canonical item ID `chest_lock`, zero value/weight, and quest-item
routing to special inventory. It is not part of shop stock or ordinary random loot.
An opened locked chest yields exactly one, through a durable per-tile recovery flag.
Dedicated material artwork and an explicit quest-item icon mapping distinguish it
from ordinary usable keys.
Loose Ends consumes five locks rather than keys; its gold/experience values remain
unchanged. See the quest integration owner for existing-save and turn-in semantics.
