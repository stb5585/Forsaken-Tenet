"""Contract and real headless execution tests for the agent runtime harness."""

import json
from types import SimpleNamespace

import pygame
import pytest
from PIL import Image

from tools.runtime_session import MAX_FRAMES, SCENARIOS, main, validate_script


def script(steps, scenario="title"):
    return {"version": 1, "scenario": scenario, "steps": steps}


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_builtin_scripts_validate(scenario):
    assert validate_script(script(SCENARIOS[scenario], scenario))["scenario"] == scenario


@pytest.mark.parametrize(
    "steps",
    [
        [{"op": "exec", "code": "arbitrary"}],
        [{"op": "capture", "name": "../escape"}],
        [{"op": "capture", "name": "REPORT"}],
        [{"op": "capture", "name": "first"}, {"op": "capture", "name": "First"}],
        [{"op": "wait", "frames": True}],
        [{"op": "wait", "frames": MAX_FRAMES}],
        [{"op": "resize", "width": 5000, "height": 600}],
        [{"op": "quit"}, {"op": "capture", "name": "after"}],
        [{"op": "expect", "path": "view.current_option", "equals": float("nan")}],
    ],
)
def test_rejects_invalid_or_unbounded_scripts(steps):
    with pytest.raises(ValueError):
        validate_script(script(steps))


def test_real_story_session_isolated_from_user_data(tmp_path, monkeypatch):
    real = tmp_path / "real-data"
    real.mkdir()
    sentinel = real / "sentinel"
    sentinel.write_text("do not touch", encoding="utf-8")
    monkeypatch.setenv("FORSAKEN_TENET_DATA_DIR", str(real))
    monkeypatch.setenv("SDL_VIDEODRIVER", "invalid-driver")
    monkeypatch.setenv("SDL_AUDIODRIVER", "invalid-driver")
    output = tmp_path / "story"
    assert main(["--scenario", "story", "--output-dir", str(output)]) == 0
    report = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assert report["status"] == "passed"
    assert report["final_state"]["view"]["transcript_count"] == 2
    with Image.open(output / "history-resized.png") as image:
        assert image.size == (800, 600)
        assert len(image.getcolors(maxcolors=1000000)) > 100
    assert sentinel.read_text(encoding="utf-8") == "do not touch"
    assert list(real.iterdir()) == [sentinel]
    assert (output / "user-data").is_dir()


def test_single_combat_replay_defeats_full_health_rat(tmp_path):
    output = tmp_path / "combat"
    assert main(["--scenario", "combat", "--seed", "42", "--output-dir", str(output)]) == 0
    before = json.loads((output / "combat.json").read_text())
    after = json.loads((output / "attack-result.json").read_text())
    assert before["combat"]["members"][0]["name"] == "Giant Rat"
    assert before["combat"]["members"][0]["health"] == before["combat"]["members"][0]["health_max"]
    assert before["combat"]["members"][0]["health"] > 1
    assert after["combat"]["living_count"] == 0


def test_failure_artifacts_and_existing_output_protection(tmp_path):
    source = tmp_path / "source.json"
    source.write_text(
        json.dumps(
            script(
                [
                    {"op": "capture", "name": "before"},
                    {"op": "expect", "path": "view.current_option", "equals": 99},
                ]
            )
        ),
        encoding="utf-8",
    )
    output = tmp_path / "failure"
    args = ["--script", str(source), "--output-dir", str(output)]
    assert main(args) == 1
    report = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assert report["status"] == "failed"
    assert "expected 99; observed 0" in report["error"]
    assert (output / "before.png").is_file()
    assert (output / "failure-diagnostic.png").is_file()
    trace = [json.loads(line) for line in (output / "trace.jsonl").read_text().splitlines()]
    assert trace[-1]["event"] == "failed"
    with pytest.raises(SystemExit) as exc:
        main(args)
    assert exc.value.code == 2
    assert json.loads((output / "report.json").read_text()) == report


def test_supervisor_enforces_wall_clock_timeout(tmp_path):
    source = tmp_path / "source.json"
    source.write_text(json.dumps(script([{"op": "wait", "frames": 600}])), encoding="utf-8")
    output = tmp_path / "timeout"
    assert main(["--script", str(source), "--output-dir", str(output), "--timeout", "1"]) == 1
    report = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assert report["status"] == "timeout"
    assert (output / "worker.log").is_file()


def test_real_mouse_click_and_quit(tmp_path):
    source = tmp_path / "source.json"
    source.write_text(
        json.dumps(
            script(
                [
                    {"op": "click", "x": 1, "y": 1},
                    {"op": "capture", "name": "clicked"},
                    {"op": "quit"},
                    # quit must be last; validate final state from report, not an additional operation.
                ]
            )
        ),
        encoding="utf-8",
    )
    output = tmp_path / "click-quit"
    assert main(["--script", str(source), "--output-dir", str(output)]) == 0
    report = json.loads((output / "report.json").read_text())
    assert report["final_state"]["quit_requested"] is True
    assert report["final_state"]["running"] is False
    assert (output / "clicked.png").is_file()


