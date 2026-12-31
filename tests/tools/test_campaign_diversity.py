"""Race eligibility, stable case identity and strict evidence contracts."""

import csv
import json
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pytest

from src.core.constants import FOUNDRY_LEVEL
from tools import campaign_diversity as diversity
from tools import campaign_endgame as endgame
from tools import campaign_progression as campaign
from tools import campaign_resources as resources
from tools import combat_readiness as readiness
from tools.analytics.readiness_policy import ProgressionReviewPolicy
from tools.mid_campaign_readiness import linked_cases


@pytest.mark.parametrize(
    ("flags", "diagnose"), [([], False), (["--linked-only"], False), (["--diagnostics"], True)]
)
def test_campaign_cli_replays_are_opt_in(flags, diagnose, tmp_path, monkeypatch):
    requested = []

    def run_case(case, **options):
        requested.append((case.index, options["diagnose"]))
        return {"race": case.race, "route": case.itinerary[0], "stage": "test", "failure": ""}

    monkeypatch.setattr(diversity, "run_case", run_case)
    monkeypatch.setattr(diversity, "ProcessPoolExecutor", ThreadPoolExecutor)
    monkeypatch.setattr(diversity, "iter_complete", lambda *args, **kwargs: ())
    out = tmp_path / "receipts"
    diversity.main(["--cohort", "diverse", "--case-index", "0", "--output-dir", str(out), *flags])

    assert requested == [(0, diagnose)]
    assert (out / "route-000.json").is_file()


def test_matrix_covers_promotion_graph_and_all_races_without_reindexing_targets():
    cases = diversity.diverse_cases()
    assert len(cases) == 26
    assert {c.itinerary[0] for c in cases} == set(campaign.class_routes())
    assert {c.race for c in cases} == set(diversity.races_dict)
    for control in cases[-2:]:
        assert control.race == "Human"
        matched = [c for c in cases[:-2] if c.itinerary == control.itinerary]
        assert len(matched) == 1 and matched[0].race != "Human"
    original = [c for mode in ("review", "prepared") for c in linked_cases(mode)]
    targeted = diversity.targeted_cases()
    assert len(targeted) == 32
    assert all(c.itinerary == original[c.index] and c.race == "Human" for c in targeted)
    assert {c.itinerary[0][-1] for c in targeted} == {"Templar", "Wizard"}


def test_illegal_race_path_and_base_rejected():
    case = next(c for c in diversity.targeted_cases() if c.itinerary[0][-1] == "Wizard")
    with pytest.raises(ValueError, match="Illegal race/class"):
        diversity.Case(0, "Half Giant", case.itinerary)
    with pytest.raises(ValueError, match="Illegal character"):
        campaign.new_player("Mage", "Half Giant")
    with readiness.seeded(42):
        player = campaign.new_player("Mage", "Elf")
    assert player.race.name == "Elf"
    assert player.cls.name == "Mage"


def test_race_grid_covers_every_legal_pair_on_matched_itineraries():
    original = diversity.diverse_cases()
    grid = diversity.race_grid_cases()
    assert grid[: len(original)] == original
    assert [case.index for case in grid] == list(range(len(grid)))
    itins = {case.itinerary[0]: case.itinerary for case in original}
    assert all(case.itinerary == itins[case.itinerary[0]] for case in grid)
    actual = {(case.itinerary[0], case.race) for case in grid}
    assert len(actual) == len(grid)
    expected = set()
    for path in campaign.class_routes():
        for name, create in diversity.races_dict.items():
            race = create()
            if path[0] in race.cls_res["Base"] and diversity.race_allows_promotion(
                race, 1, path[1]
            ):
                expected.add((path, name))
    assert actual == expected


