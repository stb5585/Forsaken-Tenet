"""Measure authored campaign rewards and class readiness without tuning the game.

This is an assumed-success reward projection, not a navigation replay. Optional
combat probes use the real engine but never feed their outcomes into the projection.
"""

from __future__ import annotations

import argparse
import copy
import json
import random
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from src.core import companions, enemies, items, main_story, quest_progress
from src.core.classes import classes_dict, mage_mechanics, transformation, wizard
from src.core.combat.battle_engine import BattleEngine
from src.core.combat.encounter import CombatEncounter
from src.core.constants import INSTANCE_NAMES, WATCHPOST_LEVEL
from src.core.data.data_loader import load_json_data
from src.core.events import event_bus
from src.core.map_tiles.bosses import BossRoom, GolemBossRoom
from src.core.map_tiles.paths import CavePath0, CavePath1, CavePath2
from src.core.progression import (
    ABILITY_TREES,
    CLASS_CHILDREN,
    TREE_NODES,
    NodeKind,
    award_experience,
    cumulative_experience_for_level,
    effective_node_level_requirement,
    increase_attribute,
    prerequisite_groups,
    purchase_node,
)
from src.core.races import races_dict
from src.core.randomness import using_random_source
from src.ui_pygame.game import PygameGame
from src.ui_pygame.gui.shop_screen import ShopScreen
from src.ui_pygame.gui.shops import ShopManager
from tools.analytics.combat_simulator import CombatSimulator
from tools.analytics.simulation_policy import select_default_action
from tools.analytics.simulation_runner import run_battle
from tools.analytics.simulation_scenario import SimulationScenario
from tools.development_pool import json_array
from tools.development_process import interrupt_on_term
from tools.development_resources import suite_cli

PROFILES = ("named", "exploration", "watchpost", "spring", "grotto", "spring-grotto")
WATCHPOST_PROFILES = {"watchpost", "spring", "grotto", "spring-grotto"}
GROTTO_QUEST = "Water Finds a Way"
CONSERVATORY_QUEST = "A Place for the Small"
FOUNDRY_QUEST = "The Right to Rest"
SPRING_QUESTS = ("The Spring's Reflection", "Naivete", "A Breath Between Stones")
WATCHPOST_QUEST = "The Watch That Would Not End"
PATROL_REPORTS = (
    "A Lantern Kept Lit",
    "The Broken Patrol Line",
    "A Place to Rest",
    "The Scorched Survey",
)


# This authored sequence models a conventional route with named contracts
# settled immediately after their objectives. It is not a minimum path solver.
# Optional bosses and related quests are included only in exploration.
@dataclass(frozen=True)
class Milestone:
    enemy: str
    quests: tuple[str, ...] = ()
    optional: bool = False
    label: str | None = None
    collects_relic: bool = False


FLOORS = {
    1: (
        Milestone("Minotaur", ("The Butcher",)),
        Milestone("Barghest", ("Cry Havoc!", "Uncertain Reports"), collects_relic=True),
    ),
    2: (
        Milestone("Pseudodragon", ("Payback",), True),
        Milestone("Nightmare", ("Ignis Equus",), collects_relic=True),
    ),
    3: (
        Milestone("Cockatrice", ("Lapidation",), True),
        Milestone("Wendigo", ("The Power of Elysia Compels You!",), collects_relic=True),
    ),
    4: (
        Milestone("Iron Golem", ("Immovable Object",)),
        Milestone("Mad Waitress", ("Something to Cry About",)),
        Milestone("Domingo", ("In the Day of Our Lord",), collects_relic=True),
    ),
    5: (
        Milestone("Golem", label="Golem 1"),
        Milestone("Golem", label="Golem 2"),
        Milestone("Golem", label="Golem 3"),
        Milestone("Golem", label="Golem 4", collects_relic=True),
        Milestone("Red Dragon", ("Dracarys",)),
    ),
    6: (Milestone("Cerberus", ("Hotter Than Hades",), collects_relic=True),),
}


def new_player(base: str, race: str = "Human"):
    """Use the exact character-creation builder with a legal race/base pair."""
    if race not in races_dict or base not in races_dict[race]().cls_res["Base"]:
        raise ValueError(f"Illegal character creation: {race}/{base}")
    context = SimpleNamespace(races_dict=races_dict, classes_dict=classes_dict)
    return PygameGame._build_player_character(context, race, base, name="Progression")


