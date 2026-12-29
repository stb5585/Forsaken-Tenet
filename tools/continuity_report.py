"""Export checked, identity-matched earned-resource continuity receipts."""

import argparse
import csv
import json
from pathlib import Path

from tools.campaign_endgame_report import RouteReceipts, write
from tools.nightmare_readiness_report import followthrough_row, identity

OPTIONAL_CASES = {3, 13, 18, 20, 30, 32, 36, 39, 47, 57, 75, 80, 83}


def index_receipts(
    directory, baseline, expected, *, optional=False, require_complete=True, validate=None
):
    """Validate identities and policy, keeping only keys and paths."""
    paths = {}
    for path in sorted(directory.glob("route-*.json")):
        index = int(path.stem.split("-")[-1])
        row = json.loads(path.read_text())
        if (
            index not in expected
            or index in paths
            or not row.get("continuity_ready")
            or row["optional_cambion_access"] != optional
            or identity(row) != identity(baseline[index])
        ):
            raise ValueError(f"Incorrect continuity receipt: {path}")
        if validate:
            validate(row)
        paths[index] = path
    if require_complete and set(paths) != expected:
        raise ValueError(
            f"Missing continuity cases in {directory}: {sorted(expected - paths.keys())}"
        )
    return RouteReceipts(sorted(paths.items()))


def load(directory, baseline, expected, **options):
    """Load validated receipts for consumers that require an in-memory dictionary."""
    return dict(index_receipts(directory, baseline, expected, **options))


def route_row(index, row, old):
    failed = next((b for b in row["battle_evidence"] if b["kind"] == "battle" and not b["won"]), {})
    nightmare = next((b for b in row["battle_evidence"] if b["label"] == "Nightmare"), {})
    purchases = [p for e in row["resource_evidence"] if e["kind"] == "shop" for p in e["purchases"]]
    return {
        **followthrough_row(index, row),
        "baseline_failure": old["failure"],
        "baseline_ending": old["main_story_complete"],
        "baseline_class": old["actual_class"],
        "travel": row["travel"],
        "gold": row["gold"],
        "retreats": row["retreats"],
        "reserve_spend": sum(
            p["price"]
            for p in purchases
            if p.get("purpose") in {"expedition reserve", "Nightmare return reserve"}
        ),
        "fire_affinity": row["affinity"].get("Fire", 0),
        "electric_affinity": row["affinity"].get("Electric", 0),
        "guardian_trials": sum(row["story"]["guardian_trials_completed"].values()),
        "epilogue_choice": row["story"]["epilogue_choice"],
        "nightmare_won": nightmare.get("won", False),
        "nightmare_hp_left": nightmare.get("terminal_hp", ""),
        "failure_position": failed.get("before", {}).get("position", ""),
        "failure_turns": failed.get("turns", ""),
        "failure_weapon": failed.get("before", {}).get("equipment", {}).get("Weapon", ""),
        "rested_copies": sum(b["rested"] for b in failed.get("matched_replays", [])),
        "earned_copies": sum(not b["rested"] for b in failed.get("matched_replays", [])),
        "rested_copy_wins": sum(b["won"] for b in failed.get("matched_replays", []) if b["rested"]),
        "earned_copy_wins": sum(
            b["won"] for b in failed.get("matched_replays", []) if not b["rested"]
        ),
    }


