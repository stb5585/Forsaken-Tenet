"""Compare budget-constrained, authored floor-three/four combat readiness.

Independent probes at earned-XP checkpoints; never feed probe results back
into the assumed-success campaign projection. No runtime balance tuning.
"""

from __future__ import annotations

import argparse
import copy
import json
import random
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from src.core import items, quest_progress
from src.core.character.models import armor_spell_modifier
from src.core.classes import transformation
from src.core.combat.encounter import CombatEncounter
from src.core.events import event_bus
from src.core.progression import increase_attribute
from src.core.randomness import using_random_source
from tools import campaign_progression as campaign
from tools.analytics.readiness_policy import ReadinessPolicy
from tools.analytics.simulation_runner import run_battle

ENCOUNTERS = ("Cockatrice", "Wendigo", "Mad Waitress", "Domingo")
MODES = ("control", "prepared-default", "prepared-tactical")
ROUTES = ("Ninja", "Templar", "Wizard", "Beast Master", "Grandmaster of Arms")
SLOTS = ("Weapon", "OffHand", "Armor", "Helmet", "Ring", "Pendant")


@contextmanager
def seeded(seed):
    """Isolate legacy standard-library draws as well as the gameplay router."""
    state = random.getstate()
    random.seed(seed)
    try:
        with using_random_source(random.Random(seed)):
            yield
    finally:
        random.setstate(state)


def earned_quests(prior, checkpoint):
    """Collect only distinct settlements before this checkpoint, in order."""
    names = []
    for record in [*prior, checkpoint]:
        phases = (
            ("preceding_income",)
            if record is checkpoint
            else ("preceding_income", "assumed_victory_income")
        )
        for phase in phases:
            for income in record.get(phase, []):
                name = income["source"]
                if "reward_options" in income and name not in names:
                    names.append(name)
    return names


def is_caster(player):
    return player.cls.name in {
        "Mage",
        "Sorcerer",
        "Wizard",
        "Warlock",
        "Spellblade",
        "Conjurer",
        "Healer",
        "Cleric",
        "Diviner",
        "Bard",
    }


def grant_rewards(player, names, catalog):
    """Materialize only combat-relevant authored rewards; never add gold/XP twice."""
    rewards = []
    for name in dict.fromkeys(names):
        quest = catalog[name]
        choices = [
            factory
            for entry in quest.get("Reward", [])
            if isinstance(factory := getattr(items, entry, None), type)
            and issubclass(factory, (items.Potion, items.Weapon, items.Armor, items.Accessory))
        ]
        if not choices:
            continue
        if len(choices) > 1:
            preferred = items.MPPotion if is_caster(player) else items.HPPotion
            selected = preferred if preferred in choices else choices[0]
        else:
            selected = choices[0]
        count = quest.get("Reward Number", 1)
        for _ in range(count):
            item = selected()
            player.modify_inventory(item)
            if item.subtyp == "Stat":
                item.use(player)
        rewards.append({"quest": name, "item": selected().name, "count": count})
    return rewards


def _gear_score(item, slot, caster, enemy):
    """Transparent role-based item ranking, not an optimized damage model."""
    mod = str(getattr(item, "mod", ""))
    value = float(getattr(item, "armor", 0))
    if slot == "Weapon":
        damage = float(getattr(item, "damage", 0))
        # Caster staff contributes 75% damage to spell rating; an offhand
        # Tome can be a better use of the budget than an expensive staff.
        return damage * (0.75 if caster and item.subtyp == "Staff" else 0.25 if caster else 1)
    if slot == "OffHand":
        if item.subtyp == "Tome":
            return float(item.mod) if caster else 0
        if item.subtyp == "Shield":
            return 20 * float(item.mod) + (4 if not caster else 0)
        return float(getattr(item, "damage", 0)) * (0.25 if caster else 0.75)
    if slot in ("Armor", "Helmet") and caster:
        value += armor_spell_modifier(item)
    for kind, weight in (
        ("Magic Damage", 1.0 if caster else 0.15),
        ("Magic Defense", 1.5 if enemy in {"Mad Waitress", "Domingo"} else 0.8),
        ("Physical Damage", 0.2 if caster else 1.0),
        ("Physical Defense", 1.0),
    ):
        if kind in mod:
            value += float(mod.split()[0]) * weight
    if mod == "Block":
        value += 10
    if mod == "Dodge":
        value += 12
    relevant = {"Cockatrice": "Stone", "Mad Waitress": "Sleep", "Domingo": "Death"}
    if mod == f"Status-{relevant.get(enemy, '')}" or mod == "Status-All":
        value += 35
    return value


