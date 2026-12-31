"""Bounded exploration for the earned-campaign resource profiler."""

from types import SimpleNamespace

from src.core import map_tiles, quest_progress
from tools.profile_earned_campaign_memory import explore_before_patrol

PATROL = "The Broken Patrol Line"


def test_exploration_stops_at_patrol_eligibility(monkeypatch):
    definition = object()
    run = SimpleNamespace(quest_types={PATROL: (None, definition)}, travel_steps=0)
    run.player = object()
    visits = []
    rests = []

    def offer(player, name, quest):
        assert (player, name, quest) == (run.player, PATROL, definition)
        return run.travel_steps >= 1

    def explore(floor, terrain, count):
        visits.append((floor, terrain, count))
        run.travel_steps += 1

    monkeypatch.setattr(quest_progress, "can_offer_authored_quest", offer)
    run.explore = explore
    run.town = rests.append

    explore_before_patrol(run, PATROL, "next encounter")

    assert visits == [(1, map_tiles.CavePath0, 4)]
    assert rests == ["next encounter"]


def test_exploration_bounds_reachable_terrain_and_skips_rest_without_travel(monkeypatch):
    run = SimpleNamespace(quest_types={PATROL: (None, object())}, player=object(), travel_steps=0)
    visits = []
    rests = []

    def explore(floor, terrain, count):
        visits.append((floor, terrain, count))
        if terrain is not map_tiles.CavePath1:
            run.travel_steps += 1

    monkeypatch.setattr(quest_progress, "can_offer_authored_quest", lambda *args: False)
    run.explore = explore
    run.town = rests.append

    explore_before_patrol(run, PATROL, "next encounter")

    assert visits == (
        [(1, map_tiles.CavePath0, 4)] * 6
        + [(1, map_tiles.CavePath1, 4)]
        + [(1, map_tiles.CavePath2, 4)] * 6
    )
    assert rests == ["next encounter"] * 12