def optional_row(index, row, old):
    labels = {e["label"] for e in row["interaction_evidence"]}
    state = row["cambion_state"] or {}
    entry = next((b for b in row["battle_evidence"] if b["label"] == "Merzhin"), {})
    settled = row["stage"] == "Cambion settled" and not row["failure"]
    return {
        **route_row(index, row, old),
        "chalice_collected": "Golden Chalice" in labels,
        "chalice_family": row["chalice_family"],
        "cambion_entered": any(m["name"] == "Cambion access" for m in row["milestones"]),
        "clues": len(state.get("clues_found", {})),
        "terminal_unlocked": "Cambion terminal unlocked" in labels,
        "merzhin_level": entry.get("before", {}).get("level", ""),
        "merzhin_class": entry.get("before", {}).get("class", ""),
        "merzhin_won": entry.get("won", False),
        "reward_persistence_verified": settled,
        "remaining_keys": row["final"]["inventory"].get("Old Key", 0),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--linked", type=Path, required=True)
    parser.add_argument("--optional", type=Path, required=True)
    parser.add_argument(
        "--optional-recheck",
        type=Path,
        action="append",
        default=[],
        help="Raw candidate directories after the Cambion-specific pre-entry resupply",
    )
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--prefix", default="earned-continuity")
    args = parser.parse_args()
    with args.baseline.open(newline="") as stream:
        baseline = {int(r["case"]): r for r in csv.DictReader(stream)}
    if set(baseline) != set(range(88)):
        raise ValueError("Expected the complete original 88-case baseline")
    linked = index_receipts(args.linked, baseline, set(baseline))
    optional = index_receipts(args.optional, baseline, OPTIONAL_CASES, optional=True)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write(
        args.output_dir,
        args.prefix,
        "routes",
        (route_row(i, r, baseline[i]) for i, r in linked.items()),
    )
    write(
        args.output_dir,
        args.prefix,
        "cambion",
        (optional_row(i, r, baseline[i]) for i, r in optional.items()),
    )
    affected = {
        i
        for i, r in optional.items()
        if any(m["name"] == "Golden Chalice" for m in r["milestones"])
    }
    if args.optional_recheck:
        rechecked = {}
        for directory in args.optional_recheck:
            subset = index_receipts(
                directory, baseline, OPTIONAL_CASES, optional=True, require_complete=False
            )
            if rechecked.keys() & subset.keys():
                raise ValueError("Duplicate optional recheck case")
            rechecked.update(subset.paths)
        if not affected <= rechecked.keys():
            raise ValueError(
                f"Missing affected optional rechecks: {sorted(affected - rechecked.keys())}"
            )
        rechecked = RouteReceipts(sorted(rechecked.items()))
        for i in affected:
            old_dragon = next(
                m["state"] for m in optional[i]["milestones"] if m["name"] == "Red Dragon"
            )
            new_dragon = next(
                (m["state"] for m in rechecked[i]["milestones"] if m["name"] == "Red Dragon"),
                None,
            )
            if old_dragon != new_dragon or rechecked[i].get("cambion_control"):
                raise ValueError(f"Optional pre-intervention state or variant changed: {i}")
        write(
            args.output_dir,
            args.prefix,
            "cambion-rechecked",
            (optional_row(i, r, baseline[i]) for i, r in rechecked.items()),
        )
        final_optional = RouteReceipts(sorted({**optional.paths, **rechecked.paths}.items()))
        write(
            args.output_dir,
            args.prefix,
            "cambion-final",
            (optional_row(i, r, baseline[i]) for i, r in final_optional.items()),
        )
    benchmarks = {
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
        "Vesperion",
        "Triangulus Echo",
        "Infinitas Echo",
        "Reflection Psychopomp",
    }
    battles = (
        {
            "case": i,
            "boss": event["label"],
            "encounter": event["encounter"],
            "level": event["before"]["level"],
            "class": event["before"]["class"],
            "entry_hp": event["before"]["hp"],
            "max_hp": event["before"]["hp_max"],
            "entry_mp": event["before"]["mp"],
            "max_mp": event["before"]["mp_max"],
            "won": event["won"],
            "timeout": event["timeout"],
            "invalid": event["invalid"],
            "terminal_hp": event["terminal_hp"],
            "terminal_mp": event["terminal_mp"],
            "enemy_hp": event["enemy_hp"],
        }
        for i, r in linked.items()
        for event in r["battle_evidence"]
        if event["label"] in benchmarks
    )
    write(args.output_dir, args.prefix, "benchmarks", battles)
    affinity = (
        {
            "case": i,
            "level": event["after"]["level"],
            "class": event["after"]["class"],
            "fire": event["affinity"].get("Fire", 0),
            "electric": event["affinity"].get("Electric", 0),
            "fireball": "sorcerer.ability.fireball" in event["after"]["nodes"],
            "combustion": "sorcerer.ability.combustion" in event["after"]["nodes"],
            "classical_enrichment": "sorcerer.ability.classical-enrichment"
            in event["after"]["nodes"],
            "wizard_promotion": "sorcerer.promotion.wizard" in event["after"]["nodes"],
            "steps": event["after"]["steps"],
        }
        for i, r in linked.items()
        for event in r["affinity_evidence"]
    )
    write(args.output_dir, args.prefix, "affinity", affinity)


if __name__ == "__main__":
    main()
