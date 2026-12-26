"""Evidence export must not silently accept partial or misidentified cohorts."""

import csv
import json
from pathlib import Path

import pytest

from tools.cerberus_readiness import linked_rows

BASELINE = (
    Path(__file__).resolve().parents[2]
    / "reports/campaign_progression/2026-12-25-earned-continuity-routes.csv"
)


def test_cerberus_export_rejects_partial_cohort(tmp_path):
    with pytest.raises(ValueError, match="Missing Cerberus receipts"):
        list(linked_rows(tmp_path, BASELINE))


def test_cerberus_export_rejects_wrong_route_identity(tmp_path):
    with BASELINE.open(newline="") as stream:
        row = next(csv.DictReader(stream))
    row.update(
        cerberus_ready=True,
        continuity_ready=True,
        optional_cambion_access=False,
        seed=999,
    )
    (tmp_path / "route-000.json").write_text(json.dumps(row))
    with pytest.raises(ValueError, match="Wrong Cerberus receipt"):
        list(linked_rows(tmp_path, BASELINE))
