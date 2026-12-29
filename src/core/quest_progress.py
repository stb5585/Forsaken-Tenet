"""Shared quest progression helpers for staged story quests."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from . import items, main_story, opening_story, quest_access, town_services

UNCERTAIN_REPORTS = "Uncertain Reports"
OPENING_PATROL = "A Lantern Kept Lit"
HOLY_RELICS = "The Holy Relics"
FOLLOW_UP_EXPLORATION_STEPS = 20
RELIC_NAMES = (
    "Triangulus",
    "Quadrata",
    "Hexagonum",
    "Luna",
    "Polaris",
    "Infinitas",
)
AUTHORED_QUEST_CATEGORIES = ("Main", "Progression", "Side")
QUEST_CATEGORIES = (*AUTHORED_QUEST_CATEGORIES, "Bounty")


@dataclass(frozen=True)
class RelicCollectionResult:
    """Outcome of the shared relic acquisition transition."""

    collected: bool
    relic: object | None = None
    quest_message: str = ""
    threshold_revealed: bool = False


def ensure_quest_categories(player) -> dict[str, dict]:
    """Return a normalized quest dictionary with core categories present."""
    quest_dict = getattr(player, "quest_dict", None)
    if not isinstance(quest_dict, dict):
        quest_dict = {}
        player.quest_dict = quest_dict
    for category in QUEST_CATEGORIES:
        if not isinstance(quest_dict.get(category), dict):
            quest_dict[category] = {}
    return quest_dict


def prepare_quest_offer(player, name: str, definition: dict[str, Any]) -> dict[str, Any]:
    """Copy an authored offer and bind the opening report to the loaded world."""
    quest = deepcopy(definition)
    if name == OPENING_PATROL:
        positions = getattr(player, "opening_patrol_positions", {})
        for stage, position in positions.items():
            quest["Stages"][stage]["Target Position"] = list(position)
        _activate_quest_stage(quest, quest["Stage"])
    return quest


def _activate_quest_stage(quest_data: dict[str, Any], stage_name: str) -> None:
    """Make one declarative quest stage the active top-level objective."""
    stage = quest_data.get("Stages", {}).get(stage_name, {})
    quest_data["Stage"] = stage_name
    for key in ("Type", "What", "Total", "Target Position", "Help Text", "Requires Read"):
        if key in stage:
            quest_data[key] = deepcopy(stage[key])
        elif key in ("Target Position", "Requires Read"):
            quest_data.pop(key, None)


def _complete_matching_quests(player, quest_type: str, predicate, *, categories=("Side",)) -> str:
    """Advance matching accepted objectives in the selected categories."""
    messages: list[str] = []
    quests = ensure_quest_categories(player)
    for quest_name, quest_data in (
        entry for category in categories for entry in quests[category].items()
    ):
        if (
            isinstance(quest_data, dict)
            and quest_data.get("Type") == quest_type
            and not quest_data.get("Completed")
            and not quest_data.get("Turned In")
            and predicate(quest_data)
        ):
            messages.append(_advance_or_complete_quest(quest_name, quest_data))
    return "\n".join(messages) + ("\n" if messages else "")


def _advance_or_complete_quest(quest_name: str, quest_data: dict[str, Any]) -> str:
    """Advance a staged quest or return its final completion text."""
    stage = quest_data.get("Stages", {}).get(quest_data.get("Stage"), {})
    next_stage = stage.get("Next Stage") if isinstance(stage, dict) else None
    if isinstance(next_stage, str) and next_stage in quest_data.get("Stages", {}):
        _activate_quest_stage(quest_data, next_stage)
        progress_text = stage.get("Progress Text", "")
        if isinstance(progress_text, str) and progress_text.strip():
            return progress_text.rstrip()
        return ""
    quest_data["Completed"] = True
    completion_text = stage.get("Completion Text", "")
    if isinstance(completion_text, str) and completion_text.strip():
        return completion_text.rstrip()
    return f"You have completed the quest {quest_name}."


CHURCH_PROVISIONS = {
    "Who": "Waitress",
    "Start Text": "The church kitchen is short again. I still have the big pot we bought for the wedding. Bring me twelve portions and I'll put it to use.",
    "Help Text": "Bring the meat here. The church sent over two lads to carry the pot.",
    "End Text": "That's enough for tonight and breakfast besides. Here, I put your potion aside.",
}

JOFFREY_CHALK_POSITION = (15, 13, 4)
JOFFREY_BODY_POSITION = (15, 15, 4)


LIORA_QUEST = "Something to Cry About"


def liora_encounter_pending(player) -> bool:
    """Only Tavin's accepted search after the locket scene can trigger the encounter."""
    story = getattr(player, "main_story", {})
    quest = getattr(player, "quest_dict", {}).get("Main", {}).get(LIORA_QUEST, {})
    return bool(
        story.get("joffrey_found")
        and story.get("liora_reply")
        and quest
        and not quest.get("Completed")
        and not quest.get("Turned In")
    )


