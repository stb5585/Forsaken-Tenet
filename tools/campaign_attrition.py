"""Compare matched linked campaigns without treating a failed route as completed."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from src.core.constants import GROTTO_LEVEL, WATCHPOST_LEVEL
from tools.campaign_resources import write_csv

BOSSES = ("Minotaur", "Barghest", "Nightmare")


def route_key(report):
    return ("/".join(report["route"]), report["seed"], report["exploration"], report["profile"])


def reached(report, floor):
    return any(
        event[endpoint]["position"][2] == floor
        for event in report["events"]
        for endpoint in ("before", "after")
    )


def summarize(label, report):
    """Preserve the terminal battle's pre-defeat resources, not death-reset HP."""
    events = report["events"]
    battles = [event for event in events if event["kind"] == "battle"]
    if not events:
        raise ValueError("Missing route evidence")
    last = events[-1]
    before = last["before"]
    after = last["after"]
    successes = set(report["completed_bosses"])
    attempts = Counter(event["label"] for event in battles if event.get("encounter") == "named")
    reached_two = reached(report, 2)
    reached_three = reached(report, 3)
    if not report["failure"]:
        phase = "completed itinerary"
    elif last.get("encounter") == "named":
        phase = last["label"]
    elif reached_three:
        phase = "floor three or later"
    elif reached_two:
        phase = "floor two or watchpost"
    elif "Barghest" in successes:
        phase = "post-Barghest return"
    elif "Minotaur" in successes:
        phase = "between Minotaur and Barghest"
    else:
        phase = "before Minotaur"
    route, seed, exploration, profile = route_key(report)
    return {
        "revision_policy": label,
        "route": route,
        "seed": seed,
        "exploration": exploration,
        "profile": profile,
        "terminal_phase": phase,
        "failure": report["failure"] or "",
        "last_location": str(before["position"]),
        "last_enemy": last["label"] if last["kind"] == "battle" else "",
        "terminal_enemy_hp": last.get("enemy_hp", ""),
        **{f"{name.lower()}_attempts": attempts[name] for name in BOSSES},
        **{f"{name.lower()}_won": name in successes for name in BOSSES},
        "floor_two": reached_two,
        "floor_three": reached_three,
        "watchpost": reached(report, WATCHPOST_LEVEL),
        "grotto": reached(report, GROTTO_LEVEL),
        "terminal_level": before["level"],
        "terminal_hp_before": before["hp"],
        "terminal_hp_max": before["hp_max"],
        "terminal_mp_before": before["mp"],
        "terminal_mp_max": before["mp_max"],
        "terminal_gold_before": before["gold"],
        "terminal_basic_health_potions": before["inventory"].get("Health Potion", 0),
        "terminal_basic_mana_potions": before["inventory"].get("Mana Potion", 0),
        "terminal_weapon": before["equipment"].get("Weapon", ""),
        "terminal_armor": before["equipment"].get("Armor", ""),
        "terminal_gold_after": after["gold"],
        "battles": len(battles),
        "wins": sum(event["won"] for event in battles),
        "travel": sum(event["kind"] == "travel" for event in events),
        "retreats": report["retreats"],
        "field_consumables": sum(event["kind"] == "consumable" for event in events),
        "combat_consumables": sum(event["consumables"] for event in battles),
        "gold_spent": sum(
            purchase["price"] for event in events for purchase in event.get("purchases", [])
        ),
        "invalid_intents": sum(event["invalid"] for event in battles),
        "timeouts": sum(event["timeout"] for event in battles),
    }


def compare(runs):
    """Reject incomplete/duplicate matrices rather than silently mismatching samples."""
    keys = None
    for label, reports in runs:
        current = [route_key(report) for report in reports]
        if len(current) != len(set(current)):
            raise ValueError(f"Duplicate route keys in {label}")
        if keys is None:
            keys = set(current)
        elif set(current) != keys:
            raise ValueError(f"Unmatched route keys in {label}")
        for report in sorted(reports, key=route_key):
            for previous, following in zip(report["events"], report["events"][1:]):
                if previous["after"] != following["before"]:
                    raise ValueError(
                        f"Discontinuous resource ledger in {label}: {route_key(report)}"
                    )
            if any(event["after"]["gold"] < 0 for event in report["events"]):
                raise ValueError(f"Overdrawn gold in {label}: {route_key(report)}")
            yield summarize(label, report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--run", nargs=2, metavar=("LABEL", "JSON_PATH"), action="append", required=True
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    runs = [(label, json.loads(Path(path).read_text())) for label, path in args.run]
    rows = list(compare(runs))
    write_csv(args.output, rows)
    for label, _ in runs:
        group = [row for row in rows if row["revision_policy"] == label]
        print(label, len(group))
        for name in BOSSES:
            print(
                f"  {name}: {sum(row[f'{name.lower()}_won'] for row in group)} wins / "
                f"{sum(row[f'{name.lower()}_attempts'] for row in group)} attempts"
            )
        print(
            "  floor two",
            sum(row["floor_two"] for row in group),
            "floor three",
            sum(row["floor_three"] for row in group),
        )
        print("  terminal stages", dict(Counter(row["terminal_phase"] for row in group)))


if __name__ == "__main__":
    main()
