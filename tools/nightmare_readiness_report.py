"""Export compact Nightmare readiness and downstream earned-route receipts."""

import argparse
import csv
import json
from pathlib import Path

from tools.campaign_endgame_report import write

IDENTITY = ("route", "profile", "seed", "preparation", "pacing")


def load_cases(directory):
    """Retain the original case index; reject incomplete raw route receipts."""
    rows = {}
    for file in sorted(directory.glob("route-*.json")):
        index = int(file.stem.split("-")[-1])
        row = json.loads(file.read_text())
        if index in rows or not row.get("nightmare_ready"):
            raise ValueError(f"Invalid Nightmare receipt: {file}")
        rows[index] = row
    return rows


def identity(row):
    return tuple(str(row[key]) for key in IDENTITY)


def nightmare_row(index, row, baseline=None):
    """Summarize real entry, live outcome and four independent copied outcomes."""
    battle = next((b for b in row["battle_evidence"] if b["label"] == "Nightmare"), None)
    entry = battle["before"] if battle else {}
    replays = {}
    if battle:
        for replay in battle["matched_replays"]:
            policy = "control" if replay["policy"] == "EncounterReviewPolicy" else "candidate"
            key = f"{policy}_{'rested' if replay['rested'] else 'earned'}"
            if key in replays:
                raise ValueError(f"Duplicate matched replay: {index} {key}")
            replays[key] = replay
        if set(replays) != {
            "control_earned",
            "control_rested",
            "candidate_earned",
            "candidate_rested",
        }:
            raise ValueError(f"Missing matched replays: {index}")
    return {
        "case": index,
        **{key: row[key] for key in IDENTITY},
        "baseline_failure": baseline["failure"] if baseline else "",
        "failure": row["failure"],
        "level": entry.get("level", ""),
        "class": entry.get("class", ""),
        "hp": entry.get("hp", ""),
        "hp_max": entry.get("hp_max", ""),
        "mp": entry.get("mp", ""),
        "mp_max": entry.get("mp_max", ""),
        "gold": entry.get("gold", ""),
        "weapon": entry.get("equipment", {}).get("Weapon", ""),
        "offhand": entry.get("equipment", {}).get("OffHand", ""),
        "won": battle["won"] if battle else False,
        "turns": battle["turns"] if battle else "",
        "hp_left": battle["terminal_hp"] if battle else "",
        "enemy_hp_left": battle["enemy_hp"] if battle else "",
        "consumables": battle["consumables"] if battle else "",
        "invalid": row["invalid_intents"],
        **{
            f"{key}_{field}": replays.get(key, {}).get(field, "")
            for key in ("control_earned", "control_rested", "candidate_earned", "candidate_rested")
            for field in ("won", "hp_left", "enemy_hp", "turns", "invalid")
        },
    }


def followthrough_row(index, row):
    """Record subsequent terminal state, separating scripted non-victory transitions."""
    lost = next((b for b in row["battle_evidence"] if b["kind"] == "battle" and not b["won"]), {})
    entry = lost.get("before", {})
    return {
        "case": index,
        **{key: row[key] for key in IDENTITY},
        "stage": row["stage"],
        "failure": row["failure"],
        "level": row["level"],
        "actual_class": row["class"],
        "promotion_tier": row["promotion_tier"],
        "ending": row["story"]["main_story_complete"],
        "invalid": row["invalid_intents"],
        "failure_entry_hp": entry.get("hp", ""),
        "failure_entry_hp_max": entry.get("hp_max", ""),
        "failure_entry_mp": entry.get("mp", ""),
        "failure_entry_mp_max": entry.get("mp_max", ""),
        "terminal_enemy_hp": lost.get("enemy_hp", ""),
        "completed_bosses": row["completed_bosses"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--prefix-runs", type=Path, required=True)
    parser.add_argument("--followthrough", type=Path, required=True)
    parser.add_argument("--independent", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--prefix", default="nightmare-readiness")
    args = parser.parse_args()
    with args.baseline.open(newline="") as stream:
        baseline = {int(r["case"]): r for r in csv.DictReader(stream)}
    prefix = load_cases(args.prefix_runs)
    follow = load_cases(args.followthrough)
    independent = load_cases(args.independent)
    if len(baseline) != 88 or set(prefix) != set(baseline):
        raise ValueError("Expected the complete 88-case matched prefix")
    if set(follow) != {i for i, row in baseline.items() if row["failure"] == "defeat: Nightmare"}:
        raise ValueError("Expected exactly the original Nightmare failures")
    for cohort in (prefix, follow):
        for i, row in cohort.items():
            if identity(row) != identity(baseline[i]):
                raise ValueError(f"Mismatched route identity: {i}")
    if any(not row["prefix_only"] for row in prefix.values()) or any(
        row["prefix_only"] for row in follow.values()
    ):
        raise ValueError("Incorrect prefix/followthrough mode")
    if not independent or any(not row["prefix_only"] for row in independent.values()):
        raise ValueError("Missing independent prefix cohort")
    for i, row in follow.items():
        first = next(b for b in prefix[i]["battle_evidence"] if b["label"] == "Nightmare")
        second = next(b for b in row["battle_evidence"] if b["label"] == "Nightmare")
        if first["before"] != second["before"] or first["actions"] != second["actions"]:
            raise ValueError(f"Prefix/followthrough battle mismatch: {i}")
        for field in ("hp", "hp_max", "mp", "mp_max"):
            if str(first["before"][field]) != baseline[i][f"failure_entry_{field}"]:
                raise ValueError(f"Original earned-entry {field} changed: {i}")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write(
        args.output_dir,
        args.prefix,
        "prefix",
        [nightmare_row(i, row, baseline[i]) for i, row in sorted(prefix.items())],
    )
    write(
        args.output_dir,
        args.prefix,
        "followthrough",
        [followthrough_row(i, row) for i, row in sorted(follow.items())],
    )
    write(
        args.output_dir,
        args.prefix,
        "independent",
        [nightmare_row(i, row) for i, row in sorted(independent.items())],
    )


if __name__ == "__main__":
    main()
