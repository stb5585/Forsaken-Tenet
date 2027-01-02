"""Shared stock, transaction, storage and town service rules."""

from copy import deepcopy

from . import items, quest_progress

# Each report can restore the full corresponding stock tier in older saves.
STOCK_RARITY = (0.90, 0.80, 0.70, 0.60, 0.50, 0.40)
STOCK_RELICS = quest_progress.RELIC_NAMES[1:4]


def shop_stock_tier(player) -> int:
    """Resolve the latest reached story checkpoint from durable quest evidence."""
    story = getattr(player, "main_story", {}) or {}
    quests = getattr(player, "quest_dict", {}) or {}
    main = quests.get("Main", {})
    holy = main.get(quest_progress.HOLY_RELICS, {})
    inventory = getattr(player, "special_inventory", {}) or {}
    if holy.get("Turned In"):
        return 5
    for tier, name in reversed(tuple(enumerate(STOCK_RELICS, start=3))):
        if (
            story.get(f"{name.lower()}_report_seen")
            or holy.get(f"{name} Recovered")
            or name in inventory
        ):
            return tier
    if (
        main.get(quest_progress.UNCERTAIN_REPORTS, {}).get("Turned In")
        or holy.get("Triangulus Recovered")
        or "Triangulus" in inventory
    ):
        return 2
    if any(
        quests.get(category, {}).get("The Butcher", {}).get("Turned In")
        for category in quest_progress.AUTHORED_QUEST_CATEGORIES
    ):
        return 1
    return 0


def shop_item_available(player, item, *, tier: int, secret=False, ignore_stock=False) -> bool:
    """Apply the same catalog rules to buy rows and category visibility."""
    restriction = getattr(item, "restriction", None)
    class_name = getattr(getattr(player, "cls", None), "name", None)
    if restriction and class_name not in restriction:
        return False
    if secret:
        return 0.2 <= item.rarity <= 0.5
    if player.in_town():
        if item.name == "Old Key":
            return False
        if not ignore_stock and item.rarity < STOCK_RARITY[tier]:
            if isinstance(item, items.DharmaPendant):
                return quest_progress.holy_relics_reported(player)
            return False
    return True


def cure_church_curses(player) -> str:
    """Offer the existing free Church cure only to a living town visitor."""
    from . import persistent_afflictions

    if not player.in_town() or not player.is_alive():
        return "Cure Curses requires a living visitor at the Church.\n"
    return persistent_afflictions.cure_curses(player)


# Catalogs are presentation-neutral; the two frontends may group them differently.
def weapon_groups(handed):
    groups = dict(items.items_dict["Weapon"][handed])
    if handed == "2-Handed":
        groups.pop("Staff", None)
    return groups


def health_potion_classes(player):
    tier = shop_stock_tier(player)
    return (
        [items.HealthPotion]
        + ([items.GreatHealthPotion] if tier >= 2 else [])
        + ([items.SuperHealthPotion] if tier >= 4 else [])
    )


def mana_potion_classes(player):
    tier = shop_stock_tier(player)
    return (
        [items.ManaPotion]
        + ([items.GreatManaPotion] if tier >= 2 else [])
        + ([items.SuperManaPotion] if tier >= 4 else [])
    )


def alchemist_groups(player):
    return {
        "Health Potions": health_potion_classes(player),
        "Mana Potions": mana_potion_classes(player),
        "Status Items": list(items.items_dict.get("Potion", {}).get("Status", [])),
    }


def jewelry_groups():
    return {
        "Rings": items.items_dict["Accessory"]["Ring"],
        "Pendants": items.items_dict["Accessory"]["Pendant"],
    }


def guild_groups():
    misc = items.items_dict["Misc"]
    tools = list(misc.get("Key", []))
    tools.extend(cls for cls in misc.get("Scroll", []) if cls is items.BlankScroll)
    for label, classes in misc.items():
        if label not in {
            "Key",
            "Scroll",
            "Magic Tool",
            "Toxin Reagent",
            "Toxin",
            "Ammunition",
            "Crossbow Bolts",
        }:
            tools.extend(classes)
    return {
        "Tools": tools,
        "Toxins": [items.MildToxin],
        "Ammunition": [items.ThrowingDaggers],
        "Crossbows": list(items.items_dict["OffHand"].get("Crossbow", [])),
        "Crossbow Bolts": list(misc.get("Crossbow Bolts", [])),
    }


