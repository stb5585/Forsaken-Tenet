"""Optional middle-floor instances: reachability, persistent evidence and settlements."""

import json
from collections import deque
from types import SimpleNamespace

import pytest

from src.core import map_tiles, quest_access, quest_progress
from src.core.combat.battle_engine import BattleEngine
from src.core.constants import (
    CONSERVATORY_ENTRANCE,
    CONSERVATORY_EXIT,
    CONSERVATORY_GUARDS,
    CONSERVATORY_RECORDS,
    FOUNDRY_ENTRANCE,
    FOUNDRY_EXIT,
    FOUNDRY_GUARDS,
    FOUNDRY_RECORDS,
    FOUNDRY_RELEASE,
    dungeon_depth,
)
from src.core.data.data_loader import get_quests
from src.core.progression import award_experience, cumulative_experience_for_level
from src.core.save_system import PlayerDataSerializer
from src.ui_pygame.gui import quest_manager
from src.ui_pygame.gui.dungeon_hud import DungeonHUD
from tools import campaign_progression as campaign
from tools import campaign_resources as resources
from tools import floor_three_readiness as readiness

AREAS = (
    (
        CONSERVATORY_ENTRANCE,
        CONSERVATORY_EXIT,
        CONSERVATORY_GUARDS,
        CONSERVATORY_RECORDS,
        "Hollow Conservatory",
        "Seraphine Voss",
        "32",
        campaign.CONSERVATORY_QUEST,
        11500,
    ),
    (
        FOUNDRY_ENTRANCE,
        FOUNDRY_EXIT,
        FOUNDRY_GUARDS,
        (*FOUNDRY_RECORDS, FOUNDRY_RELEASE),
        "Silent Foundry",
        "Griswold",
        "42",
        campaign.FOUNDRY_QUEST,
        19000,
    ),
)


def reachable(world, start, blocked=()):
    found = {start}
    queue = deque([start])
    while queue:
        x, y, z = queue.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            pos = (x + dx, y + dy, z)
            tile = world.get(pos)
            if (
                pos not in found
                and pos not in blocked
                and getattr(tile, "enter", False)
                and not isinstance(tile, (map_tiles.LockedDoor, map_tiles.FakeWall))
            ):
                found.add(pos)
                queue.append(pos)
    return found


def stand(player, pos):
    player.location_x, player.location_y, player.location_z = pos
    tile = player.world_dict[pos]
    tile.visited = True
    return tile


def reload(player):
    return PlayerDataSerializer.deserialize(
        json.loads(json.dumps(PlayerDataSerializer.serialize(player)))
    )


def manager(player, monkeypatch):
    monkeypatch.setattr(
        quest_manager, "LevelUpScreen", lambda *_: SimpleNamespace(show_level_up=lambda *_: None)
    )
    return quest_manager.QuestManager(
        SimpleNamespace(screen=None),
        player,
        quest_text_renderer=lambda _: None,
        quest_choice_renderer=lambda *_: 0,
    )


@pytest.mark.parametrize("area", AREAS)
def test_instance_topology_and_return(area):
    entrance, exit_, guards, records, label, *_ = area
    player = campaign.new_player("Warrior")
    world = player.world_dict
    starts = ((0, 12, 3), (6, 14, 3)) if entrance[2] == 3 else ((10, 0, 4),)
    bosses = {pos for pos, tile in world.items() if isinstance(tile, map_tiles.BossRoom)}
    for start in starts:
        assert entrance in reachable(world, start, bosses)
    assert set(records) <= reachable(world, exit_)
    assert records[0] in reachable(world, exit_, guards)
    assert records[1] not in reachable(world, exit_, guards)
    assert records[-1] not in reachable(world, exit_, (guards[1],))
    assert all(
        not isinstance(
            tile,
            (
                map_tiles.CavePath0,
                map_tiles.CavePath1,
                map_tiles.CavePath2,
                map_tiles.StairsDown,
                map_tiles.StairsUp,
            ),
        )
        for pos, tile in world.items()
        if pos[2] == exit_[2]
    )
    assert not world[entrance].traverse(player)
    stand(player, entrance)
    assert resources.route_path(world, entrance, exit_, entrance[2], player) == [exit_]
    assert world[entrance].traverse(player)
    assert DungeonHUD.location_label(player) == label
    assert dungeon_depth(exit_[2]) == entrance[2]
    assert not quest_access.has_access(player, f"floor_{entrance[2]+1}_route")
    player = reload(player)
    assert player.world_dict[exit_].traverse(player)
    assert resources.position(player) == entrance
    assert not player.world_dict[(0, 2, 4)].defeated  # Iron Golem unchanged


def defeat(player, pos):
    tile = stand(player, pos)
    tile.generate_enemy()
    engine = BattleEngine(player, tile.enemy, tile)
    engine.start_battle()
    tile.enemy.health.current = 0
    assert engine.end_battle().result == "victory"
    assert tile.defeated


