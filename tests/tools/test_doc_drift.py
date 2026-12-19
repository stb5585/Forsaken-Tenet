"""Semantic drift must be detected even when links and imports remain valid."""

from datetime import date
from pathlib import Path
from shutil import copy2

import pytest

from tools import check_doc_drift as drift
from tools import repo_health

INPUTS = (
    drift.RUNTIME,
    drift.RUNTIME_DOC,
    drift.CAMPAIGN,
    drift.CAMPAIGN_DOC,
    drift.ART,
    drift.ART_DOC,
    drift.BUDGET,
    drift.ROADMAP,
    drift.PRESENTATION,
    drift.DIALOGUE_MAP,
    drift.STORY,
    drift.ENCOUNTERS,
    drift.ENCOUNTER_DOC,
    drift.PROJECT,
    drift.CI,
    drift.AGENT,
    drift.AGENT_DOC,
    drift.TEST_DOC,
)


@pytest.fixture
def checkout(tmp_path):
    for name in INPUTS:
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        copy2(drift.ROOT / name, target)
    return tmp_path


def edit(root: Path, name: str, old: str, new: str):
    path = root / name
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def test_real_checkout_and_current_claim_inventory():
    findings, metrics = drift.collect(drift.ROOT)
    assert findings == []
    assert metrics == {"semantic_claims_checked": 30, "semantic_claims_passed": 30}


@pytest.mark.parametrize(
    "path,old,new,subject",
    [
        (drift.RUNTIME_DOC, "200-step limit", "300-step limit", "replay.steps"),
        (drift.RUNTIME, "MAX_STEPS = 200", "MAX_STEPS = 300", "replay.steps"),
        (drift.RUNTIME, "VERSION = 1", "VERSION = 2", "replay.version"),
        (drift.RUNTIME, "MAX_TIMEOUT = 180", "MAX_TIMEOUT = 200", "replay.timeout_range"),
        (drift.RUNTIME, "MAX_TEXT_LENGTH = 256", "MAX_TEXT_LENGTH = 255", "replay.text_limit"),
        (drift.RUNTIME, "MAX_WIDTH = 1920", "MAX_WIDTH = 2000", "replay.width"),
        (drift.RUNTIME_DOC, "| `title` |", "| `renamed` |", "replay.scenarios"),
        (drift.RUNTIME_DOC, "| `capture` |", "| `renamed` |", "replay.operations"),
        (drift.RUNTIME, '"quit": set(),', '"quit": set(), "extra": set(),', "replay.operations"),
        (drift.CI, "for scene in title naming", "for scene in title", "replay.ci_scenarios"),
        (drift.CAMPAIGN_DOC, "| `collection` |", "| `missing` |", "campaign.scenarios"),
        (drift.ART, "(1024, 1280)", "(1200, 1280)", "art.bounds.Vesperion combat sprite"),
        (drift.ART_DOC, "640×512", "640×640", "art.bounds.Item art"),
        (drift.BUDGET, "52428800", "53477376", "assets.total_allowance_bytes"),
        (drift.ROADMAP, "243,029,529-byte", "243,029,528-byte", "assets.baseline_bytes"),
        (drift.PRESENTATION, "All 70 playable", "All 71 playable", "dialogue.appearance_count"),
        (
            drift.STORY,
            "MAX_VISIBLE_PORTRAITS = 3",
            "MAX_VISIBLE_PORTRAITS = 4",
            "dialogue.visible_cap",
        ),
        (
            drift.ENCOUNTERS,
            "QUALIFIED_PILOT3_PAIR_KEYS: tuple[str, ...] = ()",
            'QUALIFIED_PILOT3_PAIR_KEYS: tuple[str, ...] = ("example",)',
            "encounters.qualified_pair_keys",
        ),
        (drift.CI, "--cov-fail-under=80", "--cov-fail-under=79", "quality.coverage_floor"),
        (
            drift.AGENT_DOC,
            "80% source coverage floor",
            "79% source coverage floor",
            "quality.coverage_floor",
        ),
        (
            drift.TEST_DOC,
            "  tools/characterize_foundational_contract.py",
            "  tools/other.py",
            "quality.strict_mypy_targets",
        ),
    ],
)
def test_source_and_document_changes_fail_closed(checkout, path, old, new, subject):
    edit(checkout, path, old, new)
    findings, metrics = drift.collect(checkout)
    assert any(f.code == "doc.semantic_drift" and f.subject == subject for f in findings)
    assert metrics["semantic_claims_passed"] < metrics["semantic_claims_checked"]


