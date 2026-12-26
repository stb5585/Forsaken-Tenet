"""Receipt guards for the independent Nightmare readiness report."""

import pytest

from tools.nightmare_readiness_report import followthrough_row, nightmare_row


def receipt():
    return {
        "route": "Mage/Sorcerer/Wizard",
        "profile": "expanded",
        "seed": 42,
        "preparation": "review",
        "pacing": "patrols",
        "stage": "Ending complete",
        "failure": "",
        "level": 80,
        "class": "Wizard",
        "promotion_tier": 3,
        "invalid_intents": 0,
        "story": {"main_story_complete": True},
        "completed_bosses": "Nightmare;Vesperion (true-final)",
        "battle_evidence": [],
    }


def test_nightmare_receipt_rejects_incomplete_matched_replays():
    row = receipt()
    row["battle_evidence"] = [
        {
            "label": "Nightmare",
            "before": {},
            "won": True,
            "matched_replays": [],
        }
    ]
    with pytest.raises(ValueError, match="Missing matched replays"):
        nightmare_row(18, row)


def test_followthrough_receipt_does_not_treat_false_final_as_defeat():
    row = receipt()
    row["battle_evidence"] = [
        {
            "kind": "transition",
            "label": "Vesperion",
            "won": False,
            "before": {"hp": 1},
            "enemy_hp": 100,
        }
    ]
    result = followthrough_row(18, row)
    assert result["ending"] is True
    assert not result["failure"]
    assert result["failure_entry_hp"] == ""
