"""Fixed-budget, independent Cerberus comparisons; no route rewards or progression credit."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from src.core import enemies, map_tiles
from src.core.classes import wizard
from src.core.progression import award_experience, cumulative_experience_for_level
from tools import campaign_progression as campaign
from tools import combat_readiness as readiness
from tools.analytics.readiness_policy import CerberusReadinessPolicy, EncounterReviewPolicy
from tools.development_pool import ordered_map
from tools.development_resources import effective_workers, suite_cli
from tools.mid_campaign_readiness import ROUTES
from tools.nightmare_readiness_report import IDENTITY, identity

SEEDS = (1337, 42, 2718)
# The PR 157 matrix supplies twelve failures; five already victorious
# controls include three classes, and one Templar is an upstream control.
CONTROL_CASES = {0, 3, 13, 29, 33, 36}


def staged(case):
    """Build both policies from one legal staged level-70 entry.

    Wizard Fire affinity uses the same completed-cast fixture as the
    endgame benchmarks; it is not counted as earned training.
    """
    route, seed = case
    with readiness.seeded(seed):
        player = campaign.new_player(route[0])
        player.gold += 5000
        casts = 0
        for level in (10, 20, 25, 30, *range(35, 70, 5), 70):
            award_experience(
                player, cumulative_experience_for_level(level) - player.progression.total_xp
            )
            campaign.advance_build(player, route)
            if route[-1] == "Wizard" and player.cls.name == "Sorcerer" and not casts:
                while wizard.ensure_affinity(player)["Fire"] < wizard.SORCERER_UNLOCK_THRESHOLD:
                    wizard.process_cast(player, player.spellbook["Spells"]["Firebolt"])
                    casts += 1
                campaign.advance_build(player, route)
            campaign.spend_spare_combat_points(
                player, route, preferred=("Ice Lance", "Smite", "Piercing Strike", "Cripple")
            )
        setup = readiness.prepare(player, route, [], {}, "Cerberus")
        pos = next(
            pos
            for pos, tile in player.world_dict.items()
            if isinstance(tile, map_tiles.CerberusBossRoom)
        )
    rows = []
    policies = (EncounterReviewPolicy,)
    if player.cls.name in CerberusReadinessPolicy.CLASSES:
        policies += (CerberusReadinessPolicy,)
    for policy in policies:
        result = readiness.battle(
            player,
            enemies.Cerberus,
            "Cerberus",
            seed,
            True,
            policy_factory=policy,
            room_position=pos,
        )
        rows.append(
            {
                "route": "/".join(route),
                "actual_class": player.cls.name,
                "seed": seed,
                "level": 70,
                "policy": policy.__name__,
                "staged_training_casts": casts,
                "purchase_cost": sum(p["price"] for p in setup["purchases"]),
                "gear": json.dumps(
                    {slot: item.name for slot, item in player.equipment.items()}, sort_keys=True
                ),
                "won": result["won"] and not result["timeout"],
                "timeout": result["timeout"],
                "invalid": result["invalid_intents"],
                "turns": result["turns"],
                "hp_left": result["hp_left"],
                "mp_left": result["mp_left"],
                "enemy_hp": result["enemy_hp_left"],
                "player_actions": json.dumps(
                    [a for a in result["last_actions"] if a.startswith("player=")]
                ),
            }
        )
    return rows


def linked_rows(directory, baseline):
    """Reject incomplete or mismatched cohorts and mismatched control outcomes."""
    with baseline.open(newline="") as stream:
        old = {int(row["case"]): row for row in csv.DictReader(stream)}
    if len(old) != 88:
        raise ValueError("Expected the full PR 157 continuity control")
    failed = {i for i, row in old.items() if row["failure"] == "defeat: Cerberus"}
    if len(failed) != 12:
        raise ValueError("Expected twelve original Cerberus failures")
    expected = failed | CONTROL_CASES
    receipts = {}
    for path in directory.glob("route-*.json"):
        index = int(path.stem.split("-")[-1])
        row = json.loads(path.read_text())
        if (
            index not in expected
            or index in receipts
            or not row.get("cerberus_ready")
            or not row.get("continuity_ready")
            or row.get("companion_ready")
            or row["optional_cambion_access"]
            or identity(row) != identity(old[index])
        ):
            raise ValueError(f"Wrong Cerberus receipt: {path}")
        receipts[index] = row
    if set(receipts) != expected:
        raise ValueError(f"Missing Cerberus receipts: {sorted(expected - receipts.keys())}")
    for index, row in sorted(receipts.items()):
        baseline_row = old[index]
        battle = next((b for b in row["battle_evidence"] if b["label"] == "Cerberus"), None)
        baseline_won = "Cerberus" in baseline_row["completed_bosses"].split(";")
        if not battle and (baseline_won or index in failed):
            raise ValueError(f"Case {index} did not reach matched Cerberus entry")
        matched = {}
        entry = battle["before"] if battle else {}
        if battle:
            for replay in battle["matched_replays"]:
                policy = replay["policy"]
                if policy not in ("CerberusReadinessPolicy", "EncounterReviewPolicy"):
                    raise ValueError(f"Unexpected Cerberus policy {policy}")
                prefix = "candidate" if policy == "CerberusReadinessPolicy" else "control"
                key = prefix + ("_rested" if replay["rested"] else "_earned")
                if key in matched:
                    raise ValueError(f"Duplicate Cerberus replay case {index}: {key}")
                matched[key] = replay
            affected = entry["class"] in CerberusReadinessPolicy.CLASSES
            required = {"control_rested", "control_earned"}
            if affected:
                required |= {"candidate_rested", "candidate_earned"}
            if set(matched) != required:
                raise ValueError(f"Incomplete Cerberus replays case {index}")
            control = matched["control_earned"]
            live = matched["candidate_earned"] if affected else control
            for field, live_field in (
                ("won", "won"),
                ("timeout", "timeout"),
                ("invalid", "invalid"),
                ("hp_left", "terminal_hp"),
                ("mp_left", "terminal_mp"),
                ("enemy_hp", "enemy_hp"),
                ("turns", "turns"),
            ):
                if live[field] != battle[live_field]:
                    raise ValueError(f"Cerberus live/copy mismatch case {index}: {field}")
            if control["won"] != baseline_won:
                raise ValueError(f"Cerberus control outcome differs case {index}")
            if index in failed:
                for field in ("hp", "hp_max", "mp", "mp_max"):
                    if entry[field] != int(baseline_row[f"failure_entry_{field}"]):
                        raise ValueError(f"Entry {field} differs case {index}")
                if (
                    entry["class"] != baseline_row["actual_class"]
                    or entry["level"] != int(baseline_row["level"])
                    or entry["equipment"]["Weapon"] != baseline_row["failure_weapon"]
                    or control["enemy_hp"] != int(baseline_row["terminal_enemy_hp"])
                    or control["turns"] != int(baseline_row["failure_turns"])
                ):
                    raise ValueError(f"Original Cerberus failure differs case {index}")
        elif row["failure"] != baseline_row["failure"]:
            raise ValueError(f"Upstream control differs case {index}")
        saved = any(e["label"] == "Epilogue save round-trip" for e in row["interaction_evidence"])
        if bool(row["story"]["main_story_complete"]) != saved:
            raise ValueError(f"Ending/save receipt differs case {index}")
        yield {
            "case": index,
            **{key: row[key] for key in IDENTITY},
            "entry_class": entry.get("class", ""),
            "entry_level": entry.get("level", ""),
            "entry_hp": entry.get("hp", ""),
            "entry_hp_max": entry.get("hp_max", ""),
            "entry_mp": entry.get("mp", ""),
            "entry_mp_max": entry.get("mp_max", ""),
            "weapon": entry.get("equipment", {}).get("Weapon", ""),
            "offhand": entry.get("equipment", {}).get("OffHand", ""),
            "battle_seed": battle["battle_seed"] if battle else "",
            "baseline_failure": baseline_row["failure"],
            "baseline_ending": baseline_row["ending"],
            "baseline_cerberus_won": baseline_won,
            "cerberus_won": battle["won"] if battle else "",
            "stage": row["stage"],
            "failure": row["failure"],
            "ending": row["story"]["main_story_complete"],
            "ending_save_roundtrip": saved,
            "guardian_trials": sum(row["story"]["guardian_trials_completed"].values()),
            "invalid": row["invalid_intents"],
            **{
                f"{key}_{field}": matched.get(key, {}).get(field, "")
                for key in (
                    "control_earned",
                    "control_rested",
                    "candidate_earned",
                    "candidate_rested",
                )
                for field in (
                    "won",
                    "timeout",
                    "hp_left",
                    "mp_left",
                    "enemy_hp",
                    "turns",
                    "invalid",
                )
            },
            "player_actions": (
                json.dumps(
                    Counter(a for a in battle["actions"] if a.startswith("player=")), sort_keys=True
                )
                if battle
                else ""
            ),
        }


def companion_rows(directory, baseline):
    """Separately record actual taming, changed upstream route and followthrough."""
    with baseline.open(newline="") as stream:
        old = {int(row["case"]): row for row in csv.DictReader(stream)}
    expected = {
        i
        for i, row in old.items()
        if row["failure"] == "defeat: Cerberus" and row["actual_class"] == "Beast Master"
    }
    if len(old) != 88 or len(expected) != 4:
        raise ValueError("Expected the four original Beast Master failures")
    receipts = {}
    for path in directory.glob("route-*.json"):
        index = int(path.stem.split("-")[-1])
        row = json.loads(path.read_text())
        if (
            index not in expected
            or index in receipts
            or not row.get("cerberus_ready")
            or not row.get("companion_ready")
            or not row.get("continuity_ready")
            or row["optional_cambion_access"]
            or identity(row) != identity(old[index])
        ):
            raise ValueError(f"Wrong earned companion receipt: {path}")
        receipts[index] = row
    if set(receipts) != expected:
        raise ValueError(f"Missing companion receipts: {sorted(expected - receipts.keys())}")
    for index, row in sorted(receipts.items()):
        tames = [e for e in row["companion_evidence"] if e["label"] == "earned tame"]
        if any(
            e["victory_rewards"]
            or e["before"]["xp"] != e["after"]["xp"]
            or e["before"]["gold"] != e["after"]["gold"]
            for e in tames
        ):
            raise ValueError(f"Unexpected reward for tame in case {index}")
        battle = next((b for b in row["battle_evidence"] if b["label"] == "Cerberus"), None)
        entry = battle["before"] if battle else {}
        companion = battle["companion_at_entry"] if battle else None
        yield {
            "case": index,
            **{key: row[key] for key in IDENTITY},
            "tame_count": len(tames),
            "tamed_animals": ";".join(e["animal"] for e in tames),
            "companion_losses": sum(
                e["label"] == "companion lost" for e in row["companion_evidence"]
            ),
            "entry_class": entry.get("class", ""),
            "entry_level": entry.get("level", ""),
            "entry_hp": entry.get("hp", ""),
            "entry_hp_max": entry.get("hp_max", ""),
            "entry_mp": entry.get("mp", ""),
            "entry_mp_max": entry.get("mp_max", ""),
            "entry_companion": companion["name"] if companion else "",
            "entry_bond": companion["bond"] if companion else "",
            "cerberus_won": battle["won"] if battle else "",
            "cerberus_hp_left": battle["terminal_hp"] if battle else "",
            "cerberus_enemy_hp": battle["enemy_hp"] if battle else "",
            "baseline_failure": old[index]["failure"],
            "stage": row["stage"],
            "failure": row["failure"],
            "ending": row["story"]["main_story_complete"],
            "invalid": row["invalid_intents"],
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--linked-dir", type=Path, help="Export matched linked receipts instead")
    parser.add_argument("--baseline", type=Path, help="PR 157 continuity routes CSV")
    parser.add_argument(
        "--companion-cohort", action="store_true", help="Export separate earned-taming cohort"
    )
    args = parser.parse_args()
    if bool(args.linked_dir) != bool(args.baseline):
        parser.error("--linked-dir and --baseline must be supplied together")
    if args.companion_cohort and not args.linked_dir:
        parser.error("--companion-cohort requires --linked-dir and --baseline")
    if args.linked_dir:
        exporter = companion_rows if args.companion_cohort else linked_rows
        rows = list(exporter(args.linked_dir, args.baseline))
        with args.output.open("x", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        return
    cases = [
        (route, seed) for route in campaign.class_routes() if route[-1] in ROUTES for seed in SEEDS
    ]
    workers = effective_workers(args.workers, len(cases))
    with (
        ProcessPoolExecutor(max_workers=workers) as pool,
        args.output.open("x", newline="") as stream,
    ):
        writer = None
        for rows in ordered_map(pool, staged, cases, workers=workers):
            if writer is None:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
                writer.writeheader()
            writer.writerows(rows)
            stream.flush()
            print(rows[0]["actual_class"], rows[0]["seed"], [r["won"] for r in rows], flush=True)


if __name__ == "__main__":
    raise SystemExit(suite_cli(main))
