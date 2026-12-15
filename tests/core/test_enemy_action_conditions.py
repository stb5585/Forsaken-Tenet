"""Regression coverage for enemy ability prerequisites across selection paths."""

import random
from typing import get_type_hints

import pytest

from src.core import abilities, items
from src.core.character import Character, Combat, Resource, Stats
from src.core.combat.action_queue import ActionPriority
from src.core.effects.special import DestroyMetalEffect
from src.core.enemies import Enemy, WaywardPriest


@pytest.fixture(params=["priority", "legacy", "fallback"])
def selection(request, monkeypatch):
    """Build an enemy that prefers the tested ability whenever it is selectable."""
    enemy = Enemy("Condition Test", 100, 999, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 0)
    target = Character("Target", Resource(100, 100), Resource(100, 0), Stats(), Combat())
    target.gold = 0
    target.inventory = {}

    def configure(ability):
        book = "Spells" if isinstance(ability, abilities.Spell) else "Skills"
        action = "Cast Spell" if book == "Spells" else "Use Skill"
        enemy.spellbook = {"Spells": {}, "Skills": {}}
        enemy.spellbook[book][ability.name] = ability
        if request.param == "priority":
            enemy.action_stack = [
                {"ability": ability.name, "priority": ActionPriority.HIGH},
                {"ability": "Attack", "priority": ActionPriority.NORMAL},
            ]
        elif request.param == "fallback":
            # An unavailable stack entry forces the ordinary fallback pool.
            enemy.action_stack = [{"ability": "Missing Ability", "priority": ActionPriority.HIGH}]
        else:
            enemy.action_stack = []

        def prefer_ability(pool):
            if isinstance(pool[0], tuple):
                return next(
                    (entry for entry in pool if entry[:2] == (action, ability.name)), pool[0]
                )
            return action if action in pool else pool[0]

        monkeypatch.setattr(random, "choice", prefer_ability)
        return action, ability.name

    return enemy, target, configure


def test_cleanse_requires_an_active_status_and_is_available_again_after_reapplication(selection):
    enemy, target, configure = selection
    expected = configure(abilities.Cleanse())
    mana_before = enemy.mana.current
    assert enemy.options(target, [], None) == ("Attack", None)
    assert enemy.mana.current == mana_before

    enemy.status_effects["Poison"].active = True
    assert enemy.options(target, [], None) == expected
    enemy.spellbook["Spells"]["Cleanse"].cast(enemy, enemy)
    assert not enemy.status_effects["Poison"].active
    assert enemy.options(target, [], None) == ("Attack", None)

    enemy.status_effects["Blind"].active = True
    assert enemy.options(target, [], None) == expected


def test_cleanse_ignores_beneficial_statuses_and_unsupported_afflictions(selection):
    enemy, target, configure = selection
    configure(abilities.Cleanse())
    for name in ("Defend", "Steal Success", "Shapeshifted"):
        enemy.status_effects[name].active = True
    enemy.physical_effects["Prone"].active = True
    enemy.magic_effects["DOT"].active = True
    enemy.stat_effects["Attack"].active = True
    enemy.stat_effects["Attack"].extra = -5
    assert enemy.options(target, [], None) == ("Attack", None)


def test_nightmare_fuel_requires_sleep_and_recognizes_waking(selection):
    enemy, target, configure = selection
    expected = configure(abilities.NightmareFuel())
    assert enemy.options(target, [], None) == ("Attack", None)
    target.status_effects["Sleep"].active = True
    target.status_effects["Sleep"].duration = 3
    assert enemy.options(target, [], None) == expected
    target.status_effects["Sleep"].active = False
    assert enemy.options(target, [], None) == ("Attack", None)


def test_mana_drain_requires_target_mana_even_when_caster_is_full(selection):
    enemy, target, configure = selection
    expected = configure(abilities.ManaDrain())
    enemy.mana.current = enemy.mana.max
    assert enemy.options(target, [], None) == ("Attack", None)
    target.mana.current = 1
    assert enemy.options(target, [], None) == expected
    target.mana.current = 0
    assert enemy.options(target, [], None) == ("Attack", None)


@pytest.mark.parametrize("private_pool", [False, True])
def test_gold_toss_checks_the_actual_spending_pool(selection, private_pool):
    enemy, target, configure = selection
    expected = configure(abilities.GoldToss())
    pool = "_gold_toss_pool" if private_pool else "gold"
    if private_pool:
        enemy.gold = 100
    setattr(enemy, pool, 0)
    assert enemy.options(target, [], None) == ("Attack", None)
    setattr(enemy, pool, 1)
    assert enemy.options(target, [], None) == expected
    assert getattr(enemy, pool) == 1  # Selection must not spend the resource.


