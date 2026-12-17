"""Loose Ends requires recovered locks, with durable one-chest-one-lock rewards."""

from copy import deepcopy

import pytest

from src.core import items, map_tiles, quest_progress
from src.core.data.data_loader import get_quests
from src.core.save_system import PlayerDataSerializer, TileStateSerializer
from tests.test_framework import TestGameState


def player_with_quest():
    player = TestGameState.create_player(class_name="Mage", level=14)
    player.quest_dict["Side"]["Loose Ends"] = deepcopy(
        get_quests()["Mara Vale"]["Side"]["14"]["Loose Ends"]
    )
    return player


@pytest.mark.parametrize("constructor", [map_tiles.LockedChestRoom, map_tiles.LockedChestRoom2])
def test_five_distinct_opened_chests_complete_quest_and_keys_do_not(constructor):
    player = player_with_quest()
    player.modify_inventory(items.Key(), num=5, quest=True)
    quest_progress.sync_collection_progress(player)
    quest = player.quest_dict["Side"]["Loose Ends"]
    assert not quest["Completed"]
    assert quest["Collected"] == 0
    for index in range(5):
        tile = constructor(index, 1, 1)
        assert tile.recover_lock(player) is None
        tile.locked = False
        assert tile.recover_lock(player) is None
        tile.open = True
        assert isinstance(tile.recover_lock(player), items.ChestLock)
        assert tile.recover_lock(player) is None
        assert quest["Collected"] == index + 1
    assert quest["Completed"]
    assert len(player.special_inventory["Chest Lock"]) == 5
    assert len(player.inventory["Key"]) == 5


def test_lock_reward_and_item_identity_survive_save_reload():
    player = player_with_quest()
    tile = map_tiles.LockedChestRoom(1, 1, 1)
    tile.open = True
    tile.recover_lock(player)
    states = TileStateSerializer.serialize_tile_state({(1, 1, 1): tile})
    restored_tile = map_tiles.LockedChestRoom(1, 1, 1)
    TileStateSerializer.restore_tile_state({(1, 1, 1): restored_tile}, states)
    restored_player = PlayerDataSerializer.deserialize(
        PlayerDataSerializer.serialize(player), skip_tiles=True
    )
    assert restored_tile.recover_lock(restored_player) is None
    assert len(restored_player.special_inventory["Chest Lock"]) == 1
    assert isinstance(restored_player.special_inventory["Chest Lock"][0], items.ChestLock)


def test_previously_opened_version_two_chest_can_recover_one_lock():
    player = player_with_quest()
    tile = map_tiles.LockedChestRoom(1, 1, 1)
    TileStateSerializer.restore_tile_state({(1, 1, 1): tile}, {"(1, 1, 1)": {"open": True}})
    assert isinstance(tile.recover_lock(player), items.ChestLock)
    assert tile.recover_lock(player) is None


@pytest.mark.parametrize("completed", [False, True])
def test_unturned_old_key_contract_is_refreshed_without_credit_for_shop_keys(completed):
    player = player_with_quest()
    quest = player.quest_dict["Side"]["Loose Ends"]
    quest.update(
        What="Key", Completed=completed, Collected=5, **{"Requires Access": "material:key"}
    )
    player.modify_inventory(items.Key(), num=5)
    quest_progress.sync_collection_progress(player)
    assert quest["What"] == "ChestLock" and quest["Collected"] == 0
    assert not quest["Completed"]
    assert "chest" in quest["Help Text"]
    assert len(player.inventory["Key"]) == 5


def test_turned_in_legacy_quest_keeps_history():
    player = player_with_quest()
    quest = player.quest_dict["Side"]["Loose Ends"]
    quest.update(What="Key", Completed=True, Collected=5, **{"Turned In": True})
    before = deepcopy(quest)
    quest_progress.refresh_collection_contracts(player)
    assert quest == before
