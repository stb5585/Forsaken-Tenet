"""Reduce raw endgame evidence into compact, reproducible review receipts."""

import argparse
import csv
import json
from collections.abc import Mapping
from pathlib import Path
from tempfile import TemporaryDirectory


class RouteReceipts(Mapping):
    """Keep a validated index of receipt paths and decode rows as needed."""

    def __init__(self, paths):
        self.paths = dict(paths)

    def __iter__(self):
        return iter(self.paths)

    def __len__(self):
        return len(self.paths)

    def __getitem__(self, key):
        return json.loads(self.paths[key].read_text(encoding="utf-8"))

    def subset(self, keys):
        """Select keys in the caller's order without decoding their receipts."""
        return RouteReceipts((key, self.paths[key]) for key in keys)


def write(out, prefix, name, rows):
    rows = iter(rows)
    first = next(rows, None)
    if first is None:
        return
    target = out / f"{prefix}-{name}.csv"
    with TemporaryDirectory(dir=target.parent) as temporary:
        path = Path(temporary) / "report.csv"
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(first), lineterminator="\n")
            writer.writeheader()
            writer.writerow(first)
            writer.writerows(rows)
        path.replace(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matched", type=Path, required=True)
    parser.add_argument("--optional", type=Path, required=True)
    parser.add_argument("--prior", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--prefix", default="continuous-endgame")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    ident = ["route", "profile", "seed", "preparation", "pacing"]
    with args.prior.open(newline="") as prior_file:
        prior = {
            tuple(r[k] if k != "seed" else int(r[k]) for k in ident): r
            for r in csv.DictReader(prior_file)
            if r["cohort"].startswith("candidate-")
        }
    summary = []
    battles = []
    replays = []
    for filename in sorted(args.matched.glob("route-*.json")):
        row = json.loads(filename.read_text())
        identity = {k: row[k] for k in ident}
        old = prior[tuple(identity.values())]
        names = row["completed_bosses"].split(";")
        luna = next((m["state"] for m in row["milestones"] if m["name"] == "Luna settled"), {})
        snapshots = [m["state"] for m in row["milestones"]] + [
            state for b in row["battle_evidence"] for state in (b["before"], b["after"])
        ]
        summary.append(
            {
                **identity,
                "prior_failure": old["failure"],
                "stage": row["stage"],
                "failure": row["failure"],
                "domingo_settled": "Domingo" in names,
                "luna_return": bool(luna),
                "luna_level": luna.get("level", ""),
                "luna_class": luna.get("class", ""),
                "golems": names.count("Golem"),
                "polaris": any("Polaris" in s["special"] for s in snapshots),
                "red_dragon": "Red Dragon" in names,
                "cerberus": "Cerberus" in names,
                "infinitas": any("Infinitas" in s["special"] for s in snapshots),
                "ending": row["story"]["main_story_complete"],
                "final_level": row["level"],
                "final_xp": row["xp"],
                "final_gold": row["gold"],
                "travel": row["travel"],
                "invalid": row["invalid_intents"],
            }
        )
        for b in row["battle_evidence"]:
            if "Luna" not in b["before"]["special"] or (
                b["won"] and b["label"] not in ("Golem", "Red Dragon", "Cerberus")
            ):
                continue
            state = b["before"]
            key = {
                **identity,
                "enemy": b["label"],
                "kind": b["encounter"],
                "position": str(tuple(state["position"])),
            }
            battles.append(
                {
                    **key,
                    "level": state["level"],
                    "class": state["class"],
                    "hp": state["hp"],
                    "hp_max": state["hp_max"],
                    "mp": state["mp"],
                    "mp_max": state["mp_max"],
                    "old_keys": state["inventory"].get("Old Key", 0),
                    "won": b["won"],
                    "timeout": b["timeout"],
                    "turns": b["turns"],
                    "enemy_hp_left": b["enemy_hp"],
                    "terminal_hp": b["terminal_hp"],
                    "terminal_mp": b["terminal_mp"],
                    "invalid": b["invalid"],
                    "consumables": b["consumables"],
                    "weapon": state["equipment"]["Weapon"],
                    "offhand": state["equipment"]["OffHand"],
                    "statuses": json.dumps(b.get("statuses", {}), sort_keys=True),
                }
            )
            for replay in b.get("matched_replays", []):
                replays.append(
                    {
                        **key,
                        "level": state["level"],
                        "battle_seed": b["battle_seed"],
                        "rested": replay["rested"],
                        "policy": replay["policy"],
                        "gear_changes": json.dumps(replay["gear_changes"], sort_keys=True),
                        "won": replay["won"],
                        "timeout": replay["timeout"],
                        "invalid": replay["invalid"],
                        "turns": replay["turns"],
                        "hp_left": replay["hp_left"],
                        "mp_left": replay["mp_left"],
                        "enemy_hp": replay["enemy_hp"],
                        "statuses": json.dumps(replay["statuses"], sort_keys=True),
                    }
                )
    write(args.output_dir, args.prefix, "routes", summary)
    write(args.output_dir, args.prefix, "late-battles", battles)
    write(args.output_dir, args.prefix, "late-replays", replays)
    optional = []
    for filename in sorted(args.optional.glob("route-*.json")):
        row = json.loads(filename.read_text())
        identity = {k: row[k] for k in ident}
        interactions = row["interaction_evidence"]
        springs = [e for e in interactions if e["label"] == "Nimue spring"]
        optional.append(
            {
                **identity,
                "stage": row["stage"],
                "failure": row["failure"],
                "level": row["level"],
                "old_keys": row["final"]["inventory"].get("Old Key", 0),
                "nimue_met": any(e["nimue"] for e in springs),
                "fuath_defeated": "Fuath" in row["completed_bosses"].split(";"),
                "incubus_defeated": "Incubus" in row["completed_bosses"].split(";"),
                "oedipal_settled": any(
                    e["quests"].get("Oedipal Complex", {}).get("turned_in") for e in springs
                ),
                "chalice_map_revealed": any(
                    e["label"] == "Chalice map revealed" for e in interactions
                ),
                "chalice_collected": any(e["label"] == "Golden Chalice" for e in interactions),
                "cambion_entered": row["stage"] == "Cambion access",
                "invalid": row["invalid_intents"],
                "travel": row["travel"],
            }
        )
    write(args.output_dir, args.prefix, "cambion-access", optional)
    print(len(summary), len(battles), len(replays), len(optional))


if __name__ == "__main__":
    main()
