"""Linked campaign resource screen, using actual combat and authored map geometry.

The itinerary is a known-route benchmark, not a UI/navigation or quest-offer
replay. Known doors and adjacent chests use real keys/loot; puzzle and
other optional interactions remain out of scope. All battles and settlements
mutate the same player. A terminal failure stops the route.
"""

from __future__ import annotations

import argparse
import copy
import csv
import heapq
import json
import random
import tempfile
from collections import Counter
from contextlib import contextmanager
from functools import partial
from math import inf
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from src.core import enemies, items, map_tiles, opening_story, quest_progress, town
from src.core.classes import transformation
from src.core.combat.encounter import CombatEncounter
from src.core.constants import (
    CONSERVATORY_ENTRANCE,
    CONSERVATORY_GUARDS,
    CONSERVATORY_RECORDS,
    FOUNDRY_ENTRANCE,
    FOUNDRY_GUARDS,
    FOUNDRY_RECORDS,
    FOUNDRY_RELEASE,
    GROTTO_CHANNEL,
    GROTTO_ENTRANCE,
    INSTANCE_NAMES,
    WATCHPOST_ENTRANCE,
    WATCHPOST_LEVEL,
    dungeon_depth,
    weapon_resistance_factor,
)
from src.core.enemies.identity import defeat_credit_name
from src.core.events import event_bus
from src.core.map_tiles.rules import active_random_encounter_quest_targets
from src.ui_pygame.gui import barracks, quest_manager
from src.ui_pygame.gui.shop_screen import ShopScreen
from tools import campaign_progression as campaign
from tools import combat_readiness as readiness
from tools.analytics.readiness_policy import (
    ActionEconomyReviewPolicy,
    EncounterReviewPolicy,
    ExpeditionPolicy,
    PreparedReviewPolicy,
    ReadinessPolicy,
    StatusReviewPolicy,
    benefits_from_mana,
)
from tools.analytics.simulation_runner import run_battle
from tools.campaign_checkpoints import Presentation
from tools.development_pool import json_array
from tools.development_resources import suite_cli

PROFILES = ("ordinary", "instances", "expanded", "expanded-instances")
EARLY_INSTANCES = ("instances", "expanded-instances")
LATE_INSTANCES = ("expanded", "expanded-instances")
EXPLORATION = ("weak-first", "broad", "contracts")
PREPARATION = ("baseline", "expedition", "review", "tactical", "equipment", "prepared")
PACING = (
    "historical",
    "patrols",
    "patrols-pseudodragon",
    "patrols-cockatrice",
    "patrols-cockatrice-jester",
)
EARLY_CONTRACTS = (
    "Rat Trap",
    "Where's the Beef?",
    "Spores in the Dark",
    "Ticket to Ride",
    "A Candle for the Descent",
)
ENTRANCE = (5, 10, 1)
ORDINARY_TILES = (map_tiles.CavePath0, map_tiles.CavePath1, map_tiles.CavePath2)
MAX_TURNS = 200
MAX_TRAVEL = 2500
MAX_RETREATS = 12
MID_CAMPAIGN_BLOCKERS = frozenset(
    {
        "War Turtle",
        "Antlion",
        "Brain Gorger",
        "Warforged",
        "Xorn",
        "Unicorn",
        "Giant",
        "Behemoth",
        "Beholder",
        "Lich",
        "Earth Myrmidon",
    }
)


class RouteStopped(Exception):
    """Expected route termination, not a swallowed engine exception."""


def normalize_action_trace(action):
    """Remove per-encounter UUID while retaining actor slot and action identity."""
    actor, intent = action.split("=", 1)
    if actor.startswith("enc-") and ":" in actor:
        actor = actor.split(":", 1)[1]
    return f"{actor}={intent}"


def combat_telemetry(result):
    """Summarize measured combat events, with stable action labels."""
    return {
        "damage_to_enemies": sum(result.damage_by_combatant.values()),
        "damage_to_player": result.total_damage_taken,
        "damage_by_source": result.damage_by_source,
        "action_counts": {
            normalize_action_trace(action): count for action, count in result.action_counts.items()
        },
        "healing_events_hp": result.healing_by_side,
        "blocked_damage": result.blocked_damage_by_side,
        "status_events": result.status_events,
        "misses": result.misses,
        "max_non_progress_streak": result.max_non_progress_streak,
    }


def combat_outcome(result, player_name):
    """Classify the simulator's terminal result without treating draws as defeats."""
    if result.winner == "transition":
        return "transition"
    if result.max_turns_reached:
        return "timeout"
    if result.winner == "draw":
        return "draw"
    return "victory" if result.winner == player_name else "defeat"


def snapshot(player):
    return {
        "position": [player.location_x, player.location_y, player.location_z],
        "level": player.progression.level,
        "class": transformation.permanent_class_name(player),
        **({"active_form": player.cls.name} if transformation.is_transformed(player) else {}),
        "xp": player.progression.total_xp,
        "gold": player.gold,
        "hp": player.health.current,
        "hp_max": player.health.max,
        "mp": player.mana.current,
        "mp_max": player.mana.max,
        "inventory": {key: len(value) for key, value in sorted(player.inventory.items())},
        "special": {key: len(value) for key, value in sorted(player.special_inventory.items())},
        "storage": {key: len(value) for key, value in sorted(player.storage.items())},
        "equipment": {key: value.name for key, value in player.equipment.items()},
        "nodes": sorted(player.progression.purchased_node_ids),
        "steps": player.gameplay_stats.get("steps_taken", 0),
        "curses": {
            name: dict(entry)
            for name, entry in getattr(player, "persistent_curses", {}).items()
            if isinstance(entry, dict) and entry.get("active")
        },
    }


def position(player):
    return player.location_x, player.location_y, player.location_z


def unlock_method(player, tile, *, chest=False):
    if not tile.locked:
        return "unlocked"
    if "Master Key" in player.special_inventory:
        return "master key"
    ability = "Lockpick" if chest else "Master Lockpick"
    if ability in player.spellbook["Skills"] and items.has_lockpick_kit(player):
        return "lockpick"
    key = "Key" if chest else "Old Key"
    return key if key in player.inventory else None


def route_path(world, start, target, max_floor, player=None, *, risk_aware=False, key_budget=None):
    """Shortest weighted map path, not a proof of puzzle or door eligibility.

    Prefer ordinary corridors to locked doors; skip impassable walls and unneeded
    undefeated fixed rooms. Only connect matching stairs/ladders and authored
    instance endpoints. Never enter deeper floors before their milestone.
    A supplied key budget bounds unopened ordinary doors, rather than assuming
    that the same consumable key can open every door in the planned route.
    """
    for _, path in _route_paths(
        world, start, {target}, target[2], max_floor, player, risk_aware, key_budget
    ):
        return path
    raise RouteStopped(f"no modeled path from {start} to {target}")


def route_path_lengths(world, start, targets, target_floor, max_floor, player, *, key_budget=None):
    """Find weighted path lengths to reachable exploration targets on one floor."""
    return {
        target: len(path)
        for target, path in _route_paths(
            world, start, targets, target_floor, max_floor, player, False, key_budget
        )
    }


