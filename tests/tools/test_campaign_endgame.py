"""Endgame route regressions: fixtures prove mechanics, not earned combat readiness."""

import random

import pytest

from src.core import enemies, items, main_story, map_tiles, quest_progress
from src.core.combat.battle_engine import BattleEngine
from src.core.combat.encounter import CombatEncounter
from tests.campaign_helpers import reach_final_threshold
from tools import campaign_endgame as endgame
from tools import campaign_resources as resources
from tools import combat_readiness as readiness
from tools.analytics.simulation_runner import run_battle
from tools.mid_campaign_readiness import linked_cases


def run_fixture():
    return endgame.EndgameRun(*linked_cases()[0])


def scenario(run, enemy, tile, mode):
    run.player.state = "fight"
    return endgame.FinaleScenario(
        player=run.player,
        encounter=CombatEncounter.singleton(enemy),
        primary_enemy=enemy,
        using_legacy_enemy=False,
        include_flee=False,
        paired_policy=False,
        room=tile,
        mode=mode,
    )


def test_legacy_budget_and_matched_cases_preserved():
    assert resources.CampaignRun.travel_limit == resources.MAX_TRAVEL == 2500
    assert endgame.EndgameRun.travel_limit > resources.MAX_TRAVEL
    review, prepared = linked_cases("review"), linked_cases("prepared")
    assert len(review) == len(prepared) == 44
    assert [r[:4] + r[5:] for r in review] == [r[:4] + r[5:] for r in prepared]


@pytest.mark.parametrize("factory", [map_tiles.TriangulusGate, map_tiles.LiminalReflection])
def test_liminal_combat_uses_real_legal_actions(factory):
    with readiness.seeded(42):
        run = run_fixture()
        tile = factory(1, 1, 9)
        assert not tile.available_actions(run.player)
        run.player.state = "fight"
        assert {"Attack", "Defend", "Use Item"} <= set(tile.available_actions(run.player))
        assert "Flee" not in tile.available_actions(run.player)


def test_false_final_is_transition_not_victory_or_reward_even_at_turn_limit():
    with readiness.seeded(42):
        run = run_fixture()
        p = run.player
        tile = map_tiles.FinalRoom(15, 11, 6)
        p.change_location(15, 9, 6)
        enemy = enemies.Vesperion()
        # Test only: reach the authored 70% threshold before the first turn.
        enemy.health.current = int(enemy.health.max * 0.65)
        before = resources.snapshot(p)
        result = run_battle(
            scenario(run, enemy, tile, "false-final"),
            1,
            rng=random.Random(42),
            char1_policy=lambda engine: engine.prepare_intent("Attack"),
            char2_policy=None,
        )
        assert result.winner == "transition"
        assert not result.max_turns_reached
        assert result.reward_gold == result.reward_experience == 0
        assert p.gold == before["gold"]
        assert p.progression.total_xp == before["xp"]
        assert p.main_story["pending_liminal_gap_entry"]
        assert not p.main_story["main_story_complete"]


