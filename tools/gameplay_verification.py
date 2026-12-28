"""Run fixed gameplay verification profiles without an agent or Codex sandbox."""

from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from tools.development_resources import suite_cli
from tools.runtime_session import DEFAULT_TIMEOUT, SCENARIOS, VERSION, scenario_seed, write_json

ROOT = Path(__file__).resolve().parents[1]
# A deliberate, reviewed matrix. A regression test requires campaign catalog parity.
CAMPAIGN_CHECKPOINT_COUNTS = {
    "collection": 4,
    "first-report": 6,
    "campaign-continuity": 11,
    "promotions": 2,
    "boss-recovery": 5,
    "mage-promotions": 2,
    "footpad-promotions": 2,
    "healer-promotions": 2,
    "pathfinder-promotions": 2,
}
CAMPAIGN_SCENARIOS = tuple(CAMPAIGN_CHECKPOINT_COUNTS)
CASE_TIMEOUT = DEFAULT_TIMEOUT + 15


@dataclass(frozen=True)
class Case:
    family: str
    scenario: str
    seed: int

    @property
    def id(self) -> str:
        return f"{self.family}-{self.scenario}-{self.seed}"

    def command(self, evidence: Path) -> list[str]:
        module = "runtime_session" if self.family == "runtime" else "campaign_checkpoints"
        return [
            sys.executable,
            "-m",
            f"tools.{module}",
            "--scenario",
            self.scenario,
            "--seed",
            str(self.seed),
            "--output-dir",
            str(evidence),
        ]

    def report_path(self, evidence: Path) -> Path:
        return evidence / (self.scenario if self.family == "campaign" else "") / "report.json"


def matrix(profile: str) -> tuple[Case, ...]:
    """Run every built-in case; extended repeats campaign checkpoints at a second seed."""
    if profile not in ("standard", "extended"):
        raise ValueError(f"Unknown verification profile: {profile}")
    seeds = (1337, 42) if profile == "extended" else (1337,)
    return tuple(
        Case("campaign", scenario, seed) for seed in seeds for scenario in CAMPAIGN_SCENARIOS
    ) + tuple(Case("runtime", scenario, scenario_seed(scenario)) for scenario in SCENARIOS)


