"""Keep broken combat rules observable instead of silently disabling their effects."""

import pytest

from src.core import abilities, enemies, items, progression
from src.core.character import offense
from src.core.classes import (
    ability_mechanics,
    astromancer,
    demonologist,
    lycan,
    mage_mechanics,
    nature_totems,
    paladin,
    promotion_kits,
    wizard,
)
from src.core.combat.contact import ContactResult
from tests.test_framework import TestGameState


@pytest.fixture(params=[RuntimeError, AttributeError], ids=["runtime-error", "missing-contract"])
def failure(request):
    return request.param("broken combat mechanic")


@pytest.fixture
def fighters(monkeypatch):
    attacker = TestGameState.create_player(
        class_name="Mage", level=60, health=(500, 500), mana=(500, 500)
    )
    defender = TestGameState.create_player(
        class_name="Mage", level=60, health=(500, 250), mana=(500, 500)
    )
    monkeypatch.setattr(
        attacker,
        "resolve_contact",
        lambda *args, **kwargs: ContactResult(hit=True, chance=1.0, roll=None, always_hit=True),
    )
    monkeypatch.setattr(offense.random, "random", lambda: 0.9999)
    return attacker, defender


def _broken(failure):
    def fail(*args, **kwargs):
        raise failure

    return fail


@pytest.mark.parametrize(
    "hook", ["mana-shield", "water-ward", "nature-orb", "ice-resistance", "mage-reduction"]
)
def test_defense_hook_errors_reach_damage_callers(monkeypatch, fighters, failure, hook):
    attacker, defender = fighters
    if hook == "mana-shield":
        shield = defender.magic_effects["Mana Shield"]
        shield.active, shield.duration = True, 25
        monkeypatch.setattr(mage_mechanics, "arcane_potency_multiplier", _broken(failure))
    elif hook == "water-ward":
        monkeypatch.setattr(nature_totems, "water_ward_absorb", _broken(failure))
    else:
        module, name = {
            "nature-orb": (ability_mechanics, "spend_nature_shield_orb"),
            "ice-resistance": (mage_mechanics, "ice_resistance_bonus"),
            "mage-reduction": (mage_mechanics, "incoming_damage_multiplier"),
        }[hook]
        monkeypatch.setattr(module, name, _broken(failure))
    with pytest.raises(type(failure)) as observed:
        if hook in {"mana-shield", "water-ward"}:
            damage_type = "Physical" if hook == "mana-shield" else "Magic"
            defender.handle_defenses(attacker, 100, typ=damage_type)
        else:
            defender.damage_reduction(100, attacker, typ="Fire")
    assert observed.value is failure


@pytest.mark.parametrize(
    "hook",
    [
        "melee_accuracy_bonus",
        "fire_inside_critical_bonus",
        "melee_damage_multiplier",
        "consume_fire_inside",
        "electrified_retaliation",
    ],
)
def test_weapon_enhancement_errors_propagate(monkeypatch, fighters, failure, hook):
    attacker, defender = fighters
    monkeypatch.setattr(mage_mechanics, hook, _broken(failure))
    with pytest.raises(type(failure)) as observed:
        if hook == "melee_accuracy_bonus":
            attacker.contact_inputs(defender, typ="weapon")
        elif hook == "fire_inside_critical_bonus":
            attacker.critical_chance("Weapon")
        else:
            attacker.weapon_damage(defender, use_offhand=False)
    assert observed.value is failure


@pytest.mark.parametrize("factory", [abilities.Firebolt, abilities.MagicMissile])
@pytest.mark.parametrize(
    "hook",
    [
        "spell_mana_cost",
        "fire_inside_critical_bonus",
        "consume_fire_inside",
        "spell_potency_multiplier",
        "spell_damage_multiplier",
    ],
)
def test_yaml_spell_and_missile_hooks_propagate(monkeypatch, fighters, failure, factory, hook):
    attacker, defender = fighters
    monkeypatch.setattr(mage_mechanics, hook, _broken(failure))
    with pytest.raises(type(failure)) as observed:
        factory().cast(attacker, defender)
    assert observed.value is failure


def test_missile_critical_hook_failures_propagate(monkeypatch, fighters, failure):
    attacker, defender = fighters
    monkeypatch.setattr(mage_mechanics, "arcane_critical_multiplier", _broken(failure))
    with pytest.raises(type(failure)) as observed:
        abilities.MagicMissile().cast(attacker, defender)
    assert observed.value is failure


