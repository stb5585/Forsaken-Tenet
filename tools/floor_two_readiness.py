"""Independent, budget-explicit diagnostics of the floor-two combat ceiling.

These are rested fixtures, not rewards earned on a linked campaign. The
route policy and production encounter are used without injecting abilities.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from tools import campaign_progression as campaign
from tools import combat_readiness as readiness
from tools.opening_floor_readiness import measure

CASES = (
    (10, 1000, ("Direwolf", "Gnoll")),
    (13, 1500, ("Direbear", "Disciple", "SteelPredator", "Nightmare")),
    (19, 3000, ("Direbear", "Disciple", "Nightmare")),
)


LOCAL_CASES = (
    (7, 700, ("Satyr", "Quasit")),
    (10, 1000, ("Direwolf", "Gnoll")),
    (13, 1500, ("SteelPredator",)),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--compare-local", action="store_true")
    args = parser.parse_args()
    rows = [
        measure(route, level, gold, name, seed, empowered=empowered)
        for route in campaign.class_routes()
        if route[-1] in readiness.ROUTES
        for level, gold, names in (LOCAL_CASES if args.compare_local else CASES)
        for seed in (42, 1337)
        for name in names
        for empowered in ((False, True) if args.compare_local else (False,))
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    for level, name, empowered in sorted(
        {(row["level"], row["enemy"], row["empowered"]) for row in rows}
    ):
        group = [
            row
            for row in rows
            if (row["level"], row["enemy"], row["empowered"]) == (level, name, empowered)
        ]
        tier = "empowered" if empowered else "ordinary"
        print(
            f"Level {level}: {name} ({tier}): {sum(row['won'] for row in group)}/{len(group)} wins"
        )


if __name__ == "__main__":
    main()