def class_routes() -> tuple[tuple[str, str, str], ...]:
    """Enumerate the promotion graph; fail if the graph stops being three tiers."""
    children = {child for values in CLASS_CHILDREN.values() for child in values}
    routes = []
    for base in CLASS_CHILDREN.keys() - children:
        for first in CLASS_CHILDREN[base]:
            for second in CLASS_CHILDREN[first]:
                if CLASS_CHILDREN[second]:
                    raise ValueError(f"Unexpected continuation after {second}")
                routes.append((base, first, second))
    return tuple(sorted(routes))


def quest_catalog() -> dict:
    result = {}
    for categories in load_json_data("quests.json").values():
        for levels in categories.values():
            for quests in levels.values():
                for name, quest in quests.items():
                    if name in result:
                        raise ValueError(f"Duplicate quest: {name}")
                    result[name] = quest
    return result


def enemy_factories(world: dict) -> dict[tuple[int, str], object]:
    """Resolve actual authored boss tiles, plus Liora's special event combat."""
    guardians = sum(
        isinstance(tile, GolemBossRoom) and position[2] == 5 for position, tile in world.items()
    )
    if guardians != sum(milestone.enemy == "Golem" for milestone in FLOORS[5]):
        raise ValueError("The modeled Polaris guardians no longer match the authored map")
    result = {(4, "Mad Waitress"): enemies.MadWaitress}
    for (_, _, floor), tile in world.items():
        if isinstance(tile, BossRoom) and floor not in INSTANCE_NAMES:
            factory = tile.enemy
            enemy = factory()
            result[floor, enemy.name] = factory
    return result


def watchpost_checkpoints(player, route, quests, seed, *, combat=False) -> list[dict]:
    """Model actual fixed rooms and one settlement before the floor-two bosses."""
    rooms = [
        tile
        for position, tile in sorted(player.world_dict.items())
        if position[2] == WATCHPOST_LEVEL and isinstance(tile, BossRoom)
    ]
    if len(rooms) != 2:
        raise ValueError("Watchpost projection requires its two fixed rooms")
    checkpoints = []
    for index, room in enumerate(rooms):
        # Reading the name should not consume draws from the modeled reward stream.
        with using_random_source(random.Random(seed + index)):
            name = room.enemy().name
        checkpoint = {
            "floor": 2,
            "location": "Abandoned Watchpost",
            "checkpoint": f"Watchpost: {name}",
            "enemy": name,
            "before": state(player, advance_build(player, route)),
            "random_encounters": 0,
            "preceding_income": [],
        }
        if combat:
            checkpoint["combat_probe"] = battle_probe(
                player, route, room.enemy, seed + index, room=room
            )
        rewards = [credit_enemy(player, room.enemy)]
        if index == len(rooms) - 1:
            rewards.append(credit_quest(player, WATCHPOST_QUEST, quests))
        checkpoint["assumed_victory_income"] = rewards
        checkpoint["after"] = state(player, advance_build(player, route))
        checkpoints.append(checkpoint)
    return checkpoints


def empowered_factory(factory):
    """Construct the same empowered local variant used by danger corridors."""
    enemy = factory()
    enemy.empower_danger()
    return enemy


def sweep_encounters(world: dict, floor: int, seed: int) -> list:
    """One neutral 1-in-5 roll per distinct ordinary encounter tile.

    This intentionally excludes revisits, traps, quest bias and class/level
    encounter modifiers. A single shared draw makes route comparisons paired.
    """
    source = random.Random(seed)
    candidates = []
    for position, tile in sorted(world.items()):
        if position[2] != floor:
            continue
        if isinstance(tile, CavePath0):
            band = "0"
        elif isinstance(tile, CavePath1):
            band = str(floor)
        elif isinstance(tile, CavePath2):
            band = tile.encounter_level()
        else:
            continue
        if source.randrange(5) == 0:
            factory = source.choice(enemies.random_enemy_candidates(band))[1]
            if isinstance(tile, CavePath2) and 1 <= floor <= 6:
                factory = partial(empowered_factory, factory)
            candidates.append(factory)
    source.shuffle(candidates)
    return candidates


def promotion_node(player, target):
    return next(
        node
        for node in ABILITY_TREES[transformation.permanent_class_name(player)].nodes
        if node.kind == NodeKind.PROMOTION and node.payload["target_class"] == target
    )


