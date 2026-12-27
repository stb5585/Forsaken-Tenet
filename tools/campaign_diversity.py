"""Earned campaign progression: matched legacy targets and a diverse class/race screen."""

from __future__ import annotations

import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

from src.core.progression.service import race_allows_promotion
from src.core.races import races_dict
from tools import campaign_endgame as endgame
from tools import campaign_progression as campaign
from tools.campaign_endgame_report import write
from tools.finale_readiness_report import BENCHMARKS
from tools.mid_campaign_readiness import linked_cases
from tools.nightmare_readiness_report import followthrough_row, identity

# Fixed, prospective representatives of the entire promotion graph. These
# are deliberately not selected from combat outcomes or optimized per race.
DIVERSE_RACES = {
    "Ninja": "Half Orc",
    "Seeker": "Half Giant",
    "Arcane Trickster": "Gnome",
    "Rogue": "Elf",
    "Troubadour": "Half Elf",
    "Hierophant": "Dwarf",
    "Templar": "Dwarf",
    "Master Monk": "Half Giant",
    "Archbishop": "Gnome",
    "Thaumaturgist": "Elf",
    "Wizard": "Elf",
    "Knight Enchanter": "Half Elf",
    "Demonologist": "Half Orc",
    "Shadowcaster": "Gnome",
    "Astromancer": "Elf",
    "Archdruid": "Half Elf",
    "Lycan": "Human",
    "Beast Master": "Half Giant",
    "Soulcatcher": "Half Orc",
    "Dragoon": "Half Elf",
    "Crusader": "Dwarf",
    "Stalwart Defender": "Half Giant",
    "Berserker": "Half Orc",
    "Grandmaster of Arms": "Dwarf",
}


@dataclass(frozen=True)
class Case:
    index: int
    race: str
    itinerary: tuple

    def __post_init__(self):
        route = self.itinerary[0]
        if route not in campaign.class_routes() or self.race not in races_dict:
            raise ValueError(f"Unknown race or class route: {self.race}/{route}")
        race = races_dict[self.race]()
        if route[0] not in race.cls_res["Base"] or not race_allows_promotion(race, 1, route[1]):
            raise ValueError(f"Illegal race/class route: {self.race}/{route}")

    @property
    def identity(self):
        route, profile, seed, _, preparation, pacing = self.itinerary
        return ("/".join(route), profile, str(seed), preparation, pacing)


def full_cases():
    """Keep the original Human matrix identities, including all 88 routes."""
    original = [case for mode in ("review", "prepared") for case in linked_cases(mode)]
    return tuple(Case(i, "Human", case) for i, case in enumerate(original))


def targeted_cases():
    """Retain original IDs so PR 160 receipts remain comparable."""
    return tuple(case for case in full_cases() if case.itinerary[0][-1] in {"Templar", "Wizard"})


def diverse_cases():
    """One legal representative per final class, plus two matched race controls."""
    routes = campaign.class_routes()
    if set(DIVERSE_RACES) != {route[-1] for route in routes}:
        raise ValueError("Diverse matrix no longer covers the promotion graph")
    cases = [
        Case(
            index,
            DIVERSE_RACES[route[-1]],
            (
                route,
                "expanded-instances",
                (2027, 8675309)[index % 2],
                "weak-first",
                ("review", "prepared")[index % 2],
                "patrols-cockatrice-jester",
            ),
        )
        for index, route in enumerate(routes)
    ]
    for case in tuple(cases):
        if case.itinerary[0][-1] in {"Templar", "Wizard"}:
            cases.append(Case(len(cases), "Human", case.itinerary))
    return tuple(cases)


def run_case(case, *, candidate, counterplay=False, pacing=False):
    """Execute the actual linked route with only the scoped policy changed."""
    return endgame.measure_worker(
        case.itinerary,
        race=case.race,
        continuity_ready=True,
        cerberus_ready=True,
        finale_ready=True,
        progression_ready=candidate,
        progression_diagnostics=True,
        counterplay_ready=counterplay,
        pacing_ready=pacing,
        collect_pacing=True,
    )


