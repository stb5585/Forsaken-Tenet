"""Campaign checkpoints use production rules and diagnose cross-system regressions."""

import json
import random
from typing import get_type_hints

import pytest

from src.core import randomness
from tools import campaign_checkpoints as campaign


@pytest.mark.parametrize("scenario", campaign.SCENARIOS)
def test_campaign_sequence_and_replay_are_deterministic(tmp_path, scenario):
    first = campaign.run_campaign(tmp_path / "first", (scenario,))[0]
    replay = campaign.run_campaign(tmp_path / "replay", (scenario,))[0]

    assert first == replay
    assert first["status"] == "passed"
    assert len(first["checkpoints"]) >= 2
    names = [entry["name"] for entry in first["checkpoints"]]
    assert len(set(names)) == len(names)
    assert names[-1] == first["active_checkpoint"]
    artifact_dir = tmp_path / "first" / scenario
    assert json.loads((artifact_dir / "report.json").read_text()) == first
    assert len(list(artifact_dir.glob("*.save"))) == len(first["checkpoints"])
    if scenario in campaign.PROMOTION_ROUTES:
        _, first_class, final_class = campaign.PROMOTION_ROUTES[scenario]
        assert [
            (entry["state"]["class"], entry["state"]["tier"]) for entry in first["checkpoints"]
        ] == [
            (first_class, 2),
            (final_class, 3),
        ]
    if scenario == "boss-recovery":
        logs = sorted(artifact_dir.glob("*-combat.json"))
        assert len(logs) == 2
        assert {json.loads(log.read_text())["metadata"]["result"] for log in logs} == {
            "defeat",
            "victory",
        }


def test_success_restores_application_globals(tmp_path):
    previous = (
        random.getstate(),
        randomness._ACTIVE_RANDOM_SOURCE.get(),
        campaign.event_bus._global_event_bus,
        campaign.SaveManager.SAVE_DIR,
        campaign.SaveManager.TMP_DIR,
        campaign.SaveManager.last_load_result,
    )
    scene = campaign.quest_manager.StorySceneScreen

    campaign.run_campaign(tmp_path, ("collection",))

    assert (
        random.getstate(),
        randomness._ACTIVE_RANDOM_SOURCE.get(),
        campaign.event_bus._global_event_bus,
        campaign.SaveManager.SAVE_DIR,
        campaign.SaveManager.TMP_DIR,
        campaign.SaveManager.last_load_result,
    ) == previous
    assert campaign.quest_manager.StorySceneScreen is scene


def test_lost_save_state_identifies_boundary_and_keeps_artifacts(tmp_path, monkeypatch):
    real_load = campaign.SaveManager.load_player_result
    previous_rng = random.getstate()
    previous_paths = campaign.SaveManager.SAVE_DIR, campaign.SaveManager.TMP_DIR
    previous_bus = campaign.event_bus._global_event_bus
    previous_result = campaign.SaveManager.last_load_result

    def lose_gold(*args, **kwargs):
        result = real_load(*args, **kwargs)
        result.player.gold = 0
        return result

    monkeypatch.setattr(campaign.SaveManager, "load_player_result", lose_gold)
    with pytest.raises(
        campaign.CheckpointFailure,
        match=("collection/tails-before-acceptance: save/reload changed: gold"),
    ):
        campaign.run_campaign(tmp_path, ("collection",))

    assert random.getstate() == previous_rng
    assert (campaign.SaveManager.SAVE_DIR, campaign.SaveManager.TMP_DIR) == previous_paths
    assert campaign.event_bus._global_event_bus is previous_bus
    assert campaign.SaveManager.last_load_result is previous_result
    directory = tmp_path / "collection"
    assert (directory / "00-tails-before-acceptance.save").exists()
    report = json.loads((directory / "report.json").read_text())
    assert report["status"] == "failed"
    assert report["active_checkpoint"] == "tails-before-acceptance"
    assert report["failure_state"]["gold"] == 0
    assert "gold" in report["error"]


def test_incorrect_reward_is_detected_after_real_turn_in(tmp_path, monkeypatch):
    real_turn_in = campaign.quest_manager.QuestManager._turn_in

    def lose_reward(manager, *args, **kwargs):
        real_turn_in(manager, *args, **kwargs)
        manager.player_char.gold -= 1

    monkeypatch.setattr(campaign.quest_manager.QuestManager, "_turn_in", lose_reward)
    with pytest.raises(campaign.CheckpointFailure, match="collection/turned-in: expected 600"):
        campaign.run_campaign(tmp_path, ("collection",))

    report = json.loads((tmp_path / "collection" / "report.json").read_text())
    assert report["status"] == "failed"
    assert [entry["name"] for entry in report["checkpoints"]] == [
        "tails-before-acceptance",
        "accepted",
    ]
    assert report["failure_state"]["quests"]["Side"]["Rat Trap"]["Turned In"]


def test_unexpected_failure_propagates_with_checkpoint_report(tmp_path, monkeypatch):
    def broken_visit(self, giver):
        raise RuntimeError("broken story mechanic")

    monkeypatch.setattr(campaign.CampaignHarness, "visit", broken_visit)
    with pytest.raises(RuntimeError, match="broken story mechanic"):
        campaign.run_campaign(tmp_path, ("first-report",))

    report = json.loads((tmp_path / "first-report" / "report.json").read_text())
    assert report["status"] == "failed"
    assert report["active_checkpoint"] == "report-accepted"
    assert report["error"] == "RuntimeError: broken story mechanic"


def test_annotations_resolve_at_runtime():
    for target in (
        campaign.snapshot,
        campaign.run_campaign,
        campaign.CampaignHarness.__init__,
        campaign.CampaignHarness.boss_tile,
    ):
        get_type_hints(target)


def test_unknown_scenario_rejected_before_creating_artifacts(tmp_path):
    with pytest.raises(ValueError, match="Unknown campaign scenarios"):
        campaign.run_campaign(tmp_path / "unused", ("missing",))
    assert not (tmp_path / "unused").exists()


def test_cli_selection_and_failure_exit(tmp_path, monkeypatch, capsys):
    def broken_visit(self, giver):
        raise campaign.CheckpointFailure(f"{self.scenario}/{self.step}: injected failure")

    monkeypatch.setattr(campaign.CampaignHarness, "visit", broken_visit)
    monkeypatch.setattr(
        "sys.argv",
        ["campaign_checkpoints", "--scenario", "first-report", "--output-dir", str(tmp_path)],
    )

    assert campaign.main() == 1
    output = capsys.readouterr().out
    assert "FAIL first-report/report-accepted" in output
    assert str(tmp_path) in output
    assert (tmp_path / "first-report" / "report.json").exists()
    assert not (tmp_path / "collection").exists()


def test_cli_preserves_existing_artifacts(tmp_path, monkeypatch):
    directory = tmp_path / "collection"
    directory.mkdir()
    report = directory / "report.json"
    report.write_text("keep this report\n")
    monkeypatch.setattr(
        "sys.argv",
        ["campaign_checkpoints", "--scenario", "collection", "--output-dir", str(tmp_path)],
    )

    with pytest.raises(SystemExit) as error:
        campaign.main()

    assert error.value.code == 2
    assert report.read_text() == "keep this report\n"