def checkout_identity() -> dict:
    """Identify the evaluated checkout, including uncommitted changes when available."""
    identity = {"revision": None, "working_tree_dirty": None}
    try:
        for field, args in (
            ("revision", ["rev-parse", "HEAD"]),
            ("working_tree_dirty", ["status", "--porcelain"]),
        ):
            value = subprocess.run(
                ["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=5, check=True
            ).stdout.strip()
            identity[field] = bool(value) if field == "working_tree_dirty" else value
    except (OSError, subprocess.SubprocessError):
        pass
    return identity


def execute_child(command: list[str], env: dict, log: Path, timeout: int) -> int:
    """Bound each entire process group, including the runtime supervisor's SDL worker."""
    with log.open("w", encoding="utf-8") as stream:
        process = subprocess.Popen(
            command,
            cwd=ROOT,
            env=env,
            stdout=stream,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        try:
            return process.wait(timeout=timeout)
        except BaseException:
            # Also clean up descendants if an interactive invocation is interrupted.
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
            raise


def validate_evidence(case: Case, evidence: Path) -> int:
    """A zero exit code is insufficient: verify the matching completed child evidence."""
    report = json.loads(case.report_path(evidence).read_text(encoding="utf-8"))
    if not isinstance(report, dict) or (
        report.get("scenario") != case.scenario
        or type(report.get("seed")) is not int
        or report["seed"] != case.seed
        or report.get("status") != "passed"
    ):
        raise ValueError("child report does not identify this passed case")
    if case.family == "campaign":
        checkpoints = report.get("checkpoints")
        if (
            not isinstance(checkpoints, list)
            or len(checkpoints) != CAMPAIGN_CHECKPOINT_COUNTS[case.scenario]
        ):
            raise ValueError("missing completed campaign checkpoints")
        if any(
            not isinstance(entry, dict)
            or not entry.get("name")
            or not isinstance(entry.get("state"), dict)
            for entry in checkpoints
        ):
            raise ValueError("invalid campaign checkpoint evidence")
        names = [entry["name"] for entry in checkpoints]
        if (
            not all(isinstance(name, str) for name in names)
            or len(set(names)) != len(names)
            or report.get("active_checkpoint") != names[-1]
        ):
            raise ValueError("invalid campaign checkpoint sequence")
        if len(list(case.report_path(evidence).parent.glob("*.save"))) != len(checkpoints):
            raise ValueError("missing campaign checkpoint saves")
        return len(checkpoints)

    script = json.loads((evidence / "script.json").read_text(encoding="utf-8"))
    if script != {"version": VERSION, "scenario": case.scenario, "steps": SCENARIOS[case.scenario]}:
        raise ValueError("runtime evidence does not match the fixed script")
    if not isinstance(report.get("final_state"), dict):
        raise ValueError("missing runtime final state")
    entries = [
        json.loads(line)
        for line in (evidence / "trace.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    completed = [
        entry.get("index")
        for entry in entries
        if isinstance(entry, dict) and entry.get("event") == "step-end"
    ]
    if completed != list(range(1, len(script["steps"]) + 1)):
        raise ValueError("runtime trace does not contain every completed step")
    for step in script["steps"]:
        if step["op"] == "capture" and not all(
            (evidence / f"{step['name']}.{suffix}").is_file() for suffix in ("png", "json")
        ):
            raise ValueError(f"missing runtime capture: {step['name']}")
    return len(completed)


def run_case(case: Case, output: Path, timeout: int = CASE_TIMEOUT) -> dict:
    directory = output / "cases" / case.id
    directory.mkdir(parents=True, exist_ok=False)
    evidence = directory / "evidence"
    private = directory / "private-data"
    private.mkdir()
    env = dict(
        os.environ,
        FORSAKEN_TENET_DATA_DIR=str(private),
        SDL_VIDEODRIVER="dummy",
        SDL_AUDIODRIVER="dummy",
        PYGAME_HIDE_SUPPORT_PROMPT="1",
        PYTHONHASHSEED="0",
        PYTHONUNBUFFERED="1",
    )
    command = case.command(evidence)
    result = {
        "id": case.id,
        "family": case.family,
        "scenario": case.scenario,
        "seed": case.seed,
        "status": "failed",
        "exit_code": None,
        "completed_units": None,
        "error": None,
        "report": str(case.report_path(evidence).relative_to(output)),
        "log": str((directory / "command.log").relative_to(output)),
        "command": command,
    }
    started = time.monotonic()
    try:
        result["exit_code"] = execute_child(command, env, directory / "command.log", timeout)
        if result["exit_code"] != 0:
            # Keep the child report and log for the precise failing assertion.
            result["error"] = f"child exited with code {result['exit_code']}"
            try:
                child = json.loads(case.report_path(evidence).read_text(encoding="utf-8"))
                if isinstance(child, dict) and child.get("status") == "timeout":
                    result["status"] = "timeout"
                if isinstance(child, dict) and isinstance(child.get("error"), str):
                    result["error"] = child["error"]
            except (OSError, ValueError):
                pass
        else:
            result["completed_units"] = validate_evidence(case, evidence)
            result["status"] = "passed"
    except subprocess.TimeoutExpired:
        result.update(status="timeout", error=f"case exceeded {timeout}s; process group stopped")
    except (OSError, ValueError) as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
    result["elapsed_seconds"] = round(time.monotonic() - started, 3)
    return result


def write_summary(output: Path, report: dict) -> None:
    """Persist aggregate evidence after each case, including pending cases on interruption."""
    write_json(output / "report.json", report)
    lines = [
        "# Gameplay verification",
        "",
        f"Profile: {report['profile']} | Status: {report['status']}",
        f"Revision: {report['revision']} | Dirty checkout: {report['working_tree_dirty']}",
        "",
        "| Family | Scenario | Seed | Status | Seconds | Completed units |",
        "| --- | --- | ---: | --- | ---: | ---: |",
    ]
    for case in report["cases"]:
        lines.append(
            f"| {case['family']} | {case['scenario']} | {case['seed']} | {case['status']} | "
            f"{case.get('elapsed_seconds', '—')} | {case.get('completed_units') or '—'} |"
        )
    lines.extend(
        [
            "",
            "Completed units are campaign checkpoints or runtime script steps. See report.json and case evidence for failure details.",
            "",
        ]
    )
    temporary = output / "summary.md.tmp"
    temporary.write_text("\n".join(lines), encoding="utf-8")
    temporary.replace(output / "summary.md")


def run_matrix(profile: str, output: Path) -> dict:
    """Run serially in fresh processes; never stop the matrix at the first failure."""
    cases = matrix(profile)
    output = output.resolve()
    report = {
        "version": 1,
        "profile": profile,
        "status": "running",
        **checkout_identity(),
        "case_timeout_seconds": CASE_TIMEOUT,
        "cases": [
            {
                "id": case.id,
                "family": case.family,
                "scenario": case.scenario,
                "seed": case.seed,
                "status": "pending",
            }
            for case in cases
        ],
    }
    output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    write_summary(output, report)
    for index, case in enumerate(cases):
        report["cases"][index]["status"] = "running"
        write_summary(output, report)
        result = run_case(case, output)
        report["cases"][index] = result
        print(
            f"{result['status'].upper()} {case.id} ({result['elapsed_seconds']:.1f}s)", flush=True
        )
        write_summary(output, report)
    report["status"] = (
        "passed" if all(case["status"] == "passed" for case in report["cases"]) else "failed"
    )
    report["elapsed_seconds"] = round(time.monotonic() - started, 3)
    write_summary(output, report)
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("standard", "extended"), default="standard")
    parser.add_argument("--output-dir", type=Path, required=True, help="new evidence directory")
    args = parser.parse_args(argv)
    if os.name != "posix":
        parser.error("the verification supervisor requires POSIX process groups")
    try:
        report = run_matrix(args.profile, args.output_dir)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Evidence: {args.output_dir.resolve() / 'report.json'}")
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(suite_cli(main))
