"""Measure warm dungeon scenery draws separately from combat sprites and HUD work.

Run as a module from the checkout being measured. Use SDL's dummy drivers for
headless comparisons; real display presentation and input latency are excluded.
"""

from __future__ import annotations

import argparse
import cProfile
import json
from statistics import median
from time import perf_counter

import pygame

from src.core import map_tiles  # Initialize the gameplay imports before the presenter.
from src.ui_pygame.gui.dungeon_renderer import DungeonRenderer
from src.ui_pygame.presentation.pygame_presenter import PygamePresenter
from tests.test_framework import TestGameState


def main() -> None:
    """Report warm frame distributions for one fixed authored camera."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--width", type=int, default=1024)
    parser.add_argument("--height", type=int, default=768)
    parser.add_argument("--frames", type=int, default=100)
    parser.add_argument("--warmup", type=int, default=3)
    parser.add_argument("--position", type=int, nargs=3, default=(5, 10, 1))
    parser.add_argument("--facing", choices=("north", "east", "south", "west"), default="east")
    parser.add_argument("--clip-to-viewport", action="store_true")
    parser.add_argument("--profile", help="Optional cProfile output; collect in a separate run.")
    args = parser.parse_args()
    if min(args.width, args.height, args.frames) < 1 or args.warmup < 0:
        parser.error("sizes and frame count must be positive; warmup must be nonnegative")

    try:
        presenter = PygamePresenter(args.width, args.height)
        player = TestGameState.create_player()
        player.load_tiles()
        player.location_x, player.location_y, player.location_z = args.position
        player.facing = args.facing
        if not isinstance(player.world_dict.get(tuple(args.position)), map_tiles.MapTile):
            parser.error("camera position must be an authored tile")
        renderer = DungeonRenderer(presenter)

        def draw():
            # Omit the new keyword for baseline checkouts with the older facade.
            if args.clip_to_viewport:
                renderer.render_dungeon_view(player, player.world_dict, clip_to_viewport=True)
            else:
                renderer.render_dungeon_view(player, player.world_dict)

        for _ in range(args.warmup):
            draw()
        elapsed_ms = []
        profiler = cProfile.Profile() if args.profile else None
        if profiler is not None:
            profiler.enable()
        for _ in range(args.frames):
            started = perf_counter()
            draw()
            elapsed_ms.append((perf_counter() - started) * 1000)
        if profiler is not None:
            profiler.disable()
            profiler.dump_stats(args.profile)
        elapsed_ms.sort()
        print(
            json.dumps(
                {
                    "size": [args.width, args.height],
                    "position": args.position,
                    "facing": args.facing,
                    "tiles": len(player.world_dict),
                    "frames": args.frames,
                    "warmup": args.warmup,
                    "clip_to_viewport": args.clip_to_viewport,
                    "profiled": bool(profiler),
                    "median_ms": median(elapsed_ms),
                    "p95_ms": elapsed_ms[max(0, (95 * len(elapsed_ms) + 99) // 100 - 1)],
                    "max_ms": max(elapsed_ms),
                },
                sort_keys=True,
            )
        )
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
