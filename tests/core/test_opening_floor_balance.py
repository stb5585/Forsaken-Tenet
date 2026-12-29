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


def test_shop_stock_tiers_follow_durable_story_checkpoints():
    player = TestGameState.create_player(level=1)
    assert town_services.shop_stock_tier(player) == 0
    player.level.level = 50
    assert town_services.shop_stock_tier(player) == 0
    player.level.level = 1
    player.quest_dict["Progression"]["The Butcher"] = {"Turned In": True}
    assert town_services.shop_stock_tier(player) == 1
    player.quest_dict["Main"]["Uncertain Reports"] = {"Turned In": True}
    assert town_services.shop_stock_tier(player) == 2
    player.quest_dict["Main"]["The Holy Relics"] = {"Quadrata Recovered": True}
    assert town_services.shop_stock_tier(player) == 3
    player.main_story["hexagonum_report_seen"] = True
    assert town_services.shop_stock_tier(player) == 4
    player.main_story["luna_report_seen"] = True
    assert town_services.shop_stock_tier(player) == 5
