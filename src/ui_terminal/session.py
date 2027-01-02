"""Interactive terminal playtest session over ordinary authored dungeon paths."""

from src.core import dungeon_interactions, items, map_tiles, quest_progress
from src.core.abilities import detects_encounter
from src.core.constants import TOWN_LOCATION
from src.core.data.data_loader import get_special_events
from src.core.enemies import random_enemy_candidates
from src.core.player import DIRECTIONS
from src.core.player.creation import create_player_character
from src.core.progression import (
    PRIMARY_ATTRIBUTES,
    NodeKind,
    NodeState,
    available_nodes,
    ensure_progression,
    increase_attribute,
    purchase_node,
)
from src.core.races import races_dict
from src.core.save_system import SaveManager
from src.ui_common.input import UiCommand

from .combat import AbandonPlaytest, run_combat

# Exact classes intentionally exclude special/story/instance/boss subclasses.
# Unsupported tile entry is blocked before position, quest or inventory mutation.
ORDINARY_PATHS = (
    map_tiles.CavePath0,
    map_tiles.CavePath1,
    map_tiles.CavePath2,
    map_tiles.EmptyCavePath,
)
ORDINARY_CHESTS = (
    map_tiles.UnlockedChestRoom,
    map_tiles.UnlockedChestRoom2,
    map_tiles.LockedChestRoom,
    map_tiles.LockedChestRoom2,
)
DOORS = (map_tiles.LockedDoor, map_tiles.OreVaultDoor)
STAIRS = (map_tiles.StairsUp, map_tiles.StairsDown)
LADDERS = (map_tiles.LadderUp, map_tiles.LadderDown)
ENVIRONMENT = (
    map_tiles.WarningTile,
    map_tiles.FirePath,
    map_tiles.FakeWall,
    map_tiles.RubbleTile,
    map_tiles.RootGrowthTile,
    map_tiles.FungusPatchTile,
    map_tiles.CrystalClusterTile,
    map_tiles.BonePileTile,
    map_tiles.BrokenGearTile,
)
FACING_GLYPHS = {"north": "^", "east": ">", "south": "v", "west": "<"}


def position(player):
    """Return the core world coordinate."""
    return player.location_x, player.location_y, player.location_z


def supported_path(tile):
    """Only authored ordinary paths in the six campaign dungeon floors are ported."""
    return type(tile) in ORDINARY_PATHS and 1 <= tile.z <= 6 and tile.enter


def supported_tile(tile):
    """Allow only explicitly ported terrain, excluding story and instance subclasses."""
    return (
        type(tile) in ORDINARY_PATHS + DOORS + STAIRS + LADDERS + ENVIRONMENT and 1 <= tile.z <= 6
    )


def map_lines(player, radius=3):
    """Render the discovered local map (unknown cells are not revealed)."""
    x, y, z = position(player)
    lines = []
    for row_y in range(y - radius, y + radius + 1):
        line = []
        for col_x in range(x - radius, x + radius + 1):
            tile = player.world_dict.get((col_x, row_y, z))
            if (col_x, row_y) == (x, y):
                glyph = FACING_GLYPHS[player.facing]
            elif tile is None or not (tile.near or tile.visited):
                glyph = " "
            elif type(tile) in ORDINARY_CHESTS:
                glyph = "c" if tile.open else "C"
            elif type(tile) in DOORS:
                if type(
                    tile
                ) is map_tiles.OreVaultDoor and not dungeon_interactions.vault_door_visible(
                    player, tile
                ):
                    glyph = "#"
                else:
                    glyph = "/" if tile.open else "D"
            elif type(tile) in (map_tiles.StairsUp, map_tiles.LadderUp):
                glyph = "<"
            elif type(tile) in (map_tiles.StairsDown, map_tiles.LadderDown):
                glyph = ">"
            elif type(tile) is map_tiles.FirePath:
                glyph = "!"
            elif type(tile) is map_tiles.FakeWall and not tile.visited:
                glyph = "#"
            elif supported_tile(tile):
                glyph = "."
            elif not tile.enter:
                glyph = "#"
            else:
                glyph = "?"
            line.append(glyph)
        lines.append(" ".join(line))
    return lines


