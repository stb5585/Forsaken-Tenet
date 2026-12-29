"""Measure matched campaign cases serially in disposable cgroups."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from tools.development_cgroup import launch
from tools.development_pool import atomic_json
from tools.development_resources import MIB, effective_workers, state_directory

DEFAULT_CASES = (14, 18, 58, 62)


def pool_size(invocation_id):
    """Look up the pool receipt from this transient service invocation."""
    path = state_directory() / "runs.jsonl"
    if not invocation_id or not path.is_file():
        return None
    with path.open() as stream:
        for line in stream:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get("invocation_id") == invocation_id and row.get("event") == "pool":
                return row["effective_workers"]
    return None


def staged_receipt(path, diagnostics):
    """Measure the same constructed Vesperion fight with or without copied replays."""
    from tools.campaign_endgame_benchmarks import measure
    from tools.campaign_resources import normalize_action_trace

    row = measure((("Mage", "Sorcerer", "Wizard"), 1337, "Vesperion", 80), diagnostics=diagnostics)
    row["actions"] = [normalize_action_trace(action) for action in json.loads(row["actions"])]
    atomic_json(path, row)
    return int(row["invalid"] != 0)


def staged_comparison(output, data, memory_mib, timeout):
    """Measure a known diagnostic workload separately from linked outcomes."""
    results = []
    for diagnostics in (False, True):
        label = f"staged-{'diagnostics' if diagnostics else 'control'}"
        metrics = output / f"{label}.json"
        receipt = output / f"{label}-battle.json"
        code = launch(
            metrics,
            memory_mib,
            64,
            timeout,
            [
                "/usr/bin/env",
                f"FORSAKEN_TENET_DATA_DIR={data}",
                "SDL_VIDEODRIVER=dummy",
                "SDL_AUDIODRIVER=dummy",
                sys.executable,
                "-m",
                "tools.development_calibration",
                "--staged",
                str(receipt),
                str(int(diagnostics)),
            ],
        )
        measured = json.loads(metrics.read_text())
        results.append({"diagnostics": diagnostics, **measured})
        if code or measured["status"] != "passed":
            return results, False
        battle = json.loads(receipt.read_text())
        measured = results[-1]
        measured["diagnostic_replays"] = len(battle.pop("diagnostic_replays", ()))
        if diagnostics and (battle != control or not measured["diagnostic_replays"]):
            return results, False
        control = battle
    return results, True


def calibration(output, cases, memory_mib, max_workers, timeout):
    """Run matched diagnostic modes and increase workers only with headroom."""
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    report = {"cases": list(cases), "memory_limit_mib": memory_mib, "runs": [], "status": "running"}
    report_path = output / "calibration.json"
    data = output / "private-data"
    data.mkdir()
    expected = None
    previous_peak = None
    atomic_json(report_path, report)
    for workers in (1, 2, 4):
        if workers > max_workers or workers > len(cases):
            break
        if previous_peak is not None and previous_peak * 2 > memory_mib * MIB * 0.75:
            report["scaling_stop"] = "Previous peak doubled would exceed 75% of the cgroup limit"
            break
        try:
            admitted_workers = effective_workers(workers, len(cases))
        except ValueError as exc:
            report["scaling_stop"] = str(exc)
            break
        if admitted_workers < workers:
            report["scaling_stop"] = (
                "Host headroom or CPU policy did not admit the next worker count"
            )
            break
        peaks = []
        admitted = True
        for diagnostics in (False, True):
            label = f"workers-{workers}-{'diagnostics' if diagnostics else 'linked-only'}"
            receipts = output / label
            metrics = output / f"{label}.json"
            command = [
                sys.executable,
                "-m",
                "tools.campaign_diversity",
                "--cohort",
                "targeted",
                "--control",
                "--counterplay",
                "--pacing",
                "--workers",
                str(workers),
                "--output-dir",
                str(receipts),
            ]
            for index in cases:
                command.extend(("--case-index", str(index)))
            if not diagnostics:
                command.append("--linked-only")
            code = launch(
                metrics,
                memory_mib,
                64,
                timeout,
                [
                    "/usr/bin/env",
                    f"FORSAKEN_TENET_DATA_DIR={data}",
                    "SDL_VIDEODRIVER=dummy",
                    "SDL_AUDIODRIVER=dummy",
                    *command,
                ],
            )
            measured = json.loads(metrics.read_text())
            run = {
                "label": label,
                "requested_workers": workers,
                "diagnostics": diagnostics,
                "effective_workers": pool_size(measured.get("invocation_id")),
                **measured,
            }
            admitted &= run["effective_workers"] == workers
            report["runs"].append(run)
            atomic_json(report_path, report)
            if code or measured.get("status") != "passed":
                report["status"] = "failed"
                atomic_json(report_path, report)
                return code or 1
            outcomes = []
            replay_count = 0
            for index in cases:
                row = json.loads((receipts / f"route-{index:03d}.json").read_text())
                outcomes.append(
                    [
                        row[field]
                        for field in ("route", "seed", "stage", "failure", "invalid_intents")
                    ]
                )
                replay_count += sum(
                    len(battle.get("matched_replays", ())) for battle in row["battle_evidence"]
                )
            run["diagnostic_replays"] = replay_count
            if expected is None:
                expected = outcomes
                report["outcomes"] = outcomes
            if outcomes != expected:
                report["status"] = "mismatched_outcomes"
                atomic_json(report_path, report)
                return 1
            if measured.get("memory_peak_bytes") is not None:
                peaks.append(measured["memory_peak_bytes"])
        if len(peaks) != 2 or not admitted:
            report["scaling_stop"] = (
                "Aggregate peaks or requested worker admission were unavailable"
            )
            break
        previous_peak = max(peaks)
    if not report["runs"]:
        report["status"] = "deferred"
        atomic_json(report_path, report)
        return 2
    report["staged"], passed = staged_comparison(output, data, memory_mib, timeout)
    report["status"] = "passed" if passed else "failed_staged_comparison"
    atomic_json(report_path, report)
    return int(not passed)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["--staged"]:
        return staged_receipt(Path(argv[1]), argv[2] == "1")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--case-index", type=int, action="append")
    parser.add_argument("--max-workers", type=int, choices=(1, 2, 4), default=1)
    parser.add_argument("--memory-mib", type=int, default=4096)
    parser.add_argument("--timeout", type=int, default=600, help="Deadline per cohort in seconds")
    args = parser.parse_args(argv)
    cases = tuple(args.case_index or DEFAULT_CASES)
    if min(args.memory_mib, args.timeout) < 1 or min(cases) < 0 or len(set(cases)) != len(cases):
        parser.error("Provide positive limits and unique, nonnegative case indexes")
    try:
        return calibration(args.output_dir, cases, args.memory_mib, args.max_workers, args.timeout)
    except (OSError, ValueError) as exc:
        print(f"development calibration: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