def resolve_liora_form(enemy) -> bool:
    """Resolve Liora's authored surrender below ten percent health."""
    if (
        getattr(enemy, "name", None) != "Mad Waitress"
        or enemy.health.current >= enemy.health.max * 0.1
    ):
        return False
    enemy.health.current = 0
    return True


def rescue_liora(player) -> bool:
    """Resolve the confrontation once and award the guaranteed narrative key."""
    if not liora_encounter_pending(player):
        return False
    player.modify_inventory(items.BrassKey(), rare=True, quest=True)
    player.quest_dict["Main"][LIORA_QUEST]["Completed"] = True
    return True


def liora_key_returned(player) -> bool:
    return bool(
        getattr(player, "quest_dict", {}).get("Main", {}).get(LIORA_QUEST, {}).get("Turned In")
    )


def joffrey_locker_ready(player) -> bool:
    inventory = getattr(player, "special_inventory", {})
    return (
        liora_key_returned(player)
        and "Brass Key" in inventory
        and "Joffrey's Letter" not in inventory
    )


def open_joffrey_locker(player) -> bool:
    """The wrong tavern key is the right locker key; reward it exactly once."""
    if not joffrey_locker_ready(player):
        return False
    player.modify_inventory(items.BrassKey(), subtract=True, rare=True)
    player.modify_inventory(items.JoffreysLetter(), rare=True)
    player.modify_inventory(items.GreatHealthPotion(), num=5)
    return True


def joffrey_site(player, tile):
    """Return the visible fourth-floor site at this tile, including after burial."""
    position = tuple(getattr(tile, axis, None) for axis in ("x", "y", "z"))
    if position != JOFFREY_BODY_POSITION:
        return None
    story = getattr(player, "main_story", {})
    if not story.get("joffrey_departed"):
        return None
    return "burial_site" if story.get("joffrey_found") else "dead_body"


def recover_joffrey(player, tile):
    """Return the locket once and settle an active search at the new site."""
    if joffrey_site(player, tile) != "dead_body":
        return False
    player.modify_inventory(items.LuckyLocket(), rare=True, quest=True)
    player.main_story["joffrey_found"] = True
    quest = player.quest_dict.get("Main", {}).get("A Bad Dream")
    if isinstance(quest, dict):
        quest["Completed"] = True
    return True


def _location_read_requirement_met(world, position, quest_data) -> bool:
    """A location stage can require its tile's explicit persisted interaction."""
    return not quest_data.get("Requires Read") or getattr(world.get(position), "read", False)


def record_location(player, position: tuple[int, int, int]) -> str:
    """Record arrival at a location for active data-driven locate quests."""
    quest_access.refresh_access(player)
    normalized_position = tuple(position)

    def matches(quest_data: dict[str, Any]) -> bool:
        target = quest_data.get("Target Position")
        return (
            isinstance(target, (list, tuple))
            and tuple(target) == normalized_position
            and _location_read_requirement_met(
                getattr(player, "world_dict", {}) or {}, normalized_position, quest_data
            )
        )

    message = _complete_matching_quests(
        player, "Locate", matches, categories=("Progression", "Side")
    )
    message += sync_prior_location_progress(player)
    ensure_story = getattr(player, "ensure_main_story_state", None)
    if callable(ensure_story):
        story = ensure_story()
        if (
            normalized_position == JOFFREY_CHALK_POSITION
            and story.get("joffrey_departed")
            and not story.get("joffrey_chalk_seen")
            and not story.get("joffrey_found")
        ):
            message += (
                "Two chalk strokes at ankle height. The second points south, toward the pens.\n"
            )
            story["joffrey_chalk_seen"] = True
        descent_text = opening_story.record_first_descent(story, normalized_position)
        if descent_text:
            message += f"{descent_text}\n"
    return message