def _route_paths(world, start, targets, target_floor, max_floor, player, risk_aware, key_budget):
    """Search once for destinations with the same floor-specific access rules."""

    def entry_cost(neighbor):
        tile = world.get(neighbor)
        if tile is None or not tile.enter:
            return None
        floor = neighbor[2]
        if dungeon_depth(floor) > max_floor and not (
            start[2] == target_floor == floor == 7 and max_floor >= 4
        ):
            return None
        if floor in INSTANCE_NAMES and floor not in (start[2], target_floor):
            return None
        if isinstance(tile, map_tiles.BossRoom) and not tile.defeated and neighbor not in targets:
            return None
        if isinstance(tile, map_tiles.FirePath):
            return None
        if isinstance(tile, map_tiles.LockedDoor):
            needs_key = False
            if not tile.open:
                method = unlock_method(player, tile) if player is not None else None
                if player is not None and method is None:
                    return None
                needs_key = (
                    key_budget is not None
                    and tile.locked
                    and (player is None or method == "Old Key")
                )
            return 12, int(needs_key)
        # Use known terrain costs without consulting hidden traps or future rolls.
        if risk_aware and isinstance(tile, map_tiles.CavePath2):
            return 4, 0
        if risk_aware and isinstance(tile, map_tiles.CavePath1):
            return 2, 0
        return 1, 0

    # The map and inventory stay fixed during a search. Reuse the entry
    # rules for tiles reached from multiple directions or key counts.
    entries = {}
    initial = (start, 0)
    queue = [(0, initial)]
    costs = {initial: 0}
    previous = {}
    pending = targets.copy()
    while queue and pending:
        cost, state = heapq.heappop(queue)
        pos, keys_used = state
        if cost != costs[state]:
            continue
        if pos in pending:
            path = []
            cursor = state
            while cursor != initial:
                path.append(cursor[0])
                cursor = previous[cursor]
            pending.remove(pos)
            path.reverse()
            yield pos, path
            if not pending:
                return
        x, y, z = pos
        tile = world[pos]
        # An undefeated boss can be a destination or the starting room.
        # It cannot be used as a waypoint when searching for other targets.
        if pos != start and isinstance(tile, map_tiles.BossRoom) and not tile.defeated:
            continue
        neighbors = [(x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z)]
        if isinstance(tile, (map_tiles.StairsDown, map_tiles.LadderDown)):
            other = (x, y, z + 1)
            if isinstance(world.get(other), (map_tiles.StairsUp, map_tiles.LadderUp)):
                neighbors.append(other)
        if isinstance(tile, (map_tiles.StairsUp, map_tiles.LadderUp)):
            other = (x, y, z - 1)
            if isinstance(world.get(other), (map_tiles.StairsDown, map_tiles.LadderDown)):
                neighbors.append(other)
        if isinstance(tile, map_tiles.InstancePassage):
            neighbors.append(tile.endpoints[pos][0])
        for neighbor in neighbors:
            if neighbor not in entries:
                entries[neighbor] = entry_cost(neighbor)
            entry = entries[neighbor]
            if entry is None:
                continue
            weight, keys_needed = entry
            spent = keys_used + keys_needed
            if keys_needed and key_budget is not None and spent > key_budget:
                continue
            next_state = (neighbor, spent)
            candidate = cost + weight
            if candidate < costs.get(next_state, inf):
                costs[next_state] = candidate
                previous[next_state] = state
                heapq.heappush(queue, (candidate, next_state))


