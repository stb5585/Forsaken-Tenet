"""Characterization coverage for the first relic boss's opening-floor tuning."""

from src.core.enemies import Barghest


def test_barghest_preserves_endurance_with_opening_floor_damage():
    """Keep Barghest's speed and damage inputs within its intended encounter band."""
    barghest = Barghest()

    assert barghest.stats.dex == 12
    assert barghest.stats.strength == 16
    assert barghest.combat.attack == 10
    assert barghest.combat.defense == 18
    assert barghest.health.max == 153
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
