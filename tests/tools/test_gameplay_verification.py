"""The standalone suite is bounded, isolated, and fail-closed on missing evidence."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from tools import gameplay_verification as verification
from tools.agent_task_contract import PROTECTED_FILES
from tools.campaign_checkpoints import SCENARIOS as CAMPAIGN_SCENARIOS
from tools.runtime_session import SCENARIOS as RUNTIME_SCENARIOS
from tools.runtime_session import VERSION


def test_profiles_cover_each_catalog_and_repeat_campaign_only():
    standard = verification.matrix("standard")
    extended = verification.matrix("extended")
    assert verification.CAMPAIGN_SCENARIOS == CAMPAIGN_SCENARIOS
    assert {case.scenario for case in standard if case.family == "runtime"} == set(
        RUNTIME_SCENARIOS
    )
    assert set(standard) < set(extended)
    assert len({case.id for case in extended}) == len(extended)
    assert len(extended) == 2 * len(CAMPAIGN_SCENARIOS) + len(RUNTIME_SCENARIOS)
    runtime_seeds = {case.scenario: case.seed for case in extended if case.family == "runtime"}
    assert runtime_seeds.pop("behemoth-meteor") == 2
    assert set(runtime_seeds.values()) == {42}
    assert {case.seed for case in extended if case.family == "campaign"} == {42, 1337}
    with pytest.raises(ValueError, match="Unknown verification profile"):
        verification.matrix("missing")


def test_supervisor_import_does_not_initialize_game():
    subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; import tools.gameplay_verification; "
            "assert 'src.paths' not in sys.modules; assert 'pygame' not in sys.modules",
        ],
        cwd=verification.ROOT,
        check=True,
        timeout=10,
    )


def campaign_report(evidence, case, **overrides):
    path = case.report_path(evidence)
    path.parent.mkdir(parents=True)
    document = {
        "scenario": case.scenario,
        "seed": case.seed,
        "status": "passed",
        "checkpoints": [{"name": f"step-{i}", "state": {}} for i in range(4)],
        "active_checkpoint": "step-3",
        **overrides,
    }
    path.write_text(json.dumps(document), encoding="utf-8")
    for i in range(4):
        (path.parent / f"{i}.save").write_text("fixture", encoding="utf-8")


@pytest.mark.parametrize(
    "mode",
    [
        "valid",
        "missing",
        "wrong-seed",
        "failed",
        "timeout",
        "nonzero",
        "incomplete",
        "malformed",
        "missing-save",
    ],
)
def test_case_evidence_and_child_failure_modes(tmp_path, monkeypatch, mode):
    case = verification.Case("campaign", "collection", 1337)
    real_data = tmp_path / "real"
    real_data.mkdir()
    sentinel = real_data / "sentinel"
    sentinel.write_text("preserve")
    monkeypatch.setenv("FORSAKEN_TENET_DATA_DIR", str(real_data))

    def fake_child(command, env, log, timeout):
        assert command[:3] == [sys.executable, "-m", "tools.campaign_checkpoints"]
        private = Path(env["FORSAKEN_TENET_DATA_DIR"])
        assert private.is_dir() and not list(private.iterdir())
        assert private != real_data
        assert env["SDL_VIDEODRIVER"] == env["SDL_AUDIODRIVER"] == "dummy"
        assert timeout == verification.CASE_TIMEOUT
        log.write_text("diagnostic")
        evidence = log.parent / "evidence"
        if mode == "timeout":
            raise subprocess.TimeoutExpired(command, timeout)
        if mode == "wrong-seed":
            campaign_report(evidence, case, seed=42)
        elif mode == "failed":
            campaign_report(evidence, case, status="failed", error="assertion failed")
            return 1
        elif mode == "incomplete":
            campaign_report(evidence, case, checkpoints=[{"name": "one", "state": {}}])
        elif mode == "malformed":
            campaign_report(evidence, case)
            case.report_path(evidence).write_text("{", encoding="utf-8")
        elif mode == "missing-save":
            campaign_report(evidence, case)
            (case.report_path(evidence).parent / "0.save").unlink()
        elif mode in ("valid", "nonzero"):
            campaign_report(evidence, case)
        return 1 if mode == "nonzero" else 0

    monkeypatch.setattr(verification, "execute_child", fake_child)
    result = verification.run_case(case, tmp_path / "matrix")
    assert result["status"] == (
        "passed" if mode == "valid" else "timeout" if mode == "timeout" else "failed"
    )
    assert (tmp_path / "matrix" / result["log"]).read_text() == "diagnostic"
    assert sentinel.read_text() == "preserve"
    assert list(real_data.iterdir()) == [sentinel]
    if mode == "failed":
        assert result["error"] == "assertion failed"


def test_matrix_continues_after_failure_and_preserves_previous_report(tmp_path, monkeypatch):
    first, second = verification.matrix("standard")[:2]
    monkeypatch.setattr(verification, "matrix", lambda _: (first, second))
    seen = []

    def fake_case(case, output):
        intermediate = json.loads((output / "report.json").read_text())
        assert intermediate["cases"][len(seen)]["status"] == "running"
        seen.append(case.id)
        return {
            "id": case.id,
            "family": case.family,
            "scenario": case.scenario,
            "seed": case.seed,
            "status": "failed" if case == first else "passed",
            "elapsed_seconds": 0.1,
            "completed_units": 2,
        }

    monkeypatch.setattr(verification, "run_case", fake_case)
    output = tmp_path / "matrix"
    args = ["--output-dir", str(output)]
    assert verification.main(args) == 1
    assert seen == [first.id, second.id]
    before = (output / "report.json").read_text()
    assert json.loads(before)["status"] == "failed"
    assert "passed" in (output / "summary.md").read_text()
    with pytest.raises(SystemExit) as error:
        verification.main(args)
    assert error.value.code == 2
    assert (output / "report.json").read_text() == before


def test_process_timeout_preserves_log(tmp_path):
    command = [sys.executable, "-u", "-c", "import time; print('started'); time.sleep(60)"]
    log = tmp_path / "command.log"
    with pytest.raises(subprocess.TimeoutExpired):
        verification.execute_child(command, dict(os.environ), log, 1)
    assert log.read_text().strip() == "started"


@pytest.mark.parametrize("mode", ("valid", "incomplete-trace", "missing-capture", "wrong-script"))
def test_runtime_evidence_requires_trace_and_captures(tmp_path, mode):
    case = verification.Case("runtime", "title", 42)
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    steps = RUNTIME_SCENARIOS["title"]
    (evidence / "report.json").write_text(
        json.dumps({"scenario": "title", "seed": 42, "status": "passed", "final_state": {}})
    )
    (evidence / "script.json").write_text(
        json.dumps(
            {
                "version": VERSION,
                "scenario": "title",
                "steps": steps if mode != "wrong-script" else [],
            }
        )
    )
    completed = len(steps) if mode != "incomplete-trace" else len(steps) - 1
    (evidence / "trace.jsonl").write_text(
        "\n".join(json.dumps({"event": "step-end", "index": i + 1}) for i in range(completed))
    )
    for step in steps:
        if step["op"] == "capture" and mode != "missing-capture":
            for suffix in ("png", "json"):
                (evidence / f"{step['name']}.{suffix}").touch()
    if mode == "valid":
        assert verification.validate_evidence(case, evidence) == len(steps)
    else:
        with pytest.raises(ValueError):
            verification.validate_evidence(case, evidence)


def test_real_campaign_case_evidence(tmp_path):
    case = verification.Case("campaign", "collection", 1337)
    result = verification.run_case(case, tmp_path)
    assert result["status"] == "passed"
    assert result["completed_units"] == 4
    assert (tmp_path / result["report"]).is_file()


def test_scheduled_workflow_read_only_and_excludes_private_data():
    workflow = yaml.safe_load(
        (verification.ROOT / ".github/workflows/gameplay-verification.yml").read_text()
    )
    assert workflow["permissions"] == {"contents": "read"}
    triggers = workflow[True]  # PyYAML's YAML 1.1 parser decodes unquoted 'on' as True.
    assert set(triggers) == {"schedule", "workflow_dispatch"}
    steps = workflow["jobs"]["gameplay"]["steps"]
    assert steps[0]["with"]["persist-credentials"] is False
    upload = next(
        step for step in steps if step.get("uses", "").startswith("actions/upload-artifact")
    )
    paths = upload["with"]["path"].splitlines()
    assert all(
        "**" not in path
        and ".save" not in path
        and "private-data" not in path
        and "user-data" not in path
        for path in paths
    )
    assert "tools/gameplay_verification.py" in PROTECTED_FILES
    assert "tools/campaign_checkpoints.py" in PROTECTED_FILES
