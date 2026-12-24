"""Durable, actor-specific evidence for authored quest access and town leads."""

from __future__ import annotations

import random
from dataclasses import dataclass

from . import items, main_story, town_services
from .enemies.catalog import FLOOR_ONE_DANGER_ENEMIES, RANDOM_ENEMY_SPECS
from .identity import ITEM_TYPES

# Reviewed against enemy inventories. Bands come from the live encounter catalog,
# rather than enemy level or an assumption that a floor has only one encounter band.
MATERIAL_ENEMIES = {
    "key": {"Green Slime"},
    "feather": {"Bandit", "Gnoll", "Giant Owl", "Harpy", "Owlbear", "Golden Eagle"},
    "leather": {
        "Panther",
        "Satyr",
        "Direwolf",
        "Orc",
        "Wererat",
        "Direbear",
        "Owlbear",
        "Werewolf",
    },
    "snake_skin": {"Giant Snake", "Pit Viper"},
    "scrap_metal": {
        "Warrior",
        "Xorn",
        "Steel Predator",
        "Evil Crusader",
        "Dragonkin",
        "Cyborg",
        "Dark Knight",
        "Fire Myrmidon",
        "Ice Myrmidon",
        "Storm Myrmidon",
        "Water Myrmidon",
        "Earth Myrmidon",
        "Wind Myrmidon",
        "Sandworm",
        "Warforged",
    },
    "cursed_hops": {"Treant"},
    "acorn": {"Treant"},
    "bird_fat": {"Golden Eagle"},
    "elemental_mote": {
        "Fire Myrmidon",
        "Ice Myrmidon",
        "Storm Myrmidon",
        "Water Myrmidon",
        "Earth Myrmidon",
        "Wind Myrmidon",
    },
    "phylactery": {"Lich"},
}
BARGHEST_DOOR = (11, 18, 1)
FUNHOUSE_DOORS = ((10, 0, 4), (11, 1, 4))


def can_unlock_ordinary_door(player) -> bool:
    """Match ordinary-door tools, without consuming keys or kit durability.

    Master Lockpick is an exploration passive outside the active-ability
    catalog. Its display-key lookup matches the existing door compatibility
    boundary; active-action prerequisites use canonical IDs in quest_progress.
    """
    return bool(
        getattr(player, "inventory", {}).get("Old Key")
        or getattr(player, "special_inventory", {}).get("Master Key")
        or (
            "Master Lockpick" in getattr(player, "spellbook", {}).get("Skills", {})
            and items.has_lockpick_kit(player)
        )
    )


def item_milestone(item) -> str | None:
    """Use registered item IDs for persisted material evidence."""
    if isinstance(item, type):
        if not issubclass(item, items.Item):
            return None
    elif not isinstance(item, items.Item):
        return None
    return f"material:{ITEM_TYPES.id_for(item)}"


def objective_milestone(target: str) -> str | None:
    """Adapt legacy authored collection targets to registered item IDs."""
    return item_milestone(getattr(items, target, None))


def record_item(player, item) -> None:
    """Latch acquisition before a key or objective material can be consumed."""
    if not hasattr(player, "main_story"):
        return
    access = main_story.ensure_state(player)["quest_access_milestones"]
    milestone = item_milestone(item)
    if milestone:
        access[milestone] = True
    if getattr(item, "name", "") in {"Old Key", "Master Key"}:
        access["barghest_route"] = True
    refresh_access(player)


def _defeated(player, enemy_name: str) -> bool:
    # Shared historical kill/tile evidence also supports existing versioned saves.
    from .town import already_defeated_enemy

    return already_defeated_enemy(player, enemy_name)