class CampaignRun:
    travel_limit = MAX_TRAVEL

    def town_story(self):
        """Optional authored story interactions during a real town visit."""

    collect_pacing = False

    def __init__(
        self,
        route,
        profile,
        seed,
        exploration="weak-first",
        preparation="baseline",
        pacing="historical",
        *,
        diagnose=False,
        race="Human",
    ):
        self.diagnose = diagnose
        self.route = route
        self.profile = profile
        self.seed = seed
        self.exploration = exploration
        if preparation not in PREPARATION:
            raise ValueError(f"Unknown preparation policy: {preparation}")
        self.preparation = preparation
        if pacing not in PACING:
            raise ValueError(f"Unknown pacing policy: {pacing}")
        self.pacing = pacing
        self.expedition = preparation != "baseline"
        # Building the lazy item rarity cache instantiates item classes and may
        # consume gameplay draws. Warm it outside the paired run's seed stream.
        with readiness.seeded(0):
            items.random_item(1, rng=random.Random(0))
            # Quest-biased random encounters lazily instantiate enemy catalogs
            # to discover collection drops. Warm those lookups as well.
            definitions = campaign.quest_catalog()
            collections = {
                name: quest
                for name, quest in definitions.items()
                if quest.get("Type") == "Collect" and isinstance(quest.get("What"), str)
            }
            active_random_encounter_quest_targets(SimpleNamespace(quest_dict={"Side": collections}))
        self.player = campaign.new_player(route[0], race)
        self.player.dungeon_trap_seed = seed
        self.player.load_tiles()
        self.game = SimpleNamespace(
            player_char=self.player,
            _random_combat=True,
            presenter=None,
            special_event=lambda name: None,
        )
        self.world = self.player.world_dict
        self.floor = 1
        self.events = []
        self.visits = Counter()
        self.unlocked_doors = Counter()
        self.transcript = []
        self.manager = quest_manager.QuestManager(
            SimpleNamespace(screen=None),
            self.player,
            quest_text_renderer=self.transcript.append,
            quest_choice_renderer=lambda prompt, options: 0,
        )
        self.quest_types = {
            name: (category, definition)
            for categories in town.quest_dict.values()
            for category, levels in categories.items()
            for quests in levels.values()
            for name, definition in quests.items()
        }
        self.rooms = {}
        for pos, tile in self.world.items():
            if (
                isinstance(tile, map_tiles.BossRoom)
                and callable(tile.enemy)
                and pos not in (*CONSERVATORY_GUARDS, *FOUNDRY_GUARDS)
            ):
                self.rooms.setdefault(tile.enemy().name, []).append(pos)
        self.completed = []
        self.preferred_gear = {}
        self.recoveries = 0
        self.travel_steps = 0

    def log(self, kind, label, before, **details):
        # Event snapshots are read-only evidence. Most events begin in the
        # preceding event's terminal state, so retain one copy of that state.
        if self.events and self.events[-1]["after"] == before:
            before = self.events[-1]["after"]
        self.events.append(
            {
                "kind": kind,
                "label": label,
                "before": before,
                "after": snapshot(self.player),
                **details,
            }
        )

    def accept(self, name):
        """Known itinerary establishes acceptance; no reward or completion fixture."""
        category, definition = self.quest_types[name]
        if name not in self.player.quest_dict[category]:
            self.player.quest_dict[category][name] = copy.deepcopy(definition)

    def settle(self, name):
        category, _ = self.quest_types[name]
        before = snapshot(self.player)
        if not self.manager.turn_in_completed_quest(name, category, show_end_text=False):
            raise RouteStopped(f"uncompleted quest: {name}")
        self.log("quest", name, before)

    def build(self):
        campaign.advance_build(self.player, self.route)
        self.spend_combat_points()
        priorities = (
            ("wisdom", "intel", "con")
            if readiness.is_caster(self.player)
            else ("con", "dex", "strength")
        )
        while self.player.progression.unspent_attribute_points:
            stat = priorities[self.player.progression.unspent_attribute_points % len(priorities)]
            if not readiness.increase_attribute(self.player, stat).success:
                raise ValueError(f"Cannot spend earned attribute on {stat}")

    def spend_combat_points(self):
        campaign.spend_spare_combat_points(self.player, self.route)

    def sell_supplies(self):
        """Sell spare non-quest ordinary loot with the public resale price."""
        p = self.player
        # Keep consumables, keys, tools, and equippable items for future builds.
        sellable = {
            name: stack
            for name, stack in p.inventory.items()
            if stack
            and not stack[0].ultimate
            and stack[0].subtyp in ("Material", "Junk", "Loot", "Reagent")
            and not any(
                quest.get("Type") == "Collect"
                and not quest.get("Turned In")
                and quest_progress._collection_target_matches(quest.get("What"), stack[0])
                for quest in p.quest_dict["Side"].values()
            )
        }
        screen = SimpleNamespace(player_char=p, item_list=[])
        ShopScreen._build_sell_list(screen, sellable)
        for name, item, price, quantity in screen.item_list:
            if price <= 0:
                continue
            before = snapshot(p)
            p.gold += price * quantity
            p.modify_inventory(item, num=quantity, subtract=True)
            self.log("sale", name, before, price=price, quantity=quantity)

    def early_contracts(self):
        """Use eligible ordinary town contracts, not arbitrary bonus XP."""
        p = self.player
        for name in EARLY_CONTRACTS:
            category, definition = self.quest_types[name]
            existing = p.quest_dict[category].get(name)
            if existing is None and quest_progress.can_offer_authored_quest(p, name, definition):
                self.accept(name)
                existing = p.quest_dict[category][name]
                if name == "A Candle for the Descent":
                    quest_progress.record_conversation(p, "Barkeep")
            if existing and existing.get("Completed") and not existing.get("Turned In"):
                self.settle(name)

    def claim_milestone_storage(self):
        """Visit the existing barracks locker and record only eligible supplies."""
        before = snapshot(self.player)
        manager = barracks.BarracksManager.__new__(barracks.BarracksManager)
        manager.player_char = self.player
        manager.presenter = self.game.presenter
        granted = manager._grant_milestone_storage_rewards()
        if granted:
            self.log("storage", "quartermaster milestone supplies", before, rewards=granted)

    def town_curse_recovery(self):
        """Optional explicit Church service, distinct from town healing."""

    def town(self, next_enemy, quests=(), *, discoveries=()):
        p = self.player
        if not p.in_town():
            self.walk(ENTRANCE, recovery=False)
        before = snapshot(p)
        p.to_town()
        p.town_heal()
        self.log("recovery", "town entry (free)", before)
        self.town_curse_recovery()
        for name in discoveries:
            category, definition = self.quest_types[name]
            if not quest_progress.can_offer_authored_quest(p, name, definition):
                raise RouteStopped(f"discovered quest unavailable: {name}")
            if not self.manager._offer(definition["Who"], name, definition, category):
                raise RouteStopped(f"discovered quest declined: {name}")
            self.settle(name)
        for name in quests:
            self.settle(name)
        self.town_story()
        if self.exploration == "contracts":
            self.early_contracts()
        self.claim_milestone_storage()
        self.sell_supplies()
        before = snapshot(p)
        self.build()
        # Starting locker supplies are retrieved only once, while in town.
        for stack in p.storage.values():
            for item in stack:
                p.modify_inventory(item)
        p.storage.clear()
        rows = campaign.public_shop_rows(p)
        purchases = self.priority_supplies(next_enemy, rows)
        # Cheap early supplies are legal even when they exceed 12% of starting gold.
        supply_targets = (
            ((items.HealthPotion, 6), (items.ManaPotion, 3))
            if self.expedition
            else ((items.HealthPotion, 5), (items.ManaPotion, 2))
        )
        for kind, desired in supply_targets:
            candidates = [row for row in rows if isinstance(row[1], kind)]
            if not candidates:
                continue
            name, item, price, _ = min(candidates, key=lambda row: (row[2], row[0]))
            count = sum(
                len(stack) for stack in p.inventory.values() if stack and isinstance(stack[0], kind)
            )
            for _ in range(min(max(0, desired - count), p.gold // price)):
                p.gold -= price
                p.modify_inventory(type(item)())
                purchases.append({"item": name, "price": price})
        preparing = self.preparation in ("equipment", "prepared") and self.mid_campaign()
        setup = readiness.prepare(
            p,
            self.route,
            [],
            {},
            next_enemy,
            mixed_region=preparing and next_enemy in ("ordinary exploration", "floor five"),
            prefer_shield=self.prefer_shield_loadout(),
        )
        if preparing:
            self.preferred_gear = {slot: p.equipment[slot].name for slot in ("Weapon", "OffHand")}
        if preparing and self.preparation == "prepared":
            # Build shop rows in an isolated deterministic stream: scroll
            # charges are real item rolls but must not perturb travel RNG.
            supply_seed = random.Random(f"{self.seed}:supplies:{len(self.events)}").randrange(2**32)
            with readiness.seeded(supply_seed):
                purchases_after_gear = stock_counterplay_supplies(p, next_enemy)
            setup["purchases"] += purchases_after_gear
        setup["purchases"] += self.additional_supplies()
        setup["purchases"] = purchases + setup["purchases"]
        if p.gold < 0 or before["gold"] - p.gold != sum(
            purchase["price"] for purchase in setup["purchases"]
        ):
            raise AssertionError("town purchase ledger does not balance")
        self.log("shop", next_enemy, before, purchases=setup["purchases"])
        before = snapshot(p)
        p.change_location(*ENTRANCE)
        p.facing = "east"
        self.log("departure", "dungeon entrance", before)

    def prefer_shield_loadout(self):
        """Opt-in class-specific town gear policy."""
        return False

    def additional_supplies(self):
        """Opt-in subclass hook after ordinary equipment and supply purchases."""
        return []

    def priority_supplies(self, next_enemy, rows):
        """Reserve an opt-in purchase before ordinary shopping spends the budget."""
        return []

    def mid_campaign(self):
        """Never alter the established opening and Nightmare readiness path."""
        return "Nightmare" in self.completed

    def battle_policy(self, kind="ordinary", *, enemy=None):
        """Keep named bosses, instances, chest encounters and the opening matched."""
        if self.preparation in ("tactical", "equipment", "prepared"):
            if self.preparation != "equipment" and self.mid_campaign() and kind == "ordinary":
                return PreparedReviewPolicy
            return EncounterReviewPolicy
        return {
            "review": EncounterReviewPolicy,
            "expedition": ExpeditionPolicy,
            "baseline": ReadinessPolicy,
        }[self.preparation]

    def prepare_travel(self, destination):
        """Adjust owned gear before movement, never after an encounter is rolled."""
        if self.preparation not in ("equipment", "prepared") or not self.mid_campaign():
            return
        before = snapshot(self.player)
        changes = regional_counterplay_gear(
            self.player, dungeon_depth(destination[2]), keep_shield=self.prefer_shield_loadout()
        )
        if changes:
            self.log(
                "gear",
                f"mixed-region depth {dungeon_depth(destination[2])}",
                before,
                changes=changes,
                destination=list(destination),
            )

    def prepare_named(self, enemy):
        """Restore the carried town loadout for a known boss, never a random fight."""
        if self.preparation not in ("equipment", "prepared") or not self.mid_campaign():
            return
        player = self.player
        if player.state != "normal":
            return
        before = snapshot(player)
        changes = restore_named_loadout(player, enemy, self.preferred_gear)
        if changes:
            self.log("gear", f"known encounter: {enemy.name}", before, changes=changes)

    def diagnose_battle(self, room, name, kind):
        return isinstance(room, map_tiles.FunhouseMimicChest) or (
            kind == "ordinary" and name in MID_CAMPAIGN_BLOCKERS
        )

    def battle(self, room, enemy, kind, seed):
        p = self.player
        if kind in ("named", "instance"):
            self.prepare_named(enemy)
        before = snapshot(p)
        room.enemy = enemy
        p.state = "fight"
        encounter = getattr(enemy, "_runtime_combat_encounter", None)
        if not isinstance(encounter, CombatEncounter):
            encounter = CombatEncounter.singleton(enemy)
        scenario = readiness.ReadinessScenario(
            player=p,
            encounter=encounter,
            using_legacy_enemy=False,
            include_flee=False,
            primary_enemy=enemy,
            paired_policy=len(encounter.members) > 1,
            room=room,
        )
        original_name = defeat_credit_name(enemy)
        roster = [defeat_credit_name(member.enemy) for member in encounter.members]
        diagnose = self.diagnose and self.diagnose_battle(room, original_name, kind)
        diagnostic_input = copy.deepcopy(scenario) if diagnose else None
        telemetry = {}
        if self.collect_pacing:
            telemetry = {
                "battle_seed": seed,
                "location": [room.x, room.y, room.z],
                "entry_enemy_hp": sum(member.enemy.health.current for member in encounter.members),
            }
        previous_bus = event_bus._global_event_bus
        try:
            with readiness.seeded(seed):
                result = run_battle(
                    scenario,
                    MAX_TURNS,
                    rng=random.Random(seed),
                    char1_policy=self.battle_policy(kind, enemy=enemy)(),
                    char2_policy=None,
                )
        finally:
            event_bus._global_event_bus = previous_bus
        won = result.winner == p.name and not result.max_turns_reached
        diagnostics = (
            self.battle_diagnostics(diagnostic_input, seed, kind, won)
            if diagnostic_input is not None
            else {}
        )
        if self.collect_pacing:
            telemetry.update(
                outcome=combat_outcome(result, p.name), telemetry=combat_telemetry(result)
            )
        self.log(
            "battle",
            original_name,
            before,
            encounter=kind,
            roster=roster,
            terminal_form=enemy.name,
            won=won,
            timeout=result.max_turns_reached,
            turns=result.turns,
            terminal_hp=result.player_hp_remaining,
            terminal_mp=result.player_mana_remaining,
            enemy_hp=sum(result.enemy_hp_remaining.values()),
            invalid=result.invalid_intents,
            consumables=result.consumables_used,
            **{**telemetry, **diagnostics},
            **(
                {
                    "actions": [
                        normalize_action_trace(action) for action in result.action_sequence
                    ],
                    "statuses": result.status_effects_applied,
                }
                if kind in ("named", "instance") or diagnose
                else {}
            ),
        )
        if result.invalid_intents:
            raise RouteStopped(f"invalid intent: {original_name}")
        if not won:
            raise RouteStopped(
                f"{'timeout' if result.max_turns_reached else 'defeat'}: {original_name}"
            )
        if kind in ("named", "instance"):
            self.completed.append(original_name)
        before = snapshot(p)
        self.build()
        if snapshot(p) != before:
            self.log("build", original_name, before)

    def battle_diagnostics(self, scenario, seed, kind, won):
        """Return copied diagnostic evidence without changing linked resources."""
        if won and not isinstance(scenario.room, map_tiles.FunhouseMimicChest):
            return {}
        return {
            "matched_replays": diagnostic_replays(
                scenario,
                seed,
                tactics=kind == "ordinary",
                prepared=kind == "ordinary" and self.preparation in ("tactical", "prepared"),
            ),
            "battle_seed": seed,
        }

    def field_recovery(self):
        """Use only owned, legal consumables, without granting free dungeon rest."""
        p = self.player
        for kind, resource in ((items.HealthPotion, p.health), (items.ManaPotion, p.mana)):
            threshold = (
                (0.80 if kind is items.HealthPotion else 0.50)
                if self.expedition
                else (0.65 if kind is items.HealthPotion else 0.20)
            )
            while resource.current < resource.max * threshold:
                candidates = [
                    stack[0]
                    for stack in p.inventory.values()
                    if stack and isinstance(stack[0], kind) and p.usable_item(stack[0])
                ]
                if not candidates:
                    break
                item = min(candidates, key=lambda value: (value.percent, value.name))
                before = snapshot(p)
                item.use(p)
                self.log("consumable", item.name, before)
                if (
                    not self.expedition
                    or resource.current <= before["hp" if kind is items.HealthPotion else "mp"]
                ):
                    break

    def need_retreat(self):
        """Decide before another exposed step, without using future RNG."""
        p = self.player
        if not self.expedition:
            return p.health.current < p.health.max * 0.45 or (
                readiness.is_caster(p) and p.mana.current < p.mana.max * 0.12
            )
        owned_health = any(
            stack and isinstance(stack[0], items.HealthPotion) for stack in p.inventory.values()
        )
        owned_mana = any(
            stack and isinstance(stack[0], items.ManaPotion) for stack in p.inventory.values()
        )
        return p.health.current < p.health.max * (0.45 if owned_health else 0.70) or (
            benefits_from_mana(p) and p.mana.current < p.mana.max * (0.12 if owned_mana else 0.25)
        )

    def unlock(self, tile, *, chest=False):
        p = self.player
        method = unlock_method(p, tile, chest=chest)
        if method is None:
            return False
        before = snapshot(p)
        if method == "lockpick":
            used, _ = items.use_lockpick_kit(p, master=not chest)
            if not used:
                raise AssertionError("lockpick was not consumed")
        elif method in ("Key", "Old Key"):
            p.modify_inventory(p.inventory[method][0], subtract=True)
        tile.locked = False
        if not chest:
            tile.open = True
            tile.blocked = None
            self.unlocked_doors[(tile.x, tile.y, tile.z)] += 1
        self.log("unlock", str((tile.x, tile.y, tile.z)), before, method=method, chest=chest)
        return True

    def adjacent_chests(self):
        p = self.player
        x, y, z = position(p)
        for pos in sorted(((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z))):
            tile = self.world.get(pos)
            if not isinstance(tile, (map_tiles.UnlockedChestRoom, map_tiles.LockedChestRoom)):
                continue
            if tile.open or (tile.locked and not self.unlock(tile, chest=True)):
                continue
            seed = random.Random(f"{self.seed}:chest:{pos}").randrange(2**32)
            with readiness.seeded(seed):
                if tile.mimic_outcome is None:
                    raise AssertionError("ordinary chest missing seeded mimic decision")
                if tile.mimic_outcome:
                    self.field_recovery()
                    level = (
                        z
                        + int(isinstance(tile, map_tiles.LockedChestRoom))
                        + int(type(tile).__name__.endswith("Room2"))
                    )
                    enemy = enemies.Mimic(level, player_level=p.player_level())
                    self.battle(tile, enemy, "chest", seed)
                before = snapshot(p)
                tile.open = True
                tile.enemy = None
                if isinstance(tile, map_tiles.LockedChestRoom):
                    tile.recover_lock(p)
                tile.generate_loot()
                if tile.loot:
                    p.modify_inventory(tile.loot())
                self.log("chest", str(pos), before, mimic=tile.mimic_outcome)

    def step(self, destination, *, search_chests=True):
        p = self.player
        self.prepare_travel(destination)
        old = position(p)
        tile = self.world[destination]
        self.field_recovery()
        if isinstance(tile, map_tiles.LockedDoor) and not tile.open:
            if not self.unlock(tile):
                raise RouteStopped(f"locked door without key: {destination}")
        before = snapshot(p)
        self.travel_steps += 1
        if self.travel_steps > self.travel_limit:
            raise RouteStopped("travel budget exhausted")
        self.visits[destination] += 1
        seed = random.Random(f"{self.seed}:{destination}:{self.visits[destination]}").randrange(
            2**32
        )
        with readiness.seeded(seed):
            if isinstance(self.world[old], map_tiles.InstancePassage) and old[2] != destination[2]:
                if not self.world[old].traverse(p):
                    raise AssertionError("authored passage failed")
            elif old[2] != destination[2]:
                p.stairs(destination[2] - old[2])
            else:
                dx, dy = destination[0] - old[0], destination[1] - old[1]
                p.facing = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}[
                    (dx, dy)
                ]
                # Trap detection may decline one entry. A known-route explorer
                # retries once; actual player.move still owns access decisions.
                if not p.move(dx, dy) and not p.move(dx, dy):
                    raise RouteStopped(f"movement blocked: {destination}")
            if position(p) != destination:
                raise AssertionError("travel did not arrive at planned position")
            tile.visited = True
            if isinstance(tile, (*ORDINARY_TILES, map_tiles.FunhousePath, map_tiles.FunhouseWall)):
                tile.modify_player(self.game)
            quest_progress.record_location(p, destination)
            if not p.is_alive():
                p.death()
                self.log("travel", str(destination), before, trap_defeat=True)
                raise RouteStopped(f"exploration defeat: {destination}")
        self.log("travel", str(destination), before)
        if (
            isinstance(tile, (*ORDINARY_TILES, map_tiles.FunhousePath))
            and tile.enemy is not None
            and p.state == "fight"
        ):
            self.battle(tile, tile.enemy, "ordinary", seed)
        if search_chests and not (isinstance(tile, map_tiles.BossRoom) and not tile.defeated):
            self.adjacent_chests()

    def path_key_budget(self):
        """Return the limit on modeled ordinary key spending, when in use."""
        return None

    def planned_path(self, start, target, *, risk_aware=False):
        """Route selection hook; the historical campaign retains its existing costs."""
        return route_path(
            self.world,
            start,
            target,
            self.floor,
            self.player,
            risk_aware=risk_aware,
            key_budget=self.path_key_budget(),
        )

    def walk(self, target, *, recovery=True):
        # At most one discretionary retreat per waypoint. A retreat itself is
        # exposed to encounters, and failure aborts instead of granting healing.
        retreated = False
        while position(self.player) != target:
            path = self.planned_path(position(self.player), target, risk_aware=self.expedition)
            self.step(path[0], search_chests=recovery)
            if (
                recovery
                and not retreated
                and self.recoveries < MAX_RETREATS
                and position(self.player) != target
                and self.need_retreat()
            ):
                retreated = True
                self.recoveries += 1
                self.town("ordinary exploration")

    def explore(self, floor, tile_type, count):
        """Visit a bounded set of unvisited encounter tiles, not farm respawns."""
        targets = {
            pos for pos, tile in self.world.items() if pos[2] == floor and type(tile) is tile_type
        }
        start_count = len(targets - self.visits.keys())
        while start_count - len(targets - self.visits.keys()) < count:
            remainder = targets - self.visits.keys()
            if not remainder:
                break
            reachable = route_path_lengths(
                self.world,
                position(self.player),
                remainder,
                floor,
                self.floor,
                self.player,
                key_budget=self.path_key_budget(),
            )
            if not reachable:
                break
            self.walk(min(reachable, key=lambda target: (reachable[target], target)))

    def boss(self, name, *, instance=False, room_position=None):
        pos = room_position or (
            quest_progress.JOFFREY_BODY_POSITION if name == "Mad Waitress" else self.rooms[name][0]
        )
        self.walk(pos)
        tile = self.world[pos]
        self.field_recovery()
        if isinstance(tile, map_tiles.BossRoom) and tile.story_blocker(self.player):
            raise RouteStopped(f"story gate: {name}")
        seed = self.seed + sum(map(ord, name))
        if room_position is not None:
            seed = random.Random(f"{self.seed}:boss:{room_position}").randrange(2**32)
        with readiness.seeded(seed):
            enemy = enemies.MadWaitress() if name == "Mad Waitress" else tile.enemy()
        self.battle(tile, enemy, "instance" if instance else "named", seed)

    def funhouse(self):
        """Use actual teleporter, Mimic loot, token gate and victory exit."""
        p = self.player
        entrance = next(
            pos
            for pos, tile in self.world.items()
            if pos[2] == 4 and isinstance(tile, map_tiles.FunhouseTeleporter)
        )
        self.walk(entrance)
        before = snapshot(p)
        self.world[entrance].modify_player(self.game)
        if p.location_z != 7:
            raise RouteStopped("Funhouse entry unavailable")
        self.log("interaction", "Funhouse entry", before)
        # No town retreats inside the Funhouse. Travel still consumes owned
        # supplies and resolves ordinary encounters; only victory exits it.
        while map_tiles.jester_token_count(p) < map_tiles.JESTER_TOKENS_REQUIRED:
            candidates = []
            for pos, tile in self.world.items():
                if not isinstance(tile, map_tiles.FunhouseMimicChest) or tile.open:
                    continue
                x, y, z = pos
                for approach in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z)):
                    if approach == self.rooms["Jester"][0]:
                        continue
                    try:
                        path = self.planned_path(position(p), approach)
                    except RouteStopped:
                        continue
                    candidates.append((len(path), pos, approach))
            if not candidates:
                raise RouteStopped("no reachable Funhouse Mimic")
            _, pos, approach = min(candidates)
            self.walk(approach, recovery=False)
            tile = self.world[pos]
            seed = random.Random(f"{self.seed}:funhouse:{pos}").randrange(2**32)
            with readiness.seeded(seed):
                mimic = enemies.Mimic(4, player_level=p.player_level(), funhouse=True)
            self.battle(tile, mimic, "chest", seed)
            before = snapshot(p)
            tile.open = True
            tile.enemy = None
            with readiness.seeded(seed):
                tile.generate_loot()
                if tile.loot:
                    p.modify_inventory(tile.loot())
                p.modify_inventory(items.JesterToken(), rare=True)
            self.log("chest", str(pos), before, mimic=True)
        self.walk(self.rooms["Jester"][0], recovery=False)
        tile = self.world[self.rooms["Jester"][0]]
        seed = self.seed + sum(map(ord, "Jester"))
        with readiness.seeded(seed):
            enemy = tile.enemy()
        self.battle(tile, enemy, "named", seed)
        before = snapshot(p)
        tile.special_text(self.game)
        if position(p) != entrance or self.world[entrance].active:
            raise AssertionError("Funhouse victory did not restore the entry location")
        self.log("interaction", "Funhouse victory exit", before)

    def relic(self, floor):
        target = next(
            pos
            for pos, tile in self.world.items()
            if pos[2] == floor and isinstance(tile, map_tiles.RelicRoom)
        )
        x, y, z = target
        adjacent = []
        for pos in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z)):
            if pos not in self.world:
                continue
            try:
                path = self.planned_path(position(self.player), pos)
            except RouteStopped:
                continue
            adjacent.append((len(path), pos))
        if not adjacent:
            raise RouteStopped(f"no modeled approach to relic {floor}")
        self.walk(min(adjacent)[1])
        before = snapshot(self.player)
        if not quest_progress.collect_relic(
            self.player, floor, triangulus_answer="Deeds"
        ).collected:
            raise RouteStopped(f"relic {floor} not collected")
        self.world[target].read = True
        self.log("relic", str(floor), before)

    def read_record(self, target):
        self.walk(target)
        before = snapshot(self.player)
        self.world[target].special_text(self.game)
        quest_progress.record_location(self.player, target)
        self.log("interaction", f"read {target}", before)

    def watchpost(self):
        self.accept(campaign.WATCHPOST_QUEST)
        self.walk(WATCHPOST_ENTRANCE)
        quest = self.player.quest_dict["Side"][campaign.WATCHPOST_QUEST]
        self.read_record(tuple(quest["Target Position"]))
        for pos, tile in sorted(self.world.items()):
            if pos[2] == WATCHPOST_LEVEL and isinstance(tile, map_tiles.BossRoom):
                self.boss(tile.enemy().name, instance=True)
                self.read_record(tuple(quest["Target Position"]))
        self.town("Nightmare", (campaign.WATCHPOST_QUEST,))

    def instance_guard(self, pos):
        """Fight the actual fixed room, not another enemy of the same species."""
        self.walk(pos)
        tile = self.world[pos]
        if tile.defeated:
            return
        seed = self.seed + sum(pos)
        self.field_recovery()
        with readiness.seeded(seed):
            tile.generate_enemy()
            enemy = tile.enemy
        self.battle(tile, enemy, "instance", seed)

    def conservatory(self):
        self.walk(CONSERVATORY_ENTRANCE)
        self.read_record(CONSERVATORY_RECORDS[0])
        for guard, record in zip(CONSERVATORY_GUARDS, CONSERVATORY_RECORDS[1:], strict=True):
            self.instance_guard(guard)
            self.read_record(record)
        self.town("Wendigo", discoveries=(campaign.CONSERVATORY_QUEST,))

    def foundry(self):
        self.walk(FOUNDRY_ENTRANCE)
        self.read_record(FOUNDRY_RECORDS[0])
        self.instance_guard(FOUNDRY_GUARDS[0])
        self.read_record(FOUNDRY_RECORDS[1])
        self.instance_guard(FOUNDRY_GUARDS[1])
        self.walk(FOUNDRY_RELEASE)
        before = snapshot(self.player)
        release = self.world[FOUNDRY_RELEASE]
        release.release(self.player)
        if not release.read:
            raise RouteStopped("foundry release unavailable")
        quest_progress.record_location(self.player, FOUNDRY_RELEASE)
        self.log("interaction", "release foundry assistant", before)
        self.town("Iron Golem", discoveries=(campaign.FOUNDRY_QUEST,))

    def grotto(self):
        self.accept(campaign.GROTTO_QUEST)
        self.walk(GROTTO_ENTRANCE)
        quest = self.player.quest_dict["Side"][campaign.GROTTO_QUEST]
        self.read_record(tuple(quest["Target Position"]))
        self.walk(GROTTO_CHANNEL)
        before = snapshot(self.player)
        self.world[GROTTO_CHANNEL].restore(self.player)
        quest_progress.record_location(self.player, GROTTO_CHANNEL)
        self.log("interaction", "restore grotto channel", before)
        self.town("Wendigo", (campaign.GROTTO_QUEST,))

    def patrol_report(self, name, next_enemy):
        """Accept a genuinely available report, read actual map records and settle in town."""
        p = self.player
        if not p.in_town():
            self.walk(ENTRANCE, recovery=False)
            before = snapshot(p)
            p.to_town()
            p.town_heal()
            self.log("recovery", "town entry (free)", before)
            self.town_curse_recovery()
        category, definition = self.quest_types[name]
        if not quest_progress.can_offer_authored_quest(p, name, definition):
            raise RouteStopped(f"patrol report unavailable: {name}")
        if not self.manager._offer("Sergeant", name, definition, category):
            raise RouteStopped(f"patrol report declined: {name}")
        quest = p.quest_dict[category][name]
        before = snapshot(p)
        p.change_location(*ENTRANCE)
        p.facing = "east"
        self.log("departure", "dungeon entrance", before)
        for _ in range(len(quest["Stages"])):
            if quest["Completed"]:
                break
            self.read_record(tuple(quest["Target Position"]))
        self.town(next_enemy, (name,))

    def run(self):
        self.accept("Uncertain Reports")
        if self.pacing != "historical":
            # The opening UI plays the ledger scene; the continuity harness
            # proves that transition. Set the witnessed ledger at this boundary.
            opening_story.record_ledger_review(self.player.main_story)
        self.town("Minotaur")
        if self.pacing != "historical":
            self.patrol_report(campaign.PATROL_REPORTS[0], "Minotaur")
        self.explore(1, map_tiles.CavePath0, 24)
        self.town("Minotaur")
        self.accept("The Butcher")
        if self.exploration == "contracts":
            self.explore(1, map_tiles.CavePath0, 9)
            self.town("Minotaur")
        if self.exploration in ("broad", "contracts"):
            self.explore(1, map_tiles.CavePath1, 24)
            self.town("Minotaur")
        self.boss("Minotaur")
        self.town("Barghest", ("The Butcher",))
        self.accept("Cry Havoc!")
        if self.pacing != "historical":
            self.patrol_report(campaign.PATROL_REPORTS[1], "Barghest")
        self.explore(1, map_tiles.CavePath1, 24)
        self.boss("Barghest")
        self.relic(1)
        self.town("Nightmare", ("Cry Havoc!", "Uncertain Reports"))
        self.floor = 2
        self.accept("Ignis Equus")
        if self.pacing != "historical":
            optional_dragon = self.pacing == "patrols-pseudodragon"
            self.patrol_report(
                campaign.PATROL_REPORTS[2], "Pseudodragon" if optional_dragon else "Nightmare"
            )
            if optional_dragon:
                self.accept("Payback")
                self.boss("Pseudodragon")
                self.town("Nightmare", ("Payback",))
            self.patrol_report(campaign.PATROL_REPORTS[3], "Nightmare")
        self.explore(2, map_tiles.CavePath1, 32)
        if self.profile in EARLY_INSTANCES:
            self.watchpost()
        self.boss("Nightmare")
        self.relic(2)
        self.town("Wendigo", ("Ignis Equus",))
        self.floor = 3
        self.accept("The Power of Elysia Compels You!")
        self.explore(3, map_tiles.CavePath1, 32)
        if self.profile in EARLY_INSTANCES:
            self.grotto()
        if self.profile in LATE_INSTANCES:
            self.conservatory()
        if self.pacing in ("patrols-cockatrice", "patrols-cockatrice-jester"):
            self.town("Cockatrice")
            self.accept("Lapidation")
            self.boss("Cockatrice")
            self.town("Wendigo", ("Lapidation",))
        self.boss("Wendigo")
        self.relic(3)
        self.town("Mad Waitress", ("The Power of Elysia Compels You!",))
        self.floor = 4
        # The narrative continuity harness independently exercises these town
        # scenes; model the witnessed departure at this itinerary boundary.
        self.player.main_story["joffrey_departed"] = True
        self.accept("A Bad Dream")
        # The authored fourth-floor descent is guarded by the Iron Golem.
        # The path to the pens crosses floor five and returns to floor four.
        self.accept("Immovable Object")
        if self.profile in LATE_INSTANCES:
            self.foundry()
        if self.pacing == "patrols-cockatrice-jester":
            # The authored offer depends on discovered access, not a level
            # fixture. Discover the approach before returning to the soldier.
            category, definition = self.quest_types["No Laughing Matter"]
            if not quest_progress.can_offer_authored_quest(
                self.player, "No Laughing Matter", definition
            ):
                self.walk(
                    next(
                        pos
                        for pos, tile in self.world.items()
                        if pos[2] == 4 and isinstance(tile, map_tiles.FunhouseTeleporter)
                    )
                )
            self.town("Jester")
            if not quest_progress.can_offer_authored_quest(
                self.player, "No Laughing Matter", definition
            ) or not self.manager._offer("Soldier", "No Laughing Matter", definition, category):
                raise RouteStopped("Funhouse quest unavailable")
            self.funhouse()
            self.town("Iron Golem", ("No Laughing Matter",))
        self.boss("Iron Golem")
        self.town("Mad Waitress", ("Immovable Object",))
        self.floor = 5
        self.walk(quest_progress.JOFFREY_BODY_POSITION)
        before = snapshot(self.player)
        if not quest_progress.recover_joffrey(
            self.player, self.world[quest_progress.JOFFREY_BODY_POSITION]
        ):
            raise RouteStopped("Joffrey recovery unavailable")
        self.log("interaction", "recover Joffrey", before)
        self.town("Mad Waitress", ("A Bad Dream",))
        self.accept(quest_progress.LIORA_QUEST)
        self.boss("Mad Waitress")
        self.town("Domingo", (quest_progress.LIORA_QUEST,))
        before = snapshot(self.player)
        if not quest_progress.open_joffrey_locker(self.player):
            raise RouteStopped("Joffrey locker unavailable")
        self.log("interaction", "Joffrey locker", before)
        self.accept("In the Day of Our Lord")
        self.boss("Domingo")
        self.relic(4)
        self.town("floor five", ("In the Day of Our Lord",))


