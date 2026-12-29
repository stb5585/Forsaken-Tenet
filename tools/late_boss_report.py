"""Generate compact matched receipts from late_boss_readiness outputs."""

import argparse
import csv
import json
from pathlib import Path

from tools.campaign_endgame_report import RouteReceipts

TARGETS = ("Red Dragon", "Cerberus", "Triangulus Echo")
GUARDIAN_TARGETS = (*TARGETS, "Infinitas Echo", "Reflection Psychopomp", "Vesperion")
ROUTE_KEYS = ("route", "profile", "seed", "preparation", "pacing")
RESTED_KEYS = ("route", "class", "seed", "target", "level", "policy")


def indexed(rows, keys, expected):
    index = {tuple(row[key] for key in keys): row for row in rows}
    if len(index) != len(rows) or len(index) != expected:
        raise ValueError(f"Expected {expected} unique receipts for {keys}")
    return index


def read_rested(path, expected=40):
    file = path if path.is_file() else path / "rested.csv"
    with file.open(newline="") as stream:
        return indexed(list(csv.DictReader(stream)), RESTED_KEYS, expected)


def read_linked(path, expected=22):
    files = sorted(path.glob("route-*.json"))
    keys = {}
    for file in files:
        row = json.loads(file.read_text(encoding="utf-8"))
        keys[tuple(row[key] for key in ROUTE_KEYS)] = file
    if len(keys) != len(files) or len(keys) != expected:
        raise ValueError(f"Expected {expected} unique receipts for {ROUTE_KEYS}")
    return RouteReceipts(keys)


def pairs(before, after):
    if before.keys() != after.keys():
        raise ValueError("Baseline and candidate identities differ")
    return ((row, after[key]) for key, row in before.items())


def fields(row, keys, prefix=""):
    return {prefix + key: row[key] for key in keys}


