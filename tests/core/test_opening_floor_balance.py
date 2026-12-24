"""Opening-tier reward, pressure and supply boundaries."""

import pytest

from src.core import abilities, enemies, items, town_services
from tests.test_framework import TestGameState


@pytest.mark.parametrize(
    "factory,minimum,maximum",
    [
        (enemies.GreenSlime, 28, 38),
        (enemies.GiantRat, 25, 35),
        (enemies.Goblin, 28, 38),
        (enemies.Bandit, 30, 40),
        (enemies.Skeleton, 30, 42),
        (enemies.Scarecrow, 30, 42),
    ],
)
def test_entry_band_earns_at_least_one_level_of_initial_xp(factory, minimum, maximum):
    for _ in range(4):
        assert minimum <= factory().experience <= maximum


def test_first_boss_preserves_rewards_and_shared_weapon_skill():
    minotaur = enemies.Minotaur()
    assert minotaur.health.max == 100
    assert minotaur.experience == 250
    assert minotaur.gold == 200
    assert minotaur.equipment["Weapon"].damage == 14
    assert items.Broadaxe().damage == 30
    assert abilities.Charge().dmg_mod == 2.5
    assert abilities.MortalStrike().dmg_mod == 1.5


def test_toad_retains_leap_without_unavoidable_kidney_punch_opening():
    toad = enemies.BattleToad()
    assert set(toad.spellbook["Skills"]) == {"Jump"}
    assert toad.single_use_abilities == {"Jump"}
    assert items.BrassKnuckles().damage == 12
    assert abilities.Jump().dmg_mod == 2.0


def test_blacksmith_opens_with_magic_shop_at_level_three():
    player = TestGameState.create_player(level=2)
    assert not town_services.blacksmith_is_open(player)
    assert not town_services.magic_shop_is_open(player)
    player.level.level = 3
    assert town_services.blacksmith_is_open(player)
    assert town_services.magic_shop_is_open(player)
    assert not town_services.jeweler_is_open(player)
    assert not town_services.thieves_guild_is_open(player)
