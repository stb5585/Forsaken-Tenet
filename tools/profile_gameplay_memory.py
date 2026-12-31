"""Measure retained memory across a fixed dungeon, fight, and town cycle on Linux."""

from __future__ import annotations

import argparse
import gc
import os
import random
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools.runtime_session import write_json


def process_memory() -> dict[str, int]:
    """Read resident memory, including SDL allocations outside Python's heap."""
    names = {"Rss:", "Pss:", "Private_Clean:", "Private_Dirty:"}
    return {
        key.rstrip(":"): int(value.split()[0])
        for line in Path("/proc/self/smaps_rollup").read_text().splitlines()
        for key, _, value in (line.partition(" "),)
        if key in names
    }


class ProfileClock:
    """Keep headless state advances deterministic without sleeping every frame."""

    milliseconds = 0

    def tick(self, frames_per_second):
        self.milliseconds += 50
        return 50

    def get_ticks(self):
        return self.milliseconds


def cycle_gameplay(cycles: int, width: int, height: int, seed: int) -> dict:
    """Drive production states repeatedly with one player, game, and SDL display."""
    import pygame

    from src.core.enemies import GiantRat
    from src.core.progression import award_experience, cumulative_experience_for_level
    from src.core.randomness import using_random_source
    from src.ui_pygame.game import PygameGame
    from src.ui_pygame.gui.runtime_state import FlowState, action_result
    from src.ui_pygame.screen_runtime import ScreenRuntime

    rng = random.Random(seed)
    random.seed(seed)
    clock = ProfileClock()
    with (
        using_random_source(rng),
        patch.object(pygame.time, "get_ticks", clock.get_ticks),
    ):
        game = PygameGame(fullscreen=False)
        game.presenter.apply_display_mode(fullscreen=False, resolution=(width, height))
        if game.presenter.screen.get_size() != (width, height):
            raise RuntimeError("SDL did not apply the requested profile resolution")
        player = game.create_default_character(name="Memory Profile")
        game.player_char = player
        game._random_combat = False
        player.intro_shown = True
        player._suppress_heal_message = True
        award_experience(player, cumulative_experience_for_level(20))
        player.stats.dex = 50
        story = player.ensure_main_story_state()
        story.update(arrival_scene_seen=True, dungeon_entry_story_seen=True)
        stairs = next(
            position
            for position, tile in player.world_dict.items()
            if position[2] == 1 and type(tile).__name__ == "StairsUp"
        )
        game.initialize_managers()
        manager = game.dungeon_manager.combat_manager
        flow = game._gameplay_flow()
        runtime = ScreenRuntime(
            game.presenter.screen,
            FlowState(game, flow, next(flow)),
            clock=clock,
            presenter=game.presenter,
        )
        samples = []

        def sample(phase, index):
            gc.collect()
            samples.append(
                {
                    "phase": phase,
                    "cycle": index,
                    **process_memory(),
                    "logger_events": len(manager.logger.events),
                    "logger_turns": manager.logger.turn_counter,
                    "logger_rounds": manager.logger.round_counter,
                    "stack_depth": runtime.depth,
                }
            )

        def key(keycode):
            for event_type in (pygame.KEYDOWN, pygame.KEYUP):
                pygame.event.post(pygame.event.Event(event_type, key=keycode, unicode="", mod=0))
                runtime.run_frame()

        def is_view(name):
            return type(getattr(runtime.current, "view", None)).__name__ == name

        def wait_for(predicate, label, *, accept_popup=False, keep_attacking=False):
            for _ in range(360):
                if predicate():
                    return
                if keep_attacking and type(runtime.current).__name__ == "CombatTurnState":
                    key(pygame.K_RETURN)
                elif accept_popup and (
                    is_view("ConfirmationPopup")
                    or type(runtime.current).__name__ == "ConfirmationPopup"
                ):
                    key(pygame.K_RETURN)
                else:
                    runtime.run_frame()
            raise RuntimeError(
                f"Expected {label}, observed {type(runtime.current).__name__}:"
                f"{type(getattr(runtime.current, 'view', None)).__name__}. "
                f"Position {(player.location_x, player.location_y, player.location_z)}, "
                f"HP {player.health.current}, last result {manager.logger.metadata.get('result')}"
            )

        def dungeon_ready():
            current = runtime.current
            return type(current).__name__ == "DungeonExplorationState" and current.ready

        try:
            wait_for(lambda: is_view("TownMenuScreen"), "initial town")
            sample("town", 0)
            for index in range(1, cycles + 1):
                # The staged character has the normal five entry choices.
                for _ in range(4):
                    key(pygame.K_DOWN)
                key(pygame.K_RETURN)
                wait_for(dungeon_ready, "dungeon")
                sample("dungeon", index)

                # Stage the same ordinary fight just beyond the patrol site.
                random.seed(seed)
                rng.seed(seed)
                player.location_x, player.location_y, player.location_z = (7, 10, 1)
                player.facing = "east"
                target = player.world_dict[(7, 10, 1)]
                target.enemy = GiantRat()
                target.detectable_random_encounter = False
                if hasattr(target, "trap_type"):
                    target.trap_type = None
                runtime._apply(
                    runtime.current.start_flow(
                        action_result(game.dungeon_manager._check_tile_effects_flow())
                    )
                )
                wait_for(
                    lambda: type(runtime.current).__name__ == "CombatTurnState",
                    f"combat in cycle {index}",
                    accept_popup=True,
                )
                sample("combat", index)
                key(pygame.K_RETURN)
                wait_for(
                    dungeon_ready,
                    f"post-combat dungeon in cycle {index}",
                    accept_popup=True,
                    keep_attacking=True,
                )
                if target.enemy is not None:
                    raise RuntimeError("The staged encounter did not end in victory")
                sample("post-combat", index)

                # Skip travel back to the stair, then use the actual stair action.
                player.location_x, player.location_y, player.location_z = stairs
                runtime._apply(
                    runtime.current.start_flow(
                        action_result(game.dungeon_manager.use_stairs_up_flow())
                    )
                )
                wait_for(lambda: is_view("TownMenuScreen"), "return to town", accept_popup=True)
                sample("town", index)
        finally:
            runtime.quit()
            pygame.quit()
    return {"size": [width, height], "seed": seed, "cycles": cycles, "samples": samples}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cycles", type=int, default=20)
    parser.add_argument("--width", type=int, default=1024)
    parser.add_argument("--height", type=int, default=768)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)
    if not 1 <= args.cycles <= 100:
        parser.error("--cycles must be between 1 and 100")
    if not (640 <= args.width <= 3840 and 480 <= args.height <= 2160):
        parser.error("Display size must be between 640×480 and 3840×2160")
    with args.output.open("x", encoding="utf-8") as stream:
        stream.write('{"status":"running"}\n')
    with TemporaryDirectory(prefix="tenet-gameplay-profile-") as data:
        with patch.dict(
            os.environ,
            SDL_VIDEODRIVER="dummy",
            SDL_AUDIODRIVER="dummy",
            FORSAKEN_TENET_DATA_DIR=data,
        ):
            write_json(args.output, cycle_gameplay(args.cycles, args.width, args.height, args.seed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
