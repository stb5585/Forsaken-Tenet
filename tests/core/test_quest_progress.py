#!/usr/bin/env python3
"""Coverage for shared staged quest progress helpers."""

from __future__ import annotations

from copy import deepcopy
from types import SimpleNamespace

import pytest

from src.core import items, opening_story, quest_progress
from src.core.data.data_loader import get_quests
from tests.test_framework import TestGameState


def _player():
    return SimpleNamespace(
        quest_dict={"Main": {}, "Progression": {}, "Side": {}, "Bounty": {}},
        special_inventory={},
    )


def test_progression_category_migrates_the_butcher_atomically():
    player = _player()
    player.quest_dict["Main"]["The Butcher"] = {"Completed": True, "Turned In": False}

    quest_progress.migrate_relic_story_quests(player)

    assert "The Butcher" not in player.quest_dict["Main"]
    assert player.quest_dict["Progression"]["The Butcher"] == {
        "Completed": True,
        "Turned In": False,
    }


def test_cry_havoc_requires_reviewed_ledger_and_remains_available_after_report():
    player = TestGameState.create_player(level=20)
    quest_progress.ensure_uncertain_reports_quest(player)

    assert quest_progress.can_offer_authored_quest(player, "Cry Havoc!") is False
    opening_story.record_ledger_review(player.ensure_main_story_state())
    assert not quest_progress.can_offer_authored_quest(player, "Cry Havoc!")
    player.modify_inventory(items.OldKey())
    assert quest_progress.can_offer_authored_quest(player, "Cry Havoc!") is True
    player.quest_dict["Main"][quest_progress.UNCERTAIN_REPORTS]["Turned In"] = True
    assert quest_progress.can_offer_authored_quest(player, "Cry Havoc!") is True


def test_first_descent_story_text_is_returned_once():
    player = TestGameState.create_player()

    first = quest_progress.record_location(player, opening_story.FIRST_DESCENT_POSITION)
    second = quest_progress.record_location(player, opening_story.FIRST_DESCENT_POSITION)

    assert "older arch" in first
    assert second == ""
    assert player.main_story["first_descent_story_seen"] is True


def test_triangulus_collection_requires_answer_and_updates_story_once():
    player = TestGameState.create_player()
    player.health.current = 1
    player.mana.current = 0
    quest_progress.ensure_uncertain_reports_quest(player)

    rejected = quest_progress.collect_relic(player, 1)
    result = quest_progress.collect_relic(player, 1, triangulus_answer="ChosenName")

    assert rejected.collected is False
    assert result.collected is True
    assert result.threshold_revealed is False
    assert "Triangulus" in player.special_inventory
    assert player.health.current == player.health.max
    assert player.mana.current == player.mana.max
    assert player.main_story["opening_patrol_fate_seen"] is False
    assert player.main_story["acolyte_triangulus_fragment_seen"] is False
    assert player.main_story["triangulus_identity_answer"] == "ChosenName"
    assert player.quest_dict["Main"][quest_progress.UNCERTAIN_REPORTS]["Stage"] == (
        "report_first_relic"
    )


def _content_quest(name: str) -> dict:
    for quests_at_level in get_quests()["Sergeant"]["Main"].values():
        if name in quests_at_level:
            return deepcopy(quests_at_level[name])
    raise AssertionError(f"Missing Sergeant quest {name}")


def test_first_relic_completes_uncertain_reports_without_creating_holy_relics():
    player = _player()
    player.quest_dict["Main"][quest_progress.UNCERTAIN_REPORTS] = _content_quest(
        quest_progress.UNCERTAIN_REPORTS
    )
    player.special_inventory["Triangulus"] = [items.Relic1()]

    message = quest_progress.sync_relic_story_progress(player)

    uncertain = player.quest_dict["Main"][quest_progress.UNCERTAIN_REPORTS]
    assert quest_progress.HOLY_RELICS not in player.quest_dict["Main"]
    assert uncertain["Stage"] == "report_first_relic"
    assert uncertain["Completed"] is True
    assert "Bring the strange relic back" in uncertain["Help Text"]
    assert quest_progress.UNCERTAIN_REPORTS in message