def _gear_options(player, rows, slot):
    options = [(player.equipment[slot], 0)]
    if slot == "OffHand" and player.equipment[slot].subtyp != "None":
        options.append((items.NoOffHand(), 0))
    for stack in player.inventory.values():
        if stack:
            item = stack[0]
            if slot in items.equipment_slots_for_item(item, player) and player.can_equip_item(
                item, slot
            ):
                options.append((item, 0))
    for _, item, price, _ in rows:
        if slot in items.equipment_slots_for_item(item, player) and player.can_equip_item(
            item, slot
        ):
            options.append((item, price))
    return options


def _equip(player, slot, item, price, purchases):
    if item is player.equipment[slot]:
        return
    if price:
        if price > player.gold:
            raise ValueError("Gear purchase exceeded earned budget")
        player.gold -= price
        player.modify_inventory(item)
        purchases.append({"item": item.name, "price": price, "slot": slot})
    if not player.equip(slot, item):
        raise ValueError(f"Cannot equip {item.name} in {slot}")


# Known mixed-region risks, not the next random enemy draw. Xorn occur on
# floor two; six elemental Myrmidons occur on floors four/five.
REGIONAL_WEAPON_RISKS = {
    2: frozenset({"Earth"}),
    4: frozenset({"Fire", "Ice", "Electric", "Water", "Earth", "Wind"}),
    5: frozenset({"Fire", "Ice", "Electric", "Water", "Earth", "Wind"}),
}


def prepare(player, route, names, catalog, enemy, *, mixed_region=False, prefer_shield=False):
    """Use earned points, reward inventory and real public shop prices."""
    player.to_town()
    if transformation.is_transformed(player):
        # Shopping is a normal-form activity. Respect frenzy/incapacitation
        # instead of forcing the overlay away for verification.
        transformation.dismiss_form(player)
    campaign.spend_spare_combat_points(
        player,
        route,
        preferred=(
            "Reflect",
            "Boost",
            "Mirror Image",
            "Gust",
            "Firebolt",
            "Heal",
            "Regen",
            "Divine Protection",
            "Smite",
            "Piercing Strike",
            "True Strike",
            "Double Strike",
            "Backstab",
            "Cripple",
            "Kidney Punch",
            "Shield Slam",
        ),
    )
    caster = is_caster(player)
    for stack in player.storage.values():
        for item in stack:
            player.modify_inventory(item)
    player.storage.clear()
    rewards = grant_rewards(player, names, catalog)
    attributes = []
    priorities = ("wisdom", "intel", "con") if caster else ("con", "dex", "strength")
    while player.progression.unspent_attribute_points:
        stat = priorities[len(attributes) % len(priorities)]
        if not increase_attribute(player, stat).success:
            raise ValueError(f"Cannot spend earned attribute point on {stat}")
        attributes.append(stat)
    purchases = []
    rows = campaign.public_shop_rows(player)
    # Reserve a practical supply using actual shop availability and currency.
    for kind, desired in ((items.HealthPotion, 6), (items.ManaPotion, 3 if caster else 2)):
        options = [row for row in rows if isinstance(row[1], kind)]
        while (
            options
            and sum(
                len(stack)
                for stack in player.inventory.values()
                if stack and isinstance(stack[0], kind)
            )
            < desired
        ):
            affordable = [row for row in options if row[2] <= min(player.gold, 0.12 * player.gold)]
            if not affordable:
                break
            name, item, price, _ = max(
                affordable, key=lambda row: (row[1].percent, -row[2], row[0])
            )
            player.gold -= price
            player.modify_inventory(type(item)())
            purchases.append({"item": name, "price": price})

    if transformation.is_transformed(player):
        # The runtime rejects gear changes while transformed. Potions and
        # progression are still legal; do not spend gold on unusable gear.
        return {"purchases": purchases, "rewards": rewards, "attributes_spent": attributes}

    # Compare weapon + offhand configurations rather than buying a costly
    # two-handed staff first and accidentally excluding a useful Tome.
    weapons = _gear_options(player, rows, "Weapon")
    offhands = _gear_options(player, rows, "OffHand")
    budget = int(player.gold * 0.65)
    candidates = []
    for weapon, wp in weapons:
        for offhand, op in offhands:
            if getattr(weapon, "handed", 1) == 2 and offhand.subtyp != "None":
                continue
            if wp + op > budget:
                continue
            if weapon.name == offhand.name and offhand.subtyp != "None" and not (wp and op):
                # Two identical items require two owned units or purchases.
                continue
            score = _gear_score(
                weapon, "Weapon", caster and not prefer_shield, enemy
            ) + _gear_score(offhand, "OffHand", caster, enemy)
            candidates.append(
                (score, -(wp + op), weapon.name, offhand.name, weapon, wp, offhand, op)
            )
    if candidates:
        if prefer_shield:
            shield_pairs = [
                row
                for row in candidates
                if row[4].handed == 1 and row[4].damage > 0 and row[6].subtyp == "Shield"
            ]
            if shield_pairs:
                candidates = shield_pairs
        if mixed_region and not caster:
            risks = REGIONAL_WEAPON_RISKS[4]
            # Only prefer safe configurations that are actually affordable and
            # class-legal. Keep the existing option when no fallback is available.
            safe = [row for row in candidates if row[4].damage > 0 and row[4].element not in risks]
            if safe:
                candidates = safe
        _, _, _, _, weapon, wp, offhand, op = max(candidates, key=lambda row: row[:4])
        _equip(player, "Weapon", weapon, wp, purchases)
        if weapon.handed != 2:
            _equip(player, "OffHand", offhand, op, purchases)
    for slot in SLOTS[2:]:
        affordable = [
            (item, price)
            for item, price in _gear_options(player, rows, slot)
            if price <= player.gold
        ]
        item, price = max(
            affordable,
            key=lambda row: (_gear_score(row[0], slot, caster, enemy), -row[1], row[0].name),
        )
        _equip(player, slot, item, price, purchases)
    return {"purchases": purchases, "rewards": rewards, "attributes_spent": attributes}