def sync_prior_location_progress(player) -> str:
    """Credit explicitly opted-in location stages from durable, visited tiles.

    Unlike proximity or map reveals, a visited record proves the player reached
    it. Consecutive locate stages can be satisfied in one pass after acceptance.
    """
    world = getattr(player, "world_dict", {}) or {}
    messages = []
    quests = ensure_quest_categories(player)
    for name, quest in (
        entry for category in ("Progression", "Side") for entry in quests[category].items()
    ):
        if not isinstance(quest, dict) or not quest.get("Credit Prior Visits"):
            continue
        seen_stages = set()
        while (
            quest.get("Type") == "Locate"
            and not quest.get("Completed")
            and not quest.get("Turned In")
        ):
            target = quest.get("Target Position")
            stage = quest.get("Stage")
            if (
                not isinstance(target, (tuple, list))
                or not getattr(world.get(tuple(target)), "visited", False)
                or not _location_read_requirement_met(world, tuple(target), quest)
                or stage in seen_stages
            ):
                break
            seen_stages.add(stage)
            message = _advance_or_complete_quest(name, quest)
            if message:
                messages.append(message)
    return "\n".join(messages) + ("\n" if messages else "")


def record_conversation(player, npc_name: str) -> str:
    """Record a conversation for active data-driven town dialogue quests."""
    return _complete_matching_quests(
        player,
        "Talk",
        lambda quest_data: quest_data.get("What") == npc_name,
    )


def has_pending_conversation(player, npc_name: str) -> bool:
    """Return whether an active quest currently asks the player to speak to an NPC."""
    return any(
        isinstance(quest_data, dict)
        and quest_data.get("Type") == "Talk"
        and quest_data.get("What") == npc_name
        and not quest_data.get("Completed")
        and not quest_data.get("Turned In")
        for category in AUTHORED_QUEST_CATEGORIES
        for quest_data in ensure_quest_categories(player)[category].values()
    )


def record_defeat(player, enemy_name: str) -> str:
    """Record a defeated enemy against active side-quest objectives."""
    messages: list[str] = []
    for quest_name, quest_data in ensure_quest_categories(player)["Side"].items():
        if (
            not isinstance(quest_data, dict)
            or quest_data.get("Type") != "Defeat"
            or quest_data.get("What") != enemy_name
            or quest_data.get("Completed")
            or quest_data.get("Turned In")
        ):
            continue
        total = max(1, int(quest_data.get("Total", 1) or 1))
        defeated = min(total, int(quest_data.get("Killed", 0) or 0) + 1)
        quest_data["Killed"] = defeated
        if defeated >= total:
            message = _advance_or_complete_quest(quest_name, quest_data)
            if message:
                messages.append(message)
    return "\n".join(messages) + ("\n" if messages else "")


def record_collection(player, item) -> str:
    """Record an item obtained against active side-quest collection objectives."""
    messages: list[str] = []
    for quest_name, quest_data in ensure_quest_categories(player)["Side"].items():
        if not isinstance(quest_data, dict) or quest_data.get("Type", "Collect") != "Collect":
            continue
        if not _collection_target_matches(quest_data.get("What"), item):
            continue
        if quest_data.get("Completed") or quest_data.get("Turned In"):
            continue
        total = max(1, int(quest_data.get("Total", 1) or 1))
        prior_collected = int(quest_data.get("Collected", 0) or 0)
        collected = min(
            total,
            max(prior_collected + 1, _collection_inventory_count(player, quest_data.get("What"))),
        )
        quest_data["Collected"] = collected
        if collected >= total and prior_collected < total:
            message = _advance_or_complete_quest(quest_name, quest_data)
            if message:
                messages.append(message)
    return "\n".join(messages) + ("\n" if messages else "")


def refresh_collection_contracts(player) -> None:
    """Refresh changed material contracts while preserving turned-in quest history."""
    from .data.data_loader import get_quests

    loose_ends = ensure_quest_categories(player)["Side"].get("Loose Ends")
    if (
        loose_ends
        and not loose_ends.get("Turned In")
        and not _collection_target_matches(loose_ends.get("What"), items.ChestLock())
    ):
        definition = get_quests()["Mara Vale"]["Side"]["14"]["Loose Ends"]
        for key in (
            "What",
            "Total",
            "Start Text",
            "End Text",
            "Help Text",
            "Requires Access",
            "Town Lead",
        ):
            loose_ends[key] = deepcopy(definition[key])
        loose_ends["Collected"] = min(5, _collection_inventory_count(player, "ChestLock"))
        loose_ends["Completed"] = loose_ends["Collected"] >= 5

    quest = ensure_quest_categories(player)["Side"].get("The Iron Ledger")
    if not quest or quest.get("Turned In"):
        return
    scrap = items.ScrapMetal()
    if not _collection_target_matches(quest.get("What"), scrap):
        return
    if quest.get("Completed"):
        # The old delivery was already earned. Settle it as proof of salvage,
        # leaving the metal available for the guard instead of charging twice.
        quest["Consume Items"] = False
        quest["Help Text"] = (
            "Report your completed salvage account to Mara; keep the metal for the guard."
        )
        quest["End Text"] = (
            "Your salvage account is complete. Keep the metal for the guard; the payment is yours."
        )
        return
    definition = get_quests()["Mara Vale"]["Side"]["35"]["The Iron Ledger"]
    for key in ("What", "Total", "Start Text", "End Text", "Help Text", "Requires Access"):
        quest[key] = deepcopy(definition[key])
    quest.pop("Consume Items", None)
    # Scrap progress cannot become credit for a different material. Held acorns
    # are durable evidence and are counted immediately by the normal synchronizer.
    quest["Collected"] = 0