@contextmanager
def headless_settlement(run):
    """Suppress presentation only; use real quest reward and story transitions."""
    presentation = partial(Presentation, run.transcript)
    with (
        patch.object(quest_manager, "LevelUpScreen", presentation),
        patch.object(quest_manager, "StorySceneScreen", presentation),
        patch.object(quest_manager, "ConfirmationPopup", presentation),
        patch.object(barracks, "ConfirmationPopup", presentation),
        patch.object(
            quest_manager, "RewardSelectionPopup", partial(presentation, reward_choice=True)
        ),
    ):
        yield


def regional_counterplay_gear(player, depth, *, keep_shield=False):
    """Equip only a carried class-legal fallback, before the next exposed step.

    The floor's documented ecology (not a rolled enemy) supplies the risks.
    Preserve caster spell-rating equipment and do not alter a fight in progress.
    """
    if player.state != "normal" or readiness.is_caster(player):
        return {}
    risks = readiness.REGIONAL_WEAPON_RISKS.get(depth, ())
    if player.equipment["Weapon"].element not in risks:
        return {}
    alternatives = [
        stack[0]
        for stack in player.inventory.values()
        if stack
        and isinstance(stack[0], items.Weapon)
        and stack[0].damage > 0
        and stack[0].element not in risks
        and (not keep_shield or stack[0].handed == 1)
        and player.can_equip_item(stack[0], "Weapon")
    ]
    if not alternatives:
        return {}
    best = max(alternatives, key=lambda item: (item.damage, item.name))
    if not player.equip("Weapon", best):
        return {}
    return {"Weapon": best.name}