def test_arcane_critical_talent_failures_propagate(monkeypatch, fighters, failure):
    attacker, _ = fighters
    monkeypatch.setattr(progression, "has_talent", _broken(failure))
    with pytest.raises(type(failure)) as observed:
        mage_mechanics.arcane_critical_multiplier(attacker, 2, abilities.MagicMissile())
    assert observed.value is failure


@pytest.mark.parametrize("source", ["talent", "threaded-output", "demonologist-cast"])
def test_mage_helpers_do_not_hide_nested_rule_failures(monkeypatch, fighters, failure, source):
    attacker, defender = fighters
    with pytest.raises(type(failure)) as observed:
        if source == "talent":
            monkeypatch.setattr(progression, "has_talent", _broken(failure))
            mage_mechanics.has_talent(attacker, "mage.arcane-fundamentals")
        elif source == "threaded-output":
            monkeypatch.setattr(astromancer, "threaded_bonus", _broken(failure))
            abilities.Firebolt().cast(attacker, defender)
        else:
            monkeypatch.setattr(demonologist, "process_spell_cast", _broken(failure))
            mage_mechanics.process_cast(attacker, abilities.Firebolt(), defender)
    assert observed.value is failure


@pytest.mark.parametrize("mechanic", ["lucidity", "healing", "immunity", "stun-event"])
def test_status_rules_propagate_failures(monkeypatch, fighters, failure, mechanic):
    attacker, defender = fighters
    with pytest.raises(type(failure)) as observed:
        if mechanic == "lucidity":
            defender.status_effects["Sleep"].active = True
            monkeypatch.setattr(astromancer, "silent_lucidity_active", _broken(failure))
            defender.check_active()
        elif mechanic == "healing":
            monkeypatch.setattr(lycan, "healing_multiplier", _broken(failure))
            defender.healing_received_multiplier()
        elif mechanic == "immunity":
            monkeypatch.setattr(promotion_kits, "combat_state", _broken(failure))
            defender.has_status_protection("Poison")
        else:
            monkeypatch.setattr(attacker, "_emit_status_event", _broken(failure))
            defender.apply_stun(2, applier=attacker)
    assert observed.value is failure


def test_invalid_purge_immunity_does_not_silently_allow_stun(fighters):
    attacker, defender = fighters
    promotion_kits.combat_state(defender)["purge_immunity_turns"] = "invalid"
    with pytest.raises(ValueError):
        defender.apply_stun(2, applier=attacker)
    assert not defender.status_effects["Stun"].active


@pytest.mark.parametrize("path", ["weapon", "spell"])
def test_oath_shelter_errors_reach_both_damage_paths(monkeypatch, fighters, failure, path):
    attacker, defender = fighters
    defender = TestGameState.create_player(
        class_name="Paladin", level=60, health=(500, 250), mana=(500, 500)
    )
    defender.choose_paladin_vow("Retribution")
    promotion_kits.combat_state(defender)["oath_retribution_shelter"] = {
        "turns": 2,
        "reduction": 0.25,
    }
    monkeypatch.setattr(defender, "_emit_damage_event", _broken(failure))
    with pytest.raises(type(failure)) as observed:
        if path == "weapon":
            attacker.weapon_damage(defender, use_offhand=False)
        else:
            defender.damage_reduction(100, attacker, typ="Fire")
    assert observed.value is failure


def test_oath_counter_failure_is_not_reported_as_no_counter(monkeypatch, fighters, failure):
    attacker, defender = fighters
    defender = TestGameState.create_player(
        class_name="Paladin", level=60, health=(500, 250), mana=(500, 500)
    )
    defender.choose_paladin_vow("Retribution")
    defender.equipment["Weapon"] = items.Rapier()
    promotion_kits.combat_state(defender)["oath_judgment_counter"] = {
        "turns": 2,
        "damage_mod": 0.25,
    }
    monkeypatch.setattr(defender, "weapon_damage", _broken(failure))
    with pytest.raises(type(failure)) as observed:
        attacker.weapon_damage(defender, use_offhand=False)
    assert observed.value is failure


def test_water_ward_healing_event_failure_propagates(monkeypatch, fighters, failure):
    attacker, defender = fighters
    monkeypatch.setattr(nature_totems, "active_totem_aspect", lambda _: "Water")
    monkeypatch.setattr(defender, "_emit_healing_event", _broken(failure))
    with pytest.raises(type(failure)) as observed:
        defender.handle_defenses(attacker, 100, typ="Magic")
    assert observed.value is failure