def test_navigation_readiness_observes_runtime_and_entry_guards(monkeypatch):
    from src.ui_pygame.gui.dungeon_manager.navigation import DungeonNavigationMixin
    from src.ui_pygame.gui.dungeon_runtime import DungeonExplorationState
    from tools.runtime_session_worker import snapshot

    now = 1000
    monkeypatch.setattr(pygame.time, "get_ticks", lambda: now)
    presenter = SimpleNamespace(screen=pygame.Surface((640, 480)), width=640, height=480)
    manager = DungeonNavigationMixin()
    manager.presenter = presenter
    manager._navigation_input_suppressed_until = 1350
    manager._navigation_keys_awaiting_release = {pygame.K_UP}
    current = DungeonExplorationState(manager)
    runtime = SimpleNamespace(current=current, depth=1, running=True, quit_requested=False)
    game = SimpleNamespace(presenter=presenter, player_char=None, dungeon_manager=manager)

    def ready():
        return snapshot(game, runtime, 0)["view"]["navigation_ready"]

    assert ready() is False
    current.ready = True
    current._armed = True
    manager._release_navigation_input(pygame.K_UP)
    assert ready() is False  # Release alone does not expire the entry cooldown.
    now = 1349
    assert ready() is False
    now = 1350
    assert ready() is True
    manager._navigation_keys_awaiting_release.add(pygame.K_UP)
    assert ready() is False  # Cooldown alone does not release a held key.
    manager._release_navigation_input(pygame.K_UP)
    current._armed = False
    assert ready() is False  # A modal return must also re-arm runtime input.
    current._armed = True
    assert ready() is True