def sync_collection_progress(player) -> None:
    """Reconcile active collection quests with items already in inventory.

    This repairs progress from saves created before ordinary enemy loot notified
    the quest system, and prevents a display count from exceeding its target.
    """
    refresh_collection_contracts(player)
    for category in AUTHORED_QUEST_CATEGORIES:
        for quest_data in ensure_quest_categories(player)[category].values():
            if (
                not isinstance(quest_data, dict)
                or quest_data.get("Type", "Collect") != "Collect"
                or quest_data.get("Completed")
                or quest_data.get("Turned In")
            ):
                continue
            total = max(1, int(quest_data.get("Total", 1) or 1))
            collected = min(total, _collection_inventory_count(player, quest_data.get("What")))
            quest_data["Collected"] = collected
            if collected >= total:
                _advance_or_complete_quest("", quest_data)


def _collection_target_matches(quest_what, item) -> bool:
    """Return whether one inventory item satisfies a collection target."""
    item_name = getattr(item, "name", None)
    item_class_name = type(item).__name__
    if isinstance(quest_what, str):
        return quest_what in {item_name, item_class_name}
    if callable(quest_what):
        return quest_what.__name__ == item_class_name
    return getattr(quest_what, "name", None) == item_name


def _collection_inventory_count(player, quest_what) -> int:
    """Count matching inventory stacks across regular and special inventory."""
    count = 0
    for inventory_name in ("inventory", "special_inventory"):
        inventory = getattr(player, inventory_name, {}) or {}
        for stack in inventory.values():
            for item in stack:
                if _collection_target_matches(quest_what, item):
                    count += 1
    return count


def relic_count(player) -> int:
    """Return how many of the six major relics the player currently carries."""
    inventory = getattr(player, "special_inventory", {}) or {}
    return sum(1 for relic_name in RELIC_NAMES if relic_name in inventory)


def has_all_relics(player) -> bool:
    """Return whether the player currently carries all six major relics."""
    if relic_count(player) == len(RELIC_NAMES):
        return True
    has_relics = getattr(player, "has_relics", None)
    if callable(has_relics):
        try:
            return bool(has_relics())
        except (AttributeError, TypeError, ValueError):
            return False
    return False


def holy_relics_reported(player) -> bool:
    """Check that the player reported the collection and still holds all six relics."""
    quest = getattr(player, "quest_dict", {}).get("Main", {}).get(HOLY_RELICS, {})
    return bool(quest.get("Turned In")) and has_all_relics(player)


def _sergeant_main_template(quest_name: str) -> dict[str, Any] | None:
    from src.core.data.data_loader import get_quests

    sergeant_mains = get_quests().get("Sergeant", {}).get("Main", {})
    for quests_at_level in sergeant_mains.values():
        if quest_name in quests_at_level:
            return deepcopy(quests_at_level[quest_name])
    return None


def ensure_uncertain_reports_quest(player) -> dict[str, Any]:
    """Create or return the staged opening investigation quest."""
    main_quests = ensure_quest_categories(player)["Main"]
    quest = main_quests.get(UNCERTAIN_REPORTS)
    if not isinstance(quest, dict):
        quest = _copy_template_or_minimal(UNCERTAIN_REPORTS)
        main_quests[UNCERTAIN_REPORTS] = quest
    return quest


def has_reached_dungeon_floor(player, floor: int) -> bool:
    """Use current or persisted exploration evidence, never character level."""
    if floor <= 0:
        return True
    current = int(getattr(player, "location_z", 0) or 0)
    if floor <= current <= 6:
        return True
    holy = getattr(player, "quest_dict", {}).get("Main", {}).get(HOLY_RELICS, {})
    if any(
        index >= floor
        and (name in getattr(player, "special_inventory", {}) or holy.get(f"{name} Recovered"))
        for index, name in enumerate(RELIC_NAMES, start=1)
    ):
        return True
    return any(
        floor <= position[2] <= 6
        and (getattr(tile, "visited", False) or getattr(tile, "defeated", False))
        for position, tile in (getattr(player, "world_dict", {}) or {}).items()
    )


