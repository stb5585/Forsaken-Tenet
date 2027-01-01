"""Exercise the survey station's authored route, quest and current save."""

import pytest

from src.core import map_tiles, quest_access, quest_progress
from src.core.constants import (
    SURVEY_CORRECTED_MARKER,
    SURVEY_ENTRANCE,
    SURVEY_EXIT,
    SURVEY_LEDGER,
    SURVEY_LEVEL,
    SURVEY_OLD_MARKER,
    SURVEY_QUEST,
    dungeon_depth,
)
from src.core.data.data_loader import get_quests
from tests.integration.test_watchpost import manager_for, reachable, reload_player, stand
from tools.campaign_progression import new_player


@pytest.mark.parametrize("discover_first", [False, True])
def test_survey_station_detour_and_settlement(monkeypatch, discover_first):
    player = new_player("Warrior")
    definition = get_quests()["Sergeant"]["Side"]["19"][SURVEY_QUEST]
    assert not quest_progress.can_offer_authored_quest(player, SURVEY_QUEST, definition)
    stand(player, (0, 0, 5))
    assert quest_progress.can_offer_authored_quest(player, SURVEY_QUEST, definition)
    control = reload_player(player)
    assert SURVEY_ENTRANCE in reachable(player.world_dict, (0, 0, 5))
    assert {SURVEY_LEDGER, SURVEY_CORRECTED_MARKER, SURVEY_OLD_MARKER} <= reachable(
        player.world_dict, SURVEY_EXIT
    )
    assert dungeon_depth(SURVEY_LEVEL) == 5
    assert all(
        not isinstance(
            tile,
            (map_tiles.CavePath0, map_tiles.CavePath1, map_tiles.CavePath2, map_tiles.BossRoom),
        )
        and not getattr(tile, "trap_type", None)
        for pos, tile in player.world_dict.items()
        if pos[2] == SURVEY_LEVEL
    )
    if not discover_first:
        assert manager_for(player, monkeypatch)._offer("Sergeant", SURVEY_QUEST, definition, "Side")

    entrance = stand(player, SURVEY_ENTRANCE)
    assert entrance.traverse(player)
    assert player.facing == "north"
    marker = stand(player, SURVEY_CORRECTED_MARKER)
    assert not marker.special_text(None)
    assert "Read the ledger first" in marker.inspect_record(player)
    assert not marker.read
    assert not quest_progress.record_location(player, SURVEY_CORRECTED_MARKER)
    assert "paired chisel marks" in stand(player, SURVEY_LEDGER).inspect_record(player)
    quest_progress.record_location(player, SURVEY_LEDGER)

    player = reload_player(player)
    assert player.location_z == SURVEY_LEVEL
    assert player.world_dict[SURVEY_LEDGER].read
    assert "fresh survey plate" in stand(player, SURVEY_CORRECTED_MARKER).inspect_record(player)
    quest_progress.record_location(player, SURVEY_CORRECTED_MARKER)
    assert stand(player, SURVEY_EXIT).traverse(player)
    assert (player.location_x, player.location_y, player.location_z) == SURVEY_ENTRANCE
    assert player.facing == "east"
    assert not quest_access.has_access(player, "floor_6_route")

    player.to_town()
    control.to_town()
    manager = manager_for(player, monkeypatch)
    if discover_first:
        assert manager._offer("Sergeant", SURVEY_QUEST, definition, "Side")
    assert player.quest_dict["Side"][SURVEY_QUEST]["Completed"]
    assert manager.turn_in_completed_quest(SURVEY_QUEST, "Side")
    assert player.progression.total_xp == control.progression.total_xp + 2500
    assert player.gold == control.gold
    potion = "Great Health Potion"
    assert len(player.inventory[potion]) == len(control.inventory.get(potion, ())) + 1
    player = reload_player(player)
    assert not manager_for(player, monkeypatch).turn_in_completed_quest(SURVEY_QUEST, "Side")
    assert player.progression.total_xp == control.progression.total_xp + 2500