def prerequisite_order(player, node) -> list[str]:
    """Choose one deterministic prerequisite closure, preferring owned nodes."""
    ordered = []
    visited = set()
    owned = player.progression.purchased_node_ids

    def include(node_id):
        if node_id in visited:
            return
        visited.add(node_id)
        for group in prerequisite_groups(TREE_NODES[node_id]):
            include(next((option for option in group if option in owned), group[0]))
        if node_id not in owned:
            ordered.append(node_id)

    include(node.id)
    return ordered


def advance_build(player, route: tuple[str, str, str]) -> dict:
    """Spend earned points toward the chosen branch, never granting missing gates.

    An authored-order prerequisite choice is a reproducible build, not a proof
    that no other legal build would succeed. Leave excess points unspent.
    """
    attempts = {}
    while (current_class := transformation.permanent_class_name(player)) != route[-1]:
        target = route[route.index(current_class) + 1]
        node = promotion_node(player, target)
        level = effective_node_level_requirement(node, current_class)
        if transformation.is_transformed(player):
            # The production promotion gate requires normal form. Do not
            # force a dismissal, nor evaluate requirements using overlay stats.
            if player.progression.level >= level:
                transformation.dismiss_form(player)
            if transformation.is_transformed(player):
                return {
                    "next_promotion": target,
                    "level_requirement": level,
                    "xp_gap": max(
                        0, cumulative_experience_for_level(level) - player.progression.total_xp
                    ),
                    "promotion_blocker": "Return to your permanent form before promotion.",
                    "prerequisite_blockers": attempts,
                }
        for stat, minimum in node.payload["requirements"].items():
            while (
                getattr(player.stats, stat) < minimum
                and player.progression.unspent_attribute_points
            ):
                result = increase_attribute(player, stat)
                if not result.success:
                    raise RuntimeError(result.message)
        for node_id in prerequisite_order(player, node):
            if node_id == node.id:
                continue
            result = purchase_node(player, node_id)
            if not result.success:
                attempts[node_id] = result.message
        choices = {}
        if target == "Warlock":
            choices["familiar"] = companions.Homunculus()
        if target == "Paladin":
            choices["vow"] = "Protection"
        result = purchase_node(player, node.id, confirm_promotion=True, promotion_choices=choices)
        if not result.success:
            return {
                "next_promotion": target,
                "level_requirement": level,
                "xp_gap": max(
                    0, cumulative_experience_for_level(level) - player.progression.total_xp
                ),
                "promotion_blocker": result.message,
                "prerequisite_blockers": attempts,
            }
    return {
        "next_promotion": None,
        "level_requirement": None,
        "xp_gap": 0,
        "promotion_blocker": None,
        "prerequisite_blockers": {},
    }


def public_shop_rows(player) -> list[tuple]:
    """Read the real public shop buy rows, at a hypothetical return to town."""
    position = (player.location_x, player.location_y, player.location_z)
    player.to_town()
    try:
        manager = SimpleNamespace(player_char=player)
        screen = SimpleNamespace(
            player_char=player,
            price_multiplier=1.0,
            ignore_rarity_filter=False,
            background_image="town.png",
        )
        catalog = items.items_dict
        groups = [
            ShopManager._health_potion_item_classes(manager),
            ShopManager._mana_potion_item_classes(manager),
        ]
        groups.extend(catalog["Weapon"]["1-Handed"].values())
        groups.extend(
            group for name, group in catalog["Weapon"]["2-Handed"].items() if name != "Staff"
        )
        groups.extend(catalog["Armor"].values())
        groups.extend(catalog["Helmet"].values())
        groups.append(catalog["OffHand"]["Shield"])
        groups.append(catalog["Weapon"]["2-Handed"].get("Staff", []))
        groups.append(catalog["OffHand"].get("Tome", []))
        groups.append(catalog["OffHand"].get("Rod", []))
        groups.append(ShopManager._musical_instrument_item_classes(manager))
        groups.extend(catalog["Accessory"].values())
        return [row for group in groups for row in ShopScreen._build_buy_rows(screen, group)]
    finally:
        player.location_x, player.location_y, player.location_z = position


def counterplay_shop_rows(player) -> list[tuple]:
    """Visible alchemist status items and magic-shop scrolls at an actual town visit."""
    if not player.in_town():
        raise ValueError("Counterplay supplies require a town visit")
    screen = SimpleNamespace(
        player_char=player,
        price_multiplier=1.0,
        ignore_rarity_filter=False,
        background_image="town.png",
    )
    manager = SimpleNamespace(player_char=player)
    groups = [ShopManager._status_item_classes(manager)]
    groups.append(
        [cls for cls in items.items_dict["Misc"]["Scroll"] if cls is not items.BlankScroll]
    )
    return [row for group in groups for row in ShopScreen._build_buy_rows(screen, group)]


