"""Endgame route regressions: fixtures prove mechanics, not earned combat readiness."""

import random

import pytest

from src.core import chalice, enemies, items, main_story, map_tiles, quest_progress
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


@pytest.mark.parametrize(
    "factory", [map_tiles.TriangulusGate, map_tiles.InfinitasGate, map_tiles.LiminalReflection]
)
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
                assert enemy.true_final == (mode == "true-final")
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
    assert quests["60"]["The Holy Grail of Quests"]["Reward"] == [chalice.REWARD]


@pytest.mark.parametrize("reward", [chalice.REWARD, chalice.LEGACY_REWARD])
def test_chalice_reward_choice_save_and_load_once(reward):
    from src.core.save_system import PlayerDataSerializer

    with readiness.seeded(42):
        run = endgame.CambionAccessRun(*linked_cases()[0])
        p = run.player
        run.accept(chalice.QUEST)
        quest = p.quest_dict["Side"][chalice.QUEST]
        quest.update(Completed=True, Reward=[reward])
        before = resources.snapshot(p)
        run.manager.quest_choice_renderer = lambda *_: None
        with resources.headless_settlement(run):
            assert not run.manager.turn_in_completed_quest(
                chalice.QUEST, "Side", show_end_text=False
            )
            assert resources.snapshot(p) == before
            assert chalice.selected_family(p) is None
            answers = iter((3, 1))
            run.manager.quest_choice_renderer = lambda *_: next(answers)
            assert run.manager.turn_in_completed_quest(chalice.QUEST, "Side", show_end_text=False)
            assert not run.manager.turn_in_completed_quest(
                chalice.QUEST, "Side", show_end_text=False
            )
        assert p.progression.total_xp == before["xp"] + 15000
        assert chalice.selected_family(p) == "Ice"
        loaded = PlayerDataSerializer.deserialize(PlayerDataSerializer.serialize(p))
        assert chalice.selected_family(loaded) == "Ice"
        assert loaded.quest_dict["Side"][chalice.QUEST]["Reward"] == [chalice.REWARD]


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


