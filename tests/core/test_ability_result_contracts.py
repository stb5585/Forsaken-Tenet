"""Focused ability result-shape contracts for P3 effects integration."""

from __future__ import annotations

from src.core import abilities
from src.core.combat.combat_result import CombatResult
from tests.contact_helpers import fixed_contact
from tests.test_framework import TestGameState

EXPECTED_EFFECT_BUCKETS = {"Status", "Physical", "Stat", "Magic", "Class"}


def _player(name: str = "Caster"):
    return TestGameState.create_player(
        name=name,
        class_name="Wizard",
        race_name="Human",
        level=30,
        health=(300, 300),
        mana=(200, 200),
        stats={
            "strength": 18,
            "intel": 30,
            "wisdom": 20,
            "con": 18,
            "charisma": 12,
            "dex": 18,
        },
    )


def _target(name: str = "Target"):
    return TestGameState.create_player(
        name=name,
        class_name="Warrior",
        race_name="Human",
        level=30,
        health=(500, 500),
        mana=(50, 50),
        stats={
            "strength": 18,
            "intel": 8,
            "wisdom": 10,
            "con": 0,
            "charisma": 10,
            "dex": 10,
        },
    )


def _assert_result_contract(result: CombatResult, *, action: str, actor, target) -> None:
    assert isinstance(result, CombatResult)
    assert result.action == action
    assert result.actor is actor
    assert result.target is target
    assert isinstance(result.message, str)
    assert str(result) == result.message
    assert EXPECTED_EFFECT_BUCKETS <= set(result.effects_applied)
    assert isinstance(result.extra, dict)
    assert isinstance(result.damage, int)
    assert isinstance(result.healing, int)


def test_data_driven_damage_spell_returns_stable_combat_result(monkeypatch):
    caster = _player()
    target = _target()
    spell = abilities.Fireball()

    monkeypatch.setattr(
        "src.core.data.data_driven_abilities.random.randint",
        lambda _low, high: high,
    )
    monkeypatch.setattr(
        "src.core.data.data_driven_abilities.random.uniform",
        lambda _low, _high: 1.0,
    )
    caster.check_mod = lambda *_args, **_kwargs: 30
    caster.resolve_contact = fixed_contact()
    target.handle_defenses = lambda _caster, damage, *_args, **_kwargs: (
        True,
        "",
        damage,
    )
    target.damage_reduction = lambda damage, *_args, **_kwargs: (True, "", damage)

    result = spell.cast(caster, target)

    _assert_result_contract(result, action="Fireball", actor=caster, target=target)
    assert result.hit is True
    assert result.damage == 60
    assert target.health.current == 440
    assert "damages Target for 60 hit points" in result.message


def test_data_driven_damage_spell_reflect_updates_result_target(monkeypatch):
    caster = _player()
    target = _target()
    spell = abilities.Fireball()
    target.magic_effects["Reflect"].active = True

    monkeypatch.setattr(
        "src.core.data.data_driven_abilities.random.randint",
        lambda _low, high: high,
    )
    monkeypatch.setattr(
        "src.core.data.data_driven_abilities.random.uniform",
        lambda _low, _high: 1.0,
    )
    caster.check_mod = lambda *_args, **_kwargs: 30
    caster.resolve_contact = fixed_contact()
    caster.handle_defenses = lambda _caster, damage, *_args, **_kwargs: (
        True,
        "",
        damage,
    )
    caster.damage_reduction = lambda damage, *_args, **_kwargs: (True, "", damage)

    result = spell.cast(caster, target)

    _assert_result_contract(result, action="Fireball", actor=caster, target=caster)
    assert result.hit is True
    assert result.damage == 60
    assert caster.health.current == 240
    assert target.health.current == 500
    assert result.extra["reflected_by"] == "Target"
    assert "Fireball is reflected back at Caster!" in result.message