def musical_instrument_classes():
    return [
        items.Lute,
        items.Mbira,
        items.Lyre,
        items.Tambourine,
        items.Accordina,
        items.Didgeridoo,
        items.Sitar,
        items.Bagpipes,
        items.Shamisen,
    ]


def magic_shop_groups():
    return {
        "Spell Scrolls": [
            cls
            for cls in items.items_dict["Misc"].get("Scroll", [])
            if cls is not items.BlankScroll
        ],
        "Staves": items.items_dict["Weapon"]["2-Handed"].get("Staff", []),
        "Tomes": items.items_dict["OffHand"].get("Tome", []),
        "Rods": items.items_dict["OffHand"].get("Rod", []),
        "Musical Instruments": musical_instrument_classes(),
        "Magic Items": items.items_dict["Misc"].get("Magic Tool", []),
    }


def public_shop_groups(player, shop):
    """Return authored categories without exposing a secret shop or backroom."""
    if shop == "Blacksmith":
        return {
            **{
                f"{handed} {name}": catalog
                for handed in ("1-Handed", "2-Handed")
                for name, catalog in weapon_groups(handed).items()
            },
            "Shields": items.items_dict["OffHand"]["Shield"],
            **{f"Armor: {name}": catalog for name, catalog in items.items_dict["Armor"].items()},
            **{f"Helmet: {name}": catalog for name, catalog in items.items_dict["Helmet"].items()},
        }
    if shop == "Alchemist":
        return alchemist_groups(player)
    if shop == "Jeweler":
        return jewelry_groups()
    if shop == "Magic Shop":
        return magic_shop_groups()
    if shop == "Thieves Guild":
        return guild_groups()
    return {}


def buy_price(player, item, multiplier=1.0):
    """The existing race-aware shop quote."""
    return max(1, int(item.value * player.shop_price_scale() * multiplier))


