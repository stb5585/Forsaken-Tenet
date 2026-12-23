"""Exercise paired evidence accounting and the standalone capture adapter."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tools.compare_balance_reports import compare_reports

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _row(winners, race="Human"):
    return {
        "tier": "base",
        "level": 10,
        "class_name": "Footpad",
        "enemy_factory": "Goblin",
        "enemy_name": "Goblin",
        "race": race,
        "battles": len(winners),
        "attempted_battles": len(winners),
        "results": [
            dict(
                seed=seed,
                winner=winner,
                turns=10,
                hp_pct=50,
                damage_taken=20,
                consumables=0,
                max_turns=False,
                invalid_intents=0,
            )
            for seed, winner in winners
        ],
    }


def _write(path, rows):
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))
    return path


def test_comparison_pairs_only_successful_seeds_and_reports_failures(tmp_path):
    before = _row([(1, "Footpad"), (2, "Footpad"), (3, "Goblin")])
    after = _row([(1, "Goblin"), (3, "Goblin")])
    after.update(attempted_battles=3, errors=[dict(seed=2, error="known failure")])
    result = compare_reports([_write(tmp_path / "b", [before])], [_write(tmp_path / "a", [after])])
    delta = result["deltas"][0]
    assert delta["n"] == 2
    assert delta["delta_win_pp"] == -50
    assert delta["new_losses"] == 1
    assert delta["mcnemar_exact_p"] == 1
    assert result["coverage"][0]["before_only_seeds"] == [2]
    assert result["errors"]["after"][0]["seed"] == 2


def test_comparison_rejects_duplicate_rows_and_seeds(tmp_path):
    row = _row([(1, "Footpad")])
    path = _write(tmp_path / "rows", [row, row])
    with pytest.raises(ValueError, match="Duplicate before matchup"):
        compare_reports([path], [])
    path = _write(path, [_row([(1, "Footpad"), (1, "Goblin")])])
    with pytest.raises(ValueError, match="Duplicate battle seeds"):
        compare_reports([path], [])


def test_comparison_does_not_pair_different_builds(tmp_path):
    before = _row([(1, "Footpad")])
    after = _row([(1, "Goblin")], race="Elf")
    result = compare_reports([_write(tmp_path / "b", [before])], [_write(tmp_path / "a", [after])])
    assert not result["deltas"]
    assert len(result["unmatched_matchups"]) == 2


def test_capture_is_reproducible_and_refuses_overwrite(tmp_path):
    command = [
        sys.executable,
        "tools/capture_balance_suite.py",
        "--tier",
        "base",
        "--level",
        "10",
        "--classes",
        "Footpad",
        "--enemy-classes",
        "Goblin",
        "--iters",
        "2",
        "--seed",
        "1337",
    ]
    captures = []
    for name in ("one.jsonl", "two.jsonl", "two.jsonl"):
        result = subprocess.run(
            command + ["--output", str(tmp_path / name)],
            cwd=PROJECT_ROOT,
            env=dict(os.environ, PYTHONHASHSEED="0"),
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        captures.append(result)
    assert captures[0].returncode == 0, captures[0].stderr
    assert captures[1].returncode == 0, captures[1].stderr
    assert captures[2].returncode != 0
    assert "output already exists" in captures[2].stderr
    first = (tmp_path / "one.jsonl").read_text()
    assert first == (tmp_path / "two.jsonl").read_text()
    row = json.loads(first)
    assert row["battles"] == 2
    assert row["enemy_factory"] == "Goblin"
    assert [battle["seed"] for battle in row["results"]] == [1337, 1338]
    assert row["avg_damage_taken"] >= 0
    assert row["simulation_metrics_version"] == 2
    assert row["runtime_race_rules"] is True


@pytest.mark.parametrize("before_version,after_version,expected", [(1, 2, None), (2, 2, 1)])
def test_comparison_does_not_treat_legacy_consumables_as_valid(
    tmp_path, before_version, after_version, expected
):
    before = _row([(1, "Footpad")])
    after = _row([(1, "Footpad")])
    before["simulation_metrics_version"] = before_version
    after["simulation_metrics_version"] = after_version
    after["results"][0]["consumables"] = 1
    result = compare_reports([_write(tmp_path / "b", [before])], [_write(tmp_path / "a", [after])])
    assert result["deltas"][0]["delta_consumables"] == expected
    assert result["deltas"][0]["identical_results"] == (1 if expected is None else 0)


@pytest.mark.parametrize("layout", ["tools", "src/core"])
def test_capture_selects_simulator_from_requested_checkout(tmp_path, layout):
    package = tmp_path / layout / "analytics"
    package.mkdir(parents=True)
    for parent in package.parents:
        if parent == tmp_path:
            break
        if parent.name != "tools":
            (parent / "__init__.py").touch()
    (package / "__init__.py").touch()
    (package / "combat_simulator.py").write_text("CHECKOUT = 'selected'\n")
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; from pathlib import Path; "
            "from tools.capture_balance_suite import load_checkout_simulator; "
            "root = Path(sys.argv[1]); sys.path.insert(0, str(root)); "
            "print(load_checkout_simulator(root).CHECKOUT)",
            str(tmp_path),
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == "selected"