def test_progression_policy_is_opt_in_and_uses_actual_class():
    case = diversity.targeted_cases()[0]
    with readiness.seeded(42):
        run = endgame.ProgressionReadyRun(*case.itinerary, race=case.race)
    cls = run.player.cls
    cls.name = "Cleric"
    assert run.battle_policy("ordinary") is not ProgressionReviewPolicy
    run.completed.append("Nightmare")
    for name in ("Cleric", "Templar", "Sorcerer"):
        cls.name = name
        assert run.battle_policy("ordinary") is ProgressionReviewPolicy
        assert run.battle_policy("named") is not ProgressionReviewPolicy
    cls.name = "Wizard"
    assert run.battle_policy("ordinary") is not ProgressionReviewPolicy
    cls.name = "Cleric"
    run.progression_ready = False
    assert run.battle_policy("ordinary") is not ProgressionReviewPolicy


def test_report_rejects_wrong_race_policy_missing_and_unsettled_ending(tmp_path):
    case = diversity.diverse_cases()[0]
    route, profile, seed, preparation, pacing = case.identity
    row = {
        "route": route,
        "profile": profile,
        "seed": seed,
        "preparation": preparation,
        "pacing": pacing,
        "race": case.race,
        "progression_ready": True,
        "finale_ready": True,
        "invalid_intents": 0,
        "story": {"main_story_complete": False},
        "interaction_evidence": [],
    }
    path = tmp_path / f"route-{case.index:03d}.json"
    with pytest.raises(ValueError, match="Incomplete"):
        diversity.load_complete(tmp_path, (case,), candidate=True)
    for changed in ({"race": "Human"}, {"progression_ready": False}, {"invalid_intents": 1}):
        path.write_text(json.dumps({**row, **changed}))
        with pytest.raises(ValueError, match="Invalid route receipt"):
            diversity.load_complete(tmp_path, (case,), candidate=True)
    path.write_text(json.dumps({**row, "story": {"main_story_complete": True}}))
    with pytest.raises(ValueError, match="Ending without save"):
        diversity.load_complete(tmp_path, (case,), candidate=True)
    path.write_text(json.dumps(row))
    assert diversity.load_complete(tmp_path, (case,), candidate=True) == {case.index: row}


def test_scoped_shield_and_sorcerer_reserves_preserve_opening_and_wizard():
    case = diversity.targeted_cases()[0]
    with readiness.seeded(42):
        run = endgame.ProgressionReadyRun(*case.itinerary)
    p = run.player
    p.gold = 6000
    p.cls.name = "Cleric"
    assert not run.prefer_shield_loadout()
    run.completed.append("Nightmare")
    assert not run.prefer_shield_loadout()
    p.cls.name = "Templar"
    assert run.prefer_shield_loadout()
    p.cls.name = "Sorcerer"
    assert not run.prefer_shield_loadout()
    assert run.reserve_budget() == (3000, 5.0, 2.0)
    p.cls.name = "Wizard"
    assert run.reserve_budget() == (2000, 3.0, 2.0)
    p.cls.name = "Sorcerer"
    run.progression_ready = False
    assert run.reserve_budget() == (2000, 3.0, 2.0)


def test_shifted_druid_uses_permanent_tree_and_preserves_form_before_promotion():
    from src.core.classes import transformation
    from tests.test_framework import TestGameState
    from tools.campaign_resources import snapshot

    player = TestGameState.create_player(class_name="Druid", race_name="Human")
    player.progression.purchased_node_ids.add("druid.ability.transform")
    assert player.select_transform_form("Panther")
    player.transform()
    assert transformation.is_transformed(player)
    route = ("Pathfinder", "Druid", "Lycan")
    result = campaign.advance_build(player, route)
    assert result["next_promotion"] == "Lycan"
    assert transformation.is_transformed(player)
    campaign.spend_spare_combat_points(player, route)
    assert snapshot(player)["class"] == "Druid"
    assert snapshot(player)["active_form"] == "Panther"
    assert player.cls.name == "Panther"
    player.progression.level = result["level_requirement"]
    player.health.current -= 3
    deficit = player.health.max - player.health.current
    campaign.advance_build(player, route)
    assert not transformation.is_transformed(player)
    assert player.health.max - player.health.current == deficit


