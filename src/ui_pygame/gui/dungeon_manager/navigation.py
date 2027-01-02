"""Navigation behavior for the dungeon manager package."""

import random

import pygame

from src.core import dungeon_interactions, map_tiles, quest_progress
from src.core.player import DIRECTIONS

from ..runtime_state import action_result, run_flow

ENCUMBERED_STEP_DELAY_MS = 250


class DungeonNavigationMixin:
    def _sync_realm_scoped_effects(self) -> None:
        """Clear effects that cannot persist after leaving their special realm."""
        dungeon_interactions.sync_realm_effects(self.player_char)

    def _check_hidden_cache(self) -> None:
        """Award the equipped Seeker ring cache once a floor is well mapped."""
        message = dungeon_interactions.check_hidden_cache(self.player_char)
        if message:
            self.add_message(message)

    def move_forward(self):
        return run_flow(self, self.move_forward_flow())

    def move_forward_flow(self):
        """Move one tile forward if the path is clear."""
        now = pygame.time.get_ticks()
        if getattr(self.player_char, "encumbered", False):
            if now < getattr(self, "_encumbered_step_ready_at", 0):
                return False
        else:
            self._encumbered_step_ready_at = 0
        dx, dy = DIRECTIONS[self.player_char.facing]["move"]
        ahead_pos = (
            self.player_char.location_x + dx,
            self.player_char.location_y + dy,
            self.player_char.location_z,
        )
        tile_ahead = self.player_char.world_dict.get(ahead_pos)
        if tile_ahead is None:
            self.add_message("You can't move that way.")
            return False
        if isinstance(tile_ahead, map_tiles.BossRoom):
            blocker = tile_ahead.story_blocker(self.player_char)
            if blocker:
                self.add_message(blocker)
                return False
        sync_tile = getattr(tile_ahead, "sync_for_player", None)
        if callable(sync_tile):
            sync_tile(self.player_char)
        blocker = dungeon_interactions.tile_entry_blocker(tile_ahead)
        if blocker:
            self.add_message(blocker)
            return False
        current_tile = self.get_current_tile()
        final_threshold = (
            current_tile if type(current_tile).__name__ == "FinalBlocker" else tile_ahead
        )
        if type(final_threshold).__name__ == "FinalBlocker":
            blocked_dir = getattr(final_threshold, "blocked", None)
            if blocked_dir and blocked_dir.lower() == self.player_char.facing:
                blocker = quest_progress.final_approach_blocker(self.player_char)
                if blocker:
                    self.add_message(f"An invisible force blocks your path. {blocker}")
                    return False
        if (
            current_tile
            and map_tiles.jester_force_field_blocks(
                current_tile, self.player_char, self.player_char.facing
            )
            or map_tiles.jester_force_field_blocks_entry(tile_ahead, self.player_char)
        ):
            yield from action_result(
                self._show_special_event_dialogue_flow(
                    map_tiles.JESTER_FORCE_FIELD_EVENT,
                    title="Jester",
                    image_path=self._enemy_combat_sprite_image_path("jester.png"),
                )
            )
            self.add_message("A crackling force field prevents you from moving forward!")
            return False
        trap_warning = dungeon_interactions.trap_warning(tile_ahead, self.player_char, rng=random)
        if trap_warning:
            self.add_message(trap_warning)
            return False
        new_tile = dungeon_interactions.advance_position(self.player_char, dx, dy)
        if getattr(self.player_char, "encumbered", False):
            self._encumbered_step_ready_at = now + ENCUMBERED_STEP_DELAY_MS
        self._mark_view_dirty()
        if new_tile:
            self._check_hidden_cache()
        try:
            tname = type(new_tile).__name__ if new_tile else "None"
            if new_tile and "FirePath" in tname:
                self.player_char.check_mod("resist", typ="Fire")
        except Exception:
            pass
        intro_messages = self._get_tile_intro()
        if intro_messages:
            for message in intro_messages:
                self.add_message(message)
        yield from action_result(self._check_tile_effects_flow())
        return True

    def turn_left(self):
        """Turn player 90 degrees counterclockwise."""
        directions = ["north", "east", "south", "west"]
        current_idx = directions.index(self.player_char.facing)
        self.player_char.facing = directions[(current_idx - 1) % 4]
        self.add_message(f"You turn to face {self.player_char.facing}.")
        self._mark_view_dirty()
        # Emit any context intro messages for the new facing (e.g., hidden door detection)
        intro_messages = self._get_tile_intro()
        if intro_messages:
            for message in intro_messages:
                self.add_message(message)

    def turn_right(self):
        """Turn player 90 degrees clockwise."""
        directions = ["north", "east", "south", "west"]
        current_idx = directions.index(self.player_char.facing)
        self.player_char.facing = directions[(current_idx + 1) % 4]
        self.add_message(f"You turn to face {self.player_char.facing}.")
        self._mark_view_dirty()
        # Emit any context intro messages for the new facing (e.g., hidden door detection)
        intro_messages = self._get_tile_intro()
        if intro_messages:
            for message in intro_messages:
                self.add_message(message)

    def turn_around(self):
        """Turn player 180 degrees."""
        directions = ["north", "east", "south", "west"]
        current_idx = directions.index(self.player_char.facing)
        self.player_char.facing = directions[(current_idx + 2) % 4]
        self.add_message(f"You turn around to face {self.player_char.facing}.")
        self._mark_view_dirty()
        # Emit any context intro messages for the new facing (e.g., hidden door detection)
        intro_messages = self._get_tile_intro()
        if intro_messages:
            for message in intro_messages:
                self.add_message(message)

    def use_stairs_up(self):
        return run_flow(self, self.use_stairs_up_flow())

    def use_stairs_up_flow(self):
        """Use stairs to go up a level."""
        destination = dungeon_interactions.stair_destination(self.player_char, -1)
        if destination is None:
            self.add_message("There are no stairs here!")
            return False
        target_level = self.player_char.location_z - 1
        loading_text = (
            "Returning to town..." if target_level <= 0 else f"Ascending to level {target_level}..."
        )
        yield from action_result(self._show_dungeon_loading_screen_flow(loading_text))
        dungeon_interactions.apply_stair_destination(self.player_char, destination)
        self._sync_dungeon_music()
        self._mark_view_dirty()
        self._suppress_navigation_input()
        self.add_message("You climb the stairs upward...")
        if self.player_char.in_town():
            self.add_message("You emerge back in town!")
            self.running = False
            return True
        else:
            self.add_message(f"Now on dungeon level {self.player_char.location_z}")
        return True

    def use_stairs_down(self):
        return run_flow(self, self.use_stairs_down_flow())

    def use_stairs_down_flow(self):
        """Use stairs to go down a level."""
        destination = dungeon_interactions.stair_destination(self.player_char, 1)
        if destination is None:
            self.add_message("There are no stairs here!")
            return False
        target_level = self.player_char.location_z + 1
        yield from action_result(
            self._show_dungeon_loading_screen_flow(f"Descending to level {target_level}...")
        )
        dungeon_interactions.apply_stair_destination(self.player_char, destination)
        self._sync_dungeon_music()
        self._mark_view_dirty()
        self._suppress_navigation_input()
        self.add_message("You descend the stairs deeper into the dungeon...")
        self.add_message(f"Now on dungeon level {self.player_char.location_z}")
        self._check_hidden_cache()
        return True

    def _suppress_navigation_input(self, ms: int = 250) -> None:
        """Discard buffered movement and block held keys until release."""
        self._navigation_input_suppressed_until = pygame.time.get_ticks() + ms
        navigation_keys = self._navigation_keys()
        try:
            pressed = pygame.key.get_pressed()
            self._navigation_keys_awaiting_release.update(
                key for key in navigation_keys if pressed[key]
            )
        except (IndexError, pygame.error):
            pass
        try:
            pygame.event.clear((pygame.KEYDOWN, pygame.KEYUP))
        except pygame.error:
            pass

    @staticmethod
    def _navigation_keys() -> set[int]:
        """Return keys that can change dungeon position or facing."""
        return {
            pygame.K_w,
            pygame.K_UP,
            pygame.K_a,
            pygame.K_LEFT,
            pygame.K_d,
            pygame.K_RIGHT,
            pygame.K_s,
            pygame.K_DOWN,
            pygame.K_u,
            pygame.K_j,
        }

    def _release_navigation_input(self, key: int) -> None:
        """Re-arm a transition-held navigation key after its key-up event."""
        self._navigation_keys_awaiting_release.discard(key)

    def _navigation_input_suppressed(self, key) -> bool:
        if key in self._navigation_keys_awaiting_release:
            return True
        return (
            key in self._navigation_keys()
            and pygame.time.get_ticks() < self._navigation_input_suppressed_until
        )

    def _is_walkable_spawn_tile(self, tile):
        """Check if tile can be used as a post-stairs spawn location."""
        return dungeon_interactions.walkable_stair_landing(tile)

    def _move_to_adjacent_from_stairs(self):
        """Reveal the shared post-stairs landing without using another stair."""
        player = self.player_char
        x, y, z = dungeon_interactions.stair_landing(player, player.location_z)
        if (x, y) != (player.location_x, player.location_y):
            player.location_x, player.location_y = x, y
            tile = player.world_dict[(x, y, z)]
            tile.visited = True
            tile.adjacent_visited(player)