def restore_named_loadout(player, enemy, preferred):
    """Restore an owned town loadout for an authored, known boss encounter."""
    changes = {}
    for slot in ("Weapon", "OffHand"):
        name = preferred.get(slot)
        if not name or player.equipment[slot].name == name or not player.inventory.get(name):
            continue
        item = player.inventory[name][0]
        element = getattr(item, "element", None)
        if element and enemy.resistance.get(element, 0) >= 1:
            continue
        if slot == "OffHand" and player.equipment["Weapon"].handed == 2:
            # Do not unequip a two-handed main weapon to restore an offhand.
            continue
        if player.can_equip_item(item, slot) and player.equip(slot, item):
            changes[slot] = name
    return changes


def stock_counterplay_supplies(player, next_enemy):
    """Reserve at most 20% of remaining earned gold for one each of useful cures."""
    rows = {row[0]: row for row in campaign.counterplay_shop_rows(player)}
    reserve = player.gold // 5
    purchases = []
    names = ["Eye Drop", "Echo Screen", "Antidote"]
    if next_enemy == "Jester":
        names.insert(0, "Phoenix Down")
    if next_enemy in ("Mad Waitress", "Domingo", "floor five", "ordinary exploration"):
        names.append("Dispel Scroll")
    for name in names:
        if player.inventory.get(name) or name not in rows:
            continue
        if name == "Dispel Scroll" and "Dispel" in player.spellbook["Spells"]:
            continue
        _, item, price, _ = rows[name]
        if price > reserve:
            continue
        player.gold -= price
        reserve -= price
        player.modify_inventory(item)
        purchases.append({"item": name, "price": price, "purpose": "counterplay"})
    return purchases