def test_uncertain_reports_turn_in_delays_a_separate_holy_relics_offer():
    player = _player()
    player.gameplay_stats = {"steps_taken": 50}
    player.quest_dict["Main"][quest_progress.UNCERTAIN_REPORTS] = {"Turned In": True}
    player.special_inventory["Triangulus"] = [items.Relic1()]
    quest_progress.handle_quest_turn_in(player, quest_progress.UNCERTAIN_REPORTS)
    assert quest_progress.HOLY_RELICS not in player.quest_dict["Main"]
    assert not quest_progress.can_offer_authored_quest(player, quest_progress.HOLY_RELICS)
    player.gameplay_stats["steps_taken"] += quest_progress.FOLLOW_UP_EXPLORATION_STEPS
    assert quest_progress.can_offer_authored_quest(player, quest_progress.HOLY_RELICS)


def test_all_relics_complete_holy_relics_without_removing_staged_metadata():
    player = _player()
    quest_progress.ensure_holy_relics_quest(player)
    player.special_inventory.update(
        {
            "Triangulus": [items.Relic1()],
            "Quadrata": [items.Relic2()],
            "Hexagonum": [items.Relic3()],
            "Luna": [items.Relic4()],
            "Polaris": [items.Relic5()],
            "Infinitas": [items.Relic6()],
        }
    )

    message = quest_progress.sync_relic_story_progress(player)

    holy = player.quest_dict["Main"][quest_progress.HOLY_RELICS]
    assert holy["Completed"] is True
    assert holy["Stage"] == "collecting"
    assert "All six relics" in holy["Help Text"]
    assert quest_progress.HOLY_RELICS in message


def test_location_and_conversation_objectives_complete_only_matching_active_quests():
    player = _player()
    player.quest_dict["Side"] = {
        "Find the Spring": {
            "Type": "Locate",
            "Target Position": [4, 9, 3],
            "Completed": False,
            "Turned In": False,
        },
        "Speak to Griswold": {
            "Type": "Talk",
            "What": "Griswold",
            "Completed": False,
            "Turned In": False,
        },
        "Already Done": {
            "Type": "Talk",
            "What": "Griswold",
            "Completed": True,
            "Turned In": False,
        },
    }

    assert quest_progress.record_location(player, (1, 1, 1)) == ""
    assert (
        quest_progress.record_location(player, (4, 9, 3))
        == "You have completed the quest Find the Spring.\n"
    )
    assert quest_progress.record_conversation(player, "Barkeep") == ""
    assert (
        quest_progress.record_conversation(player, "Griswold")
        == "You have completed the quest Speak to Griswold.\n"
    )
    assert player.quest_dict["Side"]["Already Done"]["Completed"] is True


def test_staged_talk_objective_advances_to_its_combat_objective():
    player = _player()
    player.quest_dict["Side"]["Mara's Contract"] = {
        "Type": "Talk",
        "What": "Griswold",
        "Stage": "ask_griswold",
        "Completed": False,
        "Turned In": False,
        "Stages": {
            "ask_griswold": {
                "Type": "Talk",
                "What": "Griswold",
                "Next Stage": "defeat_bandits",
                "Progress Text": "Griswold identifies the Bandits behind the theft.",
            },
            "defeat_bandits": {
                "Type": "Defeat",
                "What": "Bandit",
                "Total": 2,
                "Completion Text": "The route is clear. Return to Mara.",
            },
        },
    }

    message = quest_progress.record_conversation(player, "Griswold")
    quest = player.quest_dict["Side"]["Mara's Contract"]

    assert "identifies the Bandits" in message
    assert quest["Stage"] == "defeat_bandits"
    assert quest["Type"] == "Defeat"
    assert quest_progress.record_defeat(player, "Bandit") == ""
    assert quest_progress.record_defeat(player, "Bandit") == "The route is clear. Return to Mara.\n"
    assert quest["Completed"] is True


def test_pending_conversation_detects_active_cross_giver_objective():
    player = _player()
    player.quest_dict["Side"]["An Honest Introduction"] = {
        "Type": "Talk",
        "What": "Griswold",
        "Completed": False,
        "Turned In": False,
    }

    assert quest_progress.has_pending_conversation(player, "Griswold") is True
    assert quest_progress.has_pending_conversation(player, "Mara Vale") is False