def state(player, build: dict) -> dict:
    with using_random_source(random.Random(0)):
        rows = public_shop_rows(player)
    affordable = {}
    for name, item, cost, _ in rows:
        if cost > player.gold:
            continue
        for slot in items.equipment_slots_for_item(item, player):
            if player.can_equip_item(item, slot):
                affordable.setdefault(slot, []).append({"name": name, "price": cost})
    return {
        "class": player.cls.name,
        "level": player.progression.level,
        "xp": player.progression.total_xp,
        "points": player.progression.unspent_points,
        "attribute_points": player.progression.unspent_attribute_points,
        "nodes": sorted(player.progression.purchased_node_ids),
        "abilities": {book: sorted(entries) for book, entries in player.spellbook.items()},
        "hp": player.health.max,
        "mp": player.mana.max,
        "gold_before_spending": player.gold,
        "equipment": {
            slot: getattr(item, "name", str(item)) for slot, item in player.equipment.items()
        },
        "storage": {name: len(stack) for name, stack in player.storage.items()},
        "inventory": {name: len(stack) for name, stack in player.inventory.items()},
        "relics": [name for name in quest_progress.RELIC_NAMES if name in player.special_inventory],
        "potion_shop_prices": {
            name: cost
            for name, item, cost, _ in rows
            if isinstance(item, (items.HealthPotion, items.ManaPotion))
        },
        "affordable_equipment_count": {slot: len(values) for slot, values in affordable.items()},
        "least_expensive_equipment": {
            slot: min(values, key=lambda value: (value["price"], value["name"]))
            for slot, values in affordable.items()
        },
        **build,
    }


def credit_enemy(player, factory) -> dict:
    enemy = factory()
    xp = int(enemy.experience * player.exp_gain_multiplier())
    # Authored base gold only, no random drops or conditional class modifiers.
    player.gold += int(enemy.gold)
    award_experience(player, xp)
    return {"source": enemy.name, "xp": xp, "base_gold": int(enemy.gold)}


def credit_quest(player, name: str, quests: dict) -> dict:
    quest = quests[name]
    xp = quest["Experience"]
    rewards = quest["Reward"]
    gold = quest["Reward Number"] if rewards == ["Gold"] else 0
    player.gold += gold
    award_experience(player, xp)
    # Equipment/reward items are reported as options, not granted/equipped.
    return {"source": name, "xp": xp, "base_gold": gold, "reward_options": rewards}


def spend_spare_combat_points(player, route, preferred=()):
    """Spend non-reserved combat points without changing the promotion plan."""
    # Spend spare points on non-exclusive combat nodes, protecting the next
    # promotion's entire outstanding point cost. No affinity or quest fixtures.
    current_class = transformation.permanent_class_name(player)
    if current_class != route[-1]:
        node = promotion_node(player, route[route.index(current_class) + 1])
        reserve_ids = prerequisite_order(player, node)
        reserve = sum(TREE_NODES[node_id].cost for node_id in reserve_ids)
    else:
        reserve_ids = []
        reserve = 0
    nodes = ABILITY_TREES[current_class].nodes
    if preferred:
        nodes = sorted(
            nodes,
            key=lambda node: (
                preferred.index(node.name) if node.name in preferred else len(preferred)
            ),
        )
    for node in nodes:
        if (
            node.id not in player.progression.purchased_node_ids
            and node.id not in reserve_ids
            and node.kind in (NodeKind.ABILITY, NodeKind.HEALTH, NodeKind.MANA, NodeKind.RATING)
            and not node.payload.get("exclusive_group")
            and node.cost <= player.progression.unspent_points - reserve
        ):
            purchase_node(player, node.id)