def owned_counterplay_gear(scenario):
    """Select only already-owned, class-legal equipment for a prebattle sensitivity test.

    This is an informed counterfactual, not a route preparation or mid-fight swap.
    """
    player, enemy = scenario.player, scenario.primary_enemy
    owned = [stack[0] for stack in player.inventory.values() if stack]
    changes = {}
    weapon = player.equipment["Weapon"]
    if weapon.element and enemy.resistance.get(weapon.element, 0) >= 1:

        def score(item):
            return item.damage * weapon_resistance_factor(
                enemy.resistance.get("Physical", 0),
                enemy.resistance.get(item.element, 0) if item.element else None,
            )

        alternatives = [
            item
            for item in owned
            if isinstance(item, items.Weapon)
            and player.can_equip_item(item, "Weapon")
            and score(item) > score(weapon)
        ]
        if alternatives:
            best = max(alternatives, key=lambda item: (score(item), item.name))
            if player.equip("Weapon", best):
                changes["Weapon"] = best.name
    if enemy.equipment["Weapon"].name == "Gaze":
        pendant = next(
            (
                item
                for item in owned
                if isinstance(item, items.GorgonPendant) and player.can_equip_item(item, "Pendant")
            ),
            None,
        )
        if pendant and player.equip("Pendant", pendant):
            changes["Pendant"] = pendant.name
    return changes


