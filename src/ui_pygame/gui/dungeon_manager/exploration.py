"""Exploration behavior for the dungeon manager package."""

import traceback

import pygame

from src.core import map_tiles, quest_progress
from src.core.abilities import detects_encounter
from src.core.constants import BASEMENT_LEVEL
from src.core.player import DIRECTIONS
from src.ui_common.input import UiCommand
from src.ui_pygame.input_adapter import dungeon_command_for_key

from ..confirmation_popup import ChoicePopup, capture_popup_backdrop
from ..dungeon_hud import DungeonHUD
from ..dungeon_renderer import DungeonRenderer
from ..dungeon_runtime import DungeonExplorationState, DungeonMapState
from ..game_menu import GameMenuState
from ..runtime_state import LegacyCallState, action_result, run_flow, run_state


class DungeonExplorationMixin:
    def _red_alert_intro(self) -> str:
        position = map_tiles.red_alert_ahead(self.player_char)
        if position is None or position in self._announced_red_alert_positions:
            return ""
        self._announced_red_alert_positions.add(position)
        return "Red Alert ahead."

    def _get_tile_intro(self):
        """Get intro text for current tile and tile ahead."""
        messages = []

        # Check current tile (for stairs, shops, enemies you're standing on)
        current_tile = self.get_current_tile()
        if current_tile:
            current_position = (
                self.player_char.location_x,
                self.player_char.location_y,
                self.player_char.location_z,
            )
            intro_text = current_tile.intro_text(self.game).strip("\n")
            tile_type = type(current_tile).__name__

            if isinstance(
                current_tile,
                (
                    map_tiles.InstancePassage,
                    map_tiles.BasementShelves,
                    map_tiles.BasementStairs,
                    map_tiles.PatrolRecordTile,
                    map_tiles.GrottoPoolTile,
                    map_tiles.GrottoChannelTile,
                    map_tiles.InstanceRecordTile,
                    map_tiles.FoundryReleaseTile,
                ),
            ):
                messages.append(intro_text)
            elif "StairsUp" in tile_type:
                messages.append("You see stairs leading upward.")
            elif "LadderUp" in tile_type:
                messages.append("A sturdy ladder leads upward.")
            elif "StairsDown" in tile_type:
                messages.append("You see stairs descending into darkness.")
            elif "LadderDown" in tile_type:
                messages.append("A sturdy ladder descends into darkness.")
            elif "SecretShop" in tile_type:
                messages.append("You've found a secret shop! (Press O to enter)")
            elif "UltimateArmorShop" in tile_type:
                messages.append("You've found a mysterious forge! (Press O to enter)")
            elif "WarpPoint" in tile_type:
                if getattr(self.player_char, "warp_point", False):
                    messages.append("A warp point shimmers before you! (Press O to use)")
                else:
                    messages.append("An inactive warp point hums faintly. (Press O to inspect)")
            elif "UndergroundSpring" in tile_type:
                messages.append("An underground spring bubbles nearby. (Press O to interact)")
            elif "AntiMagicSwitch" in tile_type:
                messages.append(
                    "A humming terminal waits here. The MP Lock field may be tied to it."
                )
            elif "UnobtainiumRoom" in tile_type:
                if not (hasattr(current_tile, "looted") and not current_tile.looted):
                    messages.append("You happen upon a strange metal! (Press O to take)")
            elif "DeadBody" in tile_type:
                messages.append("The body of a fallen soldier lies here.")
            elif "FinalBlocker" in tile_type:
                blocker = quest_progress.final_approach_blocker(self.player_char)
                if blocker:
                    messages.append(f"An invisible force blocks your path northward. {blocker}")
                else:
                    messages.append("The way to the final chamber has opened!")
            elif "FinalRoom" in tile_type:
                messages.append("The final chamber awaits. (Press O to proceed)")
            elif "LiminalGuide" in tile_type:
                messages.append("The Hooded Figure waits here. (Press O to speak)")
            elif "LiminalSeventhSeat" in tile_type:
                messages.append("The empty Seventh Seat waits here. (Press O to inspect)")
            elif "LiminalAcolyte" in tile_type:
                messages.append("The Acolyte kneels in silence. (Press O to speak)")
            elif "LiminalReflection" in tile_type:
                messages.append("A mirror-dark threshold waits here. (Press O to face it)")
            elif getattr(current_tile, "liminal_gate_event", None):
                guardian_name = getattr(current_tile, "guardian_name", "Guardian")
                messages.append(f"The gate of {guardian_name} is sealed. (Press O to inspect)")
            elif "LiminalExitBlocker" in tile_type:
                messages.append("A torn threshold refuses to open. (Press O to inspect)")
            elif "Boss" in tile_type or "Lair" in tile_type:
                if self._resolve_tile_enemy(current_tile):
                    messages.append("You sense a powerful presence nearby...")
                else:
                    if intro_text:
                        messages.append(intro_text)
            else:
                enemy = self._resolve_tile_enemy(current_tile)
                if enemy:
                    messages.append(f"A {enemy.name} blocks your path!")
            if quest_progress.joffrey_site(self.player_char, current_tile) == "dead_body":
                messages.append("A scout lies beside the pens. Press O to examine him.")
            elif quest_progress.joffrey_site(
                self.player_char, current_tile
            ) == "burial_site" and quest_progress.liora_encounter_pending(self.player_char):
                messages.append("Liora's wails shake the cairn. Press O to approach her.")
            gathering_message = map_tiles.gathering_hint(
                self.player_char,
                current_tile,
                current_tile=True,
            )
            gathering_key = ("gathering", *current_position)
            if gathering_message and gathering_key not in self._announced_perception_positions:
                messages.append(gathering_message)
                self._announced_perception_positions.add(gathering_key)

        # Check tile ahead (for interactive objects like chests, doors, relics)
        direction = self.player_char.facing
        dx, dy = DIRECTIONS[direction]["move"]
        ahead_x = self.player_char.location_x + dx
        ahead_y = self.player_char.location_y + dy
        ahead_z = self.player_char.location_z

        ahead_tile = self.player_char.world_dict.get((ahead_x, ahead_y, ahead_z))
        if ahead_tile:
            tile_type = type(ahead_tile).__name__

            if alert_message := self._red_alert_intro():
                messages.append(alert_message)

            danger_sense = getattr(ahead_tile, "danger_sense_text", None)
            danger_key = ("danger", ahead_x, ahead_y, ahead_z)
            if (
                callable(danger_sense)
                and danger_key not in self._announced_perception_positions
                and (danger_message := danger_sense(self.player_char))
            ):
                messages.append(danger_message)
                self._announced_perception_positions.add(danger_key)

            if isinstance(ahead_tile, map_tiles.WatchpostPassage):
                messages.append("A marked patrol passage lies ahead.")
            elif isinstance(ahead_tile, map_tiles.GrottoPassage):
                messages.append("A passage framed by living roots lies ahead.")
            elif isinstance(ahead_tile, map_tiles.ConservatoryPassage):
                messages.append("A root-covered stone arch lies ahead.")
            elif isinstance(ahead_tile, map_tiles.FoundryPassage):
                messages.append("A soot-blackened maker's crest lies ahead.")
            elif isinstance(ahead_tile, map_tiles.SurveyPassage):
                messages.append("A faded survey crest marks a passage ahead.")
            elif isinstance(ahead_tile, map_tiles.InstanceRecordTile):
                messages.append(f"{ahead_tile.dialogue_title} lies ahead.")
            elif isinstance(ahead_tile, map_tiles.FoundryReleaseTile):
                messages.append("A damaged construct lies ahead.")
            elif isinstance(ahead_tile, map_tiles.GrottoPoolTile):
                messages.append("A shallow basin lies ahead.")
            elif isinstance(ahead_tile, map_tiles.GrottoChannelTile):
                messages.append("A narrow watercourse lies ahead.")
            elif isinstance(ahead_tile, map_tiles.PatrolRecordTile):
                messages.append("A patrol record lies ahead.")
            elif "Chest" in tile_type:
                if hasattr(ahead_tile, "open") and ahead_tile.open:
                    messages.append("There's an open chest ahead.")
                elif hasattr(ahead_tile, "locked") and ahead_tile.locked:
                    messages.append("There's a locked chest ahead! (Press O to unlock)")
                else:
                    messages.append("There's a chest ahead! (Press O to open)")
            elif tile_type == "OreVaultDoor":
                # Hidden door: appears as wall unless detected or open
                # Show identification message once when the player has means to detect it
                is_open = getattr(ahead_tile, "open", False)
                is_detected = getattr(ahead_tile, "detected", False)
                has_cryptic_key = "Cryptic Key" in self.player_char.inventory
                has_keen_eye = "Keen Eye" in self.player_char.spellbook.get("Skills", [])

                if is_open:
                    messages.append("The secret vault door stands open ahead.")
                elif not is_detected and (has_cryptic_key or has_keen_eye):
                    # Mark as detected and inform the player
                    ahead_tile.detected = True
                    if has_cryptic_key:
                        messages.append(
                            "The Cryptic Key begins to glow; faint seams reveal a hidden door ahead!"
                        )
                    else:
                        messages.append(
                            f"{self.player_char.name}'s keen eye spots a hidden door ahead!"
                        )
                    # View changed (door will render as detected)
                    self._mark_view_dirty()
            elif "Door" in tile_type:
                if hasattr(ahead_tile, "open") and ahead_tile.open:
                    messages.append("An open doorway ahead.")
                elif hasattr(ahead_tile, "locked") and ahead_tile.locked:
                    messages.append("A locked door blocks your path. (Press O to unlock)")
                else:
                    messages.append("An open doorway ahead.")
            elif "Relic" in tile_type:
                if hasattr(ahead_tile, "read") and ahead_tile.read:
                    messages.append("An empty altar stands ahead.")
                else:
                    messages.append("A glowing relic rests on a altar ahead! (Press O to collect)")
            elif "Boulder" in tile_type:
                if hasattr(ahead_tile, "read") and ahead_tile.read:
                    messages.append("A broken boulder ahead.")
                else:
                    messages.append("An oddly placed boulder ahead. (Press O to examine)")
            elif "UnobtainiumRoom" in tile_type:
                is_looted = bool(getattr(ahead_tile, "visited", False))
                if is_looted:
                    messages.append("The ground ahead is already cleared.")
                else:
                    messages.append("You see Unobtainium on the ground ahead! (Press O to take)")
            elif "GoldenChaliceRoom" in tile_type:
                if map_tiles.chalice_altar_visible(self.player_char):
                    if getattr(ahead_tile, "read", False):
                        messages.append("An empty chalice pedestal stands ahead.")
                    else:
                        messages.append(
                            "A golden chalice rests on a pedestal ahead! (Press O to take)"
                        )
            gathering_message = map_tiles.gathering_hint(
                self.player_char,
                ahead_tile,
                current_tile=False,
            )
            gathering_key = ("gathering", ahead_x, ahead_y, ahead_z)
            if gathering_message and gathering_key not in self._announced_perception_positions:
                messages.append(gathering_message)
                self._announced_perception_positions.add(gathering_key)

        return messages if messages else None

    def _check_tile_effects(self):
        return run_flow(self, self._check_tile_effects_flow())

    def _check_tile_effects_flow(self):
        """Check for tile effects like encounters, traps, etc."""
        current_tile = self.get_current_tile()
        if not current_tile:
            return
        location_message = quest_progress.record_location(
            self.player_char,
            (self.player_char.location_x, self.player_char.location_y, self.player_char.location_z),
        )
        if location_message:
            self.add_message(location_message.rstrip())

        def update_chalice():
            try:
                map_tiles.update_chalice_location(self.game)
                map_tiles.handle_chalice_adventurer(self.game)
            except Exception:
                pass

        position = (
            self.player_char.location_x,
            self.player_char.location_y,
            self.player_char.location_z,
        )
        if position in (map_tiles.CHALICE_LOCATION_POS, map_tiles.CHALICE_ADVENTURER_POS):
            yield LegacyCallState(self, update_chalice)
        else:
            update_chalice()
        tile_type = type(current_tile).__name__
        if "StairsUp" in tile_type:
            yield from action_result(self.use_stairs_up_flow())
            return
        elif "StairsDown" in tile_type:
            yield from action_result(self.use_stairs_down_flow())
            return
        elif "FinalRoom" in tile_type:
            yield from action_result(self._interact_final_room_flow(current_tile))
            return
        elif "AntiMagicSwitch" in tile_type:
            yield from action_result(self._interact_anti_magic_switch_flow(current_tile))
        if isinstance(current_tile, map_tiles.BossRoom):
            blocker = current_tile.story_blocker(self.player_char)
            if blocker:
                self.add_message(blocker)
                return
        current_enemy = self._resolve_tile_enemy(current_tile)
        is_boss_encounter = current_enemy is not None and (
            "Boss" in tile_type or "Lair" in tile_type
        )
        if is_boss_encounter and (not getattr(current_tile, "read", False)):
            yield from action_result(
                self._show_boss_intro_dialogue_flow(current_tile, current_enemy)
            )
        # Fixed instance guards use the explicit intro above; cleared guards
        # have no remaining story callback when crossed on the return trip.
        if (
            hasattr(current_tile, "special_text")
            and not is_boss_encounter
            and not isinstance(current_tile, map_tiles.InstanceGuardBossRoom)
        ):

            def tile_notice():
                try:
                    special = current_tile.special_text(self.game)
                    return str(special).strip() if special else ""
                except Exception:
                    return ""

            # These core tile callbacks may present synchronous story UI.
            if tile_type in {
                "Boulder",
                "RelicRoom",
                "UnobtainiumRoom",
                "IncubusLair",
                "GoldenChaliceRoom",
                "DeadBody",
                "FinalBlocker",
                "SecretShop",
                "UltimateArmorShop",
                "JesterBossRoom",
            } or isinstance(current_tile, map_tiles.BossRoom):
                special_text = yield LegacyCallState(self, tile_notice)
            else:
                special_text = tile_notice()
            if special_text and isinstance(
                current_tile, (map_tiles.PatrolEvidenceTile, map_tiles.InstanceRecordTile)
            ):
                progress = quest_progress.record_location(
                    self.player_char, (current_tile.x, current_tile.y, current_tile.z)
                )
                if progress:
                    self.add_message(progress.rstrip())
            if special_text:
                from ..confirmation_popup import ConfirmationPopup

                popup = ConfirmationPopup(self.presenter, special_text, show_buttons=False)
                yield popup.configure(
                    background_draw_func=self._draw_cached_popup_background,
                    flush_events=True,
                    require_key_release=True,
                    min_display_ms=300,
                )

        hp_before = getattr(self.player_char.health, "current", None)

        def modify_tile():
            try:
                if "UndergroundSpring" not in tile_type:
                    from ..confirmation_popup import ConfirmationPopup

                    try:
                        current_tile.modify_player(self.game, popup_class=ConfirmationPopup)
                    except TypeError:
                        current_tile.modify_player(self.game)
            except Exception:
                return False
            return True

        side_quests = self.player_char.quest_dict.get("Side", {})
        rescue_or_ticket = tile_type == "CavePath0" and any(
            name in side_quests and not side_quests[name].get("Completed")
            for name in ("Bring Him Home", "Ticket to Ride")
        )
        rookie = tile_type == "CavePath1" and "Rookie Mistake" in side_quests
        if (
            rescue_or_ticket
            or rookie
            or tile_type
            in {
                "FunhouseTeleporter",
                "DeadBody",
                "SecretShop",
                "UltimateArmorShop",
            }
        ):
            modified = yield LegacyCallState(self, modify_tile)
        else:
            modified = modify_tile()
        if modified:
            hp_after = getattr(self.player_char.health, "current", None)
            self._sync_dungeon_music()
            if (
                "FirePath" in tile_type
                and hp_before is not None
                and (hp_after is not None)
                and (hp_after < hp_before)
            ):
                damage = hp_before - hp_after
                self.add_message(f"The heat sears you for {damage} damage!")
                if hasattr(self.renderer, "trigger_damage_flash"):
                    self.renderer.trigger_damage_flash()
                self.ui_dirty = True
                self.view_dirty = True
        if self.player_char.health.current <= 0:
            self._handle_exploration_defeat()
            return
        cambion_messages = map_tiles.pop_cambion_messages(self.player_char)
        trap_feedback = map_tiles.pop_trap_feedback(self.player_char)
        for feedback in trap_feedback:
            queue_feedback = getattr(self.renderer, "queue_trap_feedback", None)
            if callable(queue_feedback):
                self._play_sfx(queue_feedback(feedback))
                self.ui_dirty = True
        for message in cambion_messages:
            self.add_message(message)
        if "Trap" in tile_type and cambion_messages and (not trap_feedback):
            from ..confirmation_popup import ConfirmationPopup

            popup = ConfirmationPopup(
                self.presenter, "\n".join(cambion_messages), show_buttons=False
            )
            yield popup.configure(
                background_draw_func=self._draw_cached_popup_background, min_display_ms=300
            )
        if self.player_char.in_town():
            self.add_message("You've been teleported back to town!")
            try:
                from ..confirmation_popup import ConfirmationPopup

                popup = ConfirmationPopup(
                    self.presenter, "You've been teleported back to town!", show_buttons=False
                )
                yield popup.configure(
                    background_draw_func=capture_popup_backdrop(self.presenter),
                    flush_events=True,
                    require_key_release=True,
                    min_display_ms=300,
                )
            except Exception:
                pass
            yield from action_result(self._show_town_entry_loading_screen_flow())
            self.running = False
            return
        if hasattr(current_tile, "enemy") and current_tile.enemy:
            enemy = self._resolve_tile_enemy(current_tile)
            if hasattr(enemy, "is_alive") and (not enemy.is_alive()):
                current_tile.enemy = None
                return
            if hasattr(enemy, "health") and getattr(enemy.health, "current", 1) <= 0:
                current_tile.enemy = None
                return
            if getattr(current_tile, "detectable_random_encounter", False) and detects_encounter(
                self.player_char, enemy
            ):
                from ..confirmation_popup import ConfirmationPopup

                fight = yield ConfirmationPopup(
                    self.presenter,
                    f"Detect {enemy.enemy_typ} reveals {enemy.name} ahead. Fight it?",
                ).configure()
                if not fight:
                    current_tile.enemy = None
                    current_tile.detectable_random_encounter = False
                    self.player_char.state = "normal"
                    self.add_message(f"You avoid the {enemy.name}.")
                    return
            self.add_message(f"You've encountered a {enemy.name}!")
            self.player_char.state = "fight"
            self.combat_manager.player_world_dict = self.player_char.world_dict
            self._refresh_cached_frame()
            combat_won = yield self.combat_manager.configure(self.player_char, enemy, current_tile)
            if self.player_char.in_town():
                self._detach_dungeon_background_provider()
                self.player_char.state = "normal"
                self.running = False
                return
            if combat_won:
                current_tile.enemy = None
                current_tile.detectable_random_encounter = False
                self.add_message("You emerge victorious!")
                yield from action_result(self._handle_defeated_jester_boss_flow(current_tile))
                if "MerzhinBossRoom" in type(current_tile).__name__:
                    self.add_message("Merzhin falls and the Realm of Cambion collapses around you.")
                    self.player_char.exit_realm_of_cambion()
                    self._sync_dungeon_music()
                    self._mark_view_dirty()
            elif not self.player_char.is_alive():
                self._handle_exploration_defeat()
            else:
                current_tile.enemy = None
                if isinstance(current_tile, map_tiles.InstanceGuardBossRoom):
                    # A successful escape must not put the player past a live guard.
                    current_tile.retreat(self.player_char)
                    self._mark_view_dirty()
                self.add_message("You escaped from combat.")
        if "WarningTile" in tile_type and (not hasattr(current_tile, "_warning_shown")):
            self.add_message(
                "*** WARNING: Enemies beyond this point increase in difficulty. Plan accordingly. ***"
            )
            current_tile._warning_shown = True

    def _handle_exploration_defeat(self):
        """Resolve lethal combat or environmental damage before exploration continues."""
        # Player died - return to town or exit funhouse
        if self.player_char.location_z == 7:
            # In funhouse - exit instead of going to town
            self.add_message("You were defeated... The funhouse spits you back out.")
            self.player_char.exit_funhouse()
            self._sync_dungeon_music()
        elif self.player_char.in_realm_of_cambion():
            self.add_message(
                "You were defeated... The Realm of Cambion hurls you back to the spring."
            )
            self.player_char.exit_realm_of_cambion()
            self._sync_dungeon_music()
            self._mark_view_dirty()
        else:
            self.add_message("You were defeated...")
            self._detach_dungeon_background_provider()
            self._cached_view = None
            self._cached_frame = None
            self._mark_view_dirty()
            death_message = self.player_char.death()
            for line in str(death_message or "").splitlines():
                if line.strip():
                    self.add_message(line.strip())
        self.player_char.state = "normal"
        # End dungeon exploration loop (return control to town menu)
        self.running = False

    def configure(self):
        """Build dedicated exploration with separate loading/map/encounter children."""
        return DungeonExplorationState(self)

    def explore_dungeon(self):
        return run_state(self.configure())

    def _touch_event_y(self, event) -> int | None:
        """Convert SDL's normalized finger y-coordinate to native pixels."""
        try:
            return round(float(event.y) * self.presenter.screen.get_height())
        except (AttributeError, TypeError, ValueError):
            return None

    def _scroll_navigation_log_from_touch(self, event) -> None:
        """Scroll the navigation log after a deliberate vertical finger drag."""
        current_y = self._touch_event_y(event)
        if current_y is None or self._touch_log_last_y is None:
            return
        metrics = getattr(self.presenter, "layout_metrics", None)
        threshold = metrics.unit(32) if metrics is not None else 32
        delta_y = current_y - self._touch_log_last_y
        if abs(delta_y) < threshold:
            return
        # Pull content down to reveal older entries; push it up for newer ones.
        self.scroll_message_log(-1 if delta_y > 0 else 1)
        self._touch_log_last_y = current_y

    def _handle_keypress(self, key: int):
        return run_flow(self, self._handle_keypress_flow(key))

    def _handle_keypress_flow(self, key: int):
        """Translate a Pygame key then dispatch its dungeon command."""
        if self._navigation_input_suppressed(key):
            return
        command = dungeon_command_for_key(key, debug_mode=getattr(self.game, "debug_mode", False))
        if command is not None:
            yield from action_result(self.handle_command_flow(command))

    def handle_command(self, command: UiCommand):
        return run_flow(self, self.handle_command_flow(command))

    def handle_command_flow(self, command: UiCommand):
        """Execute one platform-neutral dungeon presentation command.

        Returns:
            True when the command belongs to dungeon navigation; otherwise False.
        """
        if command is UiCommand.DUNGEON_MOVE_FORWARD:
            yield from action_result(self.move_forward_flow())
        elif command is UiCommand.DUNGEON_TURN_LEFT:
            self.turn_left()
        elif command is UiCommand.DUNGEON_TURN_RIGHT:
            self.turn_right()
        elif command is UiCommand.DUNGEON_TURN_AROUND:
            self.turn_around()
        elif command is UiCommand.DUNGEON_USE_STAIRS_UP:
            yield from action_result(self.use_stairs_up_flow())
        elif command is UiCommand.DUNGEON_USE_STAIRS_DOWN:
            yield from action_result(self.use_stairs_down_flow())
        elif command is UiCommand.DUNGEON_INTERACT:
            yield from action_result(self.interact_flow())
        elif command is UiCommand.PAGE_PREVIOUS:
            self.scroll_message_log(-1)
        elif command is UiCommand.PAGE_NEXT:
            self.scroll_message_log(1)
        elif command is UiCommand.OPEN_MAP:
            yield from action_result(self._show_enlarged_minimap_flow())
        elif command is UiCommand.OPEN_CHARACTER:
            while True:
                choice = yield self._get_character_screen().configure(self.player_char)
                if choice == "Exit Menu" or choice is None:
                    break
                else:
                    (
                        yield from action_result(
                            self._show_dungeon_dialogue_flow(
                                "This menu is not yet implemented in the dungeon."
                            )
                        )
                    )
            self._cached_frame = None
            self._mark_view_dirty()
        elif command is UiCommand.DEBUG_LEVEL_UP and getattr(self.game, "debug_mode", False):
            native = getattr(self.game, "_debug_level_up_flow", None)
            if callable(native):
                yield from native()
            else:
                self.game.debug_level_up()
        elif command is UiCommand.OPEN_MENU:
            yield from action_result(self._show_menu_flow())
        else:
            return False
        return True

    def _show_enlarged_minimap(self):
        return run_state(DungeonMapState(self))

    def _show_enlarged_minimap_flow(self):
        yield DungeonMapState(self)

    def _show_menu(self):
        return run_flow(self, self._show_menu_flow())

    def _show_menu_flow(self):
        """Use the same contextual in-game Menu as town."""
        menu = GameMenuState(
            self,
            self.game,
            self.player_char,
            in_town=False,
            choose=self._popup_menu_flow,
            background_draw=self._dungeon_dialog_background,
        )
        result = yield menu
        self._cached_frame = None
        self._mark_view_dirty()
        if menu.display_changed:
            renderer_kwargs = {}
            if getattr(self.game, "remote_playtest_performance_diagnostics", False):
                renderer_kwargs["performance_diagnostics"] = True
            self.renderer = DungeonRenderer(self.presenter, **renderer_kwargs)
            self.hud = DungeonHUD(self.presenter)
            self.combat_manager.dungeon_renderer = self.renderer
            self.combat_manager.hud = self.hud
            self._cached_view = None
        if result == "quit":
            self.add_message("Exiting game...")
            self.running = False
            self.player_char.quit = True
        elif result == "resume":
            self.add_message("Resuming exploration...")
        elif result == "saved":
            self.add_message("Game saved!")
        elif result == "save_failed":
            self.add_message("Could not save the game.")

    def _popup_menu(self, title, options, flush_events=False, require_key_release=False):
        return run_flow(
            self, self._popup_menu_flow(title, options, flush_events, require_key_release)
        )

    def _popup_menu_flow(self, title, options, flush_events=False, require_key_release=False):
        return (
            yield ChoicePopup(self.presenter, title, options).configure(
                flush_events, require_key_release
            )
        )

    def _render(self):
        """Render the complete dungeon view."""
        self._sync_health_render_state()
        # Ensure we have a cached view surface for the current resolution.
        screen = self.presenter.screen
        if self._cached_view is None or self._cached_view.get_size() != screen.get_size():
            self._cached_view = pygame.Surface(screen.get_size()).convert()
            self._mark_view_dirty()

        # --- 3D view (expensive) ---
        if self.view_dirty:
            screen.fill((0, 0, 0))
            try:
                self.renderer.render_dungeon_view(
                    self.player_char, self.player_char.world_dict, clip_to_viewport=True
                )

                # Cache the freshly-rendered 3D view *before* overlay UI is drawn.
                self._cached_view.blit(screen, (0, 0))
                self._render_error_logged = False
            except Exception as e:
                # Do not spam tracebacks every frame.
                if not self._render_error_logged:
                    print(f"Render error: {e}")
                    traceback.print_exc()
                    self._render_error_logged = True

                # Fall back to the last known-good view if available.
                screen.blit(self._cached_view, (0, 0))
        else:
            # Re-use the cached 3D view.
            screen.blit(self._cached_view, (0, 0))

        # --- UI overlays (cheap) ---
        try:
            self.renderer.render_message_area(
                self.messages,
                scroll_offset=self.message_scroll_offset,
                lines_per_page=self.message_lines_per_page,
            )
        except Exception as e:
            print(f"Message render error: {e}")

        try:
            self.hud.render_hud(self.player_char)
        except Exception as e:
            if not self._render_error_logged:
                print(f"HUD render error: {e}")
                traceback.print_exc()
                self._render_error_logged = True

        try:
            self.renderer.render_damage_flash()
        except Exception as e:
            if not self._render_error_logged:
                print(f"Damage flash render error: {e}")
                traceback.print_exc()
                self._render_error_logged = True

        try:
            self.renderer.render_trap_feedback()
        except Exception as e:
            if not self._render_error_logged:
                print(f"Trap feedback render error: {e}")
                self._render_error_logged = True

        if self.playtest_controls is not None:
            self.playtest_controls.render()

        self._cached_frame = screen.copy()

        # Clear dirty flags after a frame attempt.
        self.view_dirty = False
        self.ui_dirty = False

    def _prepare_exploration(self):
        return run_flow(self, self._prepare_exploration_flow())

    def _prepare_exploration_flow(self):
        """Prepare one dungeon entry before accepting exploration commands."""
        self._cached_view = None
        self._cached_frame = None
        self._mark_view_dirty()
        self._sync_dungeon_music()
        in_basement = self.player_char.location_z == BASEMENT_LEVEL
        if in_basement:
            msg = "Entering the Thirsty Dog basement..."
        elif hasattr(self.player_char, "in_town") and callable(self.player_char.in_town):
            msg = (
                "Descending further into the dungeon..."
                if self.player_char.in_town()
                else "Entering the dungeon..."
            )
        else:
            msg = "Entering the dungeon..."
        current_tile = self.get_current_tile()
        if current_tile:
            current_tile.visited = True
            current_tile.adjacent_visited(self.player_char)
        prepare = getattr(self.renderer, "prepare_projection_cache", None)
        preparation = (
            prepare(self.player_char, self.player_char.world_dict)
            if callable(prepare) and current_tile and (not self.player_char.in_town())
            else None
        )
        yield from action_result(
            self._show_dungeon_loading_screen_flow(msg, duration=1.25, preparation=preparation)
        )
        self._suppress_navigation_input(ms=350)
        self.add_message(
            "You enter the Thirsty Dog basement." if in_basement else "You enter the dungeon..."
        )
        self.add_message(f"Facing: {self.player_char.facing}")
        if getattr(self.game, "debug_mode", False):
            self.add_message(
                "Controls: Arrows/WASD=Move/Turn, O=Interact, U=Stairs Up, J=Stairs Down, M=Map, ESC=Menu, L=Debug Level Up"
            )
        else:
            self.add_message(
                "Controls: Arrows/WASD=Move/Turn, O=Interact, U=Stairs Up, J=Stairs Down, M=Map, ESC=Menu"
            )
        self._announced_red_alert_positions.clear()
        if alert_message := self._red_alert_intro():
            self.add_message(alert_message)
        self.running = True
        self._last_cry_time = 0
        self._cry_interval = 8000