def prepare_probe(player, route) -> list[dict]:
    """Model one independent town resupply, spending only this snapshot's gold."""
    spend_spare_combat_points(player, route)
    purchases = []
    # Retrieve starting supplies; no items or gold are created by the probe.
    for stack in player.storage.values():
        for item in stack:
            player.modify_inventory(item)
    player.storage.clear()
    rows = public_shop_rows(player)
    for potion in (items.HealthPotion, items.ManaPotion):
        options = [row for row in rows if isinstance(row[1], potion) and row[2] <= player.gold]
        if options:
            name, item, cost, _ = max(options, key=lambda row: (row[1].value, row[0]))
            for _ in range(min(2, player.gold // cost)):
                player.gold -= cost
                player.modify_inventory(type(item)())
                purchases.append({"item": name, "price": cost})

    # Fixed, deliberately simple purchasing policy, not an optimized build.
    # Higher listed value is only a heuristic for a gear upgrade.
    for slot in ("Weapon", "Armor", "Helmet", "OffHand", "Ring", "Pendant"):
        if slot == "OffHand" and player.equipment["Weapon"].handed == 2:
            continue
        options = [
            row
            for row in rows
            if row[2] <= player.gold
            and row[1].value > player.equipment[slot].value
            and player.can_equip_item(row[1], slot)
            and slot in items.equipment_slots_for_item(row[1], player)
        ]
        if not options:
            continue
        name, item, cost, _ = max(options, key=lambda row: (row[1].value, row[0]))
        player.modify_inventory(item)
        if not player.equip(slot, item):
            raise RuntimeError(f"Shop probe could not equip {name} in {slot}")
        player.gold -= cost
        purchases.append({"item": name, "price": cost, "slot": slot})
    return purchases


def probe_intent(engine, player):
    """Use the existing policy, excluding a helper already rejected by the cast gate."""
    turns = int(getattr(engine, "total_started_actor_turns", 0))
    arguments = {
        "char1": player,
        "paired_policy": False,
        "turns": turns,
        "max_turns": 200,
    }
    action, choice = select_default_action(engine, **arguments)
    if action == "Cast Spell":
        book = engine.attacker.spellbook
        spells = book["Spells"]
        if choice in spells and mage_mechanics.conjuration_unavailable_reason(
            engine.attacker, spells[choice], engine=engine
        ):
            # The gameplay gate correctly refuses repeated active helpers.
            # Filter only for the policy's read, restoring before intent resolution.
            book["Spells"] = {
                name: spell
                for name, spell in spells.items()
                if not mage_mechanics.conjuration_unavailable_reason(
                    engine.attacker, spell, engine=engine
                )
            }
            try:
                action, choice = select_default_action(engine, **arguments)
            finally:
                book["Spells"] = spells
    return engine.prepare_intent(action, choice)


@dataclass(frozen=True)
class AuthoredRoomScenario(SimulationScenario):
    """Use the actual fixed room and boss rules in the shared analytics runner."""

    room: BossRoom

    def create_engine(self, rng):
        return BattleEngine(self.player, encounter=self.encounter, tile=self.room, rng=rng)


def battle_probe(player, route, factory, seed: int, *, final: bool = False, room=None) -> dict:
    """Run an independent rested, budget-constrained combat probe."""
    with using_random_source(random.Random(seed)):
        candidate = copy.deepcopy(player)
        purchases = prepare_probe(candidate, route)
        candidate.health.current = candidate.health.max
        candidate.mana.current = candidate.mana.max
        equipment = {slot: item.name for slot, item in candidate.equipment.items()}
        remaining_gold = candidate.gold
        abilities = {book: sorted(entries) for book, entries in candidate.spellbook.items()}
        enemy = factory()
        if isinstance(enemy, enemies.ReflectionPsychopomp):
            enemy.mirror_player(candidate)
        if final:
            # Independent true-final encounter fixture: the real narrative
            # verifies these flags in its own runtime/checkpoint suites.
            story = candidate.ensure_main_story_state()
            for guardian in main_story.GUARDIAN_TRIALS:
                main_story.record_guardian_trial_completion(
                    story, guardian, main_story.guardian_trial_choices(guardian)[0]
                )
            story["true_final_unlocked"] = True
        previous_bus = event_bus._global_event_bus
        try:
            if room is None:
                result = CombatSimulator().simulate_battle(
                    candidate,
                    enemy,
                    seed=seed,
                    char1_policy=lambda engine: probe_intent(engine, candidate),
                )
            else:
                # Leave the projected player and their authored world untouched.
                tile = candidate.world_dict[(room.x, room.y, room.z)]
                tile.enemy = enemy
                candidate.location_x, candidate.location_y, candidate.location_z = (
                    room.x,
                    room.y,
                    room.z,
                )
                candidate.state = "fight"
                scenario = AuthoredRoomScenario(
                    player=candidate,
                    encounter=CombatEncounter.singleton(enemy),
                    using_legacy_enemy=False,
                    include_flee=False,
                    primary_enemy=enemy,
                    paired_policy=False,
                    room=tile,
                )
                source = random.Random(seed)
                with using_random_source(source):
                    result = run_battle(
                        scenario,
                        200,
                        rng=source,
                        char1_policy=lambda engine: probe_intent(engine, candidate),
                        char2_policy=None,
                    )
        finally:
            event_bus._global_event_bus = previous_bus
    return {
        "winner": result.winner,
        "won": result.winner == candidate.name,
        "turns": result.turns,
        "timeout": result.max_turns_reached,
        "player_hp": result.player_hp_remaining,
        "player_mana": result.player_mana_remaining,
        "invalid_intents": result.invalid_intents,
        "repeated_non_progress_actions": result.repeated_non_progress_actions,
        "last_actions": list(result.action_sequence),
        "abilities_used": result.abilities_used,
        "abilities": abilities,
        "equipment": equipment,
        "purchases": purchases,
        "gold_after_purchases": remaining_gold,
        "consumables_used": result.consumables_used,
    }


def project(
    route,
    profile: str,
    seed: int,
    *,
    combat: bool = False,
    watchpost_combat: bool = False,
    floor_three_combat: bool = False,
    transition_combat: bool = False,
    checkpoint_observer=None,
) -> dict:
    if profile not in PROFILES:
        raise ValueError(f"Unknown progression profile: {profile}")
    if route not in class_routes():
        raise ValueError(f"Unknown class route: {route}")
    with using_random_source(random.Random(seed)):
        player = new_player(route[0])
        player.dungeon_trap_seed = seed
        with using_random_source(random.Random(seed)):
            player.load_tiles()
        factories = enemy_factories(player.world_dict)
        quests = quest_catalog()
        checkpoints = []
        for floor, milestones in FLOORS.items():
            player.location_z = floor
            build = advance_build(player, route)
            checkpoints.append({"floor": floor, "checkpoint": "arrival", **state(player, build)})
            if floor == 3 and floor_three_combat:
                checkpoints[-1]["arrival_combat_probe"] = {
                    "enemy": "Invisible Stalker",
                    **battle_probe(player, route, enemies.InvisibleStalker, seed + 3000),
                }
            if floor == 2 and profile in WATCHPOST_PROFILES:
                checkpoints.extend(
                    watchpost_checkpoints(
                        player, route, quests, seed + 1000, combat=combat or watchpost_combat
                    )
                )
            selected = [m for m in milestones if profile != "named" or not m.optional]
            sweep = (
                sweep_encounters(player.world_dict, floor, seed + floor)
                if profile != "named"
                else []
            )
            for index, milestone in enumerate(selected):
                # Distribute a modeled one-sweep encounter budget between bosses
                # rather than giving the full floor's rewards before the first.
                left = len(sweep) * index // len(selected)
                right = len(sweep) * (index + 1) // len(selected)
                income = []
                # These ordinary authored reports precede the readiness fight;
                # named routes skip optional bosses but not their preparation.
                if floor == 1:
                    income.append(credit_quest(player, PATROL_REPORTS[index], quests))
                    advance_build(player, route)
                if floor == 2:
                    if index == 0:
                        income.append(credit_quest(player, PATROL_REPORTS[2], quests))
                        advance_build(player, route)
                    if milestone.enemy == "Nightmare":
                        income.append(credit_quest(player, PATROL_REPORTS[3], quests))
                        advance_build(player, route)
                if floor == 4 and milestone.enemy == "Mad Waitress":
                    income.append(credit_quest(player, "A Bad Dream", quests))
                for factory in sweep[left:right]:
                    income.append(credit_enemy(player, factory))
                    advance_build(player, route)
                if floor == 3 and index == 0 and profile in ("spring", "spring-grotto"):
                    # The existing Spring and draft objectives can be reached before either
                    # boss (the Spring requires a key). Model a successful return to town
                    # after the first portion of the normal exploration sweep.
                    for name in SPRING_QUESTS:
                        income.append(credit_quest(player, name, quests))
                        advance_build(player, route)
                if floor == 3 and index == 0 and profile in ("grotto", "spring-grotto"):
                    # Optional no-combat restoration independently accessible beside
                    # the locked Spring passage. The one-time settlement is modeled.
                    income.append(credit_quest(player, GROTTO_QUEST, quests))
                    advance_build(player, route)
                build = advance_build(player, route)
                factory = factories[floor, milestone.enemy]
                checkpoint = {
                    "floor": floor,
                    "checkpoint": milestone.label or milestone.enemy,
                    "enemy": milestone.enemy,
                    "before": state(player, build),
                    "random_encounters": right - left,
                    "preceding_income": income,
                }
                if checkpoint_observer is not None:
                    checkpoint_observer(
                        player, checkpoint, checkpoints, factory, seed + floor * 100 + index
                    )
                if combat or (
                    transition_combat
                    and milestone.enemy in ("Cockatrice", "Wendigo", "Mad Waitress", "Domingo")
                ):
                    checkpoint["combat_probe"] = battle_probe(
                        player, route, factory, seed + floor * 100 + index
                    )
                rewards = [credit_enemy(player, factory)]
                advance_build(player, route)
                if milestone.collects_relic:
                    collected = quest_progress.collect_relic(
                        player, floor, triangulus_answer="Deeds" if floor == 1 else None
                    )
                    if not collected.collected:
                        raise RuntimeError(f"Relic {floor} could not be collected")
                    checkpoint["collected_relic"] = collected.relic.name
                for name in milestone.quests:
                    rewards.append(credit_quest(player, name, quests))
                    if name == "The Butcher":
                        player.quest_dict["Progression"][name] = dict(
                            quests[name], Completed=True, **{"Turned In": True}
                        )
                    advance_build(player, route)
                if milestone.enemy == "Mad Waitress":
                    # Explicit assumed-success fixture for a guaranteed, non-XP
                    # narrative reward. The continuity harness tests eligibility.
                    qa = copy.deepcopy(quests[quest_progress.LIORA_QUEST])
                    qa.update({"Completed": True, "Turned In": True})
                    player.quest_dict["Main"][quest_progress.LIORA_QUEST] = qa
                    player.modify_inventory(items.BrassKey(), rare=True)
                    if not quest_progress.open_joffrey_locker(player):
                        raise RuntimeError("Projected locker reward could not be collected")
                    checkpoint["locker_reward"] = {"Great Health Potion": 5}
                checkpoint["assumed_victory_income"] = rewards
                checkpoint["after"] = state(player, advance_build(player, route))
                checkpoints.append(checkpoint)
        checkpoints.append(
            {
                "floor": 6,
                "checkpoint": "six-relics-before-turn-in",
                **state(player, advance_build(player, route)),
            }
        )
        if not quest_progress.has_all_relics(player):
            raise RuntimeError("The modeled campaign has not collected all six relics")
        settlement = credit_quest(player, quest_progress.HOLY_RELICS, quests)
        # The modeled report unlocks the same town stock as a real turn-in.
        quest_progress.ensure_holy_relics_quest(player, completed=True, turned_in=True)
        checkpoints.append(
            {
                "floor": 6,
                "checkpoint": "final-threshold",
                "preceding_income": [settlement],
                **state(player, advance_build(player, route)),
            }
        )
        if combat:
            checkpoints[-1]["endgame_probes"] = {
                guardian: battle_probe(
                    player,
                    route,
                    lambda guardian=guardian: enemies.GuardianTrialEcho(
                        guardian, profile=main_story.guardian_trial_choices(guardian)[0]
                    ),
                    seed + 700 + index,
                )
                for index, guardian in enumerate(main_story.GUARDIAN_TRIALS)
                if main_story.guardian_trial_definition(guardian).get("kind") == "combat"
            }
            checkpoints[-1]["endgame_probes"]["Reflection"] = battle_probe(
                player, route, enemies.ReflectionPsychopomp, seed + 710
            )
            checkpoints[-1]["endgame_probes"]["Vesperion"] = battle_probe(
                player, route, factories[6, "Vesperion"], seed + 711, final=True
            )
        return {"route": route, "profile": profile, "seed": seed, "checkpoints": checkpoints}


def threshold_probe(route, seed: int) -> dict:
    """Isolate tree reachability at exactly the two XP unlock thresholds."""
    with using_random_source(random.Random(seed)):
        player = new_player(route[0])
        stages = []
        for level in (30, 60):
            award_experience(
                player, cumulative_experience_for_level(level) - player.progression.total_xp
            )
            stages.append(state(player, advance_build(player, route)))
        report = {"route": route, "seed": seed, "stages": stages}
        if route[-1] == "Wizard" and player.cls.name == "Sorcerer":
            # This records focused successful-cast events, not turns or MP use.
            # Preserve the untrained threshold result; measure the gate separately.
            spell = player.spellbook["Spells"]["Firebolt"]
            school = wizard.school_from_ability(spell)
            casts = 0
            while wizard.ensure_affinity(player)[school] < wizard.SORCERER_UNLOCK_THRESHOLD:
                wizard.record_cast(player, school)
                casts += 1
                if casts > 100:
                    raise RuntimeError("Affinity did not reach the unlock threshold")
            report["focused_affinity_probe"] = {
                "school": school,
                "successful_cast_events": casts,
                "state": state(player, advance_build(player, route)),
            }
        return report


def append_projection(stream, section, row):
    """Append one completed probe or projection before starting the next."""
    stream.write(json.dumps({"section": section, "row": row}) + "\n")
    stream.flush()


def projection_rows(progress: Path, section: str):
    """Read complete records for one final-report section in journal order."""
    with progress.open(encoding="utf-8") as stream:
        for line in stream:
            if not line.endswith("\n"):
                break
            record = json.loads(line)
            if record["section"] == section:
                yield record["row"]


def publish_projection(output: Path, progress: Path, metadata: dict):
    """Assemble the existing schema atomically without keeping either array in memory."""
    with TemporaryDirectory(dir=output.parent) as temporary:
        path = Path(temporary) / "report.json"
        with path.open("w", encoding="utf-8") as stream:
            stream.write("{")
            for key, value in metadata.items():
                stream.write(f"\n  {json.dumps(key)}: ")
                json.dump(value, stream)
                stream.write(",")
            stream.write('\n  "routes": ')
            json_array(stream, projection_rows(progress, "routes"))
            stream.write(',\n  "threshold_probes": ')
            json_array(stream, projection_rows(progress, "threshold_probes"))
            stream.write("}\n")
        path.replace(output)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, action="append")
    parser.add_argument("--profile", choices=PROFILES, action="append")
    parser.add_argument("--route", choices=[route[-1] for route in class_routes()], action="append")
    combat_group = parser.add_mutually_exclusive_group()
    combat_group.add_argument("--combat", action="store_true")
    combat_group.add_argument("--watchpost-combat", action="store_true")
    combat_group.add_argument("--floor-three-combat", action="store_true")
    combat_group.add_argument("--transition-combat", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    routes = [route for route in class_routes() if not args.route or route[-1] in args.route]
    seeds = args.seed or [1337, 42]
    profiles = args.profile or list(PROFILES)
    if args.watchpost_combat and not WATCHPOST_PROFILES.intersection(profiles):
        parser.error("--watchpost-combat requires a profile that includes the watchpost")
    if args.output.exists():
        raise FileExistsError(args.output)
    progress = args.output.with_name(args.output.name + ".progress.jsonl")
    if progress.exists():
        raise FileExistsError(progress)
    report = {
        "schema": 1,
        "status": "running",
        "scope": "assumed-success reward projection; combat probes are independent",
        "profiles": profiles,
        "combat_scope": (
            "all"
            if args.combat
            else (
                "watchpost"
                if args.watchpost_combat
                else (
                    "floor-three"
                    if args.floor_three_combat
                    else ("transition" if args.transition_combat else "none")
                )
            )
        ),
        "seeds": seeds,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump({**report, "routes": [], "threshold_probes": []}, stream, indent=2)

    try:
        with interrupt_on_term(), progress.open("x", encoding="utf-8") as journal:
            for seed in seeds:
                for route in routes:
                    append_projection(journal, "threshold_probes", threshold_probe(route, seed))
                    for profile in profiles:
                        row = project(
                            route,
                            profile,
                            seed,
                            combat=args.combat,
                            watchpost_combat=args.watchpost_combat,
                            floor_three_combat=args.floor_three_combat,
                            transition_combat=args.transition_combat,
                        )
                        append_projection(journal, "routes", row)
                    print(f"Measured {seed}: {' -> '.join(route)}", flush=True)
    except KeyboardInterrupt:
        report["status"] = "cancelled"
        publish_projection(args.output, progress, report)
        return 130
    except Exception as error:
        report["status"] = "failed"
        report["error"] = f"{type(error).__name__}: {error}"
        if progress.is_file():
            publish_projection(args.output, progress, report)
        raise
    report["status"] = "completed"
    publish_projection(args.output, progress, report)
    print(f"Report: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(suite_cli(main))
