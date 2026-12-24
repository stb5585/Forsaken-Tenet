"""Watchpost topology, current-save persistence, combat and quest settlement."""

import json
from collections import deque
from types import SimpleNamespace

import pytest

from src.core import map_tiles, quest_access, quest_progress
from src.core.combat.battle_engine import BattleEngine
from src.core.constants import WATCHPOST_ENTRANCE, WATCHPOST_EXIT, WATCHPOST_LEVEL, dungeon_depth
from src.core.data.data_loader import get_quests
from src.core.progression import award_experience
from src.core.save_system import PlayerDataSerializer
from src.ui_pygame.gui import quest_manager
from src.ui_pygame.gui.dungeon_hud import DungeonHUD
from tools.campaign_progression import WATCHPOST_QUEST, new_player, project

RECORDS = ((2, 2, WATCHPOST_LEVEL), (6, 2, WATCHPOST_LEVEL), (10, 2, WATCHPOST_LEVEL))
GUARDS = ((4, 4, WATCHPOST_LEVEL), (8, 4, WATCHPOST_LEVEL))


def reachable(world, source, excluded=()):
    """Follow traversable cardinal routes without opening locked doors."""
    found = {source}
    queue = deque([source])
    while queue:
        x, y, z = queue.popleft()
        for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            pos = (x + dx, y + dy, z)
            tile = world.get(pos)
            if (
                pos not in excluded
                and pos not in found
                and getattr(tile, "enter", False)
                and not getattr(tile, "locked", False)
            ):
                found.add(pos)
                queue.append(pos)
    return found


def stand(player, pos):
    player.location_x, player.location_y, player.location_z = pos
    tile = player.world_dict[pos]
    tile.visited = True
    return tile


def read_record(player, pos):
    tile = stand(player, pos)
    message = quest_progress.record_location(player, pos)
    assert tile.special_text(SimpleNamespace(player_char=player))
    assert not tile.special_text(SimpleNamespace(player_char=player))
    return message


def reload_player(player):
    # Exercise the production versioned serializer through JSON, not a deepcopy.
    return PlayerDataSerializer.deserialize(
        json.loads(json.dumps(PlayerDataSerializer.serialize(player)))
    )


def manager_for(player, monkeypatch):
    monkeypatch.setattr(
        quest_manager,
        "LevelUpScreen",
        lambda *_args: SimpleNamespace(show_level_up=lambda *_: None),
    )
    return quest_manager.QuestManager(
        SimpleNamespace(screen=None),
        player,
        quest_text_renderer=lambda _text: None,
        quest_choice_renderer=lambda _prompt, _options: 0,
    )


def definition():
    return get_quests()["Sergeant"]["Side"]["18"][WATCHPOST_QUEST]


def test_watchpost_is_reachable_before_bosses_and_cannot_bypass_guards():
    player = new_player("Warrior")
    world = player.world_dict
    reachable_floor_two = reachable(
        world,
        (3, 0, 2),
        {pos for pos, tile in world.items() if isinstance(tile, map_tiles.BossRoom)},
    )
    assert WATCHPOST_ENTRANCE in reachable_floor_two
    assert (3, 0, 2) in reachable_floor_two
    assert set(RECORDS) <= reachable(world, WATCHPOST_EXIT)
    assert RECORDS[0] in reachable(world, WATCHPOST_EXIT, GUARDS)
    assert RECORDS[1] not in reachable(world, WATCHPOST_EXIT, GUARDS)
    assert RECORDS[2] not in reachable(world, WATCHPOST_EXIT, (GUARDS[1],))
    assert not any(
        isinstance(t, (map_tiles.CavePath0, map_tiles.CavePath1, map_tiles.CavePath2))
        for pos, t in world.items()
        if pos[2] == WATCHPOST_LEVEL
    )
    assert dungeon_depth(WATCHPOST_LEVEL) == 2


def test_passage_is_reversible_after_reload_and_never_counts_as_deeper_floor():
    player = new_player("Warrior")
    entrance = player.world_dict[WATCHPOST_ENTRANCE]
    assert not entrance.traverse(player)
    stand(player, WATCHPOST_ENTRANCE)
    assert entrance.traverse(player)
    assert (player.location_x, player.location_y, player.location_z) == WATCHPOST_EXIT
    assert DungeonHUD.location_label(player) == "Abandoned Watchpost"
    assert not quest_progress.has_reached_dungeon_floor(player, 3)
    assert not quest_access.has_access(player, "floor_3_route")
    player = reload_player(player)
    assert player.world_dict[WATCHPOST_EXIT].traverse(player)
    assert (player.location_x, player.location_y, player.location_z) == WATCHPOST_ENTRANCE
    assert player.facing == "east"
    assert player.world_dict[WATCHPOST_ENTRANCE].traverse(player)