def load_complete(directory, cases, *, candidate, counterplay=False, pacing=False):
    """Require precisely the expected case identities and policy receipts."""
    expected = {case.index: case for case in cases}
    paths = list(directory.glob("route-*.json"))
    files = {int(p.stem.split("-")[-1]): p for p in paths}
    if (
        len(files) != len(paths)
        or set(files) != set(expected)
        or list(directory.glob("error-*.txt"))
    ):
        raise ValueError("Incomplete cohort or execution errors")
    rows = {}
    for i, path in sorted(files.items()):
        row = json.loads(path.read_text())
        if (
            identity(row) != expected[i].identity
            or row["race"] != expected[i].race
            or row.get("progression_ready") is not candidate
            or row.get("counterplay_ready", False) is not counterplay
            or row.get("pacing_ready", False) is not pacing
            or not row.get("finale_ready")
            or row["invalid_intents"]
        ):
            raise ValueError(f"Invalid route receipt: {i}")
        if row["story"]["main_story_complete"] and not any(
            event["label"] == "Epilogue save round-trip" for event in row["interaction_evidence"]
        ):
            raise ValueError(f"Ending without save receipt: {i}")
        rows[i] = row
    return rows


def turn_target(enemy, encounter, floor):
    """Provisional upper review threshold, not a runtime turn limit."""
    if encounter == "ordinary":
        return 20
    if enemy == "Minotaur":
        return 20
    if encounter in {"guardian", "reflection", "true-final", "false-final"}:
        return 60
    if floor <= 2:
        return 30
    if floor <= 4:
        return 40
    return 60


def pacing_rows(case, row):
    """Preserve losses and timeouts separately from successful pacing outliers."""
    for battle in row.get("pacing_evidence", []):
        target = turn_target(battle["enemy"], battle["encounter"], battle["floor"])
        yield {
            "case": case,
            "race": row["race"],
            "route": row["route"],
            **battle,
            "target_max": target,
            "over_target": battle["turns"] > target,
        }


