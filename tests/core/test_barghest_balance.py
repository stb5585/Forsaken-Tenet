"""Characterization coverage for the first relic boss's opening-floor tuning."""

from src.core.enemies import Barghest


def test_barghest_preserves_endurance_with_opening_floor_damage():
    """Keep Barghest's speed and damage inputs within its intended encounter band."""
    barghest = Barghest()

    assert barghest.stats.dex == 12
    assert barghest.stats.strength == 16
    assert barghest.combat.attack == 10
    assert barghest.combat.defense == 18
    assert barghest.health.max == 285
    assert {form.__name__ for form in barghest.transform} == {"Barghest", "Goblin2", "Direwolf2"}


def test_barghest_forms_do_not_restore_old_damage_spikes():
    boss = Barghest()
    for factory in boss.transform:
        form = factory()
        assert form.stats.dex <= 13
        assert form.stats.strength <= 16
        assert form.equipment["Weapon"].damage <= 10
        assert form.equipment["OffHand"].damage <= 6
    assert boss.level.pro_level == 1
    assert boss.experience == 500
    assert boss.gold == 600


def test_barghest_uses_form_actions_and_keeps_encounter_budget(monkeypatch):
    from src.core import abilities, enemies
    from src.core.classes.pathfinder import suppress_shapeshifting
    from src.core.combat.combat_result import CombatResult
    from src.core.effects.special import ShapeshiftEffect

    boss = Barghest()
    original_stack = boss.action_stack
    boss.health.current = 91
    boss.mana.current = 70
    boss._used_single_use_abilities.add("Kidney Punch")
    monkeypatch.setattr("random.choice", lambda choices: enemies.Goblin2)
    result = CombatResult(action="Shapeshift", actor=boss, target=boss)
    ShapeshiftEffect().apply(boss, boss, result)
    assert boss.name == "Goblin"
    assert {row["ability"] for row in boss.action_stack} >= {"Mirror Image", "Goblin Punch"}
    assert boss.health.current == 91
    assert boss.health.max == 285
    assert boss.mana.current == 70
    assert boss.experience == 500
    assert boss.gold == 600
    assert "Kidney Punch" in boss._used_single_use_abilities
    assert isinstance(boss.spellbook["Skills"]["Shapeshift"], type(abilities.Shapeshift()))
    suppress_shapeshifting(boss)
    assert boss.name == "Barghest"
    assert boss.action_stack is original_stack
    assert boss.health.current == 91
    assert "Kidney Punch" in boss._used_single_use_abilities