@pytest.mark.parametrize("area", AREAS)
@pytest.mark.parametrize("discover_first", (False, True))
def test_evidence_requires_inspection_and_actual_guard_victories(area, discover_first, monkeypatch):
    entrance, _, guards, records, _, giver, group, name, xp = area
    player = campaign.new_player("Warrior")
    award_experience(player, cumulative_experience_for_level(35))
    definition = get_quests()[giver]["Side"][group][name]
    assert not quest_progress.can_offer_authored_quest(player, name, definition)
    stand(player, entrance)
    assert quest_progress.can_offer_authored_quest(player, name, definition)
    if not discover_first:
        assert manager(player, monkeypatch)._offer(giver, name, definition, "Side")
    # Previously seen/visited terrain is not evidence, even with a quest.
    final = stand(player, records[-1])
    game = SimpleNamespace(player_char=player)
    final.special_text(game)
    if isinstance(final, map_tiles.FoundryReleaseTile):
        final.release(player)
    assert not final.read
    quest_progress.record_location(player, records[-1])
    if not discover_first:
        assert not player.quest_dict["Side"][name]["Completed"]
    first = stand(player, records[0])
    quest_progress.record_location(player, records[0])
    if not discover_first:
        assert player.quest_dict["Side"][name]["Stage"] == definition["Stage"]
    assert first.special_text(game)
    assert not first.special_text(game)
    quest_progress.record_location(player, records[0])
    defeat(player, guards[0])
    player = reload(player)
    game = SimpleNamespace(player_char=player)
    assert player.world_dict[guards[0]].defeated
    middle = stand(player, records[1])
    assert middle.special_text(game)
    quest_progress.record_location(player, records[1])
    defeat(player, guards[1])
    final = stand(player, records[-1])
    if isinstance(final, map_tiles.FoundryReleaseTile):
        assert not final.special_text(game)
        assert not final.read
        quest_progress.record_location(player, records[-1])
        if not discover_first:
            assert not player.quest_dict["Side"][name]["Completed"]
        assert "free to stop" in final.release(player)
        assert "at rest" in final.release(player)
    else:
        assert final.special_text(game)
    quest_progress.record_location(player, records[-1])
    player = reload(player)
    assert all(player.world_dict[pos].read for pos in records)
    player.to_town()
    mgr = manager(player, monkeypatch)
    if discover_first:
        assert mgr._offer(giver, name, definition, "Side")
    assert player.quest_dict["Side"][name]["Completed"]
    before = player.progression.total_xp
    reward = definition["Reward"][0]
    item_name = reward().name
    count = len(player.inventory.get(item_name, []))
    assert mgr.turn_in_completed_quest(name, "Side")
    assert player.progression.total_xp == before + xp
    assert len(player.inventory[item_name]) == count + definition["Reward Number"]
    player = reload(player)
    assert not manager(player, monkeypatch).turn_in_completed_quest(name, "Side")
    assert player.progression.total_xp == before + xp


@pytest.mark.parametrize("pos", (*CONSERVATORY_GUARDS, *FOUNDRY_GUARDS))
def test_instance_guard_species_kill_cannot_clear_room_after_reload_and_flee(pos):
    player = campaign.new_player("Warrior")
    award_experience(player, cumulative_experience_for_level(35))
    tile = player.world_dict[pos]
    enemy = tile.enemy()
    # A separate ambient encounter of the same species must not clear this room.
    player.kill_dict.setdefault(enemy.enemy_typ, {})[enemy.name] = 1
    player = reload(player)
    tile = stand(player, pos)
    assert not tile.defeated
    tile.generate_enemy()
    assert tile.enemy.is_alive()
    engine = BattleEngine(player, tile.enemy, tile)
    engine.start_battle()
    engine.flee = True
    assert engine.end_battle().result == "flee"
    player.previous_location = None
    tile.retreat(player)
    dx, dy = tile.safe_approach
    assert resources.position(player) == (pos[0] + dx, pos[1] + dy, pos[2])
    assert player.world_dict[resources.position(player)].enter
    player = reload(player)
    assert not player.world_dict[pos].defeated
    tile = stand(player, pos)
    tile.generate_enemy()
    engine = BattleEngine(player, tile.enemy, tile)
    engine.start_battle()
    player.health.current = 0
    assert engine.end_battle().result == "defeat"
    assert player.in_town()
    assert not tile.defeated


def test_named_optional_budget_includes_expansion_without_jester():
    route = ("Warrior", "Weapon Master", "Grandmaster of Arms")
    old = {r["enemy"]: r for r in readiness.budget(route, "optional", 42)}
    new = {
        r["enemy"]: r
        for r in readiness.budget(route, "optional", 42, expansion=True, skip_jester=True)
    }
    assert new["Wendigo"]["xp"] >= old["Wendigo"]["xp"] + 11500
    assert not new["Jester"]["included"]
    assert campaign.FOUNDRY_QUEST in new["Iron Golem"]["income_since_nightmare"]
    assert "No Laughing Matter" not in new["Iron Golem"]["income_since_nightmare"]
    assert new["Iron Golem"]["gap"] <= 250


def test_behemoth_death_meteor_uses_typed_ability_result(monkeypatch):
    """Regression reached by deeper earned-resource runs after the Iron Golem."""
    from src.core import enemies
    from src.core.enemies import endgame

    player = campaign.new_player("Warrior")
    award_experience(player, cumulative_experience_for_level(60))
    enemy = enemies.Behemoth()
    enemy.health.current = 0
    monkeypatch.setattr(endgame.random, "randint", lambda low, high: low)
    result = enemy.special_effects(player)
    assert isinstance(result, str)
    assert "unleashes a powerful attack" in result
    assert "damages" in result