def export(
    directory,
    cases,
    *,
    candidate,
    output,
    prefix,
    baseline_path=None,
    counterplay=False,
    pacing=False,
):
    """Keep separate compact route, milestone and copied-battle receipts."""
    rows = load_complete(
        directory, cases, candidate=candidate, counterplay=counterplay, pacing=pacing
    )
    baseline = {}
    if baseline_path:
        with baseline_path.open(newline="") as stream:
            records = list(csv.DictReader(stream))
        baseline = {int(r["case"]): r for r in records}
        if len(baseline) != len(records):
            raise ValueError("Duplicate baseline cases")
        for case in cases:
            if case.race != "Human" or identity(baseline[case.index]) != case.identity:
                raise ValueError(f"Baseline identity mismatch: {case.index}")
    summaries, benchmarks, replays, focus, curses, durations = [], [], [], [], [], []
    for i, row in rows.items():
        old = baseline.get(i, {})
        durations.extend(pacing_rows(i, row))
        summaries.append(
            {
                **followthrough_row(i, row),
                "race": row["race"],
                "candidate": candidate,
                **({"counterplay": True} if counterplay else {}),
                **({"pacing": True} if pacing else {}),
                "prior_failure": old.get("failure", ""),
                "prior_ending": old.get("ending", ""),
                "gold": row["gold"],
                "travel": row["travel"],
                "retreats": row["retreats"],
                "fire_affinity": row["affinity"].get("Fire", 0),
                "guardian_trials": sum(row["story"]["guardian_trials_completed"].values()),
                "ending_save_roundtrip": any(
                    e["label"] == "Epilogue save round-trip" for e in row["interaction_evidence"]
                ),
            }
        )
        for event in row.get("curse_evidence", []):
            curses.append(
                {
                    "case": i,
                    "race": row["race"],
                    "event": event["label"],
                    "position": json.dumps(event["before"]["position"]),
                    "before": json.dumps(event["before"]["curses"], sort_keys=True),
                    "after": json.dumps(event["after"]["curses"], sort_keys=True),
                    "hp_before": event["before"]["hp"],
                    "hp_after": event["after"]["hp"],
                    "gold_before": event["before"]["gold"],
                    "gold_after": event["after"]["gold"],
                    "charges": event.get("charges", ""),
                    "message": event.get("message", "").strip(),
                }
            )
        for battle in row["battle_evidence"]:
            before = battle["before"]
            fields = {
                "case": i,
                "race": row["race"],
                "route": row["route"],
                "enemy": battle["label"],
                "encounter": battle["encounter"],
                "level": before["level"],
                "class": before["class"],
                "hp": before["hp"],
                "hp_max": before["hp_max"],
                "mp": before["mp"],
                "mp_max": before["mp_max"],
                "weapon": before["equipment"]["Weapon"],
                "offhand": before["equipment"]["OffHand"],
                "won": battle["won"],
                "timeout": battle["timeout"],
                "turns": battle["turns"],
                "terminal_hp": battle["terminal_hp"],
                "terminal_mp": battle["terminal_mp"],
                "enemy_hp": battle["enemy_hp"],
            }
            if battle["label"] in BENCHMARKS or battle["encounter"] in {
                "guardian",
                "reflection",
                "false-final",
                "true-final",
            }:
                benchmarks.append(fields)
            if battle["label"] in {
                "Warforged",
                "Beholder",
                "Antlion",
                "Brain Gorger",
                "Earth Myrmidon",
                "Behemoth",
                "Sandworm",
                "Basilisk",
                "Shadow Serpent",
            }:
                focus.append(fields)
            if (not battle["won"] or counterplay) and battle["kind"] == "battle":
                for replay in battle.get("matched_replays", []):
                    replays.append(
                        {
                            **fields,
                            "battle_seed": battle.get("battle_seed", ""),
                            "rested": replay["rested"],
                            "policy": replay["policy"],
                            "replay_won": replay["won"],
                            "replay_invalid": replay["invalid"],
                            "replay_timeout": replay["timeout"],
                            "replay_turns": replay["turns"],
                            "replay_hp": replay["hp_left"],
                            "replay_enemy_hp": replay["enemy_hp"],
                        }
                    )
    output.mkdir(parents=True, exist_ok=True)
    for name, evidence in (
        ("routes", summaries),
        ("benchmarks", benchmarks),
        ("replays", replays),
        ("ordinary-focus", focus),
        ("pacing", durations),
    ):
        write(output, prefix, name, evidence)
    if counterplay:
        write(output, prefix, "curses", curses)
    print(f"{len(summaries)} routes, {len(benchmarks)} benchmarks, {len(replays)} copied replays")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cohort", choices=("targeted", "diverse", "full"), required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--control", action="store_true")
    parser.add_argument(
        "--counterplay",
        action="store_true",
        help="Scoped counterplay with prior preparation; requires --control",
    )
    parser.add_argument(
        "--pacing", action="store_true", help="Opt-in Basilisk, Beholder and Iron Golem tactics"
    )
    parser.add_argument("--case-index", type=int, action="append")
    parser.add_argument("--export-dir", type=Path)
    parser.add_argument("--prefix", default="progression-readiness")
    parser.add_argument("--baseline", type=Path)
    args = parser.parse_args()
    if args.counterplay and not args.control:
        parser.error("--counterplay requires --control")
    if args.pacing and not args.counterplay:
        parser.error("--pacing requires --counterplay")
    cohorts = {"targeted": targeted_cases, "diverse": diverse_cases, "full": full_cases}
    cases = cohorts[args.cohort]()
    if args.case_index:
        selected = set(args.case_index)
        if len(selected) != len(args.case_index) or selected - {case.index for case in cases}:
            parser.error("Invalid or duplicated case index")
        cases = tuple(case for case in cases if case.index in selected)
    if args.workers < 1:
        parser.error("Workers must be positive")
    if args.export_dir:
        export(
            args.output_dir,
            cases,
            candidate=not args.control,
            output=args.export_dir,
            prefix=args.prefix,
            baseline_path=args.baseline,
            counterplay=args.counterplay,
            pacing=args.pacing,
        )
        return
    args.output_dir.mkdir(parents=True, exist_ok=False)
    errors = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        pending = {
            pool.submit(
                run_case,
                case,
                candidate=not args.control,
                counterplay=args.counterplay,
                pacing=args.pacing,
            ): case
            for case in cases
        }
        for future in as_completed(pending):
            case = pending[future]
            try:
                row = future.result()
            except Exception as exc:
                errors.append(case.index)
                (args.output_dir / f"error-{case.index:03d}.txt").write_text(str(exc))
                print(f"ERROR {case.index}: {exc}", flush=True)
                continue
            (args.output_dir / f"route-{case.index:03d}.json").write_text(
                json.dumps(row, indent=2, default=str)
            )
            print(case.index, row["race"], row["route"], row["stage"], row["failure"], flush=True)
    if errors:
        raise RuntimeError(f"Unexpected campaign errors: {sorted(errors)}")
    load_complete(
        args.output_dir,
        cases,
        candidate=not args.control,
        counterplay=args.counterplay,
        pacing=args.pacing,
    )


if __name__ == "__main__":
    main()