def write(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def battles(row, target):
    return [battle for battle in row["battle_evidence"] if battle["label"] == target]


def battle_summary(battle, prefix):
    if battle is None:
        return dict.fromkeys(prefix + key for key in battle_summary_keys())
    out = fields(battle["before"], ("level", "hp", "hp_max", "mp", "mp_max"), prefix)
    out.update(
        fields(
            battle,
            (
                "won",
                "timeout",
                "turns",
                "terminal_hp",
                "terminal_mp",
                "enemy_hp",
                "invalid",
                "consumables",
            ),
            prefix,
        )
    )
    out[prefix + "gear"] = json.dumps(battle["before"]["equipment"], sort_keys=True)
    out[prefix + "failure_replays"] = json.dumps(
        [
            {k: r[k] for k in ("rested", "policy", "won", "timeout", "invalid", "enemy_hp")}
            for r in battle.get("matched_replays", [])
        ],
        sort_keys=True,
    )
    return out


def battle_summary_keys():
    return (
        "level",
        "hp",
        "hp_max",
        "mp",
        "mp_max",
        "won",
        "timeout",
        "turns",
        "terminal_hp",
        "terminal_mp",
        "enemy_hp",
        "invalid",
        "consumables",
        "gear",
        "failure_replays",
    )


def prefix_rows(baseline, candidate):
    """Match the full 22-route intermediate cohort before the final subset."""
    rows = []
    for before, after in pairs(baseline, candidate):
        row = fields(before, ROUTE_KEYS)
        for target in ("Red Dragon", "Cerberus", "Triangulus Echo", "Infinitas Echo"):
            entry = [battle["before"] for battle in battles(before, target)]
            if entry != [battle["before"] for battle in battles(after, target)]:
                raise ValueError(f"Earned prefix changed: {target}")
            row[f"{target}_entry_matched"] = bool(entry)
        if before["story"]["liminal_gap_entered"] != after["story"]["liminal_gap_entered"]:
            raise ValueError("Liminal arrival identity changed")
        if not before["story"]["liminal_gap_entered"] and before["failure"] != after["failure"]:
            raise ValueError("Pre-Liminal failure changed")
        for prefix, route in (("baseline_", before), ("candidate_", after)):
            row.update(fields(route, ("stage", "failure", "level", "invalid_intents"), prefix))
            row[prefix + "liminal_gap_entered"] = route["story"]["liminal_gap_entered"]
            row[prefix + "ending_complete"] = route["story"]["main_story_complete"]
        rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in (
        "baseline-rested",
        "candidate-rested",
        "baseline-linked",
        "candidate-linked",
        "output-dir",
    ):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument(
        "--guardian", action="store_true", help="Include Guardian and finale settlement evidence"
    )
    parser.add_argument(
        "--finale",
        action="store_true",
        help="Compare 60 rested and eight prior Liminal arrivals against the 22-route baseline",
    )
    parser.add_argument(
        "--prefix-linked",
        type=Path,
        help="Optional intermediate 22-route candidate cohort for matched prefix controls",
    )
    args = parser.parse_args()
    if args.prefix_linked and not args.finale:
        parser.error("--prefix-linked requires --finale")
    guardian = args.guardian or args.finale
    targets = GUARDIAN_TARGETS if guardian else TARGETS
    args.output_dir.mkdir(parents=True, exist_ok=True)
    rested = []
    for before, after in pairs(
        read_rested(args.baseline_rested, 60 if args.finale else 40),
        read_rested(args.candidate_rested, 60 if args.finale else 40),
    ):
        setup_keys = RESTED_KEYS + ("purchase_cost", "gear")
        if args.finale:
            setup_keys += ("fixture", "initial_extra_gold")
        if fields(before, setup_keys) != fields(after, setup_keys):
            raise ValueError("Rested setup changed")
        outcome_keys = ("won", "timeout", "invalid", "turns", "hp_left", "mp_left", "enemy_hp_left")
        rested.append(
            {
                **fields(before, setup_keys),
                **fields(before, outcome_keys, "baseline_"),
                **fields(after, outcome_keys, "candidate_"),
            }
        )
    linked, receipts = [], []
    baseline = read_linked(args.baseline_linked)
    candidate = read_linked(args.candidate_linked, 8 if args.finale else 22)
    if args.finale:
        if args.prefix_linked:
            write(
                args.output_dir / "prefix.csv",
                prefix_rows(baseline, read_linked(args.prefix_linked)),
            )
        baseline = baseline.subset(
            key for key, row in baseline.items() if row["story"]["liminal_gap_entered"]
        )
        if len(baseline) != 8:
            raise ValueError("Expected eight Liminal arrivals in baseline")
    for before, after in pairs(baseline, candidate):
        identity = fields(before, ROUTE_KEYS)
        entry = [b["before"] for b in battles(before, "Red Dragon")]
        if entry != [b["before"] for b in battles(after, "Red Dragon")]:
            raise ValueError("Earned Red Dragon entry changed")
        row = {**identity, "dragon_entry_matched": bool(entry)}
        if guardian:
            echo_entry = [b["before"] for b in battles(before, "Triangulus Echo")]
            if echo_entry != [b["before"] for b in battles(after, "Triangulus Echo")]:
                raise ValueError("Earned Triangulus Echo entry changed")
            row["echo_entry_matched"] = bool(echo_entry)
        if args.finale:
            infinitas_entry = [b["before"] for b in battles(before, "Infinitas Echo")]
            if not infinitas_entry or infinitas_entry != [
                b["before"] for b in battles(after, "Infinitas Echo")
            ]:
                raise ValueError("Earned Infinitas Echo entry changed")
            row["infinitas_entry_matched"] = True
        for prefix, route in (("baseline_", before), ("candidate_", after)):
            row.update(
                fields(
                    route,
                    ("stage", "failure", "level", "class", "promotion_tier", "invalid_intents"),
                    prefix,
                )
            )
            row[prefix + "liminal_gap_entered"] = route["story"]["liminal_gap_entered"]
            row[prefix + "guardian_trials_completed"] = sum(
                bool(v) for v in route["story"]["guardian_trials_completed"].values()
            )
            row[prefix + "main_story_complete"] = route["story"]["main_story_complete"]
            if guardian:
                for trial_name, completed in route["story"]["guardian_trials_completed"].items():
                    row[prefix + trial_name + "_settled"] = completed
                    row[prefix + trial_name + "_clue"] = route["story"]["voluntas_clues_found"][
                        trial_name
                    ]
                    row[prefix + trial_name + "_started"] = route["story"][
                        "guardian_trials_started"
                    ][trial_name]
                    row[prefix + trial_name + "_choice"] = route["story"]["guardian_trial_choices"][
                        trial_name
                    ]
                    row[prefix + trial_name + "_vignette"] = route["story"][
                        "guardian_trial_vignettes_seen"
                    ][trial_name]
                for flag in (
                    "voluntas_revealed",
                    "acolyte_liminal_seen",
                    "reflection_attempts",
                    "reflection_defeated",
                    "returned_from_liminal_gap",
                    "true_final_unlocked",
                    "vesperion_true_final_defeated",
                    "epilogue_choice",
                ):
                    row[prefix + flag] = route["story"][flag]
            if args.finale:
                row[prefix + "ending_save_roundtrip"] = any(
                    event["label"] == "Epilogue save round-trip"
                    for event in route["interaction_evidence"]
                )
            for target in targets:
                row[prefix + target + "_wins"] = sum(
                    b["won"] and not b["timeout"] for b in battles(route, target)
                )
        linked.append(row)
        for target in targets:
            first, second = battles(before, target), battles(after, target)
            for i in range(max(len(first), len(second))):
                receipts.append(
                    {
                        **identity,
                        "target": target,
                        "attempt": i + 1,
                        **battle_summary(first[i] if i < len(first) else None, "baseline_"),
                        **battle_summary(second[i] if i < len(second) else None, "candidate_"),
                    }
                )
    write(args.output_dir / "rested.csv", rested)
    write(args.output_dir / "linked.csv", linked)
    write(args.output_dir / "battles.csv", receipts)


if __name__ == "__main__":
    main()