@pytest.mark.parametrize("factory", [abilities.Steal, abilities.ConsumeItem])
def test_theft_requires_inventory_or_gold_and_recognizes_depletion(selection, factory):
    enemy, target, configure = selection
    expected = configure(factory())
    target.inventory["Empty stack"] = []
    assert enemy.options(target, [], None) == ("Attack", None)
    target.gold = 100
    assert enemy.options(target, [], None) == expected
    target.gold = 0
    target.inventory["Potion"] = [items.HealthPotion(), 1]
    assert enemy.options(target, [], None) == expected
    target.inventory.clear()
    assert enemy.options(target, [], None) == ("Attack", None)


def test_dispel_requires_a_removable_benefit(selection):
    enemy, target, configure = selection
    expected = configure(abilities.Dispel())
    assert enemy.options(target, [], None) == ("Attack", None)
    effect = target.stat_effects["Attack"]
    effect.active = True
    effect.extra = -3
    assert enemy.options(target, [], None) == ("Attack", None)
    effect.extra = 0
    assert enemy.options(target, [], None) == ("Attack", None)
    effect.extra = 3
    assert enemy.options(target, [], None) == expected
    effect.active = False
    target.magic_effects["Reflect"].active = True
    assert enemy.options(target, [], None) == expected
    target.magic_effects["Reflect"].active = False
    assert enemy.options(target, [], None) == ("Attack", None)


@pytest.mark.parametrize("factory", [abilities.ManaShield, abilities.ManaShield2])
def test_mana_shield_checks_activation_cost_and_does_not_toggle_itself_off(selection, factory):
    enemy, target, configure = selection
    expected = configure(factory())
    enemy.mana.current = 3
    assert enemy.options(target, [], None) == ("Attack", None)
    enemy.mana.current = 4
    assert enemy.options(target, [], None) == expected
    enemy.spellbook["Skills"][expected[1]].use(enemy, enemy)
    assert enemy.mana.current == 0
    enemy.mana.current = 100
    assert enemy.magic_effects["Mana Shield"].active
    assert enemy.options(target, [], None) == ("Attack", None)
    enemy.magic_effects["Mana Shield"].active = False
    assert enemy.options(target, [], None) == expected


def test_mana_shield_reads_its_authored_activation_cost(selection):
    enemy, target, configure = selection
    shield = abilities.ManaShield()
    shield._effects[0].cost = 7
    expected = configure(shield)
    enemy.mana.current = 6
    assert enemy.options(target, [], None) == ("Attack", None)
    enemy.mana.current = 7
    assert enemy.options(target, [], None) == expected


def test_disarm_requires_a_weapon_that_can_actually_be_disarmed(selection):
    enemy, target, configure = selection
    expected = configure(abilities.Disarm())
    target.equipment["Weapon"] = items.NoWeapon()
    assert enemy.options(target, [], None) == ("Attack", None)
    weapon = items.Weapon("Sword", "", 10, 1.0, 1, 1, "1-Handed", "Sword", False, True)
    target.equipment["Weapon"] = weapon
    assert enemy.options(target, [], None) == expected
    target.physical_effects["Disarm"].active = True
    assert enemy.options(target, [], None) == ("Attack", None)
    target.physical_effects["Disarm"].active = False
    target.status_immunity.append("Disarm")
    assert enemy.options(target, [], None) == ("Attack", None)
    target.status_immunity.remove("Disarm")
    weapon.disarm = False
    assert enemy.options(target, [], None) == ("Attack", None)


def test_shapeshift_respects_suppression_and_its_cooldown(selection):
    enemy, target, configure = selection
    expected = configure(abilities.Shapeshift())
    enemy.shapeshift_suppressed = True
    assert enemy.options(target, [], None) == ("Attack", None)
    enemy.shapeshift_suppressed = False
    assert enemy.options(target, [], None) == expected
    enemy.status_effects["Shapeshifted"].active = True
    assert enemy.options(target, [], None) == ("Attack", None)
    enemy.status_effects["Shapeshifted"].active = False
    assert enemy.options(target, [], None) == expected


def test_surface_is_only_selected_underground(selection):
    enemy, target, configure = selection
    expected = configure(abilities.Surface())
    assert enemy.options(target, [], None) == ("Attack", None)
    enemy.tunnel = True
    # Legacy selection can use its equivalent built-in Surface action.
    assert enemy.options(target, [], None) in {expected, ("Surface", None)}


def test_shield_slam_requires_an_equipped_shield(selection):
    enemy, target, configure = selection
    expected = configure(abilities.ShieldSlam())
    enemy.equipment["OffHand"] = items.NoOffHand()
    assert enemy.options(target, [], None) == ("Attack", None)
    enemy.equipment["OffHand"] = items.Buckler()
    assert enemy.options(target, [], None) == expected
    enemy.equipment["OffHand"] = items.NoOffHand()
    assert enemy.options(target, [], None) == ("Attack", None)


