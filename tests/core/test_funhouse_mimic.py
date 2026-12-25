"""Token Mimic abilities and scaling stay distinct from ordinary chest combat."""

import pytest

from src.core import enemies
from src.core.combat.combat_result import CombatResult
from src.core.effects.skills import LickEffect
from src.core.effects.special import SlotMachineEffect
from tests.test_framework import TestGameState
from tools.combat_readiness import seeded


@pytest.mark.parametrize("level,tier", [(35, 4), (45, 5), (52, 5), (99, 5)])
def test_token_mimic_has_bounded_tier_and_finite_special_attempts(level, tier):
    with seeded(42):
        mimic = enemies.Mimic(4, player_level=level, funhouse=True)
    assert mimic.level.pro_level == tier
    assert mimic.single_use_abilities == {"Lick", "Slot Machine", "Gold Toss"}
    target = TestGameState.create_player()
    with seeded(42):
        choices = [mimic.options(target, [], None)[1] for _ in range(100)]
    for special in mimic.single_use_abilities:
        assert choices.count(special) == 1
    mimic.effects(end=True)
    assert not mimic._used_single_use_abilities


def test_ordinary_mimic_scaling_and_intended_tier_stats_unchanged():
    with seeded(42):
        ordinary = enemies.Mimic(4, player_level=45)
    with seeded(42):
        token = enemies.Mimic(4, player_level=45, funhouse=True)
    assert ordinary.health.max == token.health.max
    assert ordinary.combat == token.combat
    assert ordinary.experience == token.experience
    assert ordinary.gold == token.gold
    assert not ordinary.single_use_abilities
    assert enemies.Mimic(4, player_level=99).level.pro_level == 10


@pytest.mark.parametrize(
    "status,duration", [("Doom", 6), ("Blind", 3), ("Silence", 3), ("Poison", 3)]
)
def test_token_lick_status_is_finite(monkeypatch, status, duration):
    monkeypatch.setattr("random.choice", lambda seq: status)
    monkeypatch.setattr("random.randint", lambda start, end: end)
    user = enemies.Mimic(4, player_level=45, funhouse=True)
    target = TestGameState.create_player(health=(400, 400))
    target.stats.con = 1
    result = CombatResult("Lick", hit=True)
    LickEffect().apply(user, target, result)
    assert target.status_effects[status].active
    assert target.status_effects[status].duration == duration
    if status == "Poison":
        assert target.status_effects[status].extra == 20
    target.status_effects[status].active = False
    ordinary = enemies.Mimic(4, player_level=45)
    LickEffect().apply(ordinary, target, CombatResult("Lick", hit=True))
    if status in {"Blind", "Silence"}:
        assert target.status_effects[status].duration == -1


@pytest.mark.parametrize("status,duration", [("Doom", 6), ("Blind", 3), ("Disarm", 3), ("DOT", 3)])
def test_token_slot_pair_caps_control_and_damage(monkeypatch, status, duration):
    target = TestGameState.create_player(health=(400, 400))
    user = enemies.Mimic(4, player_level=45, funhouse=True)
    monkeypatch.setattr("random.choice", lambda seq: status if status in seq else seq[0])
    monkeypatch.setattr("random.randint", lambda start, end: end)
    user.spellbook["Skills"]["Slot Machine"].use(
        user, target, slot_machine_callback=lambda *_: "AS,AD,9C"
    )
    effect = target.effect_handler(status)[status]
    assert effect.active and effect.duration == duration
    if status == "DOT":
        assert effect.extra == 32