def test_bounty_kills_also_advance_matching_side_defeat_objectives():
    player = TestGameState.create_player(class_name="Warrior", level=10)
    player.quest_dict = {
        "Main": {},
        "Side": {
            "Mara's Contract": {
                "Type": "Defeat",
                "What": "Bandit",
                "Total": 2,
                "Completed": False,
                "Turned In": False,
            }
        },
        "Bounty": {"Bandit": [{"num": 3}, 0, False]},
    }

    player.quests(enemy=SimpleNamespace(name="Bandit"))
    player.quests(enemy=SimpleNamespace(name="Bandit"))

    assert player.quest_dict["Bounty"]["Bandit"][1] == 2
    assert player.quest_dict["Side"]["Mara's Contract"]["Killed"] == 2
    assert player.quest_dict["Side"]["Mara's Contract"]["Completed"] is True


def test_collection_progress_completes_at_inventory_target_and_caps_legacy_overflow():
    player = _player()
    player.inventory = {"Mystery Meat": [items.MysteryMeat() for _ in range(16)]}
    player.quest_dict["Side"]["Where's the Beef?"] = {
        "Type": "Collect",
        "What": "MysteryMeat",
        "Total": 12,
        "Collected": 16,
        "Completed": False,
        "Turned In": False,
    }

    quest_progress.sync_collection_progress(player)

    quest = player.quest_dict["Side"]["Where's the Beef?"]
    assert quest["Collected"] == 12
    assert quest["Completed"] is True


def test_joffrey_discovery_follows_departure_and_only_awards_locket_once():
    player = TestGameState.create_player()
    story = player.ensure_main_story_state()
    tile = SimpleNamespace(x=15, y=15, z=4)
    chalk = quest_progress.JOFFREY_CHALK_POSITION
    assert quest_progress.joffrey_site(player, tile) is None
    assert not quest_progress.recover_joffrey(player, tile)
    story["joffrey_departed"] = True
    player.quest_dict["Main"]["A Bad Dream"] = {"Completed": False}
    assert "chalk" in quest_progress.record_location(player, chalk)
    assert "chalk" not in quest_progress.record_location(player, chalk)
    assert quest_progress.joffrey_site(player, tile) == "dead_body"
    assert quest_progress.recover_joffrey(player, tile)
    assert player.quest_dict["Main"]["A Bad Dream"]["Completed"]
    assert quest_progress.joffrey_site(player, tile) == "burial_site"
    assert not quest_progress.recover_joffrey(player, tile)


def test_late_act_two_boss_rooms_follow_their_quest_milestones():
    from src.core import map_tiles

    player = TestGameState.create_player()
    domingo = map_tiles.DomingoBossRoom(15, 16, 4)
    dragon = map_tiles.RedDragonBossRoom(0, 0, 5)
    assert domingo.story_blocker(player)
    assert dragon.story_blocker(player)
    player.quest_dict["Main"]["A Bad Dream"] = {"Completed": True}
    assert not domingo.story_blocker(player)
    quest_progress.ensure_holy_relics_quest(player)
    quest_progress.collect_relic(player, 5)
    assert player.quest_dict["Main"]["The Holy Relics"]["Polaris Recovered"]
    assert not dragon.story_blocker(player)


@pytest.mark.parametrize(
    ("name", "relic"),
    [
        ("Ignis Equus", "Triangulus"),
        ("The Power of Elysia Compels You!", "Quadrata"),
        ("Hotter Than Hades", "Polaris"),
    ],
)
def test_campaign_relic_prerequisites_are_shared_with_core(name, relic):
    player = TestGameState.create_player(level=100)
    quest_progress.ensure_uncertain_reports_quest(player)["Turned In"] = True
    assert quest_progress.can_offer_authored_quest(player, name) is False
    player.special_inventory[relic] = [object()]
    assert quest_progress.can_offer_authored_quest(player, name) is True


def test_ignis_equus_waits_for_the_first_relic_report():
    player = TestGameState.create_player()
    player.special_inventory["Triangulus"] = [items.Relic1()]
    quest = quest_progress.ensure_uncertain_reports_quest(player)
    assert quest_progress.can_offer_authored_quest(player, "Ignis Equus") is False
    quest["Turned In"] = True
    assert quest_progress.can_offer_authored_quest(player, "Ignis Equus") is True


@pytest.mark.parametrize(
    "giver,group,name,floor",
    [
        ("Alchemist", "45", "Naivete", 3),
        ("Seraphine Voss", "16", "The Spring's Reflection", 3),
        ("Griswold", "60", "This Thing's Nuclear", 4),
    ],
)
def test_side_quests_unlock_before_their_destination_independent_of_level(
    giver, group, name, floor
):
    player = TestGameState.create_player(level={"Griswold": 5, "Seraphine Voss": 3}.get(giver, 1))
    definition = get_quests()[giver]["Side"][group][name]
    assert definition["Level Gated"] is False
    player.location_z = 0
    player.world_dict = {}
    assert not quest_progress.can_offer_authored_quest(player, name, definition)
    player.location_z = floor
    assert quest_progress.can_offer_authored_quest(player, name, definition)
    player.location_z = 0
    player.world_dict = {(1, 1, floor): SimpleNamespace(visited=True)}
    assert quest_progress.can_offer_authored_quest(player, name, definition)