def test_trial_loss_returns_to_hub_without_ordinary_death_or_reward():
    with readiness.seeded(42):
        run = run_fixture()
        p = run.player
        p.change_location(6, 1, 9)
        enemy = enemies.GuardianTrialEcho("Triangulus")
        trial = scenario(run, enemy, map_tiles.TriangulusGate(6, 1, 9), "guardian")
        before = resources.snapshot(p)
        p.health.current = 0
        trial.settle_battle(object())
        assert resources.position(p) == (5, 7, 9)
        assert p.health.current == max(1, p.health.max // 2)
        assert p.gold == before["gold"]
        assert p.progression.total_xp == before["xp"]
        assert not p.main_story["guardian_trials_completed"]["Triangulus"]


def test_real_finale_flow_from_threshold_seam(monkeypatch):
    """Stub only combat outcomes; use all actual story interactions and movement."""
    with readiness.seeded(42):
        run = run_fixture()
        p = run.player
        reach_final_threshold(p)
        assert not quest_progress.final_approach_blocker(p)
        p.change_location(15, 11, 6)
        run.floor = 6
        run.game._random_combat = False
        outcomes = []

        def settle(player, enemy, tile):
            if isinstance(enemy, enemies.Vesperion):
                mode = "true-final" if player.main_story["true_final_unlocked"] else "false-final"
            elif isinstance(enemy, enemies.GuardianTrialEcho):
                mode = "guardian"
            else:
                mode = "reflection"
            outcomes.append(mode)
            candidate = scenario(run, enemy, tile, mode)
            if mode == "false-final":
                candidate.script["enemy_turns"] = 3
            else:
                enemy.health.current = 0
            candidate.settle_battle(object())
            return mode != "false-final"

        monkeypatch.setattr(run.scenes.combat_manager, "configure", settle)
        run.run_finale()
        assert outcomes[0] == "false-final"
        assert outcomes[-2:] == ["reflection", "true-final"]
        assert main_story.all_guardian_trials_completed(p.main_story)
        assert p.main_story["returned_from_liminal_gap"]
        assert p.main_story["main_story_complete"]
        assert p.main_story["epilogue_choice"] == "chair"
        assert p.in_town()


def test_finale_uses_real_story_gate():
    with readiness.seeded(42):
        run = run_fixture()
        with pytest.raises(resources.RouteStopped, match="final approach"):
            run.run_finale()


def test_nimue_item_reward_identifiers_resolve_to_existing_item_classes():
    from src.core.data.data_loader import get_quests

    quests = get_quests()["Nimue"]["Side"]
    assert quests["55"]["Oedipal Complex"]["Reward"] == [items.MagicPendant]
    assert quests["65"]["The Wizard's Folly"]["Reward"] == [items.Excalibur]
    # No invented ability upgrade mechanics or substitute reward.
    assert quests["60"]["The Holy Grail of Quests"]["Reward"] == ["AbilityUpgrade"]


def test_chalice_undefined_reward_reports_blocker_without_granting_resources():
    with readiness.seeded(42):
        run = endgame.CambionAccessRun(*linked_cases()[0])
        run.player.change_location(*map_tiles.UNDERGROUND_SPRING_POS)
        run.accept("The Holy Grail of Quests")  # Independent quest-settlement fixture.
        quest = run.player.quest_dict["Side"]["The Holy Grail of Quests"]
        quest["Completed"] = True
        before = resources.snapshot(run.player)
        with pytest.raises(
            resources.RouteStopped, match="undefined authored reward: AbilityUpgrade"
        ):
            run.spring()
        assert resources.snapshot(run.player) == before
        assert not quest["Turned In"]
        assert run.player.location_z == 3


def test_cambion_access_uses_real_nimue_entry_and_mp_lock():
    with readiness.seeded(42):
        run = endgame.CambionAccessRun(*linked_cases()[0])
        p = run.player
        p.change_location(*map_tiles.UNDERGROUND_SPRING_POS)
        spring = run.world[map_tiles.UNDERGROUND_SPRING_POS]
        spring.drink = spring.nimue = spring.nimue_met_before = True
        # Explicit quest fixture tests only the authored entry, not acquisition.
        for name in ("Oedipal Complex", "The Holy Grail of Quests", "The Wizard's Folly"):
            run.accept(name)
        for name in ("Oedipal Complex", "The Holy Grail of Quests"):
            p.quest_dict["Side"][name].update(Completed=True, **{"Turned In": True})
        with resources.headless_settlement(run):
            run.spring()
        assert p.location_z == 8
        assert p.cambion_return[:3] == map_tiles.UNDERGROUND_SPRING_POS
        assert map_tiles.cambion_anti_magic_active(p)
        assert p.cambion_state["clues_found"] == {}


def test_fourth_golem_approach_has_one_real_old_key_constraint():
    with readiness.seeded(0):
        run = run_fixture()
        # Named-room geometry fixture, not a grant to the measured cohort.
        target = (17, 14, 5)
        start = (15, 10, 5)
        for pos in run.rooms["Golem"]:
            if pos != target:
                run.world[pos].defeated = True
        with pytest.raises(resources.RouteStopped, match="no modeled path"):
            resources.route_path(run.world, start, target, 5, run.player, key_budget=0)
        run.player.modify_inventory(items.OldKey())
        path = resources.route_path(run.world, start, target, 5, run.player, key_budget=1)
        unopened = [
            pos
            for pos in path
            if isinstance(run.world[pos], map_tiles.LockedDoor) and not run.world[pos].open
        ]
        assert unopened == [(16, 13, 4)]


def test_polaris_guardians_return_one_old_key_per_real_victory():
    with readiness.seeded(42):
        run = run_fixture()
        player = run.player
        starting_keys = len(player.inventory.get("Old Key", []))
        assert len(run.rooms["Golem"]) == 4
        assert enemies.IronGolem().inventory["Old Key"] == [items.OldKey]
        for index, pos in enumerate(run.rooms["Golem"], start=1):
            room = run.world[pos]
            assert isinstance(room, map_tiles.GolemBossRoom)
            player.change_location(*pos)
            room.modify_player(run.game)
            enemy = room.enemy
            assert enemy.inventory["Old Key"] == [items.OldKey]
            engine = BattleEngine(player, enemy, room, rng=random.Random(42))
            engine.start_battle()
            # Fixture forces the combat outcome only; real loot and settlement run.
            enemy.health.current = 0
            outcome = engine.end_battle()
            assert outcome.result == "victory"
            assert room.defeated and room.enemy is None
            assert len(player.inventory["Old Key"]) == starting_keys + index
            assert engine.end_battle() is outcome
            room.modify_player(run.game)
            assert room.defeated and room.enemy is None
            assert len(player.inventory["Old Key"]) == starting_keys + index
        run.sell_supplies()
        assert len(player.inventory["Old Key"]) == starting_keys + 4