def test_legacy_fire_spell_and_yaml_fireball_share_burn_contract(monkeypatch):
    caster = _player()
    legacy_target = _target("Legacy Target")
    yaml_target = _target("YAML Target")
    legacy = abilities.FireSpell("Legacy Fire", "Legacy burn spell.", 0, 2.0, 10)
    yaml_spell = abilities.Fireball()

    monkeypatch.setattr("src.core.abilities.random.randint", lambda _low, high: high)
    monkeypatch.setattr(
        "src.core.data.data_driven_abilities.random.randint",
        lambda _low, high: high,
    )
    monkeypatch.setattr(
        "src.core.data.data_driven_abilities.random.uniform",
        lambda _low, _high: 1.0,
    )
    monkeypatch.setattr("random.randint", lambda _low, high: high)
    caster.check_mod = lambda *_args, **_kwargs: 30
    caster.resolve_contact = fixed_contact()
    yaml_target.handle_defenses = lambda _caster, damage, *_args, **_kwargs: (
        True,
        "",
        damage,
    )
    yaml_target.damage_reduction = lambda damage, *_args, **_kwargs: (
        True,
        "",
        damage,
    )

    legacy_message = legacy.special_effect(caster, legacy_target, damage=60, crit=1)
    yaml_result = yaml_spell.cast(caster, yaml_target, special=True)

    assert "Legacy Target is set ablaze." in legacy_message
    assert legacy_target.magic_effects["DOT"].active is True
    assert legacy_target.magic_effects["DOT"].duration == 2
    assert legacy_target.magic_effects["DOT"].extra == 30
    assert legacy_target.magic_effects["DOT"].source == "Burn"

    assert "YAML Target is set ablaze." in yaml_result.message
    assert yaml_result.effects_applied["Magic"] == ["DOT (DOT)"]
    assert yaml_target.magic_effects["DOT"].active is True
    assert yaml_target.magic_effects["DOT"].duration == 2
    assert yaml_target.magic_effects["DOT"].extra == 30
    assert yaml_target.magic_effects["DOT"].source == "Burn"


def test_legacy_ice_spell_and_yaml_ice_lance_share_extra_damage_contract(monkeypatch):
    caster = _player()
    legacy_target = _target("Legacy Target")
    yaml_target = _target("YAML Target")
    legacy = abilities.IceSpell("Legacy Ice", "Legacy ice spell.", 0, 1.0, 3)
    yaml_spell = abilities.IceLance()

    monkeypatch.setattr("src.core.abilities.random.randint", lambda _low, high: high)
    monkeypatch.setattr(
        "src.core.data.data_driven_abilities.random.randint",
        lambda _low, high: high,
    )
    monkeypatch.setattr(
        "src.core.data.data_driven_abilities.random.uniform",
        lambda _low, _high: 1.0,
    )
    monkeypatch.setattr("random.randint", lambda _low, high: high)
    caster.check_mod = lambda *_args, **_kwargs: 30
    caster.resolve_contact = fixed_contact()
    yaml_target.handle_defenses = lambda _caster, damage, *_args, **_kwargs: (
        True,
        "",
        damage,
    )
    yaml_target.damage_reduction = lambda damage, *_args, **_kwargs: (
        True,
        "",
        damage,
    )

    legacy_message = legacy.special_effect(caster, legacy_target, damage=30, crit=1)
    yaml_result = yaml_spell.cast(caster, yaml_target, special=True)

    assert "Legacy Target is chilled to the bone, taking an extra 30 damage." in legacy_message
    assert legacy_target.health.current == 470
    assert "YAML Target is chilled to the bone, taking an extra 30 damage." in yaml_result.message
    assert yaml_result.extra["extra_damage"] == 30
    assert yaml_result.damage == 30
    assert yaml_target.health.current == 440


def test_legacy_and_yaml_heal_report_actual_capped_healing(monkeypatch):
    legacy_caster = _player("Legacy Healer")
    yaml_caster = _player("YAML Healer")
    for caster in (legacy_caster, yaml_caster):
        caster.health.max = 100
        caster.health.current = 95
        caster.check_mod = lambda *_args, **_kwargs: 0

    legacy_events = []
    yaml_events = []
    legacy_caster._emit_healing_event = lambda amount, **_kwargs: legacy_events.append(amount)
    yaml_caster._emit_healing_event = lambda amount, **_kwargs: yaml_events.append(amount)
    monkeypatch.setattr("src.core.abilities.random.randint", lambda _low, high: high)
    monkeypatch.setattr("src.core.abilities.random.uniform", lambda _low, _high: 1.0)

    legacy = abilities.HealSpell("Legacy Heal", "Legacy heal spell.", 0, 0.3, 10)
    yaml_heal = abilities.Heal()

    legacy_message = legacy.cast(legacy_caster, special=True)
    yaml_message = yaml_heal.cast(yaml_caster, special=True)

    assert "Legacy Healer heals Legacy Healer for 5 hit points." in legacy_message
    assert "YAML Healer heals YAML Healer for 5 hit points." in yaml_message
    assert legacy_caster.health.current == 100
    assert yaml_caster.health.current == 100
    assert legacy_events == [5]
    assert yaml_events == [5]