def test_town_preparation_respects_form_equipment_gate():
    from src.core.classes import transformation
    from tests.test_framework import TestGameState

    route = ("Pathfinder", "Druid", "Lycan")
    player = TestGameState.create_player(class_name="Druid", race_name="Human")
    player.progression.purchased_node_ids.add("druid.ability.transform")
    assert player.select_transform_form("Panther")
    player.transform()
    player.health.current -= 3
    deficit = player.health.max - player.health.current
    player.gold = 5000
    before = player.gold
    with readiness.seeded(42):
        setup = readiness.prepare(player, route, [], {}, "Mad Waitress")
    assert not transformation.is_transformed(player)
    assert player.health.max - player.health.current == deficit
    assert before - player.gold == sum(p["price"] for p in setup["purchases"])

    lycan = TestGameState.create_player(class_name="Lycan", race_name="Human")
    lycan.progression.purchased_node_ids.add("lycan.ability.transform3")
    assert lycan.select_transform_form("Werewolf")
    lycan.transform()
    lycan.lycan_state["frenzy_turns"] = 2
    lycan.gold = 5000
    gear = dict(lycan.equipment)
    with readiness.seeded(42):
        setup = readiness.prepare(lycan, route, [], {}, "Cerberus")
    assert transformation.is_transformed(lycan)
    assert lycan.equipment == gear
    assert not any("slot" in p for p in setup["purchases"])


def test_counterplay_scope_and_real_church_recovery():
    from src.core import enemies, persistent_afflictions
    from tools.analytics.readiness_policy import FocusedCounterplayPolicy

    case = diversity.targeted_cases()[0]
    with readiness.seeded(42):
        run = endgame.CounterplayReadyRun(*case.itinerary, progression_ready=False)
    p = run.player
    p.cls.name = "Sorcerer"
    assert run.battle_policy("ordinary", enemy=enemies.Antlion()) is not FocusedCounterplayPolicy
    run.completed.append("Nightmare")
    assert run.battle_policy("ordinary", enemy=enemies.Antlion()) is FocusedCounterplayPolicy
    assert run.battle_policy("named", enemy=enemies.Antlion()) is not FocusedCounterplayPolicy
    assert (
        run.battle_policy("ordinary", enemy=enemies.ShadowSerpent()) is not FocusedCounterplayPolicy
    )
    p.cls.name = "Templar"
    assert run.battle_policy("ordinary", enemy=enemies.ShadowSerpent()) is FocusedCounterplayPolicy
    assert run.battle_policy("ordinary", enemy=enemies.Antlion()) is not FocusedCounterplayPolicy
    p.change_location(1, 1, 1)
    persistent_afflictions.apply_curse(p, "Polydipsia")
    assert run.need_retreat()
    p.to_town()
    p.town_heal()
    assert persistent_afflictions.has_curse(p, "Polydipsia")
    run.town_curse_recovery()
    assert not persistent_afflictions.has_curse(p, "Polydipsia")
    assert run.events[-1]["label"] == "Church cure"
    assert run.events[-1]["before"]["curses"]["Polydipsia"]["active"]
    assert not run.events[-1]["after"]["curses"]


def test_full_matrix_and_advisory_pacing_thresholds():
    cases = diversity.full_cases()
    assert len(cases) == 88
    assert [case.index for case in cases] == list(range(88))
    assert all(case.race == "Human" for case in cases)
    assert len({case.identity for case in cases}) == len(cases)
    assert diversity.turn_target("Minotaur", "named", 1) == 20
    assert diversity.turn_target("Basilisk", "ordinary", 6) == 20
    assert diversity.turn_target("Iron Golem", "named", 4) == 40
    assert diversity.turn_target("Cerberus", "named", 6) == 50
    assert diversity.turn_target("Vesperion", "true-final", 6) == 60
    row = {
        "race": "Human",
        "route": "Healer/Cleric/Templar",
        "pacing_evidence": [
            {
                "enemy": "Basilisk",
                "encounter": "ordinary",
                "floor": 6,
                "turns": turns,
                "won": won,
                "timeout": False,
            }
            for turns, won in ((20, True), (21, True), (100, False))
        ],
    }
    row["battle_evidence"] = [
        {
            "kind": "battle",
            "encounter": "ordinary",
            "label": "Basilisk",
            "won": False,
            "timeout": False,
            "terminal_hp": 0,
            "enemy_hp": 350,
        }
    ]
    receipts = list(diversity.pacing_rows(56, row))
    assert [r["over_target"] for r in receipts] == [False, True, True]
    assert [r["won"] for r in receipts] == [True, True, False]
    assert [r["outcome"] for r in receipts] == ["victory", "victory", "defeat"]