def refresh_access(player) -> dict[str, bool]:
    """Backfill and latch milestones from observed routes and durable history."""
    from .quest_progress import has_reached_dungeon_floor

    story = main_story.ensure_state(player)
    access = story["quest_access_milestones"]
    access["town"] = True
    if town_services.blacksmith_is_open(player):
        access["blacksmith_open"] = True
    world = getattr(player, "world_dict", {}) or {}
    current = tuple(getattr(player, f"location_{axis}", None) for axis in ("x", "y", "z"))
    visited = [
        (pos, tile)
        for pos, tile in world.items()
        if getattr(tile, "visited", False) or pos == current
    ]
    unlock = can_unlock_ordinary_door(player)
    if unlock or getattr(world.get(BARGHEST_DOOR), "open", False) or _defeated(player, "Barghest"):
        access["barghest_route"] = True
    claimed_keys = any(
        quests.get(name, {}).get("Turned In")
        for quests in getattr(player, "quest_dict", {}).values()
        if isinstance(quests, dict)
        for name in ("The Butcher", "A Bad Dream")
    )
    holy = getattr(player, "quest_dict", {}).get("Main", {}).get("The Holy Relics", {})
    if (
        claimed_keys
        or getattr(player, "storage", {}).get("Old Key")
        or "Triangulus" in getattr(player, "special_inventory", {})
        or holy.get("Triangulus Recovered")
    ):
        access["barghest_route"] = True
    if _defeated(player, "Minotaur") or claimed_keys:
        access["floor_2_route"] = True
    # Each descent has to be stood upon, not merely revealed across a wall.
    for floor in range(2, 7):
        if has_reached_dungeon_floor(player, floor) or any(
            pos[2] == floor - 1 and type(tile).__name__ in {"StairsDown", "LadderDown"}
            for pos, tile in visited
        ):
            access[f"floor_{floor}_route"] = True
    bands = {"0"}
    accessible_enemies = set()
    for pos, tile in visited:
        kind = type(tile).__name__
        if kind == "CavePath1" and 1 <= pos[2] <= 6:
            bands.add(str(pos[2]))
        elif kind == "CavePath2" and 1 <= pos[2] <= 6:
            if pos[2] == 1:
                accessible_enemies.update(FLOOR_ONE_DANGER_ENEMIES)
                access["outer_paths"] = True
            else:
                bands.add(str(pos[2] + 1))
    for floor in range(2, 7):
        if access.get(f"floor_{floor}_route"):
            bands.add(str(floor))
    if access.get("floor_2_route"):
        bands.add("1")
    if "1" in bands:
        access["outer_paths"] = True
    # Fixed-route bosses may drop materials absent from random encounter tables.
    if access.get("floor_4_route") or _defeated(player, "Iron Golem"):
        access["material:power_core"] = True
    accessible_enemies.update(
        name for band in bands for name, _ in RANDOM_ENEMY_SPECS.get(band, ())
    )
    for material, sources in MATERIAL_ENEMIES.items():
        if sources & accessible_enemies:
            access[f"material:{material}"] = True
    for inventory in ("inventory", "special_inventory", "storage"):
        for stack in getattr(player, inventory, {}).values():
            if stack:
                milestone = item_milestone(stack[0])
                if milestone:
                    access[milestone] = True
    if getattr(world.get((4, 9, 3)), "nimue", False):
        access["nimue_met"] = True
    if (
        any(pos[2] == 7 for pos, _ in visited)
        or getattr(player, "location_z", None) == 7
        or getattr(player, "funhouse_return", None)
        or _defeated(player, "Jester")
        or (
            access.get("floor_4_route")
            and (unlock or any(getattr(world.get(pos), "open", False) for pos in FUNHOUSE_DOORS))
        )
    ):
        access["funhouse_route"] = True
    return access


def has_access(player, milestone: str) -> bool:
    """Return whether this player has ever established a named access milestone."""
    return bool(refresh_access(player).get(milestone))


TAVERN_GIVERS = frozenset({"Barkeep", "Waitress", "Busboy", "Drunkard", "Soldier", "Hooded Figure"})


@dataclass(frozen=True)
class TownLead:
    """An unheard referral whose identity is recorded only when displayed."""

    key: str
    text: str


def _unheard_town_lead(player, speaker: str) -> TownLead | None:
    from .data.data_loader import get_quests
    from .quest_progress import AUTHORED_QUEST_CATEGORIES, can_offer_authored_quest

    if speaker not in TAVERN_GIVERS | {"Sergeant"}:
        return None
    heard = main_story.ensure_state(player)["quest_leads_heard"]
    for giver, categories in get_quests().items():
        # Referring a player to someone across the same room adds little and
        # makes the out-of-location referral wording unnatural.
        if giver == speaker or (giver in TAVERN_GIVERS and speaker in TAVERN_GIVERS):
            continue
        for category in AUTHORED_QUEST_CATEGORIES:
            for quests in categories.get(category, {}).values():
                for name, definition in quests.items():
                    key = f"{giver}:{name}"
                    lead = definition.get("Town Lead")
                    if (
                        key not in heard
                        and lead
                        and name not in getattr(player, "quest_dict", {}).get(category, {})
                        and can_offer_authored_quest(player, name, definition)
                    ):
                        if giver == "Busboy" and getattr(player, "main_story", {}).get(
                            "closing_tavern_seen"
                        ):
                            lead = "Tavin left notes at the Thirsty Dog. You may find a lead there."
                        return TownLead(key, lead)
    return None


def _record_lead(player, lead: TownLead) -> str:
    main_story.ensure_state(player)["quest_leads_heard"][lead.key] = True
    return lead.text


def next_town_lead(player, speaker: str) -> str | None:
    """Return and record one unheard referral, or None when none remain."""
    lead = _unheard_town_lead(player, speaker)
    return _record_lead(player, lead) if lead else None


def choose_conversation_hint(player, speaker: str, ordinary_hints: list[str]) -> str | None:
    """Mix at most one unheard referral with the existing conversation pool.

    Narrative selection uses the ordinary dialogue RNG, independent of combat
    randomness. A referral discarded by the selection remains unheard.
    """
    choices: list[str | TownLead] = [hint for hint in ordinary_hints if hint and hint.strip()]
    lead = _unheard_town_lead(player, speaker)
    if lead:
        choices.append(lead)
    if not choices:
        return None
    chosen = random.choice(choices)
    return _record_lead(player, chosen) if isinstance(chosen, TownLead) else chosen
