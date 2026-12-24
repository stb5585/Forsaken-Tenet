"""Existing floor-three optional objectives and their first-promotion contribution."""

import json
from collections import deque
from types import SimpleNamespace

import pytest

from src.core import items, map_tiles, quest_access, quest_progress
from src.core.constants import (
    GROTTO_CHANNEL,
    GROTTO_ENTRANCE,
    GROTTO_EXIT,
    GROTTO_LEVEL,
    GROTTO_POOL,
    dungeon_depth,
)
from src.core.data.data_loader import get_quests
from src.core.progression import award_experience, cumulative_experience_for_level
from src.core.save_system import PlayerDataSerializer
from src.ui_pygame.gui import quest_manager
from src.ui_pygame.gui.dungeon_hud import DungeonHUD
from tools import campaign_progression as progression


def manager_for(character, monkeypatch):
    monkeypatch.setattr(
        quest_manager,
        "LevelUpScreen",
        lambda *_args: SimpleNamespace(show_level_up=lambda *_: None),
    )
    return quest_manager.QuestManager(
        SimpleNamespace(screen=None),
        character,
        quest_text_renderer=lambda _text: None,
        quest_choice_renderer=lambda _prompt, _options: 0,
    )


@pytest.mark.parametrize(
    "giver,group,name",
    [
        ("Seraphine Voss", "16", "The Spring's Reflection"),
        ("Mara Vale", "22", "A Breath Between Stones"),
    ],
)
def test_existing_floor_three_location_quests_credit_actual_preoffer_visit(
    monkeypatch, giver, group, name
):
    definition = get_quests()[giver]["Side"][group][name]
    position = tuple(definition["Target Position"])
    player = progression.new_player("Warrior")
    award_experience(player, cumulative_experience_for_level(20))
    assert not quest_progress.can_offer_authored_quest(player, name, definition)
    # Access before discovery; map reveal alone does not count as a visit.
    player.location_x, player.location_y, player.location_z = (0, 12, 3)
    player.world_dict[position].near = True
    assert quest_progress.can_offer_authored_quest(player, name, definition)

    assert manager_for(player, monkeypatch)._offer(giver, name, definition, "Side")
    assert not player.quest_dict["Side"][name]["Completed"]
    assert quest_progress.sync_prior_location_progress(player) == ""

    # Verify discovery before acceptance independently, including persisted evidence.
    other = progression.new_player("Warrior")
    award_experience(other, cumulative_experience_for_level(20))
    other.location_x, other.location_y, other.location_z = position
    other.world_dict[position].visited = True
    other.to_town()
    other = PlayerDataSerializer.deserialize(
        json.loads(json.dumps(PlayerDataSerializer.serialize(other)))
    )
    manager = manager_for(other, monkeypatch)
    assert manager._offer(giver, name, definition, "Side")
    assert other.quest_dict["Side"][name]["Completed"]
    xp = other.progression.total_xp
    assert manager.turn_in_completed_quest(name, "Side")
    assert not manager.turn_in_completed_quest(name, "Side")
    assert other.progression.total_xp == xp + definition["Experience"]


def test_spring_profile_counts_existing_rewards_once_and_preserves_earlier_checkpoints():
    route = ("Warrior", "Weapon Master", "Grandmaster of Arms")
    baseline = progression.project(route, "watchpost", 1337)
    spring = progression.project(route, "spring", 1337)
    arrival_index = next(
        i
        for i, c in enumerate(baseline["checkpoints"])
        if c["floor"] == 3 and c["checkpoint"] == "arrival"
    )
    assert (
        baseline["checkpoints"][: arrival_index + 1] == spring["checkpoints"][: arrival_index + 1]
    )
    settlements = [
        reward
        for checkpoint in spring["checkpoints"]
        for bucket in ("preceding_income", "assumed_victory_income")
        for reward in checkpoint.get(bucket, [])
        if reward["source"] in progression.SPRING_QUESTS
    ]
    assert {r["source"] for r in settlements} == set(progression.SPRING_QUESTS)
    assert len(settlements) == 3
    assert sum(r["xp"] for r in settlements) == 9450
    assert sum(r["base_gold"] for r in settlements) == 3500
    checkpoint = next(
        c for c in spring["checkpoints"] if c["floor"] == 4 and c["checkpoint"] == "arrival"
    )
    earlier = next(
        c for c in baseline["checkpoints"] if c["floor"] == 4 and c["checkpoint"] == "arrival"
    )
    assert checkpoint["level"] > earlier["level"]
    # Local danger tiers reduce ordinary projected XP. The profile must
    # honor the real promotion gate, not grant it at a fixed story beat.
    if checkpoint["level"] < 30:
        assert checkpoint["class"] == "Warrior"
        assert "Requires level 30" in checkpoint["promotion_blocker"]
    else:
        assert checkpoint["class"] == "Weapon Master"