def test_absent_optional_mechanics_still_return_neutral_results(fighters):
    attacker, _ = fighters
    ordinary = enemies.Goblin()
    assert not mage_mechanics.has_talent(ordinary, "mage.arcane-fundamentals")
    assert mage_mechanics.spell_damage_multiplier(ordinary, abilities.Firebolt()) == 1.0
    assert mage_mechanics.arcane_critical_multiplier(ordinary, 2, abilities.MagicMissile()) == 2
    assert ordinary.check_active() == (True, "")
    assert ordinary.healing_received_multiplier() == 1.0
    assert not ordinary.has_status_protection("Poison")
    assert paladin.resolve_oath_judgment_counter(ordinary, attacker) == ""
    assert paladin.oath_shelter_damage_reduction(ordinary, attacker, 50) == (50, "")
    assert nature_totems.water_ward_absorb(ordinary, 50) == (50, "")
    assert not ability_mechanics.spend_nature_shield_orb(ordinary)


@pytest.mark.parametrize(
    "factory,hook",
    [
        (abilities.ManaRupture, "spell_potency_multiplier"),
        (abilities.ManaRupture, "resolve_mana_rupture"),
        (abilities.Polymorph, "spell_potency_multiplier"),
        (abilities.PrismaticCataclysm, "has_skill"),
    ],
)
def test_python_spell_hooks_propagate(monkeypatch, fighters, failure, factory, hook):
    attacker, defender = fighters
    monkeypatch.setattr(mage_mechanics, hook, _broken(failure))
    with pytest.raises(type(failure)) as observed:
        factory().cast(attacker, defender)
    assert observed.value is failure


def test_prismatic_observation_failure_propagates(monkeypatch, fighters, failure):
    attacker, defender = fighters
    monkeypatch.setattr(wizard, "observe_elemental_ultimate", _broken(failure))
    with pytest.raises(type(failure)) as observed:
        abilities.PrismaticCataclysm().cast(attacker, defender)
    assert observed.value is failure


@pytest.mark.parametrize(
    "hook", ["mercy_lethal_message", "prepare_revelation_payoff", "absorb_novel_shield"]
)
def test_weapon_rule_failures_are_not_neutralized(monkeypatch, fighters, failure, hook):
    attacker, defender = fighters
    module = paladin if hook == "mercy_lethal_message" else promotion_kits
    monkeypatch.setattr(module, hook, _broken(failure))
    with pytest.raises(type(failure)) as observed:
        attacker.weapon_damage(defender, hit=True, use_offhand=False)
    assert observed.value is failure


@pytest.mark.parametrize("path", ["weapon", "spell"])
@pytest.mark.parametrize("hook", ["frozen_armor_reduction", "incoming_damage_multiplier"])
def test_remaining_damage_reductions_propagate(monkeypatch, fighters, failure, path, hook):
    attacker, defender = fighters
    module = wizard if hook == "frozen_armor_reduction" else paladin
    monkeypatch.setattr(module, hook, _broken(failure))
    with pytest.raises(type(failure)) as observed:
        if path == "weapon":
            attacker._apply_damage_reduction(defender, 100, "Weapon", False)
        else:
            defender.damage_reduction(100, attacker, typ="Fire")
    assert observed.value is failure


def test_devotion_counter_failure_reaches_weapon_resolver(monkeypatch, fighters, failure):
    attacker, defender = fighters
    monkeypatch.setattr(promotion_kits, "resolve_devotion_counter", _broken(failure))
    with pytest.raises(type(failure)) as observed:
        attacker._apply_damage_reduction(defender, 100, "Weapon", False)
    assert observed.value is failure


def test_contact_cannot_hide_malformed_dodge_hook(monkeypatch, fighters, failure):
    attacker, defender = fighters
    monkeypatch.setattr(promotion_kits, "case_prediction_dodge_bonus", _broken(failure))
    with pytest.raises(type(failure)) as observed:
        attacker.contact_inputs(defender, typ="weapon")
    assert observed.value is failure


def test_experience_multiplier_failure_reaches_award(monkeypatch, fighters, failure):
    from src.core.combat.battle_engine import BattleEngine
    from tests.core.test_battle_engine import DummyCombatTile

    player, _ = fighters
    enemy = enemies.Goblin()
    engine = BattleEngine(player, enemy, DummyCombatTile())
    monkeypatch.setattr(paladin, "redemption_reward_multiplier", _broken(failure))
    with pytest.raises(type(failure)) as observed:
        engine._process_victory()
    assert observed.value is failure