def test_pacing_receipt_uses_room_depth_and_explicit_terminal_outcome():
    before = {"level": 45, "class": "Cleric", "hp": 40, "hp_max": 90, "mp": 20, "mp_max": 50}
    event = {
        "before": before,
        "location": [1, 2, FOUNDRY_LEVEL],
        "label": "Vesperion",
        "encounter": "false-final",
        "won": False,
        "timeout": False,
        "turns": 57,
        "battle_seed": 42,
        "entry_enemy_hp": 200,
        "terminal_hp": 20,
        "terminal_mp": 10,
        "enemy_hp": 150,
        "consumables": 1,
        "telemetry": {},
    }
    for winner, capped, expected in (
        ("transition", False, "transition"),
        ("draw", True, "timeout"),
        ("draw", False, "draw"),
        ("Tester", False, "victory"),
        ("Vesperion", False, "defeat"),
    ):
        result = SimpleNamespace(winner=winner, max_turns_reached=capped)
        outcome = resources.combat_outcome(result, "Tester")
        receipt = endgame.pacing_receipt({**event, "outcome": outcome})
        assert receipt["floor"] == 4
        assert receipt["location_z"] == FOUNDRY_LEVEL
        assert receipt["outcome"] == expected


def test_pacing_export_preserves_itinerary_identity(tmp_path, monkeypatch):
    case = diversity.targeted_cases()[0]
    row = dict(zip(("route", "profile", "seed", "preparation", "pacing"), case.identity))
    row.update(
        race=case.race,
        stage="stopped",
        failure="defeat",
        level=50,
        **{"class": "Cleric"},
        promotion_tier=1,
        invalid_intents=0,
        completed_bosses="",
        gold=0,
        travel=0,
        retreats=0,
        affinity={},
        story={"main_story_complete": False, "guardian_trials_completed": {}},
        interaction_evidence=[],
        battle_evidence=[],
    )
    monkeypatch.setattr(
        diversity, "iter_complete", lambda *args, **kwargs: iter([(case.index, row)])
    )
    diversity.export(
        tmp_path, (case,), candidate=False, output=tmp_path, prefix="test", pacing=True
    )
    with (tmp_path / "test-routes.csv").open(newline="") as stream:
        exported = next(csv.DictReader(stream))
    assert diversity.identity(exported) == case.identity
    assert exported["pacing_ready"] == "True"


def test_pacing_candidate_scope_preserves_prior_counterplay():
    from src.core import enemies
    from tools.analytics.readiness_policy import FocusedCounterplayPolicy

    case = diversity.targeted_cases()[0]
    with readiness.seeded(42):
        run = endgame.PacingReadyRun(*case.itinerary, progression_ready=False)
    p = run.player
    p.cls.name = "Templar"
    assert not run.pacing_scope("ordinary", "Basilisk")
    run.completed.append("Nightmare")
    assert run.pacing_scope("ordinary", "Basilisk")
    assert run.battle_policy("ordinary", enemy=enemies.Basilisk()) is FocusedCounterplayPolicy
    assert run.battle_policy("ordinary", enemy=enemies.ShadowSerpent()) is FocusedCounterplayPolicy
    assert not run.pacing_scope("named", "Basilisk")
    p.cls.name = "Cleric"
    assert run.pacing_scope("ordinary", "Beholder")
    assert not run.pacing_scope("ordinary", "Basilisk")
    p.cls.name = "Sorcerer"
    assert run.pacing_scope("named", "Iron Golem")
    assert not run.pacing_scope("ordinary", "Iron Golem")
    assert run.battle_policy("ordinary", enemy=enemies.Antlion()) is FocusedCounterplayPolicy