def test_transition_probes_do_not_change_assumed_success_income(monkeypatch):
    route = ("Mage", "Sorcerer", "Wizard")
    baseline = progression.project(route, "spring", 42)

    def failed_probe(*_args, **_kwargs):
        return {"won": False}

    monkeypatch.setattr(progression, "battle_probe", failed_probe)
    observed = progression.project(route, "spring", 42, transition_combat=True)
    probes = [
        c["checkpoint"] for c in observed["checkpoints"] if c.pop("combat_probe", None) is not None
    ]
    assert probes == ["Cockatrice", "Wendigo", "Mad Waitress", "Domingo"]
    assert observed == baseline


def test_spring_water_settlement_consumes_sample_and_rewards_once(monkeypatch):
    player = progression.new_player("Mage")
    award_experience(player, cumulative_experience_for_level(20))
    player.location_x, player.location_y, player.location_z = (4, 9, 3)
    definition = get_quests()["Alchemist"]["Side"]["45"]["Naivete"]
    assert quest_progress.can_offer_authored_quest(player, "Naivete", definition)
    manager = manager_for(player, monkeypatch)
    assert manager._offer("Alchemist", "Naivete", definition, "Side")
    assert len(player.special_inventory["Empty Vial"]) == 1
    assert not manager.turn_in_completed_quest("Naivete", "Side")
    # The runtime replay verifies the actual interaction producing this sample.
    player.modify_inventory(items.EmptyVial(), subtract=True, rare=True)
    player.modify_inventory(items.SpringWater(), rare=True)
    player.quest_dict["Side"]["Naivete"]["Completed"] = True
    player.to_town()
    xp = player.progression.total_xp
    assert manager.turn_in_completed_quest("Naivete", "Side")
    assert not manager.turn_in_completed_quest("Naivete", "Side")
    assert "Spring Water" not in player.special_inventory
    assert len(player.inventory["Elixir"]) == 3
    assert player.progression.total_xp == xp + 7500


def _grotto_player():
    player = progression.new_player("Warrior")
    award_experience(player, cumulative_experience_for_level(20))
    return player


def _visit(player, position):
    player.location_x, player.location_y, player.location_z = position
    tile = player.world_dict[position]
    tile.visited = True
    return tile


def _reload(player):
    return PlayerDataSerializer.deserialize(
        json.loads(json.dumps(PlayerDataSerializer.serialize(player)))
    )


def _grotto_definition():
    return get_quests()["Seraphine Voss"]["Side"]["18"][progression.GROTTO_QUEST]


def test_grotto_topology_pre_boss_and_no_spring_door_bypass():
    player = _grotto_player()
    world = player.world_dict

    def reachable(source):
        found = {source}
        queue = deque([source])
        while queue:
            x, y, z = queue.popleft()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                pos = (x + dx, y + dy, z)
                tile = world.get(pos)
                if (
                    pos not in found
                    and getattr(tile, "enter", False)
                    and not isinstance(tile, (map_tiles.BossRoom, map_tiles.LockedDoor))
                ):
                    found.add(pos)
                    queue.append(pos)
        return found

    for stairs in ((0, 12, 3), (6, 14, 3)):
        approach = reachable(stairs)
        assert GROTTO_ENTRANCE in approach
        assert (4, 9, 3) not in approach  # The original Spring is still locked.
    assert {GROTTO_POOL, GROTTO_CHANNEL} <= reachable(GROTTO_EXIT)
    assert all(
        not isinstance(
            tile,
            (map_tiles.CavePath0, map_tiles.CavePath1, map_tiles.CavePath2, map_tiles.BossRoom),
        )
        for pos, tile in world.items()
        if pos[2] == GROTTO_LEVEL
    )
    assert dungeon_depth(GROTTO_LEVEL) == 3
    assert not quest_access.has_access(player, "floor_3_route")


def test_grotto_passage_return_and_depth_are_independent_of_quest():
    player = _grotto_player()
    entrance = player.world_dict[GROTTO_ENTRANCE]
    assert not entrance.traverse(player)
    _visit(player, GROTTO_ENTRANCE)
    assert entrance.traverse(player)
    assert (player.location_x, player.location_y, player.location_z) == GROTTO_EXIT
    assert DungeonHUD.location_label(player) == "Rootbound Grotto"
    assert not quest_progress.has_reached_dungeon_floor(player, 4)
    assert not quest_access.has_access(player, "floor_4_route")
    player = _reload(player)
    assert player.world_dict[GROTTO_EXIT].traverse(player)
    assert (player.location_x, player.location_y, player.location_z) == GROTTO_ENTRANCE
    assert player.world_dict[(3, 7, 3)].locked
    assert player.world_dict[GROTTO_ENTRANCE].traverse(player)