@pytest.mark.parametrize("action", ["normalize", "rename", "activate", "release", "tame"])
def test_companion_rebuild_failure_does_not_report_success_or_replace_roster(
    monkeypatch, failure, action
):
    from src.core import companions

    player = TestGameState.create_player(class_name="Ranger", stats={"charisma": 40})
    monkeypatch.setattr(ability_mechanics.random, "random", lambda: 0.0)
    first = enemies.GiantRat()
    first.health.current = 1
    ability_mechanics.attempt_tame(player, first)
    previous_state = player.tamed_companion
    previous_familiar = player.familiar
    target = enemies.GiantHornet()
    target.health.current = 1
    monkeypatch.setattr(companions, "tamed_companion_from_state", _broken(failure))
    with pytest.raises(type(failure)) as observed:
        if action == "normalize":
            player.ensure_tamed_companion()
        elif action == "rename":
            ability_mechanics.rename_tamed_companion(player, "Scout")
        elif action == "activate":
            ability_mechanics.activate_tamed_companion(player, 0)
        elif action == "release":
            ability_mechanics.release_tamed_companion(player, 0)
        else:
            ability_mechanics.attempt_tame(player, target)
    assert observed.value is failure
    assert player.tamed_companion is previous_state
    assert player.familiar is previous_familiar
    assert target.health.current == 1
    assert not getattr(target, "tamed_by_player", False)


def test_rebuild_does_not_retry_constructor_internal_type_error(monkeypatch):
    from src.core import companions

    state = {"active": True, "enemy_class": "GiantRat", "name": "Giant Rat"}
    calls = []
    failure = TypeError("broken constructor")

    def factory(level=1):
        calls.append(level)
        raise failure

    monkeypatch.setattr(enemies, "GiantRat", factory)
    before = companions.random.getstate()
    with pytest.raises(TypeError) as observed:
        companions.tamed_companion_from_state(state)
    assert observed.value is failure
    assert calls == [1]
    assert companions.random.getstate() == before


@pytest.mark.parametrize("factory", [abilities.Firebolt, abilities.MagicMissile])
def test_yaml_spell_shield_failures_reach_cast(monkeypatch, fighters, failure, factory):
    attacker, defender = fighters
    monkeypatch.setattr(promotion_kits, "absorb_novel_shield", _broken(failure))
    with pytest.raises(type(failure)) as observed:
        factory().cast(attacker, defender)
    assert observed.value is failure


def test_yaml_effect_failure_reaches_cast(monkeypatch, fighters, failure):
    from types import SimpleNamespace

    attacker, defender = fighters
    spell = abilities.Firebolt()
    spell._effects = [SimpleNamespace(apply=_broken(failure))]
    with pytest.raises(type(failure)) as observed:
        spell.cast(attacker, defender)
    assert observed.value is failure


def test_progression_talent_failure_reaches_resolve_gain(monkeypatch, failure):
    player = TestGameState.create_player(class_name="Sentinel")
    monkeypatch.setattr(progression, "has_talent", _broken(failure))
    with pytest.raises(type(failure)) as observed:
        promotion_kits.build_resolve(player, 5)
    assert observed.value is failure


def test_companion_bond_evolution_failure_reaches_owner(monkeypatch, failure):
    player = TestGameState.create_player(class_name="Ranger", stats={"charisma": 40})
    monkeypatch.setattr(ability_mechanics.random, "random", lambda: 0.0)
    enemy = enemies.GiantRat()
    enemy.health.current = 1
    ability_mechanics.attempt_tame(player, enemy)
    monkeypatch.setattr(ability_mechanics, "tamed_companion_evolution_for_bond", _broken(failure))
    # The helper lives in its owning module, not the package's compatibility export.
    from src.core.classes.promotion_kits import companions as companion_kits

    monkeypatch.setattr(companion_kits, "companion_bond_gain_roll", lambda *a, **kw: 1)
    with pytest.raises(type(failure)) as observed:
        promotion_kits.gain_companion_bond(player, 5, "test")
    assert observed.value is failure


def test_death_contest_uses_catalog_boss_identity(fighters):
    from src.core.enemies.catalog import BOSS_ENEMY_NAMES

    attacker, defender = fighters
    defender.name = sorted(BOSS_ENEMY_NAMES)[0]
    defender.resistance["Death"] = 0.0
    assert promotion_kits.resolve_death_contest(attacker, defender) == (False, True)