def test_destroy_metal_requires_a_destructible_item(selection):
    enemy, target, configure = selection
    expected = configure(abilities.DestroyMetal())
    target.equipment = {}
    target.inventory["Empty stack"] = []
    assert enemy.options(target, [], None) == ("Attack", None)
    sword = items.Weapon("Sword", "", 10, 1.0, 1, 1, "1-Handed", "Sword", False, True)
    target.equipment["Weapon"] = sword
    assert enemy.options(target, [], None) == expected
    sword.ultimate = True
    assert enemy.options(target, [], None) == ("Attack", None)
    sword.ultimate = False
    sword.rarity = 0
    assert enemy.options(target, [], None) == ("Attack", None)
    sword.rarity = 1
    target.inventory["Sword"] = [sword, 1]
    target.equipment.clear()
    assert enemy.options(target, [], None) == expected


@pytest.mark.parametrize("factory", [abilities.Backstab, abilities.SneakAttack])
def test_incapacitation_prerequisites_apply_to_all_configured_strikes(selection, factory):
    enemy, target, configure = selection
    expected = configure(factory())
    assert enemy.options(target, [], None) == ("Attack", None)
    target.status_effects["Sleep"].active = True
    target.status_effects["Sleep"].duration = 3
    assert enemy.options(target, [], None) == expected


@pytest.mark.parametrize(
    "factory,effect_name",
    [
        (abilities.MirrorImage, "Duplicates"),
        (abilities.MirrorImage2, "Duplicates"),
        (abilities.Reflect, "Reflect"),
        (abilities.ResistShadow, "Resist Shadow"),
    ],
)
def test_defensive_magic_waits_until_its_existing_effect_expires(selection, factory, effect_name):
    enemy, target, configure = selection
    expected = configure(factory())
    assert enemy.options(target, [], None) == expected
    enemy.magic_effects[effect_name].active = True
    assert enemy.options(target, [], None) == ("Attack", None)
    enemy.magic_effects[effect_name].active = False
    assert enemy.options(target, [], None) == expected


def test_full_health_heal_is_not_reintroduced_by_fallback(selection):
    enemy, target, configure = selection
    expected = configure(abilities.Heal())
    assert enemy.options(target, [], None) == ("Attack", None)
    enemy.health.current -= 1
    assert enemy.options(target, [], None) == expected


def test_ability_availability_hook_is_respected(selection, monkeypatch):
    enemy, target, configure = selection
    ability = abilities.TrueStrike()
    expected = configure(ability)
    monkeypatch.setattr(ability, "is_available", lambda user, opponent: False)
    assert enemy.options(target, [], None) == ("Attack", None)
    monkeypatch.setattr(ability, "is_available", lambda user, opponent: True)
    assert enemy.options(target, [], None) == expected


def test_rejected_single_use_ability_remains_available_for_later(selection):
    enemy, target, configure = selection
    expected = configure(abilities.NightmareFuel())
    enemy.single_use_abilities = {expected[1]}
    assert enemy.options(target, [], None) == ("Attack", None)
    assert enemy._used_single_use_abilities == set()
    target.status_effects["Sleep"].active = True
    target.status_effects["Sleep"].duration = 3
    assert enemy.options(target, [], None) == expected
    assert enemy.options(target, [], None) == ("Attack", None)


def test_conditions_use_immutable_slugs_instead_of_display_names(selection):
    enemy, target, configure = selection
    cleanse = abilities.Cleanse()
    cleanse.name = "Renamed Panacea"
    expected = configure(cleanse)
    assert enemy.options(target, [], None) == ("Attack", None)
    enemy.status_effects["Poison"].active = True
    assert enemy.options(target, [], None) == expected


def test_committed_charging_release_does_not_revalidate_start_conditions(selection, monkeypatch):
    enemy, target, configure = selection
    charge = abilities.Charge()
    expected = configure(charge)
    charge.start_charge(enemy, target)
    enemy.mana.current = 0
    monkeypatch.setattr(charge, "is_available", lambda user, opponent: False)
    assert enemy.options(target, [], None) == expected


def test_damage_riders_remain_useful_without_secondary_targets(selection):
    enemy, target, configure = selection
    expected = configure(abilities.Mug())
    assert enemy.options(target, [], None) == expected
    expected = configure(abilities.HealthManaDrain())
    assert enemy.options(target, [], None) == expected


def test_wayward_priest_keeps_cleanse_for_actual_afflictions(monkeypatch):
    priest = WaywardPriest()
    target = Character("Target", Resource(100, 100), Resource(100, 100), Stats(), Combat())

    def prefer_cleanse(pool):
        return next((entry for entry in pool if entry[1] == "Cleanse"), pool[0])

    monkeypatch.setattr(random, "choice", prefer_cleanse)
    assert priest.options(target, [], None) != ("Cast Spell", "Cleanse")
    priest.status_effects["Poison"].active = True
    assert priest.options(target, [], None) == ("Cast Spell", "Cleanse")


def test_new_condition_annotations_resolve_at_runtime():
    assert get_type_hints(Enemy._ability_is_relevant)["target"] is Character
    assert get_type_hints(DestroyMetalEffect.can_destroy)["item"] is items.Item
