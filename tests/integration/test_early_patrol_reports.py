"""Early authored progression through actual records, quest offers and settlements."""

import json
from types import SimpleNamespace

import pytest

from src.core import map_tiles, opening_story, quest_progress
from src.core.progression import award_experience, cumulative_experience_for_level
from src.core.save_system import PlayerDataSerializer
from src.ui_pygame.gui import quest_manager
from tools import campaign_progression as campaign
from tools.campaign_resources import route_path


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


def reload_player(player):
    return PlayerDataSerializer.deserialize(
        json.loads(json.dumps(PlayerDataSerializer.serialize(player)))
    )


def read(player, pos):
    player.change_location(*pos)
    tile = player.world_dict[pos]
    assert isinstance(tile, map_tiles.PatrolEvidenceTile)
    tile.visited = True
    assert tile.special_text(SimpleNamespace(player_char=player))
    assert not tile.special_text(SimpleNamespace(player_char=player))
    quest_progress.record_location(player, pos)


@pytest.mark.parametrize("name", campaign.PATROL_REPORTS)
@pytest.mark.parametrize("discover_first", (False, True))
def test_patrol_reports_reachable_and_settle_once(name, discover_first, monkeypatch):
    player = campaign.new_player("Warrior")
    q = campaign.quest_catalog()[name]
    # Production offer checks use the opening ledger and real first relic/access.
    assert not quest_progress.can_offer_authored_quest(player, name, q)
    quest_progress.ensure_uncertain_reports_quest(player)
    opening_story.record_ledger_review(player.main_story)
    positions = [tuple(stage["Target Position"]) for stage in q["Stages"].values()]
    floor = positions[0][2]
    start = (5, 10, 1) if floor == 1 else (3, 0, 2)
    if floor == 2:
        assert not quest_progress.can_offer_authored_quest(player, name, q)
        assert quest_progress.collect_relic(player, 1, triangulus_answer="Deeds").collected
        player.change_location(*start)
        quest_progress.record_location(player, start)
    player.to_town()
    if name == "The Broken Patrol Line":
        assert not quest_progress.can_offer_authored_quest(player, name, q)
        award_experience(player, cumulative_experience_for_level(10))
    assert quest_progress.can_offer_authored_quest(player, name, q)
    for pos in positions:
        # Every record can be reached before any boss or locked door is cleared.
        assert route_path(player.world_dict, start, pos, floor, player)
    if not discover_first:
        assert manager_for(player, monkeypatch)._offer("Sergeant", name, q, "Progression")
        assert not manager_for(player, monkeypatch).turn_in_completed_quest(name, "Progression")
    # Reveal alone is insufficient. Reverse discovery order and persist midway.
    player.world_dict[positions[0]].near = True
    assert not quest_progress.sync_prior_location_progress(player)
    for pos in reversed(positions[1:]):
        read(player, pos)
    player = reload_player(player)
    read(player, positions[0])
    player.to_town()
    manager = manager_for(player, monkeypatch)
    if discover_first:
        assert manager._offer("Sergeant", name, q, "Progression")
    assert player.quest_dict["Progression"][name]["Completed"]
    if name == "A Lantern Kept Lit":
        player.quest_dict["Progression"][name]["Experience"] = 2100  # Pending old-save reward.
    xp, gold = player.progression.total_xp, player.gold
    assert manager.turn_in_completed_quest(name, "Progression", show_end_text=False)
    assert player.progression.total_xp == xp + q["Experience"]
    assert player.gold == gold + q["Reward Number"]
    player = reload_player(player)
    assert player.world_dict[positions[0]].read
    assert not manager_for(player, monkeypatch).turn_in_completed_quest(name, "Progression")
    assert player.progression.total_xp == xp + q["Experience"]
    assert player.gold == gold + q["Reward Number"]
