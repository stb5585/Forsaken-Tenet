"""Phase 15 matched case reporting and human reviewer calibration (fixtures only)."""

import copy
import json

import pytest
import test_agent_task
from test_agent_review import response
from test_agent_task import FixtureProcess, manifest, prepare_run

from tools import agent_review, agent_task
from tools.agent_task_report import collect, compare_backends, make_report, summarize

repository = test_agent_task.repository


def run_case(repository, tmp_path, name, model, worker, task=None):
    root = tmp_path / name
    root.mkdir()
    run, _ = prepare_run(repository, root, task)
    agent_task.execute(repository, run, codex="/fake/codex", model=model, process=worker)
    return run


def test_exact_task_matched_across_configurations(repository, tmp_path):
    first = run_case(repository, tmp_path, "first", "a", FixtureProcess())
    second = run_case(repository, tmp_path, "second", "b", FixtureProcess(retry=True))
    blocked = run_case(repository, tmp_path, "blocked", "b", FixtureProcess(preflight_failure=True))
    changed = manifest()
    changed["title"] = "Different task despite same ID"
    different = run_case(repository, tmp_path, "different", "a", FixtureProcess(), changed)
    study = make_report([first, second, blocked, different])["backend_comparison"]
    assert not study["excluded_branches"] and not study["unpaired_configurations"]
    pair = study["pairs"][0]
    assert pair["environment"]["evidence_kind"] == "fixture"
    assert [c["requested_model"] for c in pair["configurations"]] == ["a", "b"]
    exact = next(c for c in pair["cases"] if c["matched"])
    assert exact["outcome_comparable"]
    assert exact["metrics"][0]["first_attempt_success"]["rate"] == 1
    assert exact["metrics"][1]["first_attempt_success"]["rate"] == 0
    assert exact["metrics"][1]["eventual_success"]["rate"] == 1
    assert exact["metrics"][1]["infrastructure_blocked_runs"] == 1
    unmatched = next(c for c in pair["cases"] if not c["matched"])
    assert not unmatched["outcome_comparable"]
    assert unmatched["metrics"][1] is None

    only_blocked = make_report([first, blocked])["backend_comparison"]["pairs"][0]["cases"][0]
    assert only_blocked["matched"] and not only_blocked["outcome_comparable"]
    assert only_blocked["metrics"][1]["eventual_success"]["rate"] is None


@pytest.mark.parametrize(
    "field,value",
    [
        ("base", "1" * 40),
        ("host", {"system": "different"}),
        ("runner_revision", "2" * 40),
        ("profile", "code"),
        ("evidence_kind", "live"),
    ],
)
def test_environment_mismatch_does_not_pair(repository, tmp_path, field, value):
    first = run_case(repository, tmp_path, "first", "a", FixtureProcess())
    second = run_case(repository, tmp_path, "second", "b", FixtureProcess())
    a, b = collect(first), collect(second)
    b["cohort"][field] = value
    result = compare_backends([a, b])
    assert not result["pairs"]


def test_exploratory_legacy_and_mixed_runs_are_excluded(repository, tmp_path):
    run = run_case(repository, tmp_path, "first", "a", FixtureProcess())
    row = collect(run)
    for delta in (
        {"runner_dirty": True},
        {"exploratory_run": row["branch"]},
        {"backends": None},
        {"requested_model": None},
        {"evidence_kind": "mixed"},
        {"evidence_kind": "not_executed"},
    ):
        altered = copy.deepcopy(row)
        altered["cohort"].update(delta)
        study = compare_backends([altered])
        assert study["excluded_branches"] == [row["branch"]]
        assert not study["pairs"] and not study["unpaired_configurations"]


def test_exact_review_human_calibration_separate_from_verdict(repository, tmp_path):
    run = run_case(repository, tmp_path, "review", "a", FixtureProcess())
    packet = agent_review.prepare(repository, run)
    proposed = response(
        packet,
        findings=[
            {
                "severity": "major",
                "path": "docs/owner.md",
                "line": 1,
                "detail": "Incorrect description",
                "correction": "Correct owner docs",
            }
        ],
    )
    proposed["criteria"][0]["assessment"] = "not_assessed"
    source = tmp_path / "response.json"
    source.write_text(json.dumps(proposed))
    report = agent_review.record(repository, run, source)
    recorded = json.loads((run / "independent-review/state.json").read_text())
    criteria = {c["id"]: "satisfied" for c in proposed["criteria"]}
    calibration = {
        "version": 1,
        "commit": report["commit"],
        "packet_digest": packet["digest"],
        "report_digest": recorded["report_digest"],
        "criteria": criteria,
        "findings": ["disputed"],
        "missed_material_findings": None,
    }
    path = run / "reviewer-assessment.json"
    path.write_text(json.dumps(calibration))
    row = collect(run)
    assert row["independent_review"]["verdict"] == "changes_requested"
    result = row["independent_review"]["human_assessment"]
    assert result["criterion_agreement"]["numerator"] == len(criteria) - 1
    assert result["criterion_agreement"]["denominator"] == len(criteria)
    assert result["reviewer_abstentions"] == 1
    assert result["finding_assessments"] == {"disputed": 1}
    cohort = summarize([row])["independent_review"]["by_provider"][0]
    assert cohort["identity"]["kind"] == "external"
    assert cohort["human_calibration"]["review_reports_assessed"] == 1
    assert cohort["human_calibration"]["missed_material_findings"]["total"] is None

    for delta in (
        {"commit": "0" * 40},
        {"packet_digest": "0" * 64},
        {"report_digest": "0" * 64},
        {"criteria": {}},
        {"findings": []},
        {"missed_material_findings": True},
    ):
        path.write_text(json.dumps({**calibration, **delta}))
        with pytest.raises(ValueError, match="recorded review"):
            collect(run)


def test_calibration_without_a_recorded_review_rejected(repository, tmp_path):
    run = run_case(repository, tmp_path, "missing", "a", FixtureProcess())
    (run / "reviewer-assessment.json").write_text("{}")
    with pytest.raises(ValueError, match="recorded independent review"):
        collect(run)


def test_prepare_pins_exact_current_master_and_manifest_before_allocating(repository, tmp_path):
    from tools.agent_task_contract import task_digest

    task = manifest()
    path = tmp_path / "task.json"
    path.write_text(json.dumps(task))
    base = test_agent_task.git(repository, "rev-parse", "origin/master")
    run = tmp_path / "run"
    branches = test_agent_task.git(repository, "branch", "--list")
    with pytest.raises(ValueError, match="approved pilot case"):
        agent_task.prepare(repository, path, run, expected_task_digest="0" * 64)
    with pytest.raises(ValueError, match="approved pilot base"):
        agent_task.prepare(repository, path, run, expected_base="0" * 40)
    assert not run.exists()
    assert test_agent_task.git(repository, "branch", "--list") == branches
    state = agent_task.prepare(
        repository, path, run, expected_base=base, expected_task_digest=task_digest(task)
    )
    assert state["base"] == base and state["task_digest"] == task_digest(task)