def story_boss_ready(player, quest_name: str) -> bool:
    """Physical story prerequisites, independent of accepted quests or offer caches."""
    story = getattr(player, "main_story", {}) or {}
    if quest_name == "In the Day of Our Lord":
        dream = getattr(player, "quest_dict", {}).get("Main", {}).get("A Bad Dream", {})
        return bool(
            story.get("joffrey_departed") and story.get("joffrey_found") and dream.get("Completed")
        )
    if quest_name == "Dracarys":
        return "Polaris" in getattr(player, "special_inventory", {})
    return True


def can_offer_authored_quest(
    player, quest_name: str, definition: dict[str, Any] | None = None
) -> bool:
    """Apply service-opening, access, relic, and story prerequisites to offers."""
    if definition is None:
        from src.core.data.data_loader import get_quests

        definition = next(
            (
                group[quest_name]
                for giver in get_quests().values()
                for category in AUTHORED_QUEST_CATEGORIES
                for group in giver.get(category, {}).values()
                if quest_name in group
            ),
            {},
        )
    if quest_name == LIORA_QUEST:
        # Liora is in immediate danger; the normal twenty-step quest follow-up
        # delay would wrongly strand the player in town.
        story = getattr(player, "main_story", {})
        dream = getattr(player, "quest_dict", {}).get("Main", {}).get("A Bad Dream", {})
        if not (story.get("joffrey_found") and story.get("liora_reply") and dream.get("Turned In")):
            return False
    if not story_boss_ready(player, quest_name):
        return False
    if any(
        quest_name in getattr(player, "quest_dict", {}).get(category, {})
        for category in AUTHORED_QUEST_CATEGORIES
    ):
        return True
    if not follow_up_is_ready(player, definition):
        return False
    # The wedding provisions can change purpose only if already accepted.
    # Do not let an old availability cache create a new late-story food quest.
    story = main_story.ensure_state(player)
    if quest_name == "Where's the Beef?" and (
        story.get("joffrey_found")
        or story.get("liora_reply")
        or getattr(player, "quest_dict", {}).get("Main", {}).get("A Bad Dream", {}).get("Turned In")
    ):
        return False
    if not town_services.quest_giver_is_available(player, definition.get("Who", "")):
        return False
    # Recheck the authored access milestone before a cached offer. Milestones
    # are durable, but a corrected catalog must not retain an old premature offer.
    access = definition.get("Requires Access")
    if access:
        milestones = quest_access.refresh_access(player)
        objective_proven = definition.get("Type") == "Collect" and milestones.get(
            quest_access.objective_milestone(definition.get("What", ""))
        )
        if not milestones.get(access) and not objective_proven:
            return False
    story = main_story.ensure_state(player)
    offer_key = f"offer:{definition.get('Who', '')}:{quest_name}"
    if definition.get("Requires Access") and story["quest_access_milestones"].get(offer_key):
        return True
    eligible = _meets_authored_quest_requirements(player, quest_name, definition)
    if eligible and definition.get("Requires Access"):
        main_story.ensure_state(player)["quest_access_milestones"][offer_key] = True
    return eligible


def follow_up_is_ready(player, definition: dict[str, Any]) -> bool:
    """Wait for exploration after the required quest's reward claim, when recorded."""
    required = definition.get("Requires")
    if not required or definition.get("Immediate Follow-up"):
        return True
    steps = int(getattr(player, "gameplay_stats", {}).get("steps_taken", 0) or 0)
    for category in AUTHORED_QUEST_CATEGORIES:
        quest = getattr(player, "quest_dict", {}).get(category, {}).get(required, {})
        if quest.get("Turned In"):
            # Older saves lack turn-in timing. Do not invent an exploration debt.
            return steps >= int(quest.get("Follow-up Available After Steps", 0) or 0)
    return True  # The ordinary prerequisite check handles an unclaimed requirement.


