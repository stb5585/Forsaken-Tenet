"""Completeness and identity checks for the earned continuity receipts."""

import json

import pytest

from tools.continuity_report import load


def test_continuity_receipts_reject_missing_cases_and_wrong_cohort(tmp_path):
    identity = {
        "route": "Mage/Sorcerer/Wizard",
        "profile": "expanded",
        "seed": 1337,
        "preparation": "review",
        "pacing": "patrols",
    }
    baseline = {0: identity, 1: identity}
    row = {**identity, "continuity_ready": True, "optional_cambion_access": False}
    path = tmp_path / "route-000.json"
    path.write_text(json.dumps(row))
    with pytest.raises(ValueError, match="Missing continuity cases"):
        load(tmp_path, baseline, {0, 1})
    assert load(tmp_path, baseline, {0, 1}, require_complete=False) == {0: row}
    with pytest.raises(ValueError, match="Incorrect continuity receipt"):
        load(tmp_path, baseline, {0}, optional=True)
    path.write_text(json.dumps({**row, "seed": 42}))
    with pytest.raises(ValueError, match="Incorrect continuity receipt"):
        load(tmp_path, baseline, {0})
