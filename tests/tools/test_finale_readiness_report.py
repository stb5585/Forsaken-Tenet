"""Finale evidence must not silently accept a partial or wrong-policy cohort."""

import json

import pytest

from tools.finale_readiness_report import companion_fields, load_complete


def test_complete_report_requires_all_original_cases_and_the_selected_policy(tmp_path):
    identity = {
        "route": "Pathfinder/Ranger/Beast Master",
        "profile": "normal",
        "seed": 42,
        "preparation": "review",
        "pacing": "normal",
    }
    baseline = {i: identity for i in range(88)}
    receipt = {
        **identity,
        "continuity_ready": True,
        "cerberus_ready": True,
        "companion_ready": True,
        "finale_ready": True,
        "optional_cambion_access": False,
    }
    for index in range(87):
        (tmp_path / f"route-{index:03}.json").write_text(json.dumps(receipt))
    with pytest.raises(ValueError, match="Missing continuity cases"):
        load_complete(tmp_path, baseline)
    final = tmp_path / "route-087.json"
    final.write_text(json.dumps({**receipt, "finale_ready": False}))
    with pytest.raises(ValueError, match="prospective finale policy"):
        load_complete(tmp_path, baseline)
    final.write_text(json.dumps(receipt))
    assert len(load_complete(tmp_path, baseline)) == 88
    (tmp_path / "error-087.txt").write_text("unexpected failure")
    with pytest.raises(ValueError, match="Unexpected execution errors"):
        load_complete(tmp_path, baseline)


def test_companion_receipt_distinguishes_zero_from_no_entry():
    assert companion_fields({})["health"] == ""
    state = {
        "name": "Battle Toad",
        "active": True,
        "bond": 90,
        "resources": {"health": {"current": 0, "max": 12}, "mana": {"current": 0, "max": 10}},
    }
    assert companion_fields(state) == {
        "name": "Battle Toad",
        "bond": 90,
        "health": 0,
        "health_max": 12,
        "mana": 0,
        "mana_max": 10,
    }