def _meets_authored_quest_requirements(player, quest_name: str, definition: dict[str, Any]) -> bool:
    """Evaluate current prerequisites before permanently unlocking an offer."""
    minimum_level = definition.get("Minimum Level")
    if minimum_level is not None and player.player_level() < int(minimum_level):
        return False
    floor = definition.get("Requires Dungeon Floor")
    if floor is not None and not has_reached_dungeon_floor(player, int(floor)):
        return False
    story_flag = definition.get("Requires Story Flag")
    if story_flag and not getattr(player, "main_story", {}).get(story_flag):
        return False
    required_ability = definition.get("Requires Ability")
    if required_ability:
        from .abilities.catalog import ensure_catalog_ability_identity

        learned_ids = set()
        for book in getattr(player, "spellbook", {}).values():
            for ability in book.values():
                ensure_catalog_ability_identity(ability)
                learned_ids.add(getattr(ability, "ability_id", None))
        if required_ability not in learned_ids:
            return False
    required_quest = definition.get("Requires")
    if required_quest and not any(
        getattr(player, "quest_dict", {}).get(category, {}).get(required_quest, {}).get("Turned In")
        for category in AUTHORED_QUEST_CATEGORIES
    ):
        return False
    required_relic = definition.get("Requires Relic")
    if required_relic:
        holy = getattr(player, "quest_dict", {}).get("Main", {}).get(HOLY_RELICS, {})
        if not (
            required_relic in getattr(player, "special_inventory", {})
            or holy.get(f"{required_relic} Recovered")
        ):
            return False
    if quest_name == "A Bad Dream":
        return bool(main_story.ensure_state(player)["joffrey_departed"])
    if quest_name != "Cry Havoc!":
        return True
    uncertain = ensure_quest_categories(player)["Main"].get(UNCERTAIN_REPORTS)
    if not isinstance(uncertain, dict):
        return False
    ensure_story = getattr(player, "ensure_main_story_state", None)
    story = ensure_story() if callable(ensure_story) else main_story.ensure_state(player)
    return bool(story.get("opening_ledger_seen"))


def relic_for_floor(floor: int):
    """Return the authored relic instance for floors one through six."""
    relic_types = (
        items.Relic1,
        items.Relic2,
        items.Relic3,
        items.Relic4,
        items.Relic5,
        items.Relic6,
    )
    if not 1 <= floor <= len(relic_types):
        return None
    return relic_types[floor - 1]()


def collect_relic(
    player, floor: int, *, triangulus_answer: str | None = None
) -> RelicCollectionResult:
    """Grant one relic, restore resources, and synchronize its story quest."""
    relic = relic_for_floor(floor)
    if relic is None:
        return RelicCollectionResult(False)
    inventory = getattr(player, "special_inventory", {}) or {}
    if relic.name in inventory:
        return RelicCollectionResult(False, relic=relic)

    ensure_story = getattr(player, "ensure_main_story_state", None)
    story = ensure_story() if callable(ensure_story) else main_story.ensure_state(player)
    threshold_revealed = False
    if floor == 1:
        if triangulus_answer not in opening_story.TRIANGULUS_IDENTITY_ANSWERS:
            return RelicCollectionResult(False, relic=relic)
        opening_story.record_triangulus_answer(story, triangulus_answer)

    player.modify_inventory(relic, rare=True, quest=True)
    player.health.current = player.health.max
    player.mana.current = player.mana.max
    quest_message = sync_relic_story_progress(player)
    return RelicCollectionResult(
        True,
        relic=relic,
        quest_message=quest_message,
        threshold_revealed=threshold_revealed,
    )


def _stage_help(quest_data: dict[str, Any]) -> str | None:
    stage = quest_data.get("Stage")
    stages = quest_data.get("Stages", {})
    if isinstance(stages, dict) and stage in stages:
        help_text = stages[stage].get("Help Text")
        if isinstance(help_text, str) and help_text.strip():
            return help_text
    return None


def _holy_relics_help(count: int) -> str:
    if count <= 0:
        return (
            "The first relic report proved there may be related sealed chambers. "
            "Recover each relic you find and bring proof back to the Sergeant."
        )
    if count < len(RELIC_NAMES):
        return (
            f"Recovered {count}/{len(RELIC_NAMES)} relics. The Sergeant is comparing their markings "
            "against old patrol reports while you search the remaining sealed chambers."
        )
    return (
        "All six relics have been recovered. Return to the Sergeant before pressing toward "
        "the final threshold."
    )


def _copy_template_or_minimal(quest_name: str) -> dict[str, Any]:
    template = _sergeant_main_template(quest_name)
    if template is not None:
        return template
    if quest_name == UNCERTAIN_REPORTS:
        return {
            "Who": "Sergeant",
            "Type": "Story",
            "What": "First Relic Report",
            "Total": 1,
            "Stage": "investigate",
            "Stages": {},
            "Start Text": "",
            "End Text": "",
            "Help Text": "",
            "Reward": [],
            "Reward Number": 1,
            "Experience": 0,
            "Completed": False,
            "Turned In": False,
        }
    return {
        "Who": "Sergeant",
        "Type": "Collect",
        "What": "Relics",
        "Total": len(RELIC_NAMES),
        "Stage": "collecting",
        "Stages": {},
        "Start Text": "",
        "End Text": "",
        "Help Text": _holy_relics_help(0),
        "Reward": [],
        "Reward Number": 1,
        "Experience": 0,
        "Completed": False,
        "Turned In": False,
    }