def diagnostic_replays(scenario, seed, *, tactics=False, prepared=False, policies=None):
    """Replay a copied earned build; never return rewards/resources to the linked run."""
    rows = []
    if policies is None:
        modes = (
            (True, EncounterReviewPolicy),
            (False, StatusReviewPolicy),
            (True, StatusReviewPolicy),
        )
        if tactics:
            modes += ((False, ActionEconomyReviewPolicy), (True, ActionEconomyReviewPolicy))
        if prepared:
            modes += ((True, PreparedReviewPolicy),)
    else:
        modes = [(rested, policy) for policy in policies for rested in (False, True)]
    modes = [(rested, policy, False) for rested, policy in modes]
    if tactics:
        modes += [(rested, ActionEconomyReviewPolicy, True) for rested in (False, True)]
    for rested, policy, gear in modes:
        previous_bus = event_bus._global_event_bus
        try:
            with readiness.seeded(seed):
                candidate = copy.deepcopy(scenario)
                changes = owned_counterplay_gear(candidate) if gear else {}
                if gear and not changes:
                    continue
                if rested:
                    candidate.player.health.current = candidate.player.health.max
                    candidate.player.mana.current = candidate.player.mana.max
                entry_hp = candidate.player.health.current
                entry_mp = candidate.player.mana.current
                result = run_battle(
                    candidate,
                    MAX_TURNS,
                    rng=random.Random(seed),
                    char1_policy=policy(),
                    char2_policy=None,
                )
        finally:
            event_bus._global_event_bus = previous_bus
        rows.append(
            {
                "rested": rested,
                "policy": policy.__name__,
                "gear_changes": changes,
                "won": result.winner == candidate.player.name and not result.max_turns_reached,
                "timeout": result.max_turns_reached,
                "invalid": result.invalid_intents,
                "turns": result.turns,
                "hp_left": result.player_hp_remaining,
                "mp_left": result.player_mana_remaining,
                "enemy_hp": sum(result.enemy_hp_remaining.values()),
                "entry_hp": entry_hp,
                "entry_mp": entry_mp,
                "outcome": combat_outcome(result, candidate.player.name),
                "consumables": result.consumables_used,
                "telemetry": combat_telemetry(result),
                "statuses": result.status_effects_applied,
                "actions": [normalize_action_trace(action) for action in result.action_sequence],
            }
        )
    return rows


