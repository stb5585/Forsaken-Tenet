"""Regression checks for lazy, identity-matched late-boss receipts."""

import json

import pytest

from tools.late_boss_report import ROUTE_KEYS, pairs, read_linked


def test_linked_paths_are_lazily_decoded_in_matched_order(tmp_path):
    before = tmp_path / "before"
    after = tmp_path / "after"
    before.mkdir()
    after.mkdir()
    identity = dict(zip(ROUTE_KEYS, ("Mage/Wizard", "expanded", 42, "review", "patrols")))
    baseline = before / "route-001.json"
    baseline.write_text(json.dumps({**identity, "value": "control"}))
    candidate = after / "route-001.json"
    candidate.write_text(json.dumps({**identity, "value": "candidate"}))
    baseline_index = read_linked(before, expected=1)
    candidate_index = read_linked(after, expected=1)
    assert list(baseline_index.paths.values()) == [baseline]
    assert [(a["value"], b["value"]) for a, b in pairs(baseline_index, candidate_index)] == [
        ("control", "candidate")
    ]
    (after / "route-002.json").write_text(candidate.read_text())
    with pytest.raises(ValueError, match="unique receipts"):
        read_linked(after, expected=2)