def update_staged_help_text(quest_data: dict[str, Any]) -> None:
    """Copy the current staged objective help into the standard Help Text slot."""
    help_text = _stage_help(quest_data)
    if help_text:
        quest_data["Help Text"] = help_text


def ensure_holy_relics_quest(
    player, *, completed: bool | None = None, turned_in: bool = False
) -> dict[str, Any]:
    """Ensure the staged Holy Relics quest exists in the player's main log."""
    quest_dict = ensure_quest_categories(player)
    main_quests = quest_dict["Main"]
    quest_data = main_quests.get(HOLY_RELICS)
    if not isinstance(quest_data, dict):
        quest_data = _copy_template_or_minimal(HOLY_RELICS)
        main_quests[HOLY_RELICS] = quest_data

    quest_data.setdefault("Stage", "collecting")
    if "Polaris" in getattr(player, "special_inventory", {}):
        quest_data["Polaris Recovered"] = True
    quest_data.setdefault("Total", len(RELIC_NAMES))
    quest_data["Help Text"] = _holy_relics_help(relic_count(player))

    if completed is None:
        completed = has_all_relics(player)
    quest_data["Completed"] = bool(completed)
    if turned_in:
        quest_data["Turned In"] = True
        quest_data["Completed"] = True
    else:
        quest_data.setdefault("Turned In", False)
    return quest_data


def sync_relic_story_progress(player) -> str:
    """Synchronize staged relic quest state and return any completion message."""
    quest_dict = ensure_quest_categories(player)
    main_quests = quest_dict["Main"]
    count = relic_count(player)
    message = ""

    uncertain = main_quests.get(UNCERTAIN_REPORTS)
    if isinstance(uncertain, dict):
        update_staged_help_text(uncertain)
        if count >= 1 and not uncertain.get("Turned In"):
            uncertain["Stage"] = "report_first_relic"
            update_staged_help_text(uncertain)
            if not uncertain.get("Completed"):
                uncertain["Completed"] = True
                message += f"You have completed the quest {UNCERTAIN_REPORTS}.\n"

    holy = main_quests.get(HOLY_RELICS)
    if isinstance(holy, dict):
        was_completed = bool(holy.get("Completed"))
        ensure_holy_relics_quest(
            player, completed=has_all_relics(player), turned_in=bool(holy.get("Turned In"))
        )
        if has_all_relics(player) and not was_completed:
            message += f"You have completed the quest {HOLY_RELICS}!\n"

    return message


def handle_quest_turn_in(player, quest_name: str) -> None:
    """Record a durable exploration gap before offers unlocked by this reward claim."""
    steps = int(getattr(player, "gameplay_stats", {}).get("steps_taken", 0) or 0)
    for category in AUTHORED_QUEST_CATEGORIES:
        quest = ensure_quest_categories(player)[category].get(quest_name)
        if quest and quest.get("Turned In"):
            quest.setdefault("Follow-up Available After Steps", steps + FOLLOW_UP_EXPLORATION_STEPS)
            break
    # Follow-up contracts, including The Holy Relics, are offered by their giver
    # after the gap. Previously accepted contracts remain accepted.


