"""Elemental weapon contact remains usable against resistant targets."""

import pytest

from src.core import enemies, items
from src.core.character import defense
from src.core.save_system import PlayerDataSerializer
from tests.test_framework import TestGameState


@pytest.mark.parametrize(
    "physical,elemental,expected",
    [
        (0, 0, 100),
        (0, 0.5, 87),
        (0, 1, 75),
        (0, 1.5, 75),
        (0, -1, 125),
        (0.5, 1, 37),
        (1, 0, 25),
        (1, 1, 0),
        (1.5, 1.5, 0),
    ],
)
@pytest.mark.parametrize("slot", ["Weapon", "OffHand"])
def test_weapon_resistances_apply_to_independent_components(
    monkeypatch, physical, elemental, expected, slot
):
    attacker = TestGameState.create_player(class_name="Warrior", level=60)
    defender = enemies.EarthMyrmidon()
    weapon = items.EarthHammer() if slot == "Weapon" else items.IndrasFist()
    attacker.equipment[slot] = weapon
    defender.resistance.update({"Physical": physical, weapon.element: elemental})
    original = defender.check_mod
    monkeypatch.setattr(
        defender,
        "check_mod",
        lambda mod, **kwargs: 0 if mod == "armor" else original(mod, **kwargs),
    )
    monkeypatch.setattr(defense.random, "uniform", lambda *_: 1.0)
    before = defender.health.current
    damage, _ = attacker._apply_damage_reduction(defender, 100, slot, False)
    assert damage == expected
    assert defender.health.current == before


def test_untyped_weapon_keeps_original_physical_resistance(monkeypatch):
    attacker = TestGameState.create_player(class_name="Warrior", level=60)
    defender = enemies.EarthMyrmidon()
    attacker.equipment["Weapon"] = items.WarHammer()
    defender.resistance.update({"Physical": 0.5, "Earth": 1.5})
    original = defender.check_mod
    monkeypatch.setattr(
        defender,
        "check_mod",
        lambda mod, **kwargs: 50 if mod == "armor" else original(mod, **kwargs),
    )
    monkeypatch.setattr(defense.random, "uniform", lambda *_: 1.0)
    assert attacker._apply_damage_reduction(defender, 100, "Weapon", False)[0] == 25


def test_elemental_weapon_save_keeps_identity_and_split(monkeypatch):
    attacker = TestGameState.create_player(class_name="Warrior", level=60)
    attacker.equipment["Weapon"] = items.EarthHammer()
    restored = PlayerDataSerializer.deserialize(PlayerDataSerializer.serialize(attacker))
    assert restored.equipment["Weapon"].name == "Earth Hammer"
    assert restored.equipment["Weapon"].element == "Earth"
    assert "Strike damage: 75% Physical / 25% Earth" in items.item_metadata_lines(
        restored.equipment["Weapon"]
    )
    defender = enemies.EarthMyrmidon()
    monkeypatch.setattr(defense.random, "uniform", lambda *_: 1.0)
    assert restored._apply_damage_reduction(defender, 100, "Weapon", True)[0] > 0


def test_immune_element_does_not_report_elemental_damage(monkeypatch):
    attacker = TestGameState.create_player(class_name="Warrior", level=60)
    defender = enemies.EarthMyrmidon()
    attacker.equipment["Weapon"] = items.EarthHammer()
    emitted = []
    monkeypatch.setattr(attacker, "_emit_damage_event", lambda *args, **kw: emitted.append(kw))
    attacker._apply_on_hit_effects(defender, 40, 1)
    assert len(emitted) == 1
    assert emitted[0]["damage_type"] == "Physical"
    defender.resistance["Earth"] = 0
    attacker._apply_on_hit_effects(defender, 40, 1)
    assert len(emitted) == 2
    assert emitted[1]["damage_type"] == "Earth"


def test_earth_hammer_lands_real_damage_against_earth_myrmidon(monkeypatch):
    from src.core.combat.contact import ContactResult

    attacker = TestGameState.create_player(class_name="Warrior", level=60)
    attacker.equipment["Weapon"] = items.EarthHammer()
    defender = enemies.EarthMyrmidon()
    monkeypatch.setattr(
        attacker,
        "resolve_contact",
        lambda *args, **kwargs: ContactResult(hit=True, chance=1.0, roll=None, always_hit=True),
    )
    monkeypatch.setattr(defense.random, "uniform", lambda *_: 1.0)
    monkeypatch.setattr(defense.random, "random", lambda: 0.9999)
    initial = defender.health.current
    _, hit, _ = attacker.weapon_damage(defender, hit=True, use_offhand=False)
    assert hit
    assert 0 < attacker._last_weapon_primary_damage <= initial
    assert defender.health.current < initial
