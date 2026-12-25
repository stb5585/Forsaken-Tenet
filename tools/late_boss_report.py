"""Generate compact matched receipts from late_boss_readiness outputs."""

import argparse
import csv
import json
from pathlib import Path

TARGETS = ("Red Dragon", "Cerberus", "Triangulus Echo")
GUARDIAN_TARGETS = (*TARGETS, "Infinitas Echo", "Reflection Psychopomp", "Vesperion")
ROUTE_KEYS = ("route", "profile", "seed", "preparation", "pacing")
RESTED_KEYS = ("route", "class", "seed", "target", "level", "policy")


def indexed(rows, keys, expected):
    index = {tuple(row[key] for key in keys): row for row in rows}
    if len(index) != len(rows) or len(index) != expected:
        raise ValueError(f"Expected {expected} unique receipts for {keys}")
    return index


def read_rested(path):
    with (path / "rested.csv").open(newline="") as stream:
        return indexed(list(csv.DictReader(stream)), RESTED_KEYS, 40)


def read_linked(path):
    rows = [json.loads(p.read_text()) for p in sorted(path.glob("route-*.json"))]
    return indexed(rows, ROUTE_KEYS, 22)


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
    args = parser.parse_args()
    targets = GUARDIAN_TARGETS if args.guardian else TARGETS
    args.output_dir.mkdir(parents=True, exist_ok=True)
    rested = []
    for before, after in pairs(
        read_rested(args.baseline_rested), read_rested(args.candidate_rested)
    ):
        setup_keys = RESTED_KEYS + ("purchase_cost", "gear")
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
    for before, after in pairs(
        read_linked(args.baseline_linked), read_linked(args.candidate_linked)
    ):
        identity = fields(before, ROUTE_KEYS)
        entry = [b["before"] for b in battles(before, "Red Dragon")]
        if entry != [b["before"] for b in battles(after, "Red Dragon")]:
            raise ValueError("Earned Red Dragon entry changed")
        row = {**identity, "dragon_entry_matched": bool(entry)}
        if args.guardian:
            echo_entry = [b["before"] for b in battles(before, "Triangulus Echo")]
            if echo_entry != [b["before"] for b in battles(after, "Triangulus Echo")]:
                raise ValueError("Earned Triangulus Echo entry changed")
            row["echo_entry_matched"] = bool(echo_entry)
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
            if args.guardian:
                for guardian, completed in route["story"]["guardian_trials_completed"].items():
                    row[prefix + guardian + "_settled"] = completed
                    row[prefix + guardian + "_clue"] = route["story"]["voluntas_clues_found"][
                        guardian
                    ]
                    row[prefix + guardian + "_started"] = route["story"]["guardian_trials_started"][
                        guardian
                    ]
                    row[prefix + guardian + "_choice"] = route["story"]["guardian_trial_choices"][
                        guardian
                    ]
                    row[prefix + guardian + "_vignette"] = route["story"][
                        "guardian_trial_vignettes_seen"
                    ][guardian]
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
