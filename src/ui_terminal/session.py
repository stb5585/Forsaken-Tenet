"""Interactive terminal playtest session over ordinary authored dungeon paths."""

from src.core import items, map_tiles, quest_progress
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
FACING_GLYPHS = {"north": "^", "east": ">", "south": "v", "west": "<"}


def position(player):
    """Return the core world coordinate."""
    return player.location_x, player.location_y, player.location_z


def supported_path(tile):
    """Only authored ordinary paths in the six campaign dungeon floors are ported."""
    return type(tile) in ORDINARY_PATHS and 1 <= tile.z <= 6 and tile.enter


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
            elif supported_path(tile):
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
            if not supported_path(tile):
                self.last_message = "Blocked wall or unported interaction. Choose another path."
                return
            if not player.move_forward(self):
                self.last_message = "Movement refused by the core."
                return
            location_message = quest_progress.record_location(player, position(player))
            tile.modify_player(self)
            self.last_message = location_message or "Moved forward."
            if not player.is_alive():
                self.menu.message("Defeat", player.death())
            elif player.state == "fight" and tile.enemy is not None and not player.in_town():
                outcome = run_combat(player, tile, self.menu, game=self)
                self.last_message = f"Combat: {outcome.result}"
        else:
            raise ValueError(f"Unsupported movement command: {command}")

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
            on_path = supported_path(tile) and player.is_alive()
            options = [label for label, _ in navigation] if on_path else []
            handlers = (
                [lambda command=command: self.move(command) for _, command in navigation]
                if on_path
                else []
            )
            if on_path:
                options += ["Select practice encounter", "View discovered map"]
                handlers += [
                    self.practice_encounter,
                    lambda: self.menu.message(
                        "Map (# wall, ? unported)", "\n".join(map_lines(player))
                    ),
                ]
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
                    self.last_message,
                ]
            )
            index = self.menu.choose(
                "Dungeon practice" if on_path else "Playtest staging", options, body=body
            )
            if index is None or index == len(options) - 1:
                return
            handlers[index]()
