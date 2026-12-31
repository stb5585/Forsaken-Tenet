"""Run the serial full pytest gate inside a memory-limited user service."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from tools.development_cgroup import launch
from tools.development_resources import run_slot

ROOT = Path(__file__).resolve().parents[1]


def pytest_command(output: Path) -> list[str]:
    """Keep the CI coverage floor and record test durations and machine-readable results."""
    return [
        sys.executable,
        "-m",
        "pytest",
        "tests/",
        "-q",
        "-p",
        "no:xdist",
        "--durations=20",
        "--durations-min=0.1",
        "--cov=src",
        "--cov-report=term-missing:skip-covered",
        f"--cov-report=xml:{output / 'coverage.xml'}",
        "--cov-fail-under=80",
        "-o",
        "faulthandler_timeout=45",
        "-o",
        f"cache_dir={output / 'pytest-cache'}",
        f"--junitxml={output / 'pytest.xml'}",
        f"--basetemp={output / 'pytest-tmp'}",
    ]


def run_tests(output: Path) -> int:
    """Run pytest under the shared workload lease inside the resource scope."""
    with run_slot("pytest") as (_, outcome):
        environment = dict(
            os.environ,
            PYTEST_ADDOPTS="",
            COVERAGE_FILE=str(output / ".coverage"),
            PYTHONDONTWRITEBYTECODE="1",
            SDL_VIDEODRIVER="dummy",
            SDL_AUDIODRIVER="dummy",
            FORSAKEN_TENET_DATA_DIR=str(output / "user-data"),
        )
        with (output / "pytest.log").open("x", encoding="utf-8") as log:
            code = subprocess.run(
                pytest_command(output),
                cwd=ROOT,
                env=environment,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=False,
            ).returncode
        outcome["status"] = "passed" if code == 0 else "failed"
        return code if code >= 0 else 128 - code


def main(argv=None) -> int:
    """Run one fixed full-suite profile and write receipts to a new directory."""
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        if len(argv) == 2 and argv[0] == "--inside":
            return run_tests(Path(argv[1]))
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--output-dir", type=Path, required=True)
        parser.add_argument("--memory-mib", type=int, default=3072)
        parser.add_argument("--timeout", type=int, default=900)
        args = parser.parse_args(argv)
        if min(args.memory_mib, args.timeout) < 1:
            parser.error("Provide a positive memory limit and timeout")
        output = args.output_dir.resolve()
        output.mkdir(parents=True, exist_ok=False)
        code = launch(
            output / "resources.json",
            args.memory_mib,
            64,
            args.timeout,
            [sys.executable, "-m", "tools.development_tests", "--inside", str(output)],
        )
        print(f"Full test exit {code}. Evidence in {output}", flush=True)
        return code
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"development tests: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