class TerminalApplication:
    """Development session, deliberately not a second supported campaign runtime."""

    _random_combat = True

    def __init__(self, menu):
        self.menu = menu
        self.player_char = None
        self.last_message = ""
        self.presenter = None  # Ordinary paths accept an optional presentation hook.

    def special_event(self, name, *, message=None):
        """Present the core's existing event text, never fabricate a story transition."""
        lines = get_special_events().get(name, {}).get("Text", [])
        self.menu.message(name, message or "\n".join(str(line) for line in lines if line) or name)

    def run(self):
        """Select a new character or load a copied current save."""
        while True:
            saves = SaveManager.list_saves()
            options = (
                ["New playtest character"] + [f"Load copy: {name}" for name in saves] + ["Exit"]
            )
            index = self.menu.choose(
                "The Forsaken Tenet - terminal playtest",
                options,
                body=("Development only; no campaign save writes.",),
            )
            if index is None or index == len(options) - 1:
                return
            if index == 0:
                player = self.new_character()
            else:
                player = SaveManager.load_player(saves[index - 1])
                if player is None:
                    self.menu.message(
                        "Load rejected", SaveManager.last_load_result.error or "Incompatible save."
                    )
            if player is None:
                continue
            player.state = "normal"
            self.player_char = player
            self.last_message = "Practice copy. Changes will be discarded."
            try:
                self.play()
            except AbandonPlaytest:
                pass  # No partially completed encounter can leave its in-memory sandbox.
            finally:
                self.player_char = None

    def new_character(self):
        """Use shared race/class initialization and withdraw the existing care package."""
        race_names = list(races_dict)
        index = self.menu.choose("Select race", race_names)
        if index is None:
            return None
        race = race_names[index]
        classes = races_dict[race]().cls_res["Base"]
        index = self.menu.choose("Select starting class", classes)
        if index is None:
            return None
        player = create_player_character(race, classes[index], name="Terminal Hero")
        # Use the existing storage inventory transfer, not new granted items.
        for stack in list(player.storage.values()):
            for item in tuple(stack):
                player.modify_inventory(item, storage=True)
        return player

    def choose_floor(self):
        """Explicit sandbox placement, not travel or campaign progression."""
        floor_index = self.menu.choose(
            "Practice placement (does not advance story)", [f"Floor {z}" for z in range(1, 7)]
        )
        if floor_index is None:
            return
        player = self.player_char
        floor = floor_index + 1
        candidates = [
            pos
            for pos, tile in player.world_dict.items()
            if pos[2] == floor
            and supported_path(tile)
            and tile.enemy is None
            and not getattr(tile, "trap_type", None)
        ]
        if not candidates:
            self.last_message = "No ordinary starting path on this floor."
            return
        # Prefer the authored opening difficulty band for a fresh level-one
        # character. This is only a debug placement, never a story unlock.
        origin_x, origin_y = TOWN_LOCATION[:2] if floor == 1 else (3, 0)
        target = min(
            candidates,
            key=lambda pos: (
                floor == 1 and type(player.world_dict[pos]) is not map_tiles.CavePath0,
                abs(pos[0] - origin_x) + abs(pos[1] - origin_y),
                pos,
            ),
        )
        player.change_location(*target)
        player.previous_location = target
        player.facing = next(
            (
                facing
                for facing, data in DIRECTIONS.items()
                if supported_path(
                    player.world_dict.get(
                        (target[0] + data["move"][0], target[1] + data["move"][1], floor)
                    )
                )
            ),
            "south",
        )
        player.world_dict[target].visited = True
        player.world_dict[target].adjacent_visited(player)
        self.last_message = "Placed for testing; story gates unchanged."

    def move(self, command):
        """Apply only supported movement through the existing Player and tile APIs."""
        player = self.player_char
        if command == UiCommand.DUNGEON_TURN_LEFT:
            player.turn_left()
        elif command == UiCommand.DUNGEON_TURN_RIGHT:
            player.turn_right()
        elif command == UiCommand.DUNGEON_TURN_AROUND:
            player.turn_around()
        elif command == UiCommand.DUNGEON_MOVE_FORWARD:
            x, y, z = position(player)
            dx, dy = DIRECTIONS[player.facing]["move"]
            tile = player.world_dict.get((x + dx, y + dy, z))
            if not supported_tile(tile):
                self.last_message = "Blocked wall or unported interaction. Choose another path."
                return
            blocker = dungeon_interactions.tile_entry_blocker(tile)
            if blocker:
                self.last_message = blocker.replace("Press O", "Interact")
                return
            if type(tile) in STAIRS:
                dz = -1 if type(tile) is map_tiles.StairsUp else 1
                destination = dungeon_interactions.stair_destination(
                    player, dz, origin=(tile.x, tile.y, tile.z)
                )
                if not self.stair_landing_supported(destination):
                    self.last_message = "Unported or invalid stair landing; movement stopped."
                    return
            warning = dungeon_interactions.trap_warning(tile, player)
            if warning:
                self.last_message = warning
                return
            dungeon_interactions.advance_position(player, dx, dy)
            messages = [dungeon_interactions.check_hidden_cache(player)]
            messages.append(quest_progress.record_location(player, position(player)))
            if type(tile) in STAIRS:
                self.use_stairs(dz)
                self.last_message = " | ".join(
                    message.strip() for message in (*messages, self.last_message) if message
                )
                return
            hp = player.health.current
            tile.modify_player(self)
            messages.extend(map_tiles.pop_cambion_messages(player))
            map_tiles.pop_trap_feedback(player)
            if type(tile) is map_tiles.FirePath and player.health.current < hp:
                messages.append(f"The heat sears you for {hp - player.health.current} damage!")
            if not player.is_alive():
                self.menu.message("Defeat", player.death())
            elif getattr(tile, "enemy", None) is not None and not player.in_town():
                enemy = tile.enemy
                if not enemy.is_alive():
                    tile.enemy = None
                elif (
                    getattr(tile, "detectable_random_encounter", False)
                    and detects_encounter(player, enemy)
                    and self.menu.choose(
                        f"Detect {enemy.enemy_typ} reveals {enemy.name}. Fight it?",
                        ["Fight", "Avoid"],
                    )
                    != 0
                ):
                    tile.enemy = None
                    tile.detectable_random_encounter = False
                    player.state = "normal"
                    messages.append(f"You avoid the {enemy.name}.")
                else:
                    player.state = "fight"
                    outcome = run_combat(player, tile, self.menu, game=self)
                    messages.append(f"Combat: {outcome.result}")
            self.last_message = (
                " | ".join(message.strip() for message in messages if message) or "Moved forward."
            )
        else:
            raise ValueError(f"Unsupported movement command: {command}")

    def stair_landing_supported(self, destination):
        """Do not enter unported scripted tiles or invalid endpoints through stairs."""
        if destination == TOWN_LOCATION:
            return True  # Town services are deferred; arrival returns to staging.
        tile = self.player_char.world_dict.get(destination)
        return supported_tile(tile) and not dungeon_interactions.tile_entry_blocker(tile)

    def use_stairs(self, dz):
        """Use the shared authored endpoint; ladders require an explicit command."""
        player = self.player_char
        destination = dungeon_interactions.stair_destination(player, dz)
        if destination is None:
            self.last_message = "There are no stairs or ladders in that direction."
            return
        if not self.stair_landing_supported(destination):
            self.last_message = "Unported or invalid stair landing; travel stopped."
            return
        dungeon_interactions.apply_stair_destination(player, destination)
        self.last_message = (
            "Returned to town staging; town services are not ported."
            if player.in_town()
            else f"Now on dungeon level {player.location_z}."
        )
        if dz == 1:
            message = dungeon_interactions.check_hidden_cache(player)
            if message:
                self.last_message += " " + message

    def interact(self):
        """Present the shared lock/chest/gathering interactions for adjacent terrain."""
        player = self.player_char
        x, y, z = position(player)
        dx, dy = DIRECTIONS[player.facing]["move"]
        ahead = player.world_dict.get((x + dx, y + dy, z))
        current = player.world_dict.get(position(player))
        if type(ahead) in DOORS:
            result = dungeon_interactions.unlock_door(player, ahead)
            if result.needs_confirmation:
                confirmed = (
                    self.menu.choose("Use Old Key to unlock door?", ["Use Old Key", "Cancel"]) == 0
                )
                result = dungeon_interactions.unlock_door(player, ahead, confirmed=confirmed)
            self.last_message = " ".join(result.messages)
        elif type(ahead) in ORDINARY_CHESTS:
            self.interact_chest(ahead)
        elif map_tiles.definition_for_tile(current) is not None:
            if not map_tiles.can_identify_gathering_node(player, current):
                self.last_message = (
                    "You lack the knowledge to identify or harvest this unfamiliar growth."
                )
                return
            item = map_tiles.harvest_gathering_node(player, current)
            self.last_message = (
                f"Gathered {item.name}." if item else "This resource has already been harvested."
            )
        else:
            self.last_message = "Nothing supported to interact with here."

    def interact_chest(self, tile):
        """Resolve a chest without duplicating key, mimic or reward rules."""
        player = self.player_char
        kind = type(tile).__name__
        if tile.open:
            self.last_message = " ".join(
                dungeon_interactions.recover_open_chest(player, tile).messages
            )
            return
        messages = []
        if tile.locked:
            result = dungeon_interactions.unlock_chest(player, tile)
            if result.needs_confirmation:
                confirmed = self.menu.choose("Use Key to unlock chest?", ["Use Key", "Cancel"]) == 0
                result = dungeon_interactions.unlock_chest(player, tile, confirmed=confirmed)
            messages.extend(result.messages)
            if not result.changed:
                self.last_message = " ".join(messages)
                return
        enemy = dungeon_interactions.chest_mimic(player, tile, kind)
        victory = False
        if enemy is not None:
            self.menu.message("Chest", "There is a Mimic in the chest!")
            outcome = run_combat(player, tile, self.menu, game=self)
            victory = outcome.result == "victory"
            if not victory:
                self.last_message = f"Chest combat: {outcome.result}; chest remains unopened."
                return
        notices, rewards = dungeon_interactions.complete_chest(player, tile, kind, victory=victory)
        messages.extend(notices)
        for reward in rewards:
            self.menu.message(
                reward.label, reward.item.name if reward.item else "The chest is empty."
            )
            message = reward.grant(player)
            if message:
                messages.append(message)
        self.last_message = " ".join(messages) or "Chest opened."

    def practice_encounter(self):
        """Select an ordinary enemy from the actual encounter catalog on this floor."""
        player = self.player_char
        current = player.world_dict.get(position(player))
        if not supported_path(current):
            self.last_message = "Choose a practice floor first."
            return
        # Catalog band 0 is the entrance-tier CavePath0; otherwise use the floor band.
        band = "0" if isinstance(current, map_tiles.CavePath0) else str(current.z)
        candidates = random_enemy_candidates(band)
        selected = self.menu.choose(
            "Practice encounter (ordinary enemy)", [name for name, _ in candidates]
        )
        if selected is None:
            return
        _, factory = candidates[selected]
        current.enemy = factory()
        player.state = "fight"
        outcome = run_combat(player, current, self.menu, game=self)
        self.last_message = f"Combat: {outcome.result}"

    def progression(self):
        """Purchase ordinary nodes or attributes using the core progression service."""
        player = self.player_char
        state = ensure_progression(player)
        nodes = [
            status.node
            for status in available_nodes(player)
            if status.state == NodeState.AVAILABLE and status.node.kind != NodeKind.PROMOTION
        ]
        options = [f"{node.name} ({node.cost} PP)" for node in nodes]
        attributes = list(PRIMARY_ATTRIBUTES)
        if state.unspent_attribute_points:
            options.extend(f"Increase {attr} (1 AP)" for attr in attributes)
        if not options:
            self.menu.message(
                "Progression",
                "No supported purchases available. Promotion choice screens are deferred.",
            )
            return
        index = self.menu.choose(
            "Progression",
            options,
            body=(
                f"{state.unspent_points} PP | {state.unspent_attribute_points} AP",
                "Promotion and additional-choice screens are deferred.",
            ),
        )
        if index is None:
            return
        if index < len(nodes):
            result = purchase_node(player, nodes[index].id)
        else:
            result = increase_attribute(player, attributes[index - len(nodes)])
        self.menu.message("Progression", result.message)

    def equip_item(self):
        """Select from legal slots using the real inventory and equipment service."""
        player = self.player_char
        choices = [
            (slot, item)
            for stack in player.inventory.values()
            if stack
            for item in stack[:1]
            for slot in items.equipment_slots_for_item(item, player)
        ]
        if not choices:
            self.menu.message("Equipment", "No equipable inventory items.")
            return
        index = self.menu.choose("Equip item", [f"{item.name} -> {slot}" for slot, item in choices])
        if index is not None:
            slot, item = choices[index]
            if self.menu.choose(f"Equip {item.name} in {slot}?", ["Cancel", "Equip"]) == 1:
                result = player.equip(slot, item)
                self.menu.message(
                    "Equipment",
                    f"Equipped {item.name}." if result else "Equipment rejected by the core.",
                )

    def inspect(self):
        """Display and manage supported character data using shared services."""
        selected = self.menu.choose(
            "Character workspace", ["Stats and inventory", "Equip inventory item", "Quest journal"]
        )
        if selected is None:
            return
        if selected == 1:
            self.equip_item()
            return
        if selected == 2:
            rows = []
            for category, quests in self.player_char.quest_dict.items():
                for name, quest in quests.items():
                    status = (
                        "Turned in"
                        if quest.get("Turned In")
                        else "Completed" if quest.get("Completed") else "Active"
                    )
                    rows.append(f"{category}: {name} ({status})")
            self.menu.message("Quest journal (read-only)", "\n".join(rows) or "No active quests.")
            return
        player = self.player_char
        inventory = "\n".join(f"{name}: {len(stack)}" for name, stack in player.inventory.items())
        self.menu.message(
            "Character",
            "\n".join(
                [
                    f"{player.name} | {player.race.name} {player.cls.name} | Level {player.player_level()} | Gold {player.gold}",
                    player.status_str(),
                    player.equipment_str(),
                    inventory or "Empty inventory",
                ]
            ),
        )

    def play(self):
        """Offer a bounded subset of the original game loop, with no campaign writes."""
        player = self.player_char
        navigation = [
            ("Move forward", UiCommand.DUNGEON_MOVE_FORWARD),
            ("Turn left", UiCommand.DUNGEON_TURN_LEFT),
            ("Turn right", UiCommand.DUNGEON_TURN_RIGHT),
            ("Turn around", UiCommand.DUNGEON_TURN_AROUND),
        ]
        while True:
            tile = player.world_dict.get(position(player))
            on_path = (
                supported_tile(tile)
                and not dungeon_interactions.tile_entry_blocker(tile)
                and player.is_alive()
            )
            options = [label for label, _ in navigation] if on_path else []
            handlers = (
                [lambda command=command: self.move(command) for _, command in navigation]
                if on_path
                else []
            )
            if on_path:
                if supported_path(tile):
                    options.append("Select practice encounter")
                    handlers.append(self.practice_encounter)
                options += ["View discovered map", "Interact"]
                handlers += [
                    lambda: self.menu.message(
                        "Map (# wall, D door, C chest, </> stairs, ! heat, ? unported)",
                        "\n".join(map_lines(player)),
                    ),
                    self.interact,
                ]
                if type(tile) in STAIRS + LADDERS:
                    up = type(tile) in (map_tiles.StairsUp, map_tiles.LadderUp)
                    options.append("Use stairs/ladder up" if up else "Use stairs/ladder down")
                    handlers.append(lambda dz=-1 if up else 1: self.use_stairs(dz))
            options += ["Character and inventory", "Spend progression points"]
            handlers += [self.inspect, self.progression]
            if player.is_alive():
                options.append("Choose practice floor")
                handlers.append(self.choose_floor)
            options.append("End playtest (discard)")
            body = (
                [
                    f"{player.name} | {player.race.name} {player.cls.name} L{player.player_level()}",
                    f"HP {player.health.current}/{player.health.max} MP {player.mana.current}/{player.mana.max}",
                ]
                + (map_lines(player, radius=2) if on_path else [])
                + [
                    f"Position {position(player)} | Facing {player.facing}",
                    "Red Alert ahead!" if map_tiles.red_alert_ahead(player) else "",
                    map_tiles.gathering_hint(player, tile, current_tile=True).replace(
                        "Press O", "Interact"
                    ),
                    self.last_message,
                ]
            )
            index = self.menu.choose(
                "Dungeon practice" if on_path else "Playtest staging", options, body=body
            )
            if index is None or index == len(options) - 1:
                return
            handlers[index]()