@pytest.mark.parametrize(
    "scenario",
    (
        "keyed-door",
        "paired-combat",
        "patrol-report",
        "watchpost",
        "spring",
        "grotto",
        "conservatory",
        "foundry",
        "polaris-survey",
        "red-alert",
        "nightmare-flight",
        "jester-masks",
        "iron-golem-vents",
        "beholder-ray",
        "behemoth-meteor",
        "red-dragon-breath",
        "cerberus-maul",
    ),
)
def test_connected_gameplay_runtime_scenarios(tmp_path, scenario):
    output = tmp_path / scenario
    assert main(["--scenario", scenario, "--output-dir", str(output)]) == 0
    report = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assert report["status"] == "passed"
    state = report["final_state"]
    if scenario == "keyed-door":
        assert state["player"]["old_keys"] == 0
        assert (state["player"]["x"], state["player"]["y"]) == (11, 18)
        assert state["dungeon"] == {"barghest_door_locked": False, "barghest_door_open": True}
        assert (output / "unlock-prompt.png").is_file()
        script_steps = json.loads((output / "script.json").read_text())["steps"]
        trace = [json.loads(line) for line in (output / "trace.jsonl").read_text().splitlines()]
        completed = {
            entry["index"]: entry["state"] for entry in trace if entry["event"] == "step-end"
        }
        moves = [
            index
            for index, step in enumerate(script_steps, 1)
            if step == {"op": "key", "key": "up"}
        ]
        assert len(moves) == 2
        for index in moves:
            assert completed[index - 1]["view"]["navigation_ready"] is True
        assert completed[moves[0]]["player"]["x"] == 10
    elif scenario == "nightmare-flight":
        assert state["combat"]["nightmare_phase"] == "airborne"
        assert state["combat"]["nightmare_flying"] is True
        assert state["combat"]["phase_label"] is None
        for name in ("nightmare-airborne", "nightmare-grounded", "nightmare-takeoff"):
            assert (output / f"{name}.png").is_file()
        grounded = json.loads((output / "nightmare-grounded.json").read_text())
        assert grounded["combat"]["nightmare_flying"] is False
        assert grounded["combat"]["phase_label"] is None
    elif scenario == "jester-masks":
        assert state["combat"]["jester_form"] == "amber"
        assert state["combat"]["jester_picture"] == "jester1.png"
        assert state["combat"]["phase_label"] == "Yellow Heckler"
        warning = json.loads((output / "jester-warning.json").read_text())
        assert warning["screen"] == "CombatTurnState"
        assert warning["combat"]["jester_next_form"] == "amber"
        for name in ("jester-crimson", "jester-warning", "jester-amber"):
            assert (output / f"{name}.png").is_file()
    elif scenario == "iron-golem-vents":
        assert state["combat"]["golem_phase"] == "venting"
        assert state["combat"]["phase_label"] == "Core exposed"
        warning = json.loads((output / "golem-warning.json").read_text())
        assert warning["screen"] == "CombatTurnState"
        assert warning["combat"]["golem_phase"] == "sealed"
        assert warning["combat"]["golem_turns"] == 2
        for name in ("golem-sealed", "golem-warning", "golem-venting"):
            assert (output / f"{name}.png").is_file()
    elif scenario == "beholder-ray":
        assert state["combat"]["ray_guarded"] is True
        assert state["combat"]["ray_charging"] is False
        assert 0 < state["player"]["health"] < state["player"]["health_max"]
        warning = json.loads((output / "ray-warning.json").read_text())
        assert warning["combat"]["ray_warning"] is True
        assert "Ray focusing" in warning["combat"]["phase_label"]
        for name in ("ray-warning", "ray-guarded"):
            assert (output / f"{name}.png").is_file()
    elif scenario == "behemoth-meteor":
        before = json.loads((output / "before-lethal-hit.json").read_text())
        assert before["combat"]["phase_label"] is None
        hit = json.loads((output / "lethal-meteor.json").read_text())
        assert hit["combat"]["meteor_reactions"] == 1
        assert hit["combat"]["living_count"] == 0
        assert state["combat"]["outcome"] == "defeat"
        assert state["combat"]["reward_xp"] == state["combat"]["reward_gold"] == 0
        assert state["player"]["health"] == 0
        assert (output / "lethal-meteor.png").is_file()
    elif scenario in ("red-dragon-breath", "cerberus-maul"):
        assert state["combat"]["late_phase"] == (
            "grounded" if scenario == "red-dragon-breath" else "recovering"
        )
        assert state["combat"]["late_charge_guarded"] is True
        assert state["combat"]["late_charge_active"] is False
        if scenario == "red-dragon-breath":
            assert state["combat"]["phase_label"] is None
        assert 0 < state["player"]["health"] < state["player"]["health_max"]
        warning = json.loads((output / "charge-warning.json").read_text())
        assert warning["combat"]["late_charge_warning"] is True
        assert "charging" in warning["combat"]["phase_label"]
        for name in ("charge-warning", "guarded-release", "exposed-window"):
            assert (output / f"{name}.png").is_file()
    elif scenario == "patrol-report":
        assert (state["player"]["x"], state["player"]["y"], state["player"]["z"]) == (6, 9, 1)
        assert state["patrol"]["completed"] is True
        assert state["patrol"]["tally_read"] is True
        assert state["patrol"]["lantern_read"] is True
        for name in ("patrol-approach", "patrol-tally", "patrol-lantern", "patrol-return-ready"):
            assert (output / f"{name}.png").is_file()
    elif scenario == "watchpost":
        assert (state["player"]["x"], state["player"]["y"], state["player"]["z"]) == (0, 3, 2)
        assert (output / "watchpost-orders.png").is_file()
        assert (output / "watchpost-entry.png").is_file()
    elif scenario == "spring":
        assert (state["player"]["x"], state["player"]["y"], state["player"]["z"]) == (4, 9, 3)
        assert state["player"]["old_keys"] == 0
        assert state["spring"] == {"vials": 0, "water": 1, "completed": True, "door_open": True}
        assert (output / "spring-collection.png").is_file()
    elif scenario == "conservatory":
        assert state["conservatory"] == {"stage": "nest", "completed": False}
        assert (state["player"]["x"], state["player"]["y"], state["player"]["z"]) == (2, 11, 3)
        assert (output / "conservatory-record.png").is_file()
    elif scenario == "red-alert":
        assert state["red_alert"] == {
            "visible": True,
            "messages": 1,
            "warned": False,
            "triggered": False,
        }
        for name in ("red-alert-ahead", "red-alert-map"):
            assert (output / f"{name}.png").is_file()
    elif scenario == "polaris-survey":
        assert state["survey"] == {"stage": "marker", "completed": False}
        for name in ("survey-entry", "survey-ledger", "survey-return"):
            assert (output / f"{name}.png").is_file()
    elif scenario == "foundry":
        assert state["foundry"] == {"released": True, "completed": True}
        assert (state["player"]["x"], state["player"]["y"], state["player"]["z"]) == (4, 0, 4)
        assert (output / "foundry-release.png").is_file()
    elif scenario == "grotto":
        assert (state["player"]["x"], state["player"]["y"], state["player"]["z"]) == (2, 8, 3)
        assert state["grotto"] == {
            "restored": True,
            "stage": "channel",
            "completed": True,
            "spring_door_locked": True,
        }
        for name in ("grotto-basin", "grotto-blocked", "grotto-restored", "grotto-return"):
            assert (output / f"{name}.png").is_file()
    else:
        assert state["combat"]["focus_target_id"] == "left"
        assert state["combat"]["living_slots"] == {"slot_0": True, "slot_1": False}
        assert (output / "right-defeated.png").is_file()


@pytest.mark.parametrize("scenario", ("application", "application-load"))
def test_application_root_runtime_scenarios(tmp_path, scenario):
    output = tmp_path / scenario
    assert main(["--scenario", scenario, "--output-dir", str(output)]) == 0
    report = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assert report["status"] == "passed"
    state = report["final_state"]
    assert state["depth"] == 2
    if scenario == "application":
        assert state["screen"] == "MainMenuScreen"
        assert (output / "application-settings-resized.png").is_file()
    else:
        assert state["screen"] == "DungeonExplorationState"
        assert state["player"]["z"] == 1
        assert (output / "alchemist.png").is_file()