@pytest.mark.parametrize("discover_first", [False, True])
def test_staged_watchpost_quest_credit_and_one_time_reward(monkeypatch, discover_first):
    player = new_player("Mage")
    q = definition()
    assert not quest_progress.can_offer_authored_quest(player, WATCHPOST_QUEST, q)
    stand(player, (3, 1, 2))
    assert quest_progress.can_offer_authored_quest(player, WATCHPOST_QUEST, q)
    manager = manager_for(player, monkeypatch)
    if not discover_first:
        assert manager._offer("Sergeant", WATCHPOST_QUEST, q, "Side")
        assert player.quest_dict["Side"][WATCHPOST_QUEST]["Stage"] == "orders"
    # Revealed, but not visited record must not be credited.
    player.world_dict[RECORDS[0]].near = True
    assert quest_progress.sync_prior_location_progress(player) == ""
    # Exercise out-of-order evidence and a mid-investigation reload.
    read_record(player, RECORDS[1])
    player = reload_player(player)
    if not discover_first:
        assert player.quest_dict["Side"][WATCHPOST_QUEST]["Stage"] == "orders"
    read_record(player, RECORDS[0])
    if not discover_first:
        assert player.quest_dict["Side"][WATCHPOST_QUEST]["Stage"] == "archive"
    read_record(player, RECORDS[2])
    player.to_town()
    manager = manager_for(player, monkeypatch)
    if discover_first:
        assert manager._offer("Sergeant", WATCHPOST_QUEST, q, "Side")
    assert player.quest_dict["Side"][WATCHPOST_QUEST]["Completed"]
    xp, gold = player.progression.total_xp, player.gold
    assert manager.turn_in_completed_quest(WATCHPOST_QUEST, "Side")
    assert player.progression.total_xp == xp + 11200
    assert player.gold == gold + 2500
    player = reload_player(player)
    manager = manager_for(player, monkeypatch)
    assert not manager.turn_in_completed_quest(WATCHPOST_QUEST, "Side")
    assert player.progression.total_xp == xp + 11200
    assert player.gold == gold + 2500


@pytest.mark.parametrize("position", GUARDS)
def test_watchpost_fixed_encounters_survive_escape_and_defeat_but_not_victory(position):
    player = new_player("Warrior")
    award_experience(player, 4000)
    player.gold = 100000
    tile = stand(player, position)
    enemy = tile.enemy()
    tile.enemy = enemy
    engine = BattleEngine(player, enemy, tile)
    engine.start_battle()
    engine.flee = True
    assert engine.end_battle().result == "flee"
    assert not tile.defeated
    # Escape without a persisted approach falls back to the safe west tile.
    player.previous_location = None
    tile.retreat(player)
    assert (player.location_x, player.location_y, player.location_z) == (
        position[0] - 1,
        position[1],
        position[2],
    )
    stand(player, position)
    tile.generate_enemy()
    assert tile.enemy.is_alive()
    enemy = tile.enemy
    engine = BattleEngine(player, enemy, tile)
    engine.start_battle()
    player.health.current = 0
    assert engine.end_battle().result == "defeat"
    assert not tile.defeated
    assert player.in_town()
    # Resurrection is priced at floor two, not the map ID 10.
    assert player.gold >= 100000 - (player.level.level * player.level.pro_level * 200)
    player.health.current = player.health.max
    stand(player, position)
    enemy = tile.enemy
    engine = BattleEngine(player, enemy, tile)
    engine.start_battle()
    enemy.health.current = 0
    assert engine.end_battle().result == "victory"
    assert tile.defeated
    player = reload_player(player)
    tile = player.world_dict[position]
    assert tile.defeated
    assert tile.enemy is None
    tile.modify_player(SimpleNamespace(player_char=player))
    assert tile.enemy is None


def test_watchpost_profile_credits_only_one_authored_settlement():
    route = ("Warrior", "Weapon Master", "Grandmaster of Arms")
    exploration = project(route, "exploration", 1337)
    result = project(route, "watchpost", 1337)
    arrival = lambda data, floor: next(
        c for c in data["checkpoints"] if c["floor"] == floor and c["checkpoint"] == "arrival"
    )
    assert arrival(exploration, 2) == arrival(result, 2)
    assert arrival(result, 3)["xp"] - arrival(exploration, 3)["xp"] >= 11000
    # The absolute old arrival XP assumed next-floor danger enemies. Local
    # empowerment deliberately revises random XP; assert actual leveling
    # benefit and exact one-time settlement below instead.
    assert arrival(result, 3)["level"] > arrival(exploration, 3)["level"]
    rooms = [c for c in result["checkpoints"] if c.get("location") == "Abandoned Watchpost"]
    assert [c["enemy"] for c in rooms] == ["Zombie", "Twisted Dwarf"]
    assert (
        sum(
            r["xp"]
            for c in rooms
            for r in c["assumed_victory_income"]
            if r["source"] == WATCHPOST_QUEST
        )
        == 11200
    )