def test_instant_heal_respects_healing_received_multiplier(monkeypatch):
    caster = _player("Poisoned Healer")
    caster.health.max = 100
    caster.health.current = 50
    caster.status_effects["Poison"].active = True
    caster.check_mod = lambda *_args, **_kwargs: 0
    events = []
    caster._emit_healing_event = lambda amount, **_kwargs: events.append(amount)
    monkeypatch.setattr("src.core.abilities.random.randint", lambda _low, high: high)
    monkeypatch.setattr("src.core.abilities.random.uniform", lambda _low, _high: 1.0)

    message = abilities.HealSpell("Legacy Heal", "Legacy heal spell.", 0, 0.3, 10).cast(
        caster, special=True
    )

    assert "Poisoned Healer heals Poisoned Healer for 21 hit points." in message
    assert caster.health.current == 71
    assert events == [21]


def test_yaml_heal_cast_out_uses_shared_actual_healing_helper(monkeypatch):
    caster = _player("Explorer")
    caster.health.max = 100
    caster.health.current = 95
    caster.check_mod = lambda *_args, **_kwargs: 0
    events = []
    caster._emit_healing_event = lambda amount, **_kwargs: events.append(amount)
    monkeypatch.setattr(
        "src.core.data.data_driven_abilities.random.randint",
        lambda _low, high: high,
    )

    message = abilities.Heal().cast_out(caster)

    assert "Explorer heals themself for 5 hit points." in message
    assert caster.health.current == 100
    assert events == [5]


def test_weapon_data_driven_skill_records_weapon_damage_in_result():
    user = _player("Warrior")
    target = _target()
    skill = abilities.DoubleStrike()
    calls = []

    def weapon_damage(_target, **_kwargs):
        calls.append(_kwargs)
        _target.health.current -= 7
        return "Warrior hits Target for 7 hit points.\n", True, 1

    user.weapon_damage = weapon_damage

    result = skill.use(user, target)

    _assert_result_contract(result, action="Double Strike", actor=user, target=target)
    assert result.hit is True
    assert result.damage == 14
    assert result.extra["last_damage"] == 14
    assert target.health.current == 486
    assert len(calls) == 2


def test_legacy_base_spell_cast_resets_reusable_combat_result():
    caster = _player()
    target = _target()
    spell = abilities.Spell("Legacy Probe", "A minimal legacy spell.")
    spell.result.message = "stale text"
    spell.result.hit = True
    spell.result.damage = 99
    spell.result.healing = 7
    spell.result.effects_applied["Status"].append("Poison")
    spell.result.extra["stale"] = True

    result = spell.cast(caster, target)

    _assert_result_contract(result, action="Legacy Probe", actor=caster, target=target)
    assert result.hit is None
    assert result.damage == 0
    assert result.healing == 0
    assert result.message == ""
    assert result.effects_applied == {
        "Status": [],
        "Physical": [],
        "Stat": [],
        "Magic": [],
        "Class": [],
    }
    assert result.extra == {"cost": 0, "type": "Spell", "subtype": ""}


def test_legacy_base_skill_use_resets_reusable_combat_result():
    user = _player("User")
    target = _target()
    skill = abilities.Skill("Legacy Feint", "A minimal legacy skill.")
    skill.result.message = "old move"
    skill.result.hit = False
    skill.result.damage = 42
    skill.result.healing = 3
    skill.result.effects_applied["Physical"].append("Prone")
    skill.result.extra["old"] = "value"

    result = skill.use(user, target)

    _assert_result_contract(result, action="Legacy Feint", actor=user, target=target)
    assert result.hit is None
    assert result.damage == 0
    assert result.healing == 0
    assert result.message == ""
    assert result.effects_applied == {
        "Status": [],
        "Physical": [],
        "Stat": [],
        "Magic": [],
        "Class": [],
    }
    assert result.extra == {"cost": 0, "type": "Skill", "subtype": ""}


def test_passive_placeholder_power_ups_reset_reusable_results():
    actor = _player()
    cases = [
        (abilities.EternalConduit(), "shared_healing_and_buffs"),
        (abilities.SongInspiration(), "stat_bonus_and_status_removal"),
        (abilities.PackBond(), "companion_bonus_and_intercept"),
    ]

    for ability, effect_name in cases:
        ability.result.message = "stale text"
        ability.result.damage = 99
        ability.result.effects_applied["Status"].append("Stale")

        result = ability.special_effect(actor)

        _assert_result_contract(
            result,
            action=ability.name,
            actor=actor,
            target=None,
        )
        assert result is ability.result
        assert result.extra["effect"] == effect_name
        assert result.message == ""
        assert result.damage == 0
        assert result.effects_applied["Status"] == []
