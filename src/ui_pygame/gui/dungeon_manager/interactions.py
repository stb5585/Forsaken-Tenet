"""Interactions behavior for the dungeon manager package."""

import random

import pygame

from src.core import (
    enemies,
    items,
    map_tiles,
    opening_story,
    quest_progress,
)
from src.core.constants import BASEMENT_BREACH
from src.core.player import DIRECTIONS
from src.paths import PYGAME_ASSETS_DIR

from ..runtime_state import LegacyCallState, action_result, run_flow
from ..story_scene import StoryBeat, StorySceneScreen
from .core import get_npc_art_manager, get_special_events
from .helpers import relic_discovery_text


class DungeonInteractionMixin:
    def interact(self):
        return run_flow(self, self.interact_flow())

    def interact_flow(self):
        """Interact with the tile ahead (or current tile for some types)."""
        self._mark_view_dirty()
        direction = self.player_char.facing
        dx, dy = DIRECTIONS[direction]["move"]
        ahead_x = self.player_char.location_x + dx
        ahead_y = self.player_char.location_y + dy
        ahead_z = self.player_char.location_z
        ahead_tile = self.player_char.world_dict.get((ahead_x, ahead_y, ahead_z))
        for tile in (self.get_current_tile(), ahead_tile):
            site = quest_progress.joffrey_site(self.player_char, tile)
            if site == "dead_body":
                yield from action_result(
                    self._show_special_event_dialogue_flow(
                        "Joffrey at the Pens", title="The Lower Pens"
                    )
                )
                if quest_progress.recover_joffrey(self.player_char, tile):
                    self.add_message("You take Joffrey's locket back for Liora.")
                return
            if site == "burial_site" and quest_progress.liora_encounter_pending(self.player_char):
                yield from action_result(self._interact_liora_flow(tile))
                return
            if site == "burial_site" and tile is ahead_tile:
                self.add_message("The cairn stands beside Joffrey's last chalk mark.")
                return
        current_tile = self.get_current_tile()
        if isinstance(current_tile, map_tiles.BasementStairs):
            yield from self._show_town_entry_loading_screen_flow("Returning to the Thirsty Dog...")
            self.player_char.to_town()
            self.running = False
            return
        if (
            isinstance(current_tile, map_tiles.BasementPassage)
            and (current_tile.x, current_tile.y, current_tile.z) == BASEMENT_BREACH
        ):
            decision = yield from self._show_dungeon_choice_flow(
                "Behind the shelves, the wall crumbles into a low dirt burrow. Climb through?",
                ["Climb through", "Stay here"],
            )
            if decision != 0:
                return
        # The explicit passage interaction takes priority over adjacent objects.
        if isinstance(current_tile, map_tiles.InstancePassage):
            if current_tile.traverse(self.player_char):
                self._sync_realm_scoped_effects()
                self._sync_dungeon_music()
                self._mark_view_dirty()
                self._suppress_navigation_input()
                for message in self._get_tile_intro() or ():
                    self.add_message(message)
                yield from action_result(self._check_tile_effects_flow())
            else:
                self.add_message("The passage is blocked.")
            return
        if ahead_tile:
            tile_type = type(ahead_tile).__name__
            if "Chest" in tile_type:
                yield from action_result(self._interact_chest_flow(ahead_tile, tile_type))
                return
            elif "Door" in tile_type:
                if tile_type == "OreVaultDoor":
                    has_cryptic_key = "Cryptic Key" in self.player_char.inventory
                    has_keen_eye = "Keen Eye" in self.player_char.spellbook.get("Skills", [])
                    is_open = getattr(ahead_tile, "open", False)
                    if not (has_cryptic_key or has_keen_eye or is_open):
                        self.add_message("There's nothing to interact with here.")
                        return
                yield from action_result(self._interact_door_flow(ahead_tile))
                return
            elif "Relic" in tile_type:
                yield from action_result(self._interact_relic_flow(ahead_tile))
                return
            elif "Boulder" in tile_type:
                yield from self._interact_boulder_flow(ahead_tile)
                return
            elif "UnobtainiumRoom" in tile_type:
                yield from self._interact_unobtainium_room_flow(ahead_tile)
                return
            elif "GoldenChaliceRoom" in tile_type:
                yield from action_result(self._interact_golden_chalice_room_flow(ahead_tile))
                return
        if not current_tile:
            self.add_message("There's nothing to interact with here.")
            return
        tile_type = type(current_tile).__name__
        adjacent_secret_shop = None
        if "SecretShop" not in tile_type:
            dx, dy = DIRECTIONS[self.player_char.facing]["move"]
            adjacent_pos = (
                self.player_char.location_x + dx,
                self.player_char.location_y + dy,
                self.player_char.location_z,
            )
            adjacent_tile = self.player_char.world_dict.get(adjacent_pos)
            if adjacent_tile and "SecretShop" in type(adjacent_tile).__name__:
                adjacent_secret_shop = adjacent_tile
        if isinstance(current_tile, (map_tiles.InstanceRecordTile, map_tiles.FoundryReleaseTile)):
            if isinstance(current_tile, map_tiles.InstanceRecordTile):
                message = current_tile.inspect_record(self.player_char)
                title = current_tile.dialogue_title
            else:
                message = current_tile.release(self.player_char)
                title = "Silent Foundry"
            if message:
                progress = quest_progress.record_location(
                    self.player_char, (current_tile.x, current_tile.y, current_tile.z)
                )
                if progress:
                    self.add_message(progress.rstrip())
                self._mark_view_dirty()
                yield from action_result(self._show_dungeon_dialogue_flow(message, title=title))
        elif isinstance(current_tile, map_tiles.PatrolRecordTile):
            yield from action_result(
                self._show_dungeon_dialogue_flow(current_tile.record_text(), title="Patrol Record")
            )
        elif isinstance(current_tile, map_tiles.GrottoChannelTile):
            message = current_tile.restore(self.player_char)
            if message:
                progress = quest_progress.record_location(
                    self.player_char, (current_tile.x, current_tile.y, current_tile.z)
                )
                if progress:
                    self.add_message(progress.rstrip())
                self._mark_view_dirty()
                yield from action_result(
                    self._show_dungeon_dialogue_flow(message, title="Rootbound Grotto")
                )
        elif "SecretShop" in tile_type or adjacent_secret_shop:
            shop_tile = current_tile if "SecretShop" in tile_type else adjacent_secret_shop
            if not hasattr(shop_tile, "read") or not shop_tile.read:
                (
                    yield from action_result(
                        self._show_dungeon_dialogue_flow(
                            'You\'ve discovered a secret shop!\n\nA mysterious merchant appears from the shadows...\n\n"Welcome, traveler. I have rare goods for sale."',
                            image_path=str(
                                PYGAME_ASSETS_DIR
                                / "dungeon_tiles"
                                / "special_tiles"
                                / "secret_shop.png"
                            ),
                        )
                    )
                )
                shop_tile.read = True
            self.add_message("Entering secret shop...")
            native_shop = getattr(self.shop_manager, "visit_secret_shop_flow", None)
            if callable(native_shop):
                yield from native_shop()
            else:
                yield LegacyCallState(self, self.shop_manager.visit_secret_shop)
        elif "UltimateArmorShop" in tile_type:
            self.add_message("Approaching the forge...")
            yield LegacyCallState(
                self, lambda: self.ultimate_armor_shop.visit_shop(self.player_char, current_tile)
            )
        elif "WarpPoint" in tile_type:
            yield from action_result(self._handle_warp_point_flow(current_tile))
        elif "UndergroundSpring" in tile_type:
            yield from action_result(self._interact_underground_spring_flow(current_tile))
        elif "AntiMagicSwitch" in tile_type:
            yield from action_result(self._interact_anti_magic_switch_flow(current_tile))
        elif "UnobtainiumRoom" in tile_type:
            yield from self._interact_unobtainium_room_flow(current_tile)
        elif "DeadBody" in tile_type:
            yield from action_result(self._interact_dead_body_flow(current_tile))
        elif "FinalRoom" in tile_type:
            yield from action_result(self._interact_final_room_flow(current_tile))
        elif "LiminalGuide" in tile_type:
            yield from action_result(self._interact_liminal_guide_flow(current_tile))
        elif "LiminalSeventhSeat" in tile_type:
            self._interact_liminal_seventh_seat(current_tile)
        elif "LiminalAcolyte" in tile_type:
            self._interact_liminal_acolyte(current_tile)
        elif "LiminalReflection" in tile_type:
            yield from action_result(self._interact_liminal_reflection_flow(current_tile))
        elif getattr(current_tile, "liminal_gate_event", None):
            yield from action_result(self._interact_liminal_guardian_gate_flow(current_tile))
        elif "LiminalExitBlocker" in tile_type:
            self._interact_liminal_exit_blocker(current_tile)
        elif "IncubusLair" in tile_type:
            yield from action_result(self._interact_incubus_lair_flow(current_tile))
        elif "GoldenChaliceRoom" in tile_type:
            yield from action_result(self._interact_golden_chalice_room_flow(current_tile))
        elif map_tiles.definition_for_tile(current_tile) is not None:
            yield from action_result(self._interact_gathering_node_flow(current_tile))
        else:
            self.add_message("There's nothing to interact with here.")

    def _interact_gathering_node(self, tile):
        return run_flow(self, self._interact_gathering_node_flow(tile))

    def _interact_gathering_node_flow(self, tile):
        """Harvest a recognized resource node through the standard loot presentation."""
        if not map_tiles.can_identify_gathering_node(self.player_char, tile):
            self.add_message(
                "You lack the knowledge to identify or harvest this unfamiliar growth."
            )
            return
        item = map_tiles.harvest_gathering_node(self.player_char, tile)
        if item is None:
            self.add_message("This resource has already been harvested.")
            return
        self._mark_view_dirty()
        self._refresh_cached_frame()
        yield self.loot_popup.configure_loot(
            item,
            "Foraged Resource",
            background_draw_func=self._draw_cached_popup_background,
            flush_events=True,
            require_key_release=True,
        )
        self.add_message(f"Gathered {item.name}.")

    def _interact_chest(self, chest_tile, tile_type):
        return run_flow(self, self._interact_chest_flow(chest_tile, tile_type))

    def _interact_chest_flow(self, chest_tile, tile_type):
        """Handle chest interaction."""
        if hasattr(chest_tile, "open") and chest_tile.open:
            if isinstance(chest_tile, map_tiles.LockedChestRoom):
                lock = chest_tile.recover_lock(self.player_char)
                if lock is not None:
                    self.add_message(f"Recovered {lock.name} from the opened chest.")
                    self._mark_view_dirty()
                    return
            self.add_message("This chest has already been opened.")
            return
        if hasattr(chest_tile, "locked") and chest_tile.locked:
            if "Master Key" in self.player_char.special_inventory:
                chest_tile.locked = False
                self.add_message("You unlock the chest with the Master Key!")
            elif "Lockpick" in self.player_char.spellbook.get(
                "Skills", []
            ) and items.has_lockpick_kit(self.player_char):
                chest_tile.locked = False
                self.add_message("You skillfully pick the lock!")
                _used, kit_message = items.use_lockpick_kit(self.player_char)
                self.add_message(kit_message)
            elif "Key" in self.player_char.inventory:
                self._refresh_cached_frame()
                use_key = yield self.loot_popup.configure_unlock(
                    "chest",
                    background_draw_func=self._draw_cached_popup_background,
                    flush_events=True,
                    require_key_release=True,
                )
                if use_key:
                    chest_tile.locked = False
                    self.player_char.modify_inventory(
                        self.player_char.inventory["Key"][0], subtract=True
                    )
                    self.add_message("You unlock the chest with a Key!")
                else:
                    self.add_message("The chest remains locked.")
                    return
            else:
                self.add_message(
                    "The chest is locked! You need a Key or Lockpick Kit with the Lockpick skill."
                )
                return
            self._cached_frame = None
            self._mark_view_dirty()
            self._refresh_cached_frame()
        locked = int("Locked" in tile_type)
        plus = int("ChestRoom2" in tile_type)
        is_funhouse_mimic = "FunhouseMimicChest" in tile_type
        mimic_outcome = getattr(chest_tile, "mimic_outcome", None)
        if not is_funhouse_mimic and mimic_outcome is None:
            mimic_outcome = map_tiles.ordinary_chest_spawns_mimic(
                self.player_char, locked=locked, plus=plus
            )
            chest_tile.mimic_outcome = mimic_outcome
        if is_funhouse_mimic or mimic_outcome:
            from src.core import enemies

            mimic_level = 4 if is_funhouse_mimic else self.player_char.location_z + locked + plus
            enemy = enemies.Mimic(
                mimic_level,
                player_level=self.player_char.player_level(),
                funhouse=is_funhouse_mimic,
            )
            enemy.anti_magic_active = self.player_char.anti_magic_active
            chest_tile.enemy = enemy
            self.add_message("There is a Mimic in the chest!")
            if is_funhouse_mimic:
                self.add_message(
                    "Its tricks are finite; watch for Doom and use cures before the countdown ends."
                )
            self.player_char.state = "fight"
            self._refresh_cached_frame()
            victory = yield self.combat_manager.configure(self.player_char, enemy, chest_tile)
            if not getattr(enemy, "is_alive", lambda: True)():
                chest_tile.enemy = None
            if not victory or not self.player_char.is_alive():
                return
        chest_tile.open = True
        if isinstance(chest_tile, map_tiles.LockedChestRoom):
            lock = chest_tile.recover_lock(self.player_char)
            if lock is not None:
                self.add_message(f"Recovered {lock.name} from the opened chest.")
        self._cached_frame = None
        self._mark_view_dirty()
        self._refresh_cached_frame()
        if not hasattr(chest_tile, "loot") or chest_tile.loot is None:
            chest_tile.generate_loot()
        if chest_tile.loot:
            loot_item = chest_tile.loot()
            chest_name = "Locked Chest" if "Locked" in tile_type else "Chest"
            self._refresh_cached_frame()
            yield self.loot_popup.configure_loot(
                loot_item,
                chest_name,
                background_draw_func=self._draw_cached_popup_background,
                flush_events=True,
                require_key_release=True,
            )
            self.player_char.modify_inventory(loot_item)
            self.add_message(f"Obtained {loot_item.name}!")
        else:
            self._refresh_cached_frame()
            yield self.loot_popup.configure_loot(
                [],
                "Empty Chest",
                background_draw_func=self._draw_cached_popup_background,
                flush_events=True,
                require_key_release=True,
            )

        if is_funhouse_mimic:
            from src.core import items as items_module

            token = items_module.JesterToken()
            self._refresh_cached_frame()
            yield self.loot_popup.configure_loot(
                token,
                "Mimic Reward",
                background_draw_func=self._draw_cached_popup_background,
                flush_events=True,
                require_key_release=True,
            )
            self.player_char.modify_inventory(token, rare=True)
            self.add_message(f"A shimmering {token.name} manifests as the Mimic dissolves!")

    def _interact_door(self, door_tile):
        return run_flow(self, self._interact_door_flow(door_tile))

    def _interact_door_flow(self, door_tile):
        """Handle door interaction."""
        if not hasattr(door_tile, "locked"):
            self.add_message("This door cannot be interacted with.")
            return
        if not door_tile.locked:
            self.add_message("The door is already unlocked.")
            return
        door_type = type(door_tile).__name__
        if door_type == "OreVaultDoor":
            if "Cryptic Key" in self.player_char.inventory:
                door_tile.locked = False
                door_tile.open = True
                door_tile.enter = True
                door_tile.detected = True
                self.player_char.modify_inventory(
                    self.player_char.inventory["Cryptic Key"][0], subtract=True
                )
                self.add_message("The Cryptic Key turns smoothly in the hidden lock.")
                self.add_message("The door swings open, revealing the vault beyond!")
                self._play_sfx("open_door")
                self._mark_view_dirty()
                return
            elif "Master Key" in self.player_char.special_inventory:
                if "Keen Eye" in self.player_char.spellbook.get("Skills", []):
                    door_tile.locked = False
                    door_tile.open = True
                    door_tile.enter = True
                    door_tile.detected = True
                    self.add_message("You unlock and open the hidden door with the Master Key!")
                    self._play_sfx("open_door")
                    self._mark_view_dirty()
                    return
            elif "Master Lockpick" in self.player_char.spellbook.get(
                "Skills", []
            ) and items.has_lockpick_kit(self.player_char):
                if "Keen Eye" in self.player_char.spellbook.get("Skills", []):
                    door_tile.locked = False
                    door_tile.open = True
                    door_tile.enter = True
                    door_tile.detected = True
                    _used, kit_message = items.use_lockpick_kit(self.player_char, master=True)
                    self.add_message("You skillfully pick the hidden door's lock!")
                    self.add_message(kit_message)
                    self._play_sfx("open_door")
                    self._mark_view_dirty()
                    return
            self.add_message(
                "You sense something is hidden here, but you lack the means to open it."
            )
            return
        if "Master Key" in self.player_char.special_inventory:
            door_tile.locked = False
            door_tile.open = True
            door_tile.blocked = None
            self.add_message("You unlock and open the door with the Master Key!")
            self._play_sfx("open_door")
        elif "Master Lockpick" in self.player_char.spellbook.get(
            "Skills", []
        ) and items.has_lockpick_kit(self.player_char):
            door_tile.locked = False
            door_tile.open = True
            door_tile.blocked = None
            _used, kit_message = items.use_lockpick_kit(self.player_char, master=True)
            self.add_message("You skillfully pick the lock and open the door!")
            self.add_message(kit_message)
            self._play_sfx("open_door")
        elif "Old Key" in self.player_char.inventory:
            self._refresh_cached_frame()
            use_key = yield self.loot_popup.configure_unlock(
                "door",
                background_draw_func=self._draw_cached_popup_background,
                flush_events=True,
                require_key_release=True,
            )
            if use_key:
                door_tile.locked = False
                door_tile.open = True
                door_tile.blocked = None
                self.player_char.modify_inventory(
                    self.player_char.inventory["Old Key"][0], subtract=True
                )
                self.add_message("You unlock and open the door with an Old Key!")
                self._play_sfx("open_door")
            else:
                self.add_message("The door remains locked.")
        else:
            self.add_message(
                "The door is locked! You need an Old Key or Lockpick Kit with the Master Lockpick skill."
            )
        if door_tile.open:
            door_tile.enter = True
            self._mark_view_dirty()

    def _interact_relic(self, relic_tile):
        return run_flow(self, self._interact_relic_flow(relic_tile))

    def _interact_relic_flow(self, relic_tile):
        """Handle relic room interaction."""
        if hasattr(relic_tile, "read") and relic_tile.read:
            self.add_message("You already collected the relic from this room.")
            return
        z = self.player_char.location_z
        relic = quest_progress.relic_for_floor(z)
        if relic is not None:
            answer = None
            if z == 1:
                choose_answer = getattr(self.game, "choose_triangulus_identity", None)
                native_choice = getattr(self.game, "_triangulus_identity_flow", None)
                if callable(native_choice):
                    answer = yield from native_choice()
                elif callable(choose_answer):
                    answer = choose_answer()
                    choice = None
                else:
                    choice = yield from action_result(
                        self._show_dungeon_choice_flow(
                            "When title, blood, and expectation fall silent, what remains yours?",
                            list(opening_story.TRIANGULUS_ANSWER_TEXT.values()),
                        )
                    )
                    answer = (
                        None
                        if choice is None
                        else opening_story.TRIANGULUS_IDENTITY_ANSWERS[choice]
                    )
                if answer is None:
                    self.add_message("You leave Triangulus undisturbed.")
                    return
            discovery_message = relic_discovery_text(relic)
            show_discovery = getattr(self.game, "show_relic_discovery", None)
            native_discovery = getattr(self.game, "_relic_discovery_flow", None)
            if callable(native_discovery):
                yield from native_discovery(discovery_message)
            elif callable(show_discovery):
                show_discovery(discovery_message)
            elif self.game is not None:
                yield from self._game_special_event_flow("Relic Room", message=discovery_message)
            else:
                self.add_message(discovery_message)
            result = quest_progress.collect_relic(self.player_char, z, triangulus_answer=answer)
            if not result.collected:
                self.add_message("The relic remains on its pedestal.")
                return
            relic_tile.read = True
            self._cached_frame = None
            self._mark_view_dirty()
            if result.quest_message:
                for line in result.quest_message.strip().splitlines():
                    self.add_message(line)
            self.add_message("Your health and mana have been fully restored!")
        else:
            self.add_message("The pedestal is empty.")

    def _handle_warp_point(self, warp_tile):
        return run_flow(self, self._handle_warp_point_flow(warp_tile))

    def _handle_warp_point_flow(self, warp_tile):
        """Handle warp point interaction - return to town."""
        if not getattr(self.player_char, "warp_point", False):
            self.add_message("The warp point is inactive. It looks like it requires authorization.")
            return
        choice = yield from action_result(
            self._show_dungeon_choice_flow(
                "You've found a warp point!\n\nDo you want to return to town?", ["Yes", "No"]
            )
        )
        if choice == 0:
            self.add_message("Warping to town...")
            yield from action_result(self._show_town_entry_loading_screen_flow())
            self.player_char.to_town()
            self.running = False
        else:
            self.add_message("You remain in the dungeon.")
            warp_tile.warped = False

    def _game_special_event_flow(self, name, **kwargs):
        native = getattr(self.game, "_special_event_flow", None)
        if callable(native):
            yield from native(name, **kwargs)
        else:
            self.game.special_event(name, **kwargs)

    def _interact_boulder(self, boulder_tile):
        return run_flow(self, self._interact_boulder_flow(boulder_tile))

    def _interact_boulder_flow(self, boulder_tile):
        """Handle boulder interaction - can find Excaliper sword."""
        communion = map_tiles.nature_communion_text(self.player_char, "Earth")
        if communion:
            self.add_message(communion.strip())

        progress = map_tiles.get_chalice_progress(self.player_char)
        map_ready = bool(progress and progress.get("Hooded") and not progress.get("Map"))
        has_excaliper = "Excaliper" in self.player_char.special_inventory

        # Backfill old saves/states where Excaliper was already obtained but tile wasn't marked read.
        if has_excaliper and hasattr(boulder_tile, "read") and not boulder_tile.read:
            boulder_tile.read = True

        if hasattr(boulder_tile, "read") and boulder_tile.read and not map_ready:
            self.add_message("Just a broken boulder where you found that sword.")
            return

        # Check if player has drunk from the spring
        spring_tile = self.player_char.world_dict.get((4, 9, 3))
        if spring_tile and hasattr(spring_tile, "drink") and spring_tile.drink:
            if not getattr(boulder_tile, "read", False):
                yield from self._game_special_event_flow("Boulder")
                self.add_message("You find a magnificent sword embedded in the boulder!")
                self.add_message("You obtained: Excaliper!")
                self.player_char.modify_inventory(items.Excaliper(), rare=True)
                boulder_tile.read = True
        else:
            self.add_message("An oddly placed boulder. Nothing seems special about it.")

        if map_ready and getattr(boulder_tile, "read", False):
            yield from self._game_special_event_flow("Chalice Map")
            self.add_message("You find a weathered map tucked inside a crevice.")
            self.player_char.modify_inventory(items.ChaliceMap(), rare=True, quest=True)
            progress["Map"] = True
            map_tiles.sync_chalice_map_description(self.player_char)
            chalice_quest = self.player_char.quest_dict["Side"]["The Holy Grail of Quests"]
            chalice_quest["Help Text"] = (
                "Bring the map to the Sergeant at the barracks for help deciphering it."
            )

    def _interact_underground_spring(self, spring_tile):
        return run_flow(self, self._interact_underground_spring_flow(spring_tile))

    def _interact_underground_spring_flow(self, spring_tile):
        """Handle underground spring interaction."""
        from ..confirmation_popup import ConfirmationPopup

        nimue_image_path = get_npc_art_manager().get_image_path("Nimue")
        popup = ConfirmationPopup(
            self.presenter,
            "You see a refreshing underground spring.\n\nDo you want to drink from it?",
            show_buttons=True,
        )
        if not (
            yield popup.configure(
                background_draw_func=self._dungeon_dialog_background,
                flush_events=True,
                require_key_release=True,
                min_display_ms=300,
            )
        ):
            return
        self._play_sfx("underground_spring")
        communion = map_tiles.nature_communion_text(self.player_char, "Water")
        if communion:
            self.add_message(communion.strip())
        if "Naivete" in self.player_char.quest_dict.get("Side", {}):
            if not self.player_char.quest_dict["Side"]["Naivete"]["Completed"]:
                self.add_message("You fill the vial with spring water.")
                self.player_char.modify_inventory(items.EmptyVial(), subtract=True, rare=True)
                self.player_char.modify_inventory(items.SpringWater(), rare=True)
                self.player_char.quest_dict["Side"]["Naivete"]["Completed"] = True
                self.add_message("Quest completed: Naivete")
                popup = ConfirmationPopup(
                    self.presenter,
                    "You fill the empty vial with Spring Water.\n\nItem received: Spring Water",
                    show_buttons=False,
                )
                yield popup.configure(
                    background_draw_func=self._dungeon_dialog_background,
                    flush_events=True,
                    require_key_release=True,
                    min_display_ms=300,
                )
        if self.player_char.level.pro_level > 1 and (not random.randint(0, 1)):
            if not hasattr(spring_tile, "defeated") or not spring_tile.defeated:
                self.add_message("A Fuath emerges from the spring!")
                enemy = enemies.Fuath()
                self._refresh_cached_frame()
                yield self.combat_manager.configure(self.player_char, enemy, spring_tile)
                spring_tile.defeated = True
        if not hasattr(spring_tile, "drink"):
            spring_tile.drink = False
        if not spring_tile.drink:
            self.add_message("You drink from the spring... nothing seems to have changed.")
            spring_tile.drink = True
        if not hasattr(spring_tile, "nimue"):
            spring_tile.nimue = False
        if not spring_tile.nimue and "Excaliper" in self.player_char.special_inventory:
            yield from action_result(self._animate_nimue_materialization_flow())
            yield from action_result(
                self._show_special_event_dialogue_flow(
                    "Nimue", title="Nimue", image_path=nimue_image_path
                )
            )
            self.player_char.modify_inventory(items.Excaliper(), subtract=True, rare=True)
            spring_tile.nimue = True
            if not hasattr(spring_tile, "nimue_met_before"):
                spring_tile.nimue_met_before = False
        if spring_tile.nimue:
            if not hasattr(spring_tile, "nimue_met_before"):
                spring_tile.nimue_met_before = True
            if hasattr(spring_tile, "nimue_met_before") and spring_tile.nimue_met_before:
                from ..confirmation_popup import ConfirmationPopup
                from ..quest_manager import QuestManager

                qm = QuestManager(
                    self.presenter,
                    self.player_char,
                    quest_text_renderer=lambda text: self._show_dungeon_dialogue(
                        text, title="Nimue", image_path=nimue_image_path
                    ),
                    quest_choice_renderer=lambda prompt, options: self._show_dungeon_choice(
                        prompt, options, image_path=nimue_image_path
                    ),
                    renderer_preserve_formatting=True,
                )
                did_action, showed_message = yield LegacyCallState(
                    self,
                    lambda: qm.check_and_offer(
                        "Nimue", show_help=False, suppress_no_quests_message=True
                    ),
                )
                if not did_action and (not showed_message):
                    hint = qm.get_random_help_hint("Nimue")
                    if hint:
                        self.add_message(hint)
            spring_tile.nimue_met_before = True
        if spring_tile.nimue:
            if "Excalibur" in self.player_char.inventory:
                self.add_message("The Lady of the Lake appears and upgrades your Excalibur!")
                self.player_char.modify_inventory(items.Excalibur2())
                self.player_char.modify_inventory(items.Excalibur(), subtract=True)
            elif "Excalibur" == self.player_char.equipment.get("Weapon").name:
                self.add_message("The Lady of the Lake appears and upgrades your Excalibur!")
                self.player_char.equipment["Weapon"] = items.Excalibur2()
        wizard_folly = self.player_char.quest_dict.get("Side", {}).get("The Wizard's Folly")
        if (
            wizard_folly
            and (not wizard_folly.get("Completed"))
            and (not wizard_folly.get("Turned In"))
        ):
            realm_popup = ConfirmationPopup(
                self.presenter,
                "Nimue parts the spring and reveals a hidden way.\n\nEnter the Realm of Cambion?",
                show_buttons=True,
            )
            if (
                yield realm_popup.configure(
                    background_draw_func=self._dungeon_dialog_background,
                    flush_events=True,
                    require_key_release=True,
                    min_display_ms=300,
                )
            ):
                map_tiles.enter_realm_of_cambion(self.player_char)
                self._sync_dungeon_music()
                self._mark_view_dirty()
                self.add_message("The spring pulls you into the Realm of Cambion.")

    def _interact_anti_magic_switch(self, switch_tile):
        return run_flow(self, self._interact_anti_magic_switch_flow(switch_tile))

    def _interact_anti_magic_switch_flow(self, switch_tile):
        """Handle the Cambion anti-magic terminal."""
        from ..confirmation_popup import CodeEntryPopup

        if getattr(switch_tile, "has_kaelenon_branch", lambda _game: False)(self.game):
            switch_tile.resolve_kaelenon_branch(self.game)
            for message in map_tiles.pop_cambion_messages(self.player_char):
                self.add_message(message)
            return
        popup = CodeEntryPopup(
            self.presenter, "Anti-Magic Terminal", "Enter the 4-digit override code"
        )
        code = yield popup.configure(
            background_draw_func=self._dungeon_dialog_background,
            flush_events=True,
            require_key_release=True,
        )
        if code is None:
            self.add_message("You step away from the terminal.")
            return
        switch_tile.attempt_disable(self.game, code)
        for message in map_tiles.pop_cambion_messages(self.player_char):
            self.add_message(message)

    def _interact_unobtainium_room(self, unobtainium_tile):
        return run_flow(self, self._interact_unobtainium_room_flow(unobtainium_tile))

    def _interact_unobtainium_room_flow(self, unobtainium_tile):
        """Handle Unobtainium room interaction."""
        if hasattr(unobtainium_tile, "visited") and unobtainium_tile.visited:
            self.add_message("The ground here is already cleared.")
            return

        yield from self._game_special_event_flow("Unobtainium")
        self.add_message("You spot Unobtainium on the ground and pick it up!")
        self.player_char.modify_inventory(items.Unobtainium(), rare=True, quest=True)
        unobtainium_tile.visited = True

    def _interact_dead_body(self, body_tile):
        return run_flow(self, self._interact_dead_body_flow(body_tile))

    def _interact_dead_body_flow(self, body_tile):
        """The former second-floor encounter site is now an ambient expedition cairn."""
        self.add_message("The expedition cairn is quiet.")
        yield from ()

    def _interact_liora_flow(self, tile):
        """Face Liora at Joffrey's cairn; victory rescues her rather than killing her."""
        if not quest_progress.liora_encounter_pending(self.player_char):
            return
        yield from action_result(
            self._show_special_event_dialogue_flow(
                "Mad Waitress",
                title="Liora",
                image_path=self._enemy_combat_sprite_image_path("mad_waitress.png"),
            )
        )
        self._play_sfx("waitress_wail")
        self._refresh_cached_frame()
        # The cairn is an ordinary path tile; unlike a BossRoom it did not
        # enter combat on arrival. Expose the actual combat action menu.
        self.player_char.state = "fight"
        won = yield self.combat_manager.configure(self.player_char, enemies.MadWaitress(), tile)
        if won:
            quest_progress.rescue_liora(self.player_char)
            yield from action_result(
                self._show_special_event_dialogue_flow("Liora Rescued", title="Liora")
            )

    def _interact_final_room(self, final_room_tile):
        return run_flow(self, self._interact_final_room_flow(final_room_tile))

    def _interact_final_room_flow(self, final_room_tile):
        """Handle final room interaction - ask if player wants to fight final boss."""
        ensure_story = getattr(self.player_char, "ensure_main_story_state", None)
        story_state = (
            ensure_story()
            if callable(ensure_story)
            else getattr(self.player_char, "main_story", {})
        )
        if isinstance(story_state, dict) and story_state.get("main_story_complete"):
            if story_state.get("vesperion_true_final_defeated") and not story_state.get(
                "epilogue_choice"
            ):
                # A saved victory can outlive an interrupted ending scene. Resume
                # the presentation without another boss, reward, or story choice.
                yield from action_result(self._complete_true_final_sequence_flow())
                return
            yield from action_result(
                self._show_special_event_dialogue_flow(
                    "The Forsaken Tenet Ending", title="The Forsaken Tenet"
                )
            )
            self.add_message("The Forsaken Tenet is already remembered.")
            self._mark_view_dirty()
            return
        if (
            isinstance(story_state, dict)
            and story_state.get("vesperion_false_final_triggered")
            and (not story_state.get("true_final_unlocked"))
        ):
            yield from action_result(
                self._show_special_event_dialogue_flow("Liminal Gap Blocker", title="Voluntas")
            )
            self.add_message("Voluntas remains unresolved. The final chamber will not open yet.")
            self._mark_view_dirty()
            return
        blocker = quest_progress.final_approach_blocker(self.player_char)
        if blocker:
            self.add_message(blocker)
            return
        true_final = isinstance(story_state, dict) and story_state.get("true_final_unlocked")
        choice = yield from action_result(
            self._show_dungeon_choice_flow(
                "You stand before the final chamber.\n\nVesperion awaits within.\n\nDo you wish to enter and face your destiny?",
                ["Yes, I'm ready", "No, not yet"],
            )
        )
        if choice == 0:
            self.add_message("You step forward into the final chamber...")
            return_location = (
                self.player_char.location_x,
                self.player_char.location_y,
                self.player_char.location_z,
                self.player_char.facing,
            )
            self.player_char.location_y -= 2
            self._mark_view_dirty()
            final_room_tile.adjacent_visited(self.player_char)
            special_event_dict = get_special_events()
            event_name = (
                "True Final Prelude"
                if true_final and "True Final Prelude" in special_event_dict
                else "Final Boss"
            )
            if event_name in special_event_dict:
                yield from action_result(
                    self._show_special_event_dialogue_flow(event_name, title="Vesperion")
                )
            if true_final:
                yield from action_result(
                    self._show_vesperion_choice_argument_if_ready_flow(story_state)
                )
            pygame.event.clear()
            vesperion = enemies.Vesperion(true_final=bool(true_final))
            self.player_char.state = "fight"
            self.combat_manager.player_world_dict = self.player_char.world_dict
            self._refresh_cached_frame()
            combat_won = yield self.combat_manager.configure(
                self.player_char, vesperion, final_room_tile
            )
            story_state = (
                ensure_story()
                if callable(ensure_story)
                else getattr(self.player_char, "main_story", {})
            )
            if isinstance(story_state, dict) and story_state.get("pending_liminal_gap_entry"):
                self._enter_liminal_gap_stub(return_location, vesperion)
                return
            if combat_won:
                if true_final:
                    yield from action_result(self._complete_true_final_sequence_flow())
                else:
                    self._enter_liminal_gap_stub(return_location, vesperion)
            elif not self.player_char.is_alive():
                self.add_message("You were defeated... The world fades to black.")
                self._detach_dungeon_background_provider()
                try:
                    self.player_char.to_town()
                except Exception:
                    (
                        self.player_char.location_x,
                        self.player_char.location_y,
                        self.player_char.location_z,
                    ) = (5, 10, 0)
                self.player_char.state = "normal"
                self.running = False
            else:
                self.add_message("You escaped from combat.")
        else:
            self.add_message("You step back to prepare yourself...")
            self.player_char.location_y += 1
            self._mark_view_dirty()

    def _complete_true_final_sequence(self):
        return run_flow(self, self._complete_true_final_sequence_flow())

    def _complete_true_final_sequence_flow(self):
        """Play the completed main-story ending after true-final Vesperion victory."""
        story_state = self.player_char.ensure_main_story_state()
        story_state["vesperion_true_final_defeated"] = True
        story_state["main_story_complete"] = True
        yield from action_result(
            self._show_special_event_dialogue_flow(
                "Vesperion True Final Victory", title="Vesperion"
            )
        )
        yield from action_result(
            self._show_special_event_dialogue_flow(
                "The Forsaken Tenet Ending", title="The Forsaken Tenet"
            )
        )
        yield from action_result(self._show_tavern_epilogue_flow(story_state))
        self.add_message("Vesperion is defeated. Voluntas endures, and the main story is complete.")
        self.player_char.state = "normal"
        self.player_char.to_town()
        save_game = getattr(self.game, "save_game", None)
        self.player_char.quit = bool(save_game()) if callable(save_game) else True
        self.running = False
        self._mark_view_dirty()

    def _show_tavern_epilogue(self, story):
        return run_flow(self, self._show_tavern_epilogue_flow(story))

    def _show_tavern_epilogue_flow(self, story):
        """Return to the inn for the player's last ordinary choice."""
        events = get_special_events()
        scene = StorySceneScreen(
            self.presenter,
            "The Thirsty Dog — Closing Time",
            participants=(
                ("Oren", "Pell", "Liora") if story.get("liora_reply") else ("Oren", "Pell")
            ),
            background_image="tavern.jpg",
            player_char=self.player_char,
        )
        beats = []
        if story.get("liora_reply"):
            kitchen = events["Liora After the Evening Star"]["Text"]
            beats.extend((StoryBeat("Narrator", kitchen[0]), StoryBeat("Liora", kitchen[1])))
        beats.extend(
            (StoryBeat("Narrator", line) for line in events["The Thirsty Dog Epilogue"]["Text"])
        )
        yield scene.configure_dialogue(beats)
        choice = yield scene.configure_choice(
            "A traveler stands dripping on the step. What do you do?",
            ["Find her a dry chair.", "Cut the bread.", "Hang her coat by the fire."],
            allow_cancel=False,
        )
        yield scene.configure_dialogue(
            (
                StoryBeat(
                    "Narrator",
                    (
                        "Pell tests the mended rung with his heel. Between you, you carry the stool to the fire. She sits.",
                        "You cut the heel off the loaf. She takes it before you've found a plate. Oren cuts another slice.",
                        "There's a free peg behind the door. By the time you sit down, a little steam is rising from her coat.",
                    )[choice],
                ),
            )
        )
        story["epilogue_choice"] = ("chair", "bread", "coat")[choice]