@pytest.mark.parametrize("discover_first", (False, True))
def test_grotto_restoration_is_explicit_persistent_and_repeat_safe(monkeypatch, discover_first):
    player = _grotto_player()
    definition = _grotto_definition()
    name = progression.GROTTO_QUEST
    assert not quest_progress.can_offer_authored_quest(player, name, definition)
    _visit(player, (0, 12, 3))
    assert quest_progress.can_offer_authored_quest(player, name, definition)
    if not discover_first:
        manager = manager_for(player, monkeypatch)
        assert manager._offer("Seraphine Voss", name, definition, "Side")
        player.world_dict[GROTTO_POOL].near = True
        assert quest_progress.sync_prior_location_progress(player) == ""
        assert player.quest_dict["Side"][name]["Stage"] == "basin"

    # Even actually visiting the channel first gives no restoration credit.
    channel = _visit(player, GROTTO_CHANNEL)
    assert not channel.special_text(SimpleNamespace(player_char=player))
    quest_progress.record_location(player, GROTTO_CHANNEL)
    assert not channel.read

    pool = _visit(player, GROTTO_POOL)
    assert pool.special_text(SimpleNamespace(player_char=player))
    quest_progress.record_location(player, GROTTO_POOL)
    assert not channel.restore(player)
    if not discover_first:
        assert player.quest_dict["Side"][name]["Stage"] == "channel"
        assert not player.quest_dict["Side"][name]["Completed"]

    player = _reload(player)
    channel = _visit(player, GROTTO_CHANNEL)
    quest_progress.record_location(player, GROTTO_CHANNEL)
    if not discover_first:
        assert not player.quest_dict["Side"][name]["Completed"]
        assert not manager_for(player, monkeypatch).turn_in_completed_quest(name, "Side")
    assert "shift the loose stones" in channel.restore(player)
    quest_progress.record_location(player, GROTTO_CHANNEL)
    assert "already clear" in channel.restore(player)
    player = _reload(player)
    assert player.world_dict[GROTTO_CHANNEL].read
    assert "Water trickles" in player.world_dict[GROTTO_POOL].intro_text(
        SimpleNamespace(player_char=player)
    )
    player.to_town()
    manager = manager_for(player, monkeypatch)
    if discover_first:
        assert manager._offer("Seraphine Voss", name, definition, "Side")
    assert player.quest_dict["Side"][name]["Completed"]
    xp = player.progression.total_xp
    assert manager.turn_in_completed_quest(name, "Side")
    assert not manager.turn_in_completed_quest(name, "Side")
    assert player.progression.total_xp == xp + 2500
    assert len(player.inventory["Great Health Potion"]) == 2
    player = _reload(player)
    assert not manager_for(player, monkeypatch).turn_in_completed_quest(name, "Side")
    assert player.progression.total_xp == xp + 2500


def test_grotto_restoration_before_basin_discovery_uses_recovered_story(monkeypatch):
    player = _grotto_player()
    channel = _visit(player, GROTTO_CHANNEL)
    assert channel.restore(player)
    pool = _visit(player, GROTTO_POOL)
    assert "Water has returned" in pool.special_text(SimpleNamespace(player_char=player))
    player = _reload(player)
    player.to_town()
    manager = manager_for(player, monkeypatch)
    name = progression.GROTTO_QUEST
    assert manager._offer("Seraphine Voss", name, _grotto_definition(), "Side")
    assert player.quest_dict["Side"][name]["Completed"]


@pytest.mark.parametrize("profile,control", [("grotto", "watchpost"), ("spring-grotto", "spring")])
def test_grotto_projections_add_one_settlement_after_floor_three_arrival(profile, control):
    route = ("Warrior", "Weapon Master", "Grandmaster of Arms")
    baseline = progression.project(route, control, 42)
    expansion = progression.project(route, profile, 42)
    index = next(
        i
        for i, c in enumerate(baseline["checkpoints"])
        if c["floor"] == 3 and c["checkpoint"] == "arrival"
    )
    assert baseline["checkpoints"][: index + 1] == expansion["checkpoints"][: index + 1]
    rewards = [
        reward
        for c in expansion["checkpoints"]
        for key in ("preceding_income", "assumed_victory_income")
        for reward in c.get(key, [])
        if reward["source"] == progression.GROTTO_QUEST
    ]
    assert len(rewards) == 1
    assert rewards[0]["xp"] == 2500 and rewards[0]["reward_options"] == ["GreatHealthPotion"]