def test_side_quest_chain_and_canonical_ultimate_requirement_remain_in_force():
    from src.core import abilities

    player = TestGameState.create_player(level=1)
    player.location_z = 5
    assert not quest_progress.can_offer_authored_quest(player, "Pandora's Box")
    player.spellbook["Spells"]["Ultima"] = abilities.PhotonSphere()
    assert quest_progress.can_offer_authored_quest(player, "Pandora's Box")
    assert not quest_progress.can_offer_authored_quest(player, "The Holy Grail of Quests")
    player.quest_dict["Side"]["Oedipal Complex"] = {"Turned In": True}
    assert quest_progress.can_offer_authored_quest(player, "The Holy Grail of Quests")


def test_all_authored_side_quests_have_explicit_exploration_unlocks():
    for giver in get_quests().values():
        for group in giver.get("Side", {}).values():
            for definition in group.values():
                assert definition["Level Gated"] is False
                assert isinstance(definition["Requires Access"], str)
                assert "Requires Dungeon Floor" not in definition


def test_followup_exploration_gap_survives_save_round_trip_and_preserves_accepted_quests():
    from src.core.save_system.quests import QuestDataSerializer

    player = TestGameState.create_player(level=30)
    player.gameplay_stats["steps_taken"] = 100
    player.quest_dict["Main"][quest_progress.UNCERTAIN_REPORTS] = {
        "Turned In": True,
        "Completed": True,
    }
    quest_progress.handle_quest_turn_in(player, quest_progress.UNCERTAIN_REPORTS)
    encoded = QuestDataSerializer.serialize_quest_dict(player.quest_dict)
    player.quest_dict = QuestDataSerializer.deserialize_quest_dict(encoded)
    assert not quest_progress.can_offer_authored_quest(player, quest_progress.HOLY_RELICS)
    player.gameplay_stats["steps_taken"] = 119
    assert not quest_progress.can_offer_authored_quest(player, quest_progress.HOLY_RELICS)
    player.gameplay_stats["steps_taken"] = 120
    assert quest_progress.can_offer_authored_quest(player, quest_progress.HOLY_RELICS)
    player.quest_dict["Main"][quest_progress.HOLY_RELICS] = {"Completed": False}
    player.gameplay_stats["steps_taken"] = 100
    assert quest_progress.can_offer_authored_quest(player, quest_progress.HOLY_RELICS)


def test_legacy_claimed_quests_do_not_get_invented_timing_debt():
    player = _player()
    player.quest_dict["Main"][quest_progress.UNCERTAIN_REPORTS] = {"Turned In": True}
    assert quest_progress.can_offer_authored_quest(player, quest_progress.HOLY_RELICS)


def test_iron_ledger_active_legacy_objective_migrates_to_acorns_without_scrap_credit():
    player = TestGameState.create_player(level=30)
    ledger = deepcopy(get_quests()["Mara Vale"]["Side"]["35"]["The Iron Ledger"])
    ledger.update(What="ScrapMetal", Collected=7)
    player.quest_dict["Side"]["The Iron Ledger"] = ledger
    player.modify_inventory(items.ScrapMetal(), num=8)
    player.modify_inventory(items.Acorn(), num=2)
    quest_progress.sync_collection_progress(player)
    assert ledger["What"] == "Acorn"
    assert ledger["Collected"] == 2
    assert not ledger["Completed"]
    assert ledger["Requires Access"] == "material:acorn"


def test_completed_legacy_iron_ledger_keeps_earned_credit_and_guard_materials():
    player = _player()
    ledger = {
        "Type": "Collect",
        "What": "ScrapMetal",
        "Total": 10,
        "Collected": 10,
        "Completed": True,
        "Turned In": False,
    }
    player.quest_dict["Side"]["The Iron Ledger"] = ledger
    quest_progress.refresh_collection_contracts(player)
    assert ledger["Completed"]
    assert ledger["Consume Items"] is False
    assert ledger["What"] == "ScrapMetal"