def pre_final_objective(player, *, require_closing: bool = True) -> str:
    """Return the earliest unresolved campaign milestone before the final threshold.

    Derive guidance without modifying the player's state or advancing any scene.
    """
    story = getattr(player, "main_story", {}) or {}
    main = getattr(player, "quest_dict", {}).get("Main", {})
    inventory = getattr(player, "special_inventory", {}) or {}
    uncertain = main.get(UNCERTAIN_REPORTS, {})
    holy = main.get(HOLY_RELICS, {})
    dream = main.get("A Bad Dream", {})

    if not uncertain:
        return "Visit Sergeant Varr at the barracks and accept Uncertain Reports."
    if not story.get("opening_ledger_seen"):
        return "Review the patrol ledgers at the barracks."
    if not story.get("first_descent_story_seen"):
        return "Explore the first floor and reach the northern descent beyond the Minotaur."
    if not story.get("joffrey_route_review_seen"):
        return "Return to Silvana to discuss the patrol's route in the courtyard."
    if "Triangulus" not in inventory:
        return "Investigate the first-floor threshold and recover the relic."
    if not uncertain.get("Turned In"):
        return "Report Triangulus to Sergeant Varr and claim your Uncertain Reports reward."
    if not holy:
        if not follow_up_is_ready(player, {"Requires": UNCERTAIN_REPORTS}):
            return "Continue exploring the dungeon, then return to Sergeant Varr for his next assignment."
        return "Return to Sergeant Varr and accept The Holy Relics."
    if not story.get("hooded_figure_triangulus_response_seen"):
        return "Visit the Thirsty Dog and leave after hearing the townspeople discuss Triangulus."
    if not story.get("route_order"):
        return "Return to the barracks to discuss the south gate key."
    if "Quadrata" not in inventory:
        return "Recover Quadrata from the second floor."
    if not story.get("quadrata_report_seen"):
        return "Return to the barracks for the report on Quadrata."
    if "Hexagonum" not in inventory:
        return "Recover Hexagonum from the third floor."
    if not story.get("hexagonum_report_seen"):
        return "Return to the barracks for the report on Hexagonum."
    if not story.get("joffrey_departed"):
        return "Visit the Thirsty Dog for news of the missing patrol."
    if not dream:
        return "Speak to Liora at the Thirsty Dog and accept A Bad Dream."
    if not story.get("joffrey_found"):
        return "Follow Joffrey's chalk marks to the outer pens on the fourth floor."
    if not dream.get("Turned In") or not story.get("liora_reply"):
        return "Bring the locket back to Liora at the Thirsty Dog."
    search = main.get(LIORA_QUEST, {})
    if not search:
        return "Speak to Tavin at the Thirsty Dog about Liora's disappearance."
    if not search.get("Completed"):
        return "Follow Liora's wails to Joffrey's cairn on the fourth floor."
    if not search.get("Turned In"):
        return "Take the brass key back to Tavin at the Thirsty Dog."
    if not story.get("liora_letter_read"):
        if "Joffrey's Letter" not in inventory:
            return "Take the rejected brass key to Sergeant Varr at the barracks."
        return "Return to the Thirsty Dog to check on Liora and show her Joffrey's letter."
    if "Luna" not in inventory:
        return "Recover Luna from the fourth floor."
    if not story.get("luna_report_seen"):
        return "Return to the barracks for the report on Luna."
    if "Polaris" not in inventory:
        return "Recover Polaris from the four guardians on the fifth floor."
    if not story.get("polaris_advice"):
        return "Visit the Thirsty Dog to hear the Hooded Figure's advice about Polaris."
    if "Infinitas" not in inventory:
        return "Recover Infinitas from the sixth floor."
    if not holy.get("Turned In"):
        return "Report all six relics to Sergeant Varr and claim The Holy Relics reward."
    if not story.get("infinitas_return"):
        return "Return to the Thirsty Dog after recovering Infinitas."
    if require_closing and not story.get("closing_tavern_seen"):
        return "Return to the Thirsty Dog for the closing gathering before your final descent."
    return ""


def final_approach_blocker(player) -> str:
    """The final threshold cannot bypass unfinished campaign milestones."""
    return pre_final_objective(player)


def campaign_objective(player) -> str:
    """Report the current mandatory objective, including the endgame after the threshold."""
    story = getattr(player, "main_story", {}) or {}
    if story.get("main_story_complete"):
        return "The campaign is complete. Silvana remembers your choice."
    if story.get("vesperion_false_final_triggered"):
        if not story.get("liminal_gap_entered"):
            return "Follow the opened passage beyond the fallen threshold."
        if not story.get("liminal_gap_guide_revealed"):
            return "Speak to the Hooded Figure in the sanctuary."
        if not main_story.all_guardian_trials_completed(story):
            completed = story.get("guardian_trials_completed", {})
            remaining = sum(not completed.get(guardian) for guardian in main_story.GUARDIAN_TRIALS)
            return f"Complete the remaining Guardian trials ({remaining} left)."
        if not story.get("voluntas_revealed"):
            return "Examine the Seventh Seat."
        if not story.get("acolyte_liminal_seen"):
            return "Speak with the Acolyte."
        if not story.get("reflection_defeated"):
            return "Face the Reflection at the mirror-dark threshold."
        if not story.get("returned_from_liminal_gap"):
            return "Return to the living world through the opened threshold."
        return "Return to the final chamber and confront Vesperion."
    return pre_final_objective(player) or "Descend to the final chamber on the sixth floor."