def test_pacing_studies_scope_earlier_recovery_and_true_finale():
    from src.core import enemies
    from tools.analytics.readiness_policy import (
        FocusedCounterplayPolicy,
        IronGolemRecoveryPolicy,
    )

    case = diversity.targeted_cases()[0]
    with readiness.seeded(42):
        run = endgame.PacingStudyRun(
            *case.itinerary, progression_ready=False, studies={"recovery", "ordinary", "late"}
        )
    run.player.cls.name = "Sorcerer"
    assert run.battle_policy("named", enemy=enemies.IronGolem()) is not IronGolemRecoveryPolicy
    run.completed.append("Nightmare")
    assert run.battle_policy("named", enemy=enemies.IronGolem()) is IronGolemRecoveryPolicy
    assert run.study_policy("ordinary", "Iron Golem") is None
    run.player.cls.name = "Templar"
    assert run.battle_policy("ordinary", enemy=enemies.Archvile()) is FocusedCounterplayPolicy
    assert run.study_policy("named", "Red Dragon") is FocusedCounterplayPolicy
    assert run.study_policy("true-final", "Vesperion") is FocusedCounterplayPolicy
    assert run.study_policy("false-final", "Vesperion") is None
    run.player.cls.name = "Cleric"
    assert run.study_policy("ordinary", "Behemoth") is FocusedCounterplayPolicy
    assert run.study_policy("named", "Red Dragon") is None


def test_retreat_study_uses_owned_mana_once_before_the_thirst_tick():
    from src.core import items, persistent_afflictions

    case = diversity.targeted_cases()[0]
    with readiness.seeded(42):
        run = endgame.PacingStudyRun(*case.itinerary, progression_ready=False, studies={"retreat"})
    player = run.player
    player.cls.name = "Sorcerer"
    player.change_location(1, 1, 4)
    player.mana.current = player.mana.max - 1
    potion = items.ManaPotion()
    player.modify_inventory(potion)
    persistent_afflictions.apply_curse(player, "Polydipsia")
    thirst = persistent_afflictions.ensure_curses(player)["Polydipsia"]
    thirst["exploration_steps"] = 9
    run.completed.append("Nightmare")
    run.field_recovery()
    assert potion in player.inventory[potion.name]
    run.completed.append("Iron Golem")
    run.field_recovery()
    assert player.mana.current == player.mana.max
    assert potion.name not in player.inventory
    assert thirst["held_turns"] == 1
    assert run.events[-1]["label"] == "Mana Potion for thirst"
    player.modify_inventory(items.ManaPotion())
    player.mana.current -= 1
    run.field_recovery()
    assert len(player.inventory[potion.name]) == 1


def test_timed_boss_guard_uses_forecast_then_guards_if_release_is_next():
    from src.core import enemies
    from tools.analytics.readiness_policy import TimedBossGuardPolicy

    dragon = enemies.RedDragon()
    breath = dragon.spellbook["Skills"]["Dragon Breath (Fire)"]
    breath.charging = True
    breath.charge_turns = 2
    engine = SimpleNamespace(
        defender=dragon,
        encounter=SimpleNamespace(members=[dragon]),
        current_actor_id="player",
        focus_target_id="dragon",
    )
    policy = TimedBossGuardPolicy()
    engine.timeline_entries = lambda _: [
        SimpleNamespace(actor_id=actor) for actor in ("player", "dragon", "player", "dragon")
    ]
    assert not policy.should_guard(engine)
    breath.charge_turns = 1
    assert policy.should_guard(engine)
    engine.timeline_entries = lambda _: []
    assert policy.should_guard(engine)