@dataclass(frozen=True)
class ReadinessScenario(campaign.AuthoredRoomScenario):
    """Actual authored room; Liora uses the same surrender rule as Pygame."""

    def resolve_scripted_threshold(self, engine):
        return self.player.is_alive() and quest_progress.resolve_liora_form(self.primary_enemy)


def authored_room(player, factory, name):
    if name == "Mad Waitress":
        return player.world_dict[quest_progress.JOFFREY_BODY_POSITION]
    matches = [
        tile
        for tile in player.world_dict.values()
        if isinstance(tile, campaign.BossRoom) and tile.enemy is factory
    ]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one actual room for {name}")
    return matches[0]


def battle(
    player,
    factory,
    name,
    seed,
    tactical,
    *,
    policy_factory=None,
    configure_enemy=None,
    room_position=None,
):
    """Replay an isolated rested build under the actual singleton room rules."""
    with seeded(seed):
        candidate = copy.deepcopy(player)
        room = (
            authored_room(candidate, factory, name)
            if room_position is None
            else candidate.world_dict[room_position]
        )
        enemy = factory()
        if configure_enemy is not None:
            configure_enemy(enemy)
        room.enemy = enemy
        # Isolate accidental trap placement rather than granting initiative.
        candidate.location_x, candidate.location_y, candidate.location_z = room.x, room.y, room.z
        candidate.state = "fight"
        candidate.health.current = candidate.health.max
        candidate.mana.current = candidate.mana.max
        scenario = ReadinessScenario(
            player=candidate,
            encounter=CombatEncounter.singleton(enemy),
            using_legacy_enemy=False,
            include_flee=False,
            primary_enemy=enemy,
            paired_policy=False,
            room=room,
        )
        previous_bus = event_bus._global_event_bus
        try:
            policy = (
                (policy_factory or ReadinessPolicy)()
                if tactical
                else lambda engine: campaign.probe_intent(engine, candidate)
            )
            result = run_battle(
                scenario, 200, rng=random.Random(seed), char1_policy=policy, char2_policy=None
            )
        finally:
            event_bus._global_event_bus = previous_bus
    return {
        "won": result.winner == candidate.name,
        "timeout": result.max_turns_reached,
        "turns": result.turns,
        "hp_left": result.player_hp_remaining,
        "mp_left": result.player_mana_remaining,
        "enemy_hp_left": sum(result.enemy_hp_remaining.values()),
        "enemy_hp_max": enemy.health.max,
        "damage_taken": result.total_damage_taken,
        "damage_by_combatant": result.damage_by_combatant,
        "statuses": result.status_effects_applied,
        "invalid_intents": result.invalid_intents,
        "consumables_used": result.consumables_used,
        "abilities_used": result.abilities_used,
        "last_actions": list(result.action_sequence),
    }