def test_coordinated_change_is_accepted_and_catalog_order_is_irrelevant(checkout):
    edit(checkout, drift.RUNTIME, "MAX_STEPS = 200", "MAX_STEPS = 300")
    edit(checkout, drift.RUNTIME_DOC, "200-step limit", "300-step limit")
    edit(checkout, drift.CI, "for scene in title naming", "for scene in naming title")
    findings, _ = drift.collect(checkout)
    assert not findings


@pytest.mark.parametrize(
    "replacement", ["", "200-step limit and 200-step limit", "unbounded steps"]
)
def test_missing_and_duplicate_claims_fail(checkout, replacement):
    edit(checkout, drift.RUNTIME_DOC, "200-step limit", replacement)
    findings, _ = drift.collect(checkout)
    assert [f.subject for f in findings] == ["replay.steps"]


def test_fenced_and_historical_text_cannot_satisfy_missing_claim(checkout):
    edit(checkout, drift.RUNTIME_DOC, "200-step limit", "300-step limit")
    doc = checkout / drift.RUNTIME_DOC
    doc.write_text(doc.read_text() + "\n```text\n200-step limit\n```\n")
    history = checkout / "docs/history"
    history.mkdir()
    (history / "past.md").write_text("200-step limit", encoding="utf-8")
    findings, _ = drift.collect(checkout)
    assert [f.subject for f in findings] == ["replay.steps"]
    original = findings[0].to_record()["id"]
    doc.write_text("\n\n" + doc.read_text())
    moved, _ = drift.collect(checkout)
    assert moved[0].to_record()["id"] == original
    assert moved[0].lines[0] == findings[0].lines[0] + 2


def test_duplicate_scenario_rows_are_detected(checkout):
    edit(checkout, drift.RUNTIME_DOC, "| `title` |", "| `title` | duplicate |\n| `title` |")
    findings, _ = drift.collect(checkout)
    assert [f.subject for f in findings] == ["replay.scenarios"]


@pytest.mark.parametrize(
    "row", ["| extra | undocumented format |", "| `extra` | undocumented scenario |"]
)
def test_unregistered_scenario_rows_fail(checkout, row):
    edit(checkout, drift.RUNTIME_DOC, "| `title` |", row + "\n| `title` |")
    findings, _ = drift.collect(checkout)
    assert [f.subject for f in findings] == ["replay.scenarios"]


@pytest.mark.parametrize("new", ["--cov-fail-under=80.5", "# --cov-fail-under=80"])
def test_coverage_command_must_be_an_exact_active_argument(checkout, new):
    edit(checkout, drift.CI, "--cov-fail-under=80", new)
    findings, _ = drift.collect(checkout)
    assert [f.subject for f in findings] == ["quality.coverage_floor"]


@pytest.mark.parametrize(
    "source",
    [
        "MAX_STEPS = int('200')",
        "MAX_STEPS = 200\nMAX_STEPS = 200",
        "MAX_STEPS = True",
        "MAX_STEPS = 0",
    ],
)
def test_nonliteral_ambiguous_and_wrong_type_authorities_are_incomplete(checkout, source):
    edit(checkout, drift.RUNTIME, "MAX_STEPS = 200", source)
    edit(checkout, drift.ART_DOC, "640×512", "640×640")
    findings, metrics = drift.collect(checkout)
    assert {f.code for f in findings} == {"doc.semantic_authority", "doc.semantic_drift"}
    assert metrics["semantic_claims_checked"] < 30


def test_required_missing_document_and_authority_fail_without_execution(checkout):
    (checkout / drift.ENCOUNTER_DOC).unlink()
    (checkout / drift.RUNTIME).unlink()
    findings, _ = drift.collect(checkout)
    assert {(f.code, f.subject) for f in findings} == {
        ("doc.semantic_authority", "runtime"),
        ("doc.semantic_authority", "encounters"),
    }


def test_cli_failure_and_real_audit_integration(checkout, monkeypatch, capsys):
    edit(checkout, drift.RUNTIME_DOC, "200-step limit", "300-step limit")
    monkeypatch.setattr(drift, "ROOT", checkout)
    assert drift.main([]) == 1
    assert "replay.steps" in capsys.readouterr().out
    actual_collect = drift.collect
    monkeypatch.setattr(drift, "collect", lambda root: actual_collect(checkout))
    report, _ = repo_health.audit(repo_health.ROOT, date(2026, 12, 19))
    assert report["checks"]["semantic_documentation"] == "failed"
    assert report["status"] == "failed"
    assert report["metrics"]["semantic_claims_passed"] == 29
    (checkout / drift.RUNTIME).unlink()
    incomplete, _ = repo_health.audit(repo_health.ROOT, date(2026, 12, 19))
    assert incomplete["checks"]["semantic_documentation"] == "incomplete"
    assert repo_health.compare(report, incomplete)["status"] == "unavailable"