def sell_price(player, item):
    return int((item.value // 2) * player.shop_sell_price_multiplier())


def buy_rows(player, item_classes, *, secret=False, ignore_stock=False, multiplier=1.0):
    """Quote eligible authored stock with current ownership."""
    tier = shop_stock_tier(player)
    result = []
    for factory in item_classes:
        item = factory()
        if shop_item_available(player, item, tier=tier, secret=secret, ignore_stock=ignore_stock):
            result.append(
                (
                    item.name,
                    item,
                    buy_price(player, item, multiplier),
                    len(player.inventory.get(item.name, ())),
                )
            )
    return result


def sellable_inventory(player):
    return {
        name: stack for name, stack in player.inventory.items() if stack and not stack[0].ultimate
    }


def purchase_limit(player, item, price):
    return max(
        0,
        min(
            99 - len(player.inventory.get(item.name, ())), player.gold // price if price > 0 else 99
        ),
    )


def purchase_item(player, item, quantity, price):
    """Commit a confirmed shop quote; never charge for items that cannot fit."""
    if quantity <= 0 or price <= 0:
        return False, "Invalid purchase quantity or price."
    if player.gold < price * quantity:
        return False, f"Not enough gold! Need {price * quantity}g"
    if quantity > 99 - len(player.inventory.get(item.name, ())):
        return False, f"There is no room for {quantity} more {item.name}."
    # Distinct instances matter for charged ammunition and mutable equipment.
    purchased = [deepcopy(item) for _ in range(quantity)]
    for entry in purchased:
        player.modify_inventory(entry)
    player.gold -= price * quantity
    return True, f"Purchased {quantity}x {item.name}!\n\nGold remaining: {player.gold}"


def sell_item(player, item, quantity, price):
    """Commit only an owned, sellable quantity at the confirmed quote."""
    stack = sellable_inventory(player).get(item.name, ())
    if quantity <= 0 or price < 0 or quantity > len(stack):
        return False, "That quantity is not available to sell."
    player.modify_inventory(stack[0], num=quantity, subtract=True)
    player.gold += price * quantity
    return True, f"Sold {quantity}x {item.name} for {price * quantity}g!\n\nGold: {player.gold}"


def storage_limit(player, item_name, *, retrieve=False):
    """The locker is unbounded; carried stacks are limited to 99."""
    if retrieve:
        return max(
            0,
            min(
                len(player.storage.get(item_name, ())),
                99 - len(player.inventory.get(item_name, ())),
            ),
        )
    return len(player.inventory.get(item_name, ()))


def transfer_storage(player, item_name, quantity, *, retrieve=False):
    """Move an exact quantity using the existing storage/inventory contract."""
    if quantity <= 0 or quantity > storage_limit(player, item_name, retrieve=retrieve):
        return False, "That quantity cannot be transferred."
    source = player.storage if retrieve else player.inventory
    player.modify_inventory(source[item_name][0], num=quantity, storage=True, subtract=not retrieve)
    return True, f"{'Retrieved' if retrieve else 'Stored'} {quantity}x {item_name}"


def grant_milestone_storage_rewards(player):
    """Deposit each authored quartermaster supply once after its report."""
    quest_dict = getattr(player, "quest_dict", None)
    if not isinstance(quest_dict, dict):
        return []
    claimed = quest_dict.setdefault("Milestone Storage Rewards", {})
    granted = []
    for quest_name, rewards in MILESTONE_STORAGE_REWARDS:
        if claimed.get(quest_name) or not any(
            isinstance(quest_data, dict) and quest_data.get("Turned In")
            for category in ("Main", "Progression", "Side")
            for quest_data in (quest_dict.get(category, {}).get(quest_name),)
        ):
            continue
        if not isinstance(getattr(player, "storage", None), dict):
            player.storage = {}
        for factory, quantity in rewards:
            sample = factory()
            player.storage.setdefault(sample.name, []).extend(factory() for _ in range(quantity))
            granted.append(f"{quantity}x {sample.name}")
        claimed[quest_name] = True
    return granted


def legacy_vow_available(player):
    from .classes import paladin

    return paladin.is_paladin_lineage(player) and not paladin.path(player)


MILESTONE_STORAGE_REWARDS = (
    (
        "Rookie Mistake",
        (
            (items.HealthPotion, 2),
            (items.ManaPotion, 1),
        ),
    ),
    (
        "The Butcher",
        (
            (items.HealthPotion, 3),
            (items.ManaPotion, 1),
        ),
    ),
    ("The Power of Elysia Compels You!", ((items.OldKey, 1),)),
    (
        "A Bad Dream",
        (
            (items.GreatHealthPotion, 2),
            (items.GreatManaPotion, 1),
        ),
    ),
    (
        "No Laughing Matter",
        (
            (items.Remedy, 2),
            (items.Elixir, 1),
        ),
    ),
    (
        "The Wizard's Folly",
        (
            (items.Elixir, 2),
            (items.Megalixir, 1),
        ),
    ),
)


def craft_ultimate_weapon(player, choice):
    """Consume the ore only when an eligible weapon can actually be received."""
    if "Unobtainium" not in player.special_inventory:
        return False, "You have no Unobtainium."
    factory = dict(items.ultimate_weapon_options_for(player)).get(choice)
    if factory is None:
        return False, "That weapon is not available for your class."
    weapon = factory()
    if len(player.inventory.get(weapon.name, ())) >= 99:
        return False, f"No inventory room for {weapon.name}."
    player.modify_inventory(weapon)
    del player.special_inventory["Unobtainium"]
    return True, f"I present to you the mighty {weapon.name}!"


def perform_grove_ritual(player, affinity):
    """Commit the existing ritual and update an equipped Class Ring."""
    from .classes import archdruid

    success, message = archdruid.perform_ritual(player, affinity)
    ring = player.equipment.get("Ring")
    if success and getattr(ring, "name", None) == "Class Ring":
        ring.class_mod(player)
    return success, message