@pytest.mark.parametrize("guardian", ["Triangulus", "Infinitas"])
def test_guardian_victory_with_consumable_settles_and_survives_save(monkeypatch, guardian):
    """A legal potion refreshes quest access while the real story flow is suspended."""
    from src.core.save_system import PlayerDataSerializer

    with readiness.seeded(42):
        run = run_fixture()
        p = run.player
        p.main_story["liminal_gap_guide_revealed"] = True
        position, gate = next(
            (pos, tile)
            for pos, tile in run.world.items()
            if isinstance(tile, map_tiles.LiminalGuardianGate) and tile.guardian_name == guardian
        )
        p.change_location(*position)
        potion = items.HealthPotion()
        p.modify_inventory(potion)
        p.health.current = max(1, p.health.max // 4)
        p.mana.current = 0
        before = resources.snapshot(p)
        calls = []

        def fight(player, enemy, tile):
            calls.append(enemy.name)
            potion.use(player)
            enemy.health.current = 0  # Outcome fixture; production settlement is real.
            return endgame.settlement_adapter()._handle_guardian_trial_echo_end(player, enemy)

        monkeypatch.setattr(run.scenes.combat_manager, "configure", fight)
        endgame.drive(run.scenes._interact_guardian_trial_flow(gate, guardian))
        answer = main_story.guardian_trial_choices(guardian)[0]
        for flag in (
            "guardian_trials_started",
            "guardian_trials_completed",
            "guardian_trial_vignettes_seen",
            "voluntas_clues_found",
        ):
            assert p.main_story[flag][guardian] is True
        assert p.main_story["guardian_trial_choices"][guardian] == answer
        assert gate.read
        assert len(p.inventory.get(potion.name, [])) == before["inventory"][potion.name] - 1
        assert p.gold == before["gold"]
        assert p.progression.total_xp == before["xp"]
        assert p.mana.current > 0

        loaded = PlayerDataSerializer.deserialize(PlayerDataSerializer.serialize(p))
        assert loaded.main_story == p.main_story
        assert loaded.world_dict[position].read
        run.scenes.player_char = loaded
        settled = resources.snapshot(loaded)
        endgame.drive(
            run.scenes._interact_guardian_trial_flow(loaded.world_dict[position], guardian)
        )
        assert resources.snapshot(loaded) == settled
        assert calls == [f"{guardian} Echo"]


def test_guardian_failed_consumable_attempt_survives_load_and_can_retry(monkeypatch):
    from src.core.save_system import PlayerDataSerializer

    with readiness.seeded(42):
        run = run_fixture()
        p = run.player
        p.main_story["liminal_gap_guide_revealed"] = True
        position = next(
            pos for pos, tile in run.world.items() if isinstance(tile, map_tiles.TriangulusGate)
        )
        gate = run.world[position]
        p.change_location(*position)
        potion = items.HealthPotion()
        p.modify_inventory(potion)
        p.health.current = max(1, p.health.max // 4)
        before = resources.snapshot(p)

        def lose(player, enemy, tile):
            potion.use(player)
            player.health.current = 0
            return endgame.settlement_adapter()._handle_guardian_trial_echo_end(player, enemy)

        monkeypatch.setattr(run.scenes.combat_manager, "configure", lose)
        endgame.drive(run.scenes._interact_guardian_trial_flow(gate, "Triangulus"))
        assert resources.position(p) == (5, 7, 9)
        assert p.gold == before["gold"] and p.progression.total_xp == before["xp"]
        loaded = PlayerDataSerializer.deserialize(PlayerDataSerializer.serialize(p))
        assert loaded.main_story["guardian_trials_started"]["Triangulus"]
        assert loaded.main_story["guardian_trial_choices"]["Triangulus"] is None
        assert not loaded.main_story["guardian_trials_completed"]["Triangulus"]
        assert not loaded.main_story["voluntas_clues_found"]["Triangulus"]
        assert not loaded.main_story["guardian_trial_vignettes_seen"]["Triangulus"]
        assert not loaded.world_dict[position].read

        def win(player, enemy, tile):
            assert enemy.liminal_trial_profile == "Memory"
            enemy.health.current = 0
            return endgame.settlement_adapter()._handle_guardian_trial_echo_end(player, enemy)

        run.scenes.player_char = loaded
        loaded.change_location(*position)
        monkeypatch.setattr(run.scenes.combat_manager, "configure", win)
        monkeypatch.setattr(
            run.scenes,
            "_popup_menu_flow",
            lambda prompt, options, **kwargs: 0 if "Begin Trial" in options else 2,
        )
        endgame.drive(
            run.scenes._interact_guardian_trial_flow(loaded.world_dict[position], "Triangulus")
        )
        assert loaded.main_story["guardian_trials_completed"]["Triangulus"]
        assert loaded.main_story["guardian_trial_choices"]["Triangulus"] == "Memory"
        assert loaded.main_story["voluntas_clues_found"]["Triangulus"]
        assert loaded.world_dict[position].read


@pytest.mark.parametrize("answer,value", [(0, "chair"), (1, "bread"), (2, "coat")])
def test_interrupted_ending_recovers_choice_once_after_save(monkeypatch, answer, value):
    from src.core.save_system import PlayerDataSerializer
    from src.ui_pygame.gui.dungeon_manager import interactions

    class EpiloguePresentation(endgame.EndingPresentation):
        def choose(self, *args, **kwargs):
            return answer

    with readiness.seeded(42):
        run = run_fixture()
        p = run.player
        reach_final_threshold(p)
        p.change_location(15, 11, 6)
        p.main_story.update(
            main_story_complete=True,
            vesperion_true_final_defeated=True,
            true_final_unlocked=True,
        )
        # Represents a save made after combat settlement, before choosing.
        loaded = PlayerDataSerializer.deserialize(PlayerDataSerializer.serialize(p))
        run.scenes.player_char = loaded
        before = resources.snapshot(loaded)
        tile = loaded.world_dict[(15, 11, 6)]
        saved = []
        run.game.save_game = lambda: saved.append(PlayerDataSerializer.serialize(loaded)) or True
        monkeypatch.setattr(
            run.scenes.combat_manager,
            "configure",
            lambda *args: pytest.fail("completed boss must not restart"),
        )
        monkeypatch.setattr(
            interactions,
            "StorySceneScreen",
            lambda *args, **kwargs: EpiloguePresentation(run.transcript),
        )
        endgame.drive(run.scenes._interact_final_room_flow(tile))
        assert loaded.in_town()
        assert loaded.main_story["epilogue_choice"] == value
        assert loaded.progression.total_xp == before["xp"]
        assert loaded.gold == before["gold"]
        assert len(saved) == 1
        restored = PlayerDataSerializer.deserialize(saved[0])
        assert restored.main_story["epilogue_choice"] == value
        assert restored.main_story["vesperion_true_final_defeated"]
        run.scenes.player_char = restored
        endgame.drive(run.scenes._interact_final_room_flow(tile))
        assert len(saved) == 1
        assert restored.main_story["epilogue_choice"] == value


def test_cambion_clues_and_terminal_use_actual_portal_and_rotator_moves():
    with readiness.seeded(42):
        run = endgame.CambionAccessRun(*linked_cases()[0])
        p = run.player
        p.change_location(*map_tiles.UNDERGROUND_SPRING_POS)
        map_tiles.enter_realm_of_cambion(p)
        run.game._random_combat = False  # Navigation fixture only; not earned readiness.
        messages = []
        for target in map_tiles.CAMBION_CODE_CLUES:
            if not p.cambion_state["clues_found"].get(f"{target[0]},{target[1]},{target[2]}"):
                messages.extend(run.cambion_waypoint(target))
        assert len(p.cambion_state["clues_found"]) == 4
        assert len([m for m in messages if "digit" in m]) == 4
        assert p.anti_magic_active
        run.cambion_waypoint(map_tiles.CAMBION_SWITCH_POS)
        terminal = run.world[map_tiles.CAMBION_SWITCH_POS]
        assert terminal.attempt_disable(run.game, "2749")
        assert not p.anti_magic_active
        assert run.travel_steps > 4


def test_cambion_save_restores_clues_lock_and_return():
    from src.core.save_system import PlayerDataSerializer

    p = run_fixture().player
    p.change_location(*map_tiles.UNDERGROUND_SPRING_POS)
    map_tiles.enter_realm_of_cambion(p)
    map_tiles.reveal_cambion_code_clue(p, next(iter(map_tiles.CAMBION_CODE_CLUES)))
    map_tiles.disable_cambion_anti_magic(p)
    payload = PlayerDataSerializer.serialize(p)
    restored = PlayerDataSerializer.deserialize(payload)
    assert restored.cambion_state == p.cambion_state
    assert not map_tiles.cambion_anti_magic_active(restored)
    restored.exit_realm_of_cambion()
    assert resources.position(restored) == map_tiles.UNDERGROUND_SPRING_POS
    payload.pop("cambion_return")
    payload.pop("cambion_state")
    restored = PlayerDataSerializer.deserialize(payload)
    assert map_tiles.cambion_anti_magic_active(restored)
    restored.exit_realm_of_cambion()
    assert resources.position(restored) == map_tiles.UNDERGROUND_SPRING_POS


def test_spring_real_quest_manager_receives_synchronous_choice(monkeypatch):
    from functools import partial
    from types import SimpleNamespace

    from src.ui_pygame.gui import confirmation_popup
    from src.ui_pygame.gui.dungeon_manager import interactions

    run = endgame.CambionAccessRun(*linked_cases()[0])
    p = run.player
    p.change_location(*map_tiles.UNDERGROUND_SPRING_POS)
    spring = run.world[map_tiles.UNDERGROUND_SPRING_POS]
    spring.drink = spring.nimue = spring.nimue_met_before = True
    run.accept(chalice.QUEST)
    p.quest_dict["Side"][chalice.QUEST]["Completed"] = True
    run.scenes.presenter = SimpleNamespace(screen=None)
    answers = iter((3, 2))
    monkeypatch.setattr(run.scenes, "_show_dungeon_choice", lambda *a, **k: next(answers))
    monkeypatch.setattr(
        confirmation_popup, "ConfirmationPopup", partial(endgame.EndingPresentation, run.transcript)
    )
    monkeypatch.setattr(
        interactions, "get_npc_art_manager", lambda: SimpleNamespace(get_image_path=lambda _: None)
    )
    with resources.headless_settlement(run):
        # No QuestManager factory patch: production passes the real synchronous
        # renderer into its real settlement boundary.
        endgame.drive(run.scenes._interact_underground_spring_flow(spring))
    assert chalice.selected_family(p) == "Electric"


def test_class_ready_reserve_uses_only_gold_and_real_shop_stock():
    from src.core.progression import award_experience, cumulative_experience_for_level

    run = endgame.ClassReadyRun(*linked_cases()[0])
    p = run.player
    assert run.additional_supplies() == []
    run.completed.append("Nightmare")
    award_experience(p, cumulative_experience_for_level(65))
    p.gold = 100000
    assert run.additional_supplies() == []
    p.main_story["hexagonum_report_seen"] = True
    before = p.gold
    purchases = run.additional_supplies()
    assert purchases
    assert before - p.gold == sum(row["price"] for row in purchases) <= before // 5
    for row in purchases:
        item = p.inventory[row["item"]][0]
        assert isinstance(item, (items.HealthPotion, items.ManaPotion))
        assert item.percent >= 0.5
    # Once stocked, the reserve does not continue buying.
    assert run.additional_supplies() == []


@pytest.mark.parametrize("index", [18, 30])
def test_nightmare_readiness_is_opt_in_and_only_for_actual_promoted_class(index):
    from src.core.progression import award_experience, cumulative_experience_for_level
    from tools import campaign_progression as campaign
    from tools.analytics.readiness_policy import EncounterReviewPolicy, NightmareReadinessPolicy

    run = endgame.NightmareReadyRun(*linked_cases()[index])
    enemy = enemies.Nightmare()
    assert run.battle_policy("named", enemy=enemy) is EncounterReviewPolicy
    award_experience(run.player, cumulative_experience_for_level(30))
    campaign.advance_build(run.player, run.route)
    assert run.battle_policy("named", enemy=enemy) is NightmareReadinessPolicy
    assert run.battle_policy("ordinary", enemy=enemy) is EncounterReviewPolicy
    assert run.battle_policy("named", enemy=enemies.Wendigo()) is EncounterReviewPolicy
    base = endgame.EndgameRun(*linked_cases()[index])
    award_experience(base.player, cumulative_experience_for_level(30))
    campaign.advance_build(base.player, base.route)
    assert base.battle_policy("named", enemy=enemy) is EncounterReviewPolicy
    if run.player.cls.name == "Sorcerer":
        award_experience(
            run.player, cumulative_experience_for_level(34) - run.player.progression.total_xp
        )
        assert run.battle_policy("named", enemy=enemy) is EncounterReviewPolicy


def test_nightmare_diagnostics_replay_both_policies_without_mutating_actual_state():
    with readiness.seeded(42):
        run = endgame.NightmareReadyRun(*linked_cases()[18], diagnose=True)
        p = run.player
        enemy = enemies.Nightmare()
        room = run.world[run.rooms["Nightmare"][0]]
        room.enemy = enemy
        p.state = "fight"
        p.health.current = 1
        p.mana.current = 0
        probe = readiness.ReadinessScenario(
            player=p,
            encounter=CombatEncounter.singleton(enemy),
            primary_enemy=enemy,
            room=room,
            using_legacy_enemy=False,
            include_flee=False,
            paired_policy=False,
        )
        before = resources.snapshot(p)
        rng = random.getstate()
        result = run.battle_diagnostics(probe, 42, "named", True)
        assert result["battle_seed"] == 42
        assert {(row["rested"], row["policy"]) for row in result["matched_replays"]} == {
            (False, "EncounterReviewPolicy"),
            (True, "EncounterReviewPolicy"),
            (False, "NightmareReadinessPolicy"),
            (True, "NightmareReadinessPolicy"),
        }
        assert resources.snapshot(p) == before
        assert room.enemy is enemy and enemy.health.current == enemy.health.max
        assert enemy.flight_phase == "airborne"
        assert random.getstate() == rng
        assert not run.events


def test_continuity_reserve_counts_capacity_and_keeps_real_gold_ledger():
    from src.core.progression import award_experience, cumulative_experience_for_level

    run = endgame.ContinuityReadyRun(*linked_cases()[0])
    p = run.player
    assert run.additional_supplies() == []
    run.completed.append("Nightmare")
    award_experience(p, cumulative_experience_for_level(65))
    p.gold = 100_000
    before = p.gold
    purchases = run.additional_supplies()
    assert purchases
    assert before - p.gold == sum(row["price"] for row in purchases) <= before // 3
    for kind, desired in ((items.HealthPotion, 3.0), (items.ManaPotion, 2.0)):
        assert (
            sum(
                len(stack) * stack[0].percent
                for stack in p.inventory.values()
                if stack and isinstance(stack[0], kind)
            )
            >= desired
        )
    assert run.additional_supplies() == []


def test_continuity_retreat_checks_before_exposed_step_and_stays_bounded(monkeypatch):
    run = endgame.ContinuityReadyRun(*linked_cases()[0])
    run.completed.append("Nightmare")
    p = run.player
    start = (1, 1, 1)
    target = (2, 1, 1)
    p.change_location(*start)
    actions = []

    def town(_name):
        actions.append("town")
        p.change_location(*resources.ENTRANCE)

    def step(pos, *, search_chests):
        actions.append("step")
        p.change_location(*pos)

    monkeypatch.setattr(run, "town", town)
    monkeypatch.setattr(run, "step", step)
    monkeypatch.setattr(run, "field_recovery", lambda: None)
    monkeypatch.setattr(run, "need_retreat", lambda: True)
    monkeypatch.setattr(run, "planned_path", lambda *a, **kw: [target])
    run.walk(target)
    assert actions == ["town", "step"]
    assert run.recoveries == 1
    p.change_location(*start)
    actions.clear()
    run.walk(target, recovery=False)
    assert actions == ["step"]
    assert run.recoveries == 1


def test_continuity_path_uses_owned_keys_and_optional_branch_inherits_policy(monkeypatch):
    run = endgame.ContinuityCambionRun(*linked_cases()[3])
    run.completed.append("Nightmare")
    run.player.modify_inventory(items.OldKey())
    captured = {}

    def path(*args, **kwargs):
        captured.update(kwargs)
        return [(1, 1, 1)]

    monkeypatch.setattr(resources, "route_path", path)
    assert run.planned_path((0, 1, 1), (1, 1, 1), risk_aware=True) == [(1, 1, 1)]
    assert captured["key_budget"] == len(run.player.inventory["Old Key"])
    assert captured["risk_aware"] is True
    assert isinstance(run, endgame.CambionAccessRun)


def test_sorcerer_return_reserve_is_one_paid_item_and_includes_existing_nightmare_policy():
    from src.core.progression import award_experience, cumulative_experience_for_level
    from tools import campaign_progression as campaign
    from tools.analytics.readiness_policy import NightmareReturnPolicy

    run = endgame.ContinuityReadyRun(*linked_cases()[18])
    p = run.player
    award_experience(p, cumulative_experience_for_level(30))
    campaign.advance_build(p, run.route)
    p.gold = 1000
    before = p.gold
    count = len(p.inventory.get("Health Potion", []))
    purchases = run.additional_supplies()
    assert len(purchases) == 1
    assert before - p.gold == purchases[0]["price"]
    assert len(p.inventory["Health Potion"]) == count + 1
    assert run.additional_supplies() == []
    assert run.battle_policy("named", enemy=enemies.Nightmare()) is NightmareReturnPolicy


def test_cambion_resupply_is_scoped_to_optional_preentry_town(monkeypatch):
    run = endgame.ContinuityCambionRun(*linked_cases()[3])
    p = run.player
    p.gold = 12_000
    assert run.reserve_budget() == (4000, 3.0, 2.0)
    observed = []
    monkeypatch.setattr(run, "town", lambda enemy: observed.append((enemy, run.reserve_budget())))
    monkeypatch.setattr(
        endgame.CambionAccessRun,
        "optional_after_dragon",
        lambda self: observed.append(("departure", self.reserve_budget())),
    )
    run.optional_after_dragon()
    assert observed == [("Merzhin", (6000, 6.0, 2.0)), ("departure", (4000, 3.0, 2.0))]


def test_cambion_control_restores_old_cadence_only_in_its_fixture(monkeypatch):
    run = endgame.ContinuityCambionControlRun(*linked_cases()[3])
    enemy = enemies.Merzhin()
    unrelated = enemies.Beholder()
    observed = []
    monkeypatch.setattr(
        endgame.ContinuityReadyRun,
        "battle",
        lambda self, room, actor, kind, seed: observed.append(set(actor.single_use_abilities)),
    )
    run.battle(None, enemy, "named", 42)
    run.battle(None, unrelated, "ordinary", 42)
    assert observed == [{"Focused Disintegrate"}, unrelated.single_use_abilities]
    assert "Photon Sphere" in enemies.Merzhin().single_use_abilities


def test_cerberus_readiness_is_scoped_to_named_target_and_actual_class():
    from tools.analytics.readiness_policy import CerberusReadinessPolicy, EncounterReviewPolicy

    candidate = endgame.CerberusReadyRun(*linked_cases()[0])
    control = endgame.ContinuityReadyRun(*linked_cases()[0])
    for cls in ("Ninja", "Wizard", "Beast Master", "Sorcerer", "Templar", "Grandmaster of Arms"):
        candidate.player.cls.name = control.player.cls.name = cls
        for kind, enemy in (
            ("ordinary", enemies.Cerberus()),
            ("named", enemies.RedDragon()),
            ("named", enemies.Nightmare()),
            ("named", enemies.Cerberus()),
        ):
            actual = candidate.battle_policy(kind, enemy=enemy)
            if (
                kind == "named"
                and isinstance(enemy, enemies.Cerberus)
                and cls in CerberusReadinessPolicy.CLASSES
            ):
                assert actual is CerberusReadinessPolicy
                assert control.battle_policy(kind, enemy=enemy) is EncounterReviewPolicy
            else:
                assert actual is control.battle_policy(kind, enemy=enemy)


def test_cerberus_copied_replays_preserve_entry_resources_and_phase():
    run = endgame.CerberusReadyRun(*linked_cases()[0])
    p = run.player
    p.cls.name = "Ninja"
    enemy = enemies.Cerberus()
    room = next(
        tile for tile in p.world_dict.values() if isinstance(tile, map_tiles.CerberusBossRoom)
    )
    room.enemy = enemy
    p.state = "fight"
    probe = readiness.ReadinessScenario(
        player=p,
        encounter=CombatEncounter.singleton(enemy),
        primary_enemy=enemy,
        room=room,
        using_legacy_enemy=False,
        include_flee=False,
        paired_policy=False,
    )
    before = resources.snapshot(p)
    rng = random.getstate()
    result = run.battle_diagnostics(probe, 42, "named", False)
    assert result["battle_seed"] == 42
    assert {(row["rested"], row["policy"]) for row in result["matched_replays"]} == {
        (False, "EncounterReviewPolicy"),
        (True, "EncounterReviewPolicy"),
        (False, "CerberusReadinessPolicy"),
        (True, "CerberusReadinessPolicy"),
    }
    assert all(not row["invalid"] for row in result["matched_replays"])
    assert resources.snapshot(p) == before
    assert room.enemy is enemy and enemy.maul_phase == "guarding"
    assert enemy.health.current == enemy.health.max
    assert random.getstate() == rng


def test_campaign_worker_preserves_unpicklable_save_validation_error(monkeypatch):
    import pickle

    from src.core.save_system.errors import SaveValidationError

    def fail(*args, **kwargs):
        raise SaveValidationError("player.spellbook", "invalid test ability")

    monkeypatch.setattr(endgame, "measure", fail)
    with pytest.raises(RuntimeError, match="player.spellbook: invalid test ability") as exc:
        endgame.measure_worker(linked_cases()[0])
    restored = pickle.loads(pickle.dumps(exc.value))
    assert str(restored) == str(exc.value)
    assert "SaveValidationError" in str(restored)


def test_earned_companion_route_uses_tame_only_after_nightmare_on_ordinary_animals():
    from src.core import abilities
    from tools.analytics.readiness_policy import EarnedTamingReviewPolicy

    run = endgame.CerberusCompanionRun(*linked_cases()[26])
    player = run.player
    player.cls.name = "Ranger"
    player.spellbook["Skills"]["Tame"] = abilities.Tame()
    animal = enemies.Direbear()
    assert run.battle_policy("ordinary", enemy=animal) is not EarnedTamingReviewPolicy
    run.completed.append("Nightmare")
    assert run.battle_policy("ordinary", enemy=animal) is EarnedTamingReviewPolicy
    assert run.battle_policy("named", enemy=animal) is not EarnedTamingReviewPolicy
    assert run.battle_policy("ordinary", enemy=enemies.Cerberus()) is not EarnedTamingReviewPolicy


@pytest.mark.parametrize(
    "run_type", [endgame.PostCerberusReadyRun, endgame.PostCerberusCompanionRun]
)
def test_post_cerberus_reserve_only_begins_at_cerberus_departure(monkeypatch, run_type):
    run = run_type(*linked_cases()[0])
    run.player.gold = 12_000
    budgets = []
    monkeypatch.setattr(
        endgame.CerberusReadyRun,
        "town",
        lambda self, next_enemy, *a, **kw: budgets.append((next_enemy, self.reserve_budget())),
    )
    run.town("Red Dragon")
    run.town("Cerberus")
    run.town("Vesperion")
    assert budgets == [
        ("Red Dragon", (4000, 3.0, 2.0)),
        ("Cerberus", (6000, 6.0, 2.0)),
        ("Vesperion", (6000, 6.0, 2.0)),
    ]


def test_finale_policy_uses_preparation_not_seed_and_scopes_silence_counterplay():
    from tools.analytics.readiness_policy import StatusReviewPolicy

    run = endgame.FinaleReadyRun(*linked_cases()[0])
    run.player.gold = 12000
    run._late_reserve = True
    run.player.cls.name = "Wizard"
    run.preparation = "prepared"
    assert run.reserve_budget() == (4000, 3.0, 2.0)
    run.preparation = "review"
    assert run.reserve_budget() == (6000, 6.0, 2.0)
    enemy = enemies.Vesperion()
    assert run.finale_policy("true-final", enemy) is not StatusReviewPolicy
    run.player.cls.name = "Beast Master"
    assert run.finale_policy("false-final", enemy) is not StatusReviewPolicy
    assert run.finale_policy("guardian", enemy) is not StatusReviewPolicy
    assert run.finale_policy("true-final", enemy) is StatusReviewPolicy


def test_finale_cure_purchase_is_earned_scoped_and_not_duplicated(monkeypatch):
    from src.core import items

    run = endgame.FinaleReadyRun(*linked_cases()[0])
    run.player.cls.name = "Beast Master"
    run.player.gold = 100
    monkeypatch.setattr(endgame.ContinuityReadyRun, "additional_supplies", lambda self: [])
    monkeypatch.setattr(
        endgame.campaign,
        "counterplay_shop_rows",
        lambda player: [("Echo Screen", items.EchoScreen(), 75, "shop")],
    )
    assert run.additional_supplies() == []
    run._finale_supply_visit = True
    purchases = run.additional_supplies()
    assert purchases == [{"item": "Echo Screen", "price": 75, "purpose": "finale silence cure"}]
    assert run.player.gold == 25
    assert len(run.player.inventory["Echo Screen"]) == 1
    assert run.additional_supplies() == []
    run.player.inventory.pop("Echo Screen")
    assert run.additional_supplies() == []
