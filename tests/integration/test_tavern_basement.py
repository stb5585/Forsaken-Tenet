"""Rat Trap unlock, basement traversal, and persistent Rat King proof."""

from copy import deepcopy
from types import SimpleNamespace

from src.core import enemies, items, quest_progress
from src.core.combat.battle_engine import BattleEngine
from src.core.constants import (
    BASEMENT_BREACH,
    BASEMENT_LEVEL,
    BASEMENT_QUEST,
    BASEMENT_STAIRS,
    BASEMENT_TUNNEL_ENTRY,
    dungeon_depth,
)
from src.core.map_tiles import BasementTunnel, RatKingBossRoom
from src.ui_pygame.gui import quest_manager
from tools import campaign_progression as campaign
from tools.campaign_resources import route_path

from .test_early_patrol_reports import manager_for, reload_player


def test_rat_trap_follow_up_boss_and_trophy_settle_once(monkeypatch):
    player = campaign.new_player("Warrior")
    catalog = campaign.quest_catalog()
    assert not quest_progress.can_offer_authored_quest(
        player, BASEMENT_QUEST, catalog[BASEMENT_QUEST]
    )
    scenes = []
    monkeypatch.setattr(
        quest_manager,
        "StorySceneScreen",
        lambda *_args, **_kwargs: SimpleNamespace(show_dialogue=scenes.append),
    )
    player.quest_dict["Side"]["Rat Trap"] = deepcopy(catalog["Rat Trap"])
    for _ in range(6):
        tail = items.RatTail()
        player.modify_inventory(tail)
        player.quests(item=tail)
    quest_progress.refresh_collection_contracts(player)
    assert manager_for(player, monkeypatch).turn_in_completed_quest("Rat Trap", "Side")
    assert len(scenes) == 1 and scenes[0][1].speaker == "Kitchen hand"
    assert BASEMENT_QUEST in player.quest_dict["Side"]

    player.change_location(*BASEMENT_STAIRS)
    assert not player.in_town()
    assert dungeon_depth(player.location_z) == 0
    assert route_path(player.world_dict, BASEMENT_STAIRS, BASEMENT_BREACH, BASEMENT_LEVEL, player)
    player.change_location(*BASEMENT_BREACH)
    assert player.world_dict[BASEMENT_BREACH].traverse(player)
    assert (player.location_x, player.location_y, player.location_z) == BASEMENT_TUNNEL_ENTRY
    lair = next(pos for pos, tile in player.world_dict.items() if isinstance(tile, RatKingBossRoom))
    assert route_path(player.world_dict, BASEMENT_TUNNEL_ENTRY, lair, BASEMENT_LEVEL, player)

    player = reload_player(player)
    player.change_location(*lair)
    room = player.world_dict[lair]
    room.modify_player(SimpleNamespace(player_char=player))
    engine = BattleEngine(player, room.enemy, room)
    room.enemy.health.current = 0
    assert engine.end_battle().result == "victory"
    assert room.defeated
    assert len(player.special_inventory["Rat King's Head"]) == 1

    player = reload_player(player)
    room = player.world_dict[lair]
    room.modify_player(SimpleNamespace(player_char=player))
    assert room.defeated and room.enemy is None
    player.change_location(*BASEMENT_TUNNEL_ENTRY)
    assert player.world_dict[BASEMENT_TUNNEL_ENTRY].traverse(player)
    player.to_town()
    manager = manager_for(player, monkeypatch)
    assert manager.turn_in_completed_quest(BASEMENT_QUEST, "Side")
    assert not manager.turn_in_completed_quest(BASEMENT_QUEST, "Side")
    assert "Rat King's Head" not in player.special_inventory


def test_wererat_roll_is_limited_to_deeper_tunnels_and_level_seven(monkeypatch):
    from src.core.map_tiles import paths

    player = SimpleNamespace(player_level=lambda: 6)
    monkeypatch.setattr(paths.random, "random", lambda: 0.0)
    shallow = BasementTunnel(7, 1, BASEMENT_LEVEL)
    deep = BasementTunnel(7, 7, BASEMENT_LEVEL)
    deep.enter_combat(player)
    assert isinstance(deep.enemy, enemies.GiantRat)
    player.player_level = lambda: 7
    shallow.enter_combat(player)
    assert isinstance(shallow.enemy, enemies.GiantRat)
    deep.enter_combat(player)
    assert isinstance(deep.enemy, enemies.Wererat)
    assert deep.enemy.transform == []