def annotate_purchase_replay(rows):
    """Replay independent purchase lists, retaining bought gear across checkpoints.

    Assume all purchased consumables must be replaced and no gear is sold.
    This is a diagnostic of these shopping lists, not a playable linked budget.
    Each mode is separate; a negative balance does not imply all builds are
    unaffordable, since a player can retain cheaper gear or adjust purchases.
    """
    held = {}
    cumulative = {}
    for row in rows:
        key = (tuple(row["route"]), row["seed"], row["profile"], row["mode"])
        owned = held.setdefault(key, Counter())
        total = cumulative.get(key, 0)
        requested = Counter()
        for purchase in row["setup"]["purchases"]:
            if "slot" not in purchase:
                total += purchase["price"]
                continue
            name = purchase["item"]
            requested[name] += 1
            if owned[name] < requested[name]:
                total += purchase["price"]
                owned[name] += 1
        cumulative[key] = total
        row["purchase_replay_cost"] = total
        row["purchase_replay_balance"] = row["gold_before"] - total
    return rows


def measure(route, profile, seed, modes=MODES):
    rows = []
    catalog = campaign.quest_catalog()

    def observe(player, checkpoint, prior, factory, battle_seed):
        name = checkpoint["enemy"]
        if name not in ENCOUNTERS:
            return
        names = earned_quests(prior, checkpoint)
        prepared = {}
        for mode in modes:
            kind = "control" if mode == "control" else "prepared"
            if kind not in prepared:
                with seeded(battle_seed + 10000):
                    candidate = copy.deepcopy(player)
                    if kind == "control":
                        setup = {
                            "purchases": campaign.prepare_probe(candidate, route),
                            "rewards": [],
                            "attributes_spent": [],
                        }
                    else:
                        setup = prepare(candidate, route, names, catalog, name)
                prepared[kind] = candidate, setup
            candidate, setup = prepared[kind]
            row = {
                "seed": seed,
                "battle_seed": battle_seed,
                "route": list(route),
                "profile": profile,
                "mode": mode,
                "enemy": name,
                "class": candidate.cls.name,
                "level": candidate.progression.level,
                "xp": candidate.progression.total_xp,
                "gold_before": player.gold,
                "gold_after": candidate.gold,
                "equipment": {slot: item.name for slot, item in candidate.equipment.items()},
                "supplies": {
                    key: len(stack)
                    for key, stack in candidate.inventory.items()
                    if stack and isinstance(stack[0], items.Potion)
                },
                "stats": {
                    k: getattr(candidate.stats, k)
                    for k in ("strength", "intel", "wisdom", "con", "charisma", "dex")
                },
                "hp_max": candidate.health.max,
                "mp_max": candidate.mana.max,
                "setup": setup,
                **battle(candidate, factory, name, battle_seed, mode == "prepared-tactical"),
            }
            rows.append(row)

    with seeded(seed):
        campaign.project(route, profile, seed, checkpoint_observer=observe)
    return annotate_purchase_replay(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--route", choices=[r[-1] for r in campaign.class_routes()], action="append"
    )
    parser.add_argument("--seed", type=int, action="append")
    parser.add_argument("--profile", choices=campaign.PROFILES, default="spring-grotto")
    parser.add_argument("--mode", choices=MODES, action="append")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output already exists")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    report = {"status": "running", "rows": [], "scope": "independent rested checkpoint probes"}
    for seed in args.seed or (1337, 42):
        for route in campaign.class_routes():
            if route[-1] not in (args.route or ROUTES):
                continue
            report["rows"].extend(measure(route, args.profile, seed, args.mode or MODES))
            args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
            print(f"Measured {seed}: {route[-1]}", flush=True)
    report["status"] = "completed"
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
