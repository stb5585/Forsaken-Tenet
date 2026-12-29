"""Stock rules for public town shops and the dungeon Secret Shop."""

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
