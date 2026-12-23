"""Compare matched battle seeds, excluding failed simulations explicitly."""

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path


def _mean_result(data, field, seeds):
    return sum(data[seed][field] for seed in seeds) / len(seeds)


def compare_reports(before_paths, after_paths):
    """Compare only matched successful seeds; reject duplicate matchup rows."""
    rows = {}
    counts = defaultdict(int)
    errors = defaultdict(list)
    for side, paths in (("before", before_paths), ("after", after_paths)):
        for path in paths:
            for line in Path(path).read_text().splitlines():
                row = json.loads(line)
                key = (
                    row["tier"],
                    row["level"],
                    row["class_name"],
                    row["enemy_factory"],
                    row.get("race", "Human"),
                    row.get("gear", "tiered"),
                    row.get("meta_loadouts", "on"),
                    row.get("progression", "on"),
                )
                if (side, key) in rows:
                    raise ValueError(f"Duplicate {side} matchup: {key}")
                if len({r["seed"] for r in row["results"]}) != len(row["results"]):
                    raise ValueError(f"Duplicate battle seeds: {key}")
                rows[side, key] = row
                counts[side] += row.get("attempted_battles", row["battles"])
                errors[side].extend(dict(error, matchup=key) for error in row.get("errors", []))
    coverage = []
    deltas = []
    for side, key in sorted(rows):
        if side != "before" or ("after", key) not in rows:
            continue
        before, after = rows["before", key], rows["after", key]
        b = {r["seed"]: r for r in before["results"]}
        a = {r["seed"]: r for r in after["results"]}
        seeds = sorted(b.keys() & a.keys())
        coverage.append(
            {
                "matchup": list(key),
                "paired": len(seeds),
                "before_only_seeds": sorted(b.keys() - a.keys()),
                "after_only_seeds": sorted(a.keys() - b.keys()),
            }
        )
        if not seeds:
            continue
        n = len(seeds)
        name = before["class_name"]
        before_wins = sum(b[s]["winner"] == name for s in seeds)
        after_wins = sum(a[s]["winner"] == name for s in seeds)
        losses = sum(b[s]["winner"] == name and a[s]["winner"] != name for s in seeds)
        gains = sum(b[s]["winner"] != name and a[s]["winner"] == name for s in seeds)
        discordant = losses + gains
        mean_delta = (gains - losses) / n
        se = math.sqrt(max(0, (discordant - n * mean_delta**2) / (n - 1) / n)) if n > 1 else 0
        exact_p = (
            min(
                1.0,
                2
                * sum(math.comb(discordant, i) for i in range(min(losses, gains) + 1))
                / 2**discordant,
            )
            if discordant
            else 1.0
        )
        bt, at = _mean_result(b, "turns", seeds), _mean_result(a, "turns", seeds)
        before_metrics = before.get("simulation_metrics_version", 1)
        after_metrics = after.get("simulation_metrics_version", 1)
        comparable_consumables = before_metrics == after_metrics == 2
        delta = {
            "tier": key[0],
            "level": key[1],
            "race": key[4],
            "class_name": name,
            "enemy": before["enemy_name"],
            "enemy_factory": key[3],
            "n": n,
            "before_win_pct": 100 * before_wins / n,
            "after_win_pct": 100 * after_wins / n,
            "delta_win_pp": 100 * (after_wins - before_wins) / n,
            "before_turns": bt,
            "after_turns": at,
            "delta_turn_pct": 100 * (at - bt) / max(1, bt),
            "delta_hp_pp": _mean_result(a, "hp_pct", seeds) - _mean_result(b, "hp_pct", seeds),
            "delta_recorded_damage": _mean_result(a, "damage_taken", seeds)
            - _mean_result(b, "damage_taken", seeds),
            "before_simulation_metrics_version": before_metrics,
            "after_simulation_metrics_version": after_metrics,
            "delta_consumables": (
                _mean_result(a, "consumables", seeds) - _mean_result(b, "consumables", seeds)
                if comparable_consumables
                else None
            ),
            "new_losses": losses,
            "new_wins": gains,
            "paired_delta_95ci_pp": [
                100 * (mean_delta - 1.96 * se),
                100 * (mean_delta + 1.96 * se),
            ],
            "mcnemar_exact_p": exact_p,
            "identical_results": sum(
                (
                    b[s] == a[s]
                    if comparable_consumables
                    else {k: v for k, v in b[s].items() if k != "consumables"}
                    == {k: v for k, v in a[s].items() if k != "consumables"}
                )
                for s in seeds
            ),
            "before_max_turns": sum(b[s]["max_turns"] for s in seeds),
            "after_max_turns": sum(a[s]["max_turns"] for s in seeds),
            "before_invalid": sum(b[s]["invalid_intents"] for s in seeds),
            "after_invalid": sum(a[s]["invalid_intents"] for s in seeds),
        }
        deltas.append(delta)

    payload = {
        "attempts": dict(counts),
        "errors": dict(errors),
        "deltas": deltas,
        "coverage": coverage,
        "unmatched_matchups": [
            {"side": side, "matchup": list(key)}
            for side, key in rows
            if ("after" if side == "before" else "before", key) not in rows
        ],
    }
    return payload


def main():
    """Write paired comparisons without overwriting an existing report."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", nargs="+", type=Path, required=True)
    parser.add_argument("--after", nargs="+", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = compare_reports(args.before, args.after)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as handle:
        handle.write(json.dumps(payload, indent=2) + "\n")
    print(f"Compared {len(payload['deltas'])} matchups; see {args.output}")


if __name__ == "__main__":
    main()
