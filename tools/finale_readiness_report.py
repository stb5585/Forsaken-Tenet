"""Reduce the complete prospective finale cohort to identity-checked receipts."""

import argparse
import csv
import json
from pathlib import Path

from tools.campaign_endgame_report import write
from tools.continuity_report import load
from tools.nightmare_readiness_report import followthrough_row

BENCHMARKS = {
    "Minotaur",
    "Barghest",
    "Pseudodragon",
    "Nightmare",
    "Cockatrice",
    "Wendigo",
    "Jester",
    "Iron Golem",
    "Red Dragon",
    "Cerberus",
}


def load_complete(directory, baseline):
    if set(baseline) != set(range(88)):
        raise ValueError("Expected all 88 prior continuity case identities")
    if list(directory.glob("error-*.txt")):
        raise ValueError("Unexpected execution errors in finale cohort")
    rows = load(directory, baseline, set(baseline))
    if any(
        not row.get("finale_ready")
        or not row.get("cerberus_ready")
        or not row.get("companion_ready")
        for row in rows.values()
    ):
        raise ValueError("Expected prospective finale policy on every route")
    return rows


def companion_fields(state):
    resources = state.get("resources", {})
    return {
        "name": state.get("name") or "",
        "bond": state.get("bond") if state.get("active") else "",
        "health": resources.get("health", {}).get("current", ""),
        "health_max": resources.get("health", {}).get("max", ""),
        "mana": resources.get("mana", {}).get("current", ""),
        "mana_max": resources.get("mana", {}).get("max", ""),
    }


def companion_columns(before, after):
    return {
        **{f"companion_entry_{key}": value for key, value in companion_fields(before).items()},
        **{f"companion_exit_{key}": value for key, value in companion_fields(after).items()},
    }


def cerberus_companion_event(row):
    return next(
        (
            event
            for event in row["companion_evidence"]
            if event["label"] == "battle resources" and event.get("animal") == "Cerberus"
        ),
        {},
    )