def measure(
    route,
    profile,
    seed,
    exploration="weak-first",
    preparation="baseline",
    pacing="historical",
    *,
    diagnose=False,
):
    with readiness.seeded(seed):
        run = CampaignRun(route, profile, seed, exploration, preparation, pacing, diagnose=diagnose)
        with headless_settlement(run):
            try:
                run.run()
                failure = None
            except RouteStopped as exc:
                failure = str(exc)
        return {
            "route": route,
            "profile": profile,
            "seed": seed,
            "exploration": exploration,
            "preparation": preparation,
            "pacing": pacing,
            "failure": failure,
            "completed_bosses": run.completed,
            "retreats": run.recoveries,
            "unlocked_doors": {str(pos): count for pos, count in run.unlocked_doors.items()},
            "final": snapshot(run.player),
            "events": run.events,
        }


def summarize(report):
    events = report["events"]
    battles = [event for event in events if event["kind"] == "battle"]
    lost = next((event for event in battles if not event["won"]), None)
    final = report["final"]
    return {
        "route": "/".join(report["route"]),
        "profile": report["profile"],
        "seed": report["seed"],
        "exploration": report["exploration"],
        "preparation": report.get("preparation", "baseline"),
        "pacing": report.get("pacing", "historical"),
        "failure": report["failure"] or "",
        "named_bosses": ";".join(report["completed_bosses"]),
        "level": final["level"],
        "xp": final["xp"],
        "gold": final["gold"],
        "steps": final["steps"],
        "travel_entries": sum(event["kind"] == "travel" for event in events),
        "retreats": report["retreats"],
        "town_entries": sum(event["kind"] == "recovery" for event in events),
        "chests": sum(event["kind"] == "chest" for event in events),
        "doors": sum(report["unlocked_doors"].values()),
        "wins": sum(event["won"] for event in battles),
        "invalid_intents": sum(event["invalid"] for event in battles),
        "timeouts": sum(event["timeout"] for event in battles),
        "combat_consumables": sum(event["consumables"] for event in battles),
        "field_consumables": sum(event["kind"] == "consumable" for event in events),
        "purchase_gold": sum(
            purchase["price"] for event in events for purchase in event.get("purchases", [])
        ),
        "sale_gold": sum(
            event["after"]["gold"] - event["before"]["gold"]
            for event in events
            if event["kind"] == "sale"
        ),
        "victory_gold": sum(
            event["after"]["gold"] - event["before"]["gold"] for event in battles if event["won"]
        ),
        "quest_gold": sum(
            event["after"]["gold"] - event["before"]["gold"]
            for event in events
            if event["kind"] == "quest"
        ),
        "failed_pre_hp": lost["before"]["hp"] if lost else "",
        "failed_pre_hp_max": lost["before"]["hp_max"] if lost else "",
        "failed_pre_mp": lost["before"]["mp"] if lost else "",
        "failed_pre_mp_max": lost["before"]["mp_max"] if lost else "",
        "failed_enemy_hp": lost["enemy_hp"] if lost else "",
        "failed_terminal_hp": lost["terminal_hp"] if lost else "",
        "failed_terminal_mp": lost["terminal_mp"] if lost else "",
    }


def inventory_delta(before, after):
    return {
        key: after.get(key, 0) - before.get(key, 0)
        for key in sorted(before.keys() | after.keys())
        if after.get(key, 0) != before.get(key, 0)
    }


def ledger_rows(report):
    """Compact audit evidence; complete before/after snapshots remain in JSON."""
    for index, event in enumerate(report["events"]):
        before, after = event["before"], event["after"]
        fields = ("gold", "xp", "level", "hp", "hp_max", "mp", "mp_max")
        inventory = inventory_delta(before["inventory"], after["inventory"])
        special = inventory_delta(before["special"], after["special"])
        storage = inventory_delta(before["storage"], after["storage"])
        equipment = {
            slot: value
            for slot, value in after["equipment"].items()
            if value != before["equipment"].get(slot)
        }
        if (
            event["kind"] == "travel"
            and not event.get("trap_defeat")
            and not inventory
            and not special
            and not storage
            and not equipment
            and all(before[field] == after[field] for field in fields)
        ):
            continue
        yield {
            "route": "/".join(report["route"]),
            "profile": report["profile"],
            "seed": report["seed"],
            "exploration": report["exploration"],
            "preparation": report.get("preparation", "baseline"),
            "pacing": report.get("pacing", "historical"),
            "event": index,
            "kind": event["kind"],
            "label": event["label"],
            "position": str(before["position"]),
            **{f"{field}_before": before[field] for field in fields},
            **{f"{field}_after": after[field] for field in fields},
            "inventory_delta": json.dumps(inventory, sort_keys=True),
            "special_delta": json.dumps(special, sort_keys=True),
            "storage_delta": json.dumps(storage, sort_keys=True),
            "equipment_changes": json.dumps(equipment, sort_keys=True),
            "detail": json.dumps(
                {
                    key: value
                    for key, value in event.items()
                    if key not in ("kind", "label", "before", "after")
                },
                sort_keys=True,
            ),
        }


def write_csv(path, rows):
    rows = iter(rows)
    first = next(rows, None)
    if first is None:
        raise ValueError("No campaign rows to write")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(first), lineterminator="\n")
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=PROFILES, action="append")
    parser.add_argument("--exploration", choices=EXPLORATION, action="append")
    parser.add_argument("--route", choices=readiness.ROUTES, action="append")
    parser.add_argument("--preparation", choices=PREPARATION, default="baseline")
    parser.add_argument("--pacing", choices=PACING, default="historical")
    parser.add_argument("--seed", type=int, action="append")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--summary", type=Path)
    parser.add_argument("--ledger", type=Path)
    parser.add_argument(
        "--diagnose",
        action="store_true",
        help="Replay isolated copies of selected mid-campaign battles",
    )
    args = parser.parse_args()

    def measured_rows():
        for route in campaign.class_routes():
            if route[-1] not in (args.route or readiness.ROUTES):
                continue
            for seed in args.seed or [1337, 42]:
                for exploration in args.exploration or ["weak-first"]:
                    for profile in args.profile or ("ordinary", "instances"):
                        row = measure(
                            route,
                            profile,
                            seed,
                            exploration,
                            args.preparation,
                            args.pacing,
                            diagnose=args.diagnose,
                        )
                        print(
                            route[-1],
                            profile,
                            seed,
                            exploration,
                            row["failure"] or "completed",
                            flush=True,
                        )
                        yield row

    summaries = []
    with tempfile.TemporaryFile(mode="w+t", encoding="utf-8") as ledger:

        def observed_rows():
            for row in measured_rows():
                if args.summary:
                    summaries.append(summarize(row))
                if args.ledger:
                    for event in ledger_rows(row):
                        print(json.dumps(event), file=ledger)
                yield row

        args.output.parent.mkdir(parents=True, exist_ok=True)
        temporary = args.output.with_name(args.output.name + ".partial")
        with temporary.open("w", encoding="utf-8") as stream:
            json_array(stream, observed_rows())
        temporary.replace(args.output)
        if args.summary:
            write_csv(args.summary, summaries)
        if args.ledger:
            ledger.seek(0)
            write_csv(args.ledger, (json.loads(line) for line in ledger))


if __name__ == "__main__":
    raise SystemExit(suite_cli(main))
