"""Adaptive form selection, declared counterplay and actual owner-turn cadence."""

import random

import pytest

from src.core import abilities, enemies, map_tiles
from src.core.combat.battle_engine import BattleEngine
from tests.test_framework import TestGameState


def _make_target():
    target = TestGameState.create_player(class_name="Warrior", race_name="Human", level=45)
    target.health.current = target.health.max
    target.mana.current = target.mana.max
    for bucket_name in ("stat_effects", "magic_effects", "class_effects"):
        for effect in getattr(target, bucket_name, {}).values():
            effect.active = False
    return target


def _engine(jester, target):
    target.state = "fight"
    room = map_tiles.JesterBossRoom(3, 4, 7)
    room.enemy = jester
    engine = BattleEngine(target, jester, room, rng=random.Random(42))
    engine.start_battle()
    engine.attacker, engine.defender = jester, target
    return engine


def test_jester_starts_in_crimson_form():
    jester = enemies.Jester()
    assert jester._jester_form == "crimson"
    assert jester.picture == "jester.png"
    assert {"Fireball", "Dispel", "Silence"} <= jester.spellbook["Spells"].keys()
    assert "Slot Machine" in jester.spellbook["Skills"]
    assert jester.health.max == 1138 and jester.experience == 22000


def test_jester_action_stack_names_resolve_to_real_form_abilities():
    jester = enemies.Jester()
    for form_name in jester.FORM_DEFS:
        jester._apply_jester_form(form_name, track_cooldown=False)
        spells, skills = jester.spellbook["Spells"], jester.spellbook["Skills"]
        assert all(hasattr(ability, "cast") for ability in spells.values())
        assert all(hasattr(ability, "use") for ability in skills.values())
        assert {row["ability"] for row in jester.action_stack} <= (
            spells.keys() | skills.keys() | {"Attack"}
        )
    jester._apply_jester_form("amber", track_cooldown=False)
    assert "Mana Shield" in jester.spellbook["Skills"]


@pytest.mark.parametrize(
    "profile,expected",
    [("magic", "amber"), ("buff", "azure"), ("physical", "verdant"), ("low-hp", "violet")],
)
def test_jester_still_weights_forms_against_player_profile(monkeypatch, profile, expected):
    jester = enemies.Jester()
    target = _make_target()
    target.check_mod = lambda mod, **kwargs: (
        80
        if profile in ("magic", "buff") and mod == "magic"
        else 90 if profile == "physical" and mod == "weapon" else 20
    )
    if profile == "buff":
        target.mana.current = 0
        target.magic_effects["Reflect"].active = True
    if profile == "low-hp":
        target.health.current = target.health.max // 5
    monkeypatch.setattr(
        enemies.random,
        "choices",
        lambda candidates, weights, k=1: [candidates[weights.index(max(weights))]],
    )
    assert jester._choose_jester_form(target) == expected


def test_jester_owner_phase_telegraph_stun_pause_and_no_free_attack(monkeypatch):
    jester = enemies.Jester()
    target = _make_target()
    engine = _engine(jester, target)
    monkeypatch.setattr(jester, "_choose_jester_form", lambda target: "amber")
    # Several player actions cannot accelerate the enemy's mask.
    for _ in range(5):
        assert not jester.special_effects(target)
    assert jester._jester_form == "crimson"
    assert engine.pre_turn().can_act
    warning = engine.pre_turn()
    assert warning.can_act and "Yellow Heckler" in warning.effects_text
    assert jester.picture == "jester.png"
    jester.status_effects["Stun"].active = True
    jester.status_effects["Stun"].duration = 1
    assert not engine.pre_turn().can_act
    assert jester._jester_form == "crimson"
    values = (target.health.current, jester.health.current, jester.mana.current)
    transition = engine.pre_turn()
    assert not transition.can_act and "Yellow Heckler" in transition.inactive_reason
    assert jester.picture == "jester1.png"
    assert values == (target.health.current, jester.health.current, jester.mana.current)
    assert engine.pre_turn().can_act


def test_form_techniques_have_finite_windows_and_reset(monkeypatch):
    jester = enemies.Jester()
    target = _make_target()
    assert jester.spellbook["Spells"]["Silence"]._effects[0].effect.duration == 3
    assert abilities.Silence()._effects[0].effect.duration == -1
    jester._apply_jester_form("azure")
    assert (
        jester.spellbook["Spells"]["Regen"].heal,
        jester.spellbook["Spells"]["Regen"].turns,
    ) == (0.1, 2)
    assert abilities.Regen2().heal == 0.3
    for effect in ("Reflect", "Duplicates", "Regen"):
        jester.magic_effects[effect].active = True
        jester.magic_effects[effect].duration = 5
    jester.status_effects["Poison"].active = True
    jester._used_single_use_abilities.update({"Silence", "Regen", "Gold Toss"})
    monkeypatch.setattr(jester, "_choose_jester_form", lambda target: "amber")
    jester.prepare_encounter_turn(target)
    jester.prepare_encounter_turn(target)
    assert not jester.prepare_encounter_turn(target)[0]
    assert all(not jester.magic_effects[name].active for name in ("Reflect", "Duplicates", "Regen"))
    assert jester.status_effects["Poison"].active
    assert jester._used_single_use_abilities == {"Silence", "Regen"}
    assert "Gold Toss" in jester.single_use_abilities
    jester.effects(end=True)
    assert jester._jester_form == "crimson"
    assert jester._jester_next_form is None and not jester._used_single_use_abilities
    assert not jester._jester_form_cooldowns


def test_weighted_choice_keeps_all_other_forms_possible(monkeypatch):
    jester = enemies.Jester()
    target = _make_target()
    captured = []
    monkeypatch.setattr(
        enemies.random,
        "choices",
        lambda choices, weights, k=1: captured.extend(choices) or ["violet"],
    )
    assert jester._choose_jester_form(target) == "violet"
    assert set(captured) == {"amber", "violet", "verdant", "azure"}