def route_row(index, row, old):
    battles = row["battle_evidence"]
    failed = next((b for b in battles if b["kind"] == "battle" and not b["won"]), {})
    cerberus = next((b for b in battles if b["label"] == "Cerberus"), {})
    final = next((b for b in battles if b["encounter"] == "true-final"), {})
    cerberus_companion = cerberus_companion_event(row)
    cerberus_entry = companion_fields(cerberus_companion.get("companion_before", {}))
    cerberus_exit = companion_fields(cerberus_companion.get("companion_after", {}))
    finale_entry = companion_fields(final.get("companion_before", {}))
    finale_exit = companion_fields(final.get("companion_after", {}))
    purchases = [
        (event["label"], item)
        for event in row["resource_evidence"]
        if event["kind"] == "shop"
        for item in event["purchases"]
    ]
    save = next(
        (e for e in row["interaction_evidence"] if e["label"] == "Epilogue save round-trip"), {}
    )
    downed = 0
    for event in row["companion_evidence"] + battles:
        old_hp = companion_fields(event.get("companion_before", {}))["health"]
        new_hp = companion_fields(event.get("companion_after", {}))["health"]
        if isinstance(old_hp, int) and old_hp > 0 and new_hp == 0:
            downed += 1
    return {
        **followthrough_row(index, row),
        "prior_failure": old["failure"],
        "prior_ending": old["ending"],
        "ending_save_roundtrip": bool(save),
        "guardian_trials": sum(row["story"]["guardian_trials_completed"].values()),
        "cerberus_level": cerberus.get("before", {}).get("level", ""),
        "cerberus_won": cerberus.get("won", False),
        "true_final_won": final.get("won", False),
        "true_final_echo_screen_owned": final.get("before", {})
        .get("inventory", {})
        .get("Echo Screen", 0),
        "true_final_echo_screen_used": final.get("actions", []).count(
            "player=item.use:Echo Screen"
        ),
        "echo_screen_purchases": sum(p["item"] == "Echo Screen" for _, p in purchases),
        "echo_screen_purchase_spend": sum(
            p["price"] for _, p in purchases if p["item"] == "Echo Screen"
        ),
        "finale_echo_screen_purchases": sum(
            p["item"] == "Echo Screen" and label == "Vesperion" for label, p in purchases
        ),
        "cerberus_departure_health_reserve_spend": sum(
            p["price"]
            for label, p in purchases
            if label == "Cerberus"
            and p.get("purpose") == "expedition reserve"
            and "Health" in p["item"]
        ),
        "late_health_reserve_spend": sum(
            p["price"]
            for label, p in purchases
            if label in {"Cerberus", "Vesperion"}
            and p.get("purpose") == "expedition reserve"
            and "Health" in p["item"]
        ),
        "earned_tames": sum(e["label"] == "earned tame" for e in row["companion_evidence"]),
        "companion_downed_transitions": downed,
        "cerberus_companion_name": cerberus_entry["name"],
        "cerberus_companion_bond": cerberus_entry["bond"],
        "cerberus_companion_hp": cerberus_entry["health"],
        "cerberus_companion_hp_max": cerberus_entry["health_max"],
        "cerberus_companion_exit_hp": cerberus_exit["health"],
        "true_final_companion_hp": finale_entry["health"],
        "true_final_companion_exit_hp": finale_exit["health"],
        "saved_companion_hp": companion_fields(save.get("companion", {}))["health"],
        "saved_companion_bond": companion_fields(save.get("companion", {}))["bond"],
        "travel": row["travel"],
        "gold": row["gold"],
        "retreats": row["retreats"],
        "failure_turns": failed.get("turns", ""),
        "failure_timeout": failed.get("timeout", False),
        "rested_copy_wins": sum(b["won"] for b in failed.get("matched_replays", []) if b["rested"]),
        "rested_copies": sum(b["rested"] for b in failed.get("matched_replays", [])),
        "earned_copy_wins": sum(
            b["won"] for b in failed.get("matched_replays", []) if not b["rested"]
        ),
        "earned_copies": sum(not b["rested"] for b in failed.get("matched_replays", [])),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--linked", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--prefix", default="finale-readiness")
    args = parser.parse_args()
    with args.baseline.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    baseline = {int(row["case"]): row for row in rows}
    if len(rows) != len(baseline):
        raise ValueError("Duplicate baseline cases")
    linked = load_complete(args.linked, baseline)
    summaries, benchmarks, companion_battles, replays = [], [], [], []
    for i, row in sorted(linked.items()):
        summaries.append(route_row(i, row, baseline[i]))
        for event in row["battle_evidence"]:
            before = event["before"]
            fields = {
                "case": i,
                "enemy": event["label"],
                "encounter": event["encounter"],
                "level": before["level"],
                "class": before["class"],
                "hp": before["hp"],
                "hp_max": before["hp_max"],
                "mp": before["mp"],
                "mp_max": before["mp_max"],
                "won": event["won"],
                "timeout": event["timeout"],
                "invalid": event["invalid"],
                "turns": event["turns"],
                "terminal_hp": event["terminal_hp"],
                "terminal_mp": event["terminal_mp"],
                "enemy_hp": event["enemy_hp"],
            }
            if event["label"] in BENCHMARKS or event["encounter"] in {
                "guardian",
                "reflection",
                "false-final",
                "true-final",
            }:
                benchmarks.append(fields)
            companion_event = (
                cerberus_companion_event(row) if event["label"] == "Cerberus" else event
            )
            if companion_event.get("companion_before"):
                companion_battles.append(
                    {
                        **fields,
                        **companion_columns(
                            companion_event["companion_before"], companion_event["companion_after"]
                        ),
                        "echo_screen_owned": before["inventory"].get("Echo Screen", 0),
                        "echo_screen_used": event.get("actions", []).count(
                            "player=item.use:Echo Screen"
                        ),
                    }
                )
            if not event["won"] and event["kind"] == "battle":
                for replay in event.get("matched_replays", []):
                    replays.append(
                        {
                            **fields,
                            "battle_seed": event.get("battle_seed", ""),
                            "rested": replay["rested"],
                            "policy": replay["policy"],
                            "replay_won": replay["won"],
                            "replay_timeout": replay["timeout"],
                            "replay_invalid": replay["invalid"],
                            "replay_turns": replay["turns"],
                            "replay_hp": replay["hp_left"],
                            "replay_enemy_hp": replay["enemy_hp"],
                            "statuses": json.dumps(replay["statuses"], sort_keys=True),
                        }
                    )
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write(args.output_dir, args.prefix, "routes", summaries)
    write(args.output_dir, args.prefix, "benchmarks", benchmarks)
    write(args.output_dir, args.prefix, "companion-finale", companion_battles)
    write(args.output_dir, args.prefix, "failed-replays", replays)
    print(
        f"{len(summaries)} routes, {len(benchmarks)} benchmark battles, "
        f"{len(companion_battles)} companion finale battles, {len(replays)} copied replays"
    )


if __name__ == "__main__":
    main()
