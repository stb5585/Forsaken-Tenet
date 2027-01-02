"""Interactive terminal playtest over authored dungeon and optional-instance paths."""

from src.core import (
    dungeon_interactions,
    map_tiles,
    opening_story,
    quest_progress,
    special_dungeon,
)
from src.core.abilities import detects_encounter
from src.core.classes import archdruid
from src.core.constants import BASEMENT_QUEST, BASEMENT_STAIRS, INSTANCE_NAMES, TOWN_LOCATION
from src.core.data.data_loader import get_special_events
from src.core.enemies import random_enemy_candidates
from src.core.player import DIRECTIONS
from src.core.player.creation import create_player_character
from src.core.progression import (
    PRIMARY_ATTRIBUTES,
    NodeState,
    available_nodes,
    ensure_progression,
    increase_attribute,
)
from src.core.races import races_dict
from src.core.save_system import SaveManager
from src.ui_common.input import UiCommand

from . import character, town
from .combat import AbandonPlaytest, run_combat
from .progression import purchase_with_choices

# Exact classes intentionally exclude unported story and boss subclasses.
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
PASSAGES = (
    map_tiles.WatchpostPassage,
    map_tiles.WatchpostExit,
    map_tiles.GrottoPassage,
    map_tiles.GrottoExit,
    map_tiles.ConservatoryPassage,
    map_tiles.ConservatoryExit,
    map_tiles.FoundryPassage,
    map_tiles.FoundryExit,
    map_tiles.SurveyPassage,
    map_tiles.SurveyExit,
    map_tiles.BasementPassage,
)
RECORDS = (
    map_tiles.PatrolEvidenceTile,
    map_tiles.WatchpostRecordTile,
    map_tiles.GrottoPoolTile,
    map_tiles.GrottoChannelTile,
    map_tiles.ConservatoryRecordTile,
    map_tiles.FoundryRecordTile,
    map_tiles.FoundryReleaseTile,
    map_tiles.SurveyRecordTile,
)
GUARDS = (
    map_tiles.WatchpostSentryBossRoom,
    map_tiles.WatchpostKeeperBossRoom,
    map_tiles.ConservatoryBurrowBossRoom,
    map_tiles.ConservatorySeepBossRoom,
    map_tiles.FoundrySentinelBossRoom,
    map_tiles.FoundryFurnaceBossRoom,
    map_tiles.RatKingBossRoom,
)
CLEARED_BOSSES = (
    map_tiles.MinotaurBossRoom,
    map_tiles.BarghestBossRoom,
    map_tiles.PseudodragonBossRoom,
    map_tiles.NightmareBossRoom,
    map_tiles.CockatriceBossRoom,
    map_tiles.WendigoBossRoom,
    map_tiles.IronGolemBossRoom,
    map_tiles.GolemBossRoom,
    map_tiles.DomingoBossRoom,
    map_tiles.RedDragonBossRoom,
    map_tiles.CerberusBossRoom,
)
BASEMENT = (
    map_tiles.BasementStorage,
    map_tiles.BasementShelves,
    map_tiles.BasementStairs,
    map_tiles.BasementTunnel,
)
SPECIAL_TERRAIN = (map_tiles.WarpPoint, map_tiles.StrangeDraftTile, map_tiles.FirePathSpecial)
FACING_GLYPHS = {"north": "^", "east": ">", "south": "v", "west": "<"}


def position(player):
    """Return the core world coordinate."""
    return player.location_x, player.location_y, player.location_z


def supported_path(tile):
    """Only authored ordinary paths in the six campaign dungeon floors are ported."""
    return type(tile) in ORDINARY_PATHS and 1 <= tile.z <= 6 and tile.enter


def supported_tile(tile):
    """Allow only explicitly ported terrain, including authored optional instances."""
    kind = type(tile)
    if kind in ORDINARY_PATHS + DOORS + STAIRS + LADDERS + ENVIRONMENT + SPECIAL_TERRAIN:
        return 1 <= tile.z <= 6 or tile.z in INSTANCE_NAMES
    if kind in PASSAGES + RECORDS + GUARDS + BASEMENT:
        return 1 <= tile.z <= 6 or tile.z in INSTANCE_NAMES
    if kind in CLEARED_BOSSES:
        return 1 <= tile.z <= 6 and tile.defeated
    # Claim vault ore from the adjacent tile before stepping on it, preserving
    # the existing visited flag used by the graphical collection path.
    return kind is map_tiles.UnobtainiumRoom and tile.visited and 1 <= tile.z <= 6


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
            elif type(tile) in PASSAGES:
                glyph = "P"
            elif type(tile) in RECORDS:
                glyph = "r" if tile.read else "R"
            elif type(tile) in GUARDS:
                glyph = "." if tile.defeated else "G"
            elif type(tile) is map_tiles.WarpPoint:
                glyph = "W"
            elif type(tile) in (map_tiles.FirePath, map_tiles.FirePathSpecial):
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
        """Use shared race/class initialization with the authored starting locker."""
        race_names = list(races_dict)
        index = self.menu.choose("Select race", race_names)
        if index is None:
            return None
        race = race_names[index]
        classes = races_dict[race]().cls_res["Base"]
        index = self.menu.choose("Select starting class", classes)
        if index is None:
            return None
        return create_player_character(race, classes[index], name="Terminal Hero")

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
            messages.extend(self.resolve_tile_arrival(tile))
            self.last_message = (
                " | ".join(message.strip() for message in messages if message) or "Moved forward."
            )
        else:
            raise ValueError(f"Unsupported movement command: {command}")

    def resolve_tile_arrival(self, tile):
        """Apply supported special notices, tile mutations and real combat once."""
        player = self.player_char
        messages = []
        if special_dungeon.is_arrival_notice(tile):
            notice = special_dungeon.arrival_notice(self, tile)
            self.present_notice(notice)
            if notice.progress:
                messages.append(notice.progress)
        hp = player.health.current
        tile.modify_player(self)
        messages.extend(map_tiles.pop_cambion_messages(player))
        map_tiles.pop_trap_feedback(player)
        if isinstance(tile, map_tiles.BossRoom) and tile.defeated:
            return messages
        if isinstance(tile, map_tiles.FirePath) and player.health.current < hp:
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
                if type(tile) in GUARDS and not tile.read:
                    self.menu.message(enemy.name, tile.intro_text(self))
                    tile.read = True
                player.state = "fight"
                outcome = run_combat(player, tile, self.menu, game=self)
                if outcome.result == "flee":
                    special_dungeon.resolve_escape(player, tile)
                messages.append(f"Combat: {outcome.result}")
        return messages

    def present_notice(self, notice):
        """Display shared text and quest progress in a scrollable terminal report."""
        if notice.text:
            self.menu.message(notice.title, notice.text)
        if notice.progress:
            self.last_message = notice.progress.strip()

    def traverse_passage(self, tile):
        """Use the actual passage counterpart and the authored entry effects."""
        player = self.player_char
        endpoint = tile.endpoints.get(position(player))
        if not endpoint or not supported_tile(player.world_dict.get(endpoint[0])):
            self.last_message = "The passage is blocked."
            return
        consent = not special_dungeon.passage_requires_confirmation(tile) or (
            self.menu.choose(
                "Behind the shelves, the wall crumbles into a low dirt burrow. Climb through?",
                ["Climb through", "Stay here"],
            )
            == 0
        )
        if not consent:
            self.last_message = "You stay here."
            return
        if not special_dungeon.traverse_passage(player, tile, confirmed=consent):
            self.last_message = "The passage is blocked."
            return
        dungeon_interactions.sync_realm_effects(player)
        destination = player.world_dict[position(player)]
        messages = [quest_progress.record_location(player, position(player))]
        messages.extend(self.resolve_tile_arrival(destination))
        place = INSTANCE_NAMES.get(player.location_z, f"Dungeon floor {player.location_z}")
        self.last_message = " | ".join([place, *(m.strip() for m in messages if m)])

    def interact_relic(self, tile):
        """Use the authored answer, collection and resource-restoration service."""
        player = self.player_char
        if tile.read:
            self.last_message = "You already collected the relic from this room."
            return
        answer = None
        if player.location_z == 1:
            choice = self.menu.choose(
                "When title, blood, and expectation fall silent, what remains yours?",
                list(opening_story.TRIANGULUS_ANSWER_TEXT.values()),
            )
            if choice is None:
                self.last_message = "You leave Triangulus undisturbed."
                return
            answer = opening_story.TRIANGULUS_IDENTITY_ANSWERS[choice]
        relic = quest_progress.relic_for_floor(player.location_z)
        if relic is None:
            self.last_message = "The pedestal is empty."
            return
        self.menu.message("Relic Room", map_tiles.relic_discovery_text(relic))
        result = special_dungeon.collect_relic(player, tile, triangulus_answer=answer)
        self.last_message = (
            (result.quest_message + " Your health and mana have been fully restored!").strip()
            if result.collected
            else "The relic remains on its pedestal."
        )

    def interact_boulder(self, tile):
        """Present the boulder's existing conditional sword and map rewards."""
        player = self.player_char
        messages = [map_tiles.nature_communion_text(player, "Earth")]
        options = map_tiles.boulder_options(player, tile)
        if options.read and not options.map_ready:
            messages.append("Just a broken boulder where you found that sword.")
        elif options.sword:
            self.special_event("Boulder")
            if map_tiles.claim_boulder_sword(player, tile):
                messages.append("You obtained: Excaliper!")
        elif not getattr(player.world_dict.get((4, 9, 3)), "drink", False):
            messages.append("An oddly placed boulder. Nothing seems special about it.")
        options = map_tiles.boulder_options(player, tile)
        if options.map_ready and options.read:
            self.special_event("Chalice Map")
            if map_tiles.claim_boulder_map(player, tile):
                messages.append("You find a weathered map tucked inside a crevice.")
        self.last_message = " ".join(message.strip() for message in messages if message)

    def interact_warp(self, tile):
        """Prompt only when the existing warp authorization is present."""
        player = self.player_char
        if not special_dungeon.warp_authorized(player):
            self.last_message = (
                "The warp point is inactive. It looks like it requires authorization."
            )
            return
        confirmed = (
            self.menu.choose(
                "You've found a warp point! Do you want to return to town?", ["Yes", "No"]
            )
            == 0
        )
        if special_dungeon.use_warp_point(player, tile, confirmed=confirmed):
            self.last_message = "Returned to town."
        else:
            self.last_message = "You remain in the dungeon."

    def stair_landing_supported(self, destination):
        """Do not enter unported scripted tiles or invalid endpoints through stairs."""
        if destination == TOWN_LOCATION:
            return True  # The main session applies the existing town recovery.
        tile = self.player_char.world_dict.get(destination)
        return (
            supported_tile(tile)
            and not dungeon_interactions.tile_entry_blocker(tile)
            and not (type(tile) in GUARDS and not tile.defeated)
        )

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
            "Returned to town."
            if player.in_town()
            else f"Now on dungeon level {player.location_z}."
        )
        if dz == 1:
            message = dungeon_interactions.check_hidden_cache(player)
            if message:
                self.last_message += " " + message

    def interact(self):
        """Present the shared adjacent and current-tile dungeon operations."""
        player = self.player_char
        x, y, z = position(player)
        dx, dy = DIRECTIONS[player.facing]["move"]
        ahead = player.world_dict.get((x + dx, y + dy, z))
        current = player.world_dict.get(position(player))
        for tile in (current, ahead):
            site = quest_progress.joffrey_site(player, tile)
            if site == "dead_body":
                self.special_event("Joffrey at the Pens")
                if quest_progress.recover_joffrey(player, tile):
                    self.last_message = "You take Joffrey's locket back for Liora."
                return
            if site == "burial_site" and quest_progress.liora_encounter_pending(player):
                self.last_message = "The scripted Liora encounter is not ported."
                return
            if site == "burial_site" and tile is ahead:
                self.last_message = "The cairn stands beside Joffrey's last chalk mark."
                return
        if type(current) is map_tiles.BasementStairs:
            player.to_town()
            self.last_message = "Returned to the Thirsty Dog."
        elif type(current) in PASSAGES:
            self.traverse_passage(current)
        elif type(ahead) in DOORS:
            result = dungeon_interactions.unlock_door(player, ahead)
            if result.needs_confirmation:
                confirmed = (
                    self.menu.choose("Use Old Key to unlock door?", ["Use Old Key", "Cancel"]) == 0
                )
                result = dungeon_interactions.unlock_door(player, ahead, confirmed=confirmed)
            self.last_message = " ".join(result.messages)
        elif type(ahead) in ORDINARY_CHESTS:
            self.interact_chest(ahead)
        elif type(ahead) is map_tiles.RelicRoom:
            self.interact_relic(ahead)
        elif type(ahead) is map_tiles.Boulder:
            self.interact_boulder(ahead)
        elif type(ahead) is map_tiles.UnobtainiumRoom or type(current) is map_tiles.UnobtainiumRoom:
            tile = ahead if type(ahead) is map_tiles.UnobtainiumRoom else current
            if tile.visited:
                self.last_message = "The ground here is already cleared."
            else:
                self.special_event("Unobtainium")
                if special_dungeon.claim_unobtainium(player, tile):
                    self.last_message = "You spot Unobtainium on the ground and pick it up!"
        elif special_dungeon.is_record_interaction(current):
            notice = special_dungeon.inspect_record(player, current)
            self.present_notice(notice)
        elif type(current) is map_tiles.WarpPoint:
            self.interact_warp(current)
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
        """Purchase available nodes, promotions, or attributes through core services."""
        player = self.player_char
        state = ensure_progression(player)
        nodes = [
            status.node for status in available_nodes(player) if status.state == NodeState.AVAILABLE
        ]
        options = [f"{node.name} ({node.cost} PP)" for node in nodes]
        attributes = list(PRIMARY_ATTRIBUTES)
        if state.unspent_attribute_points:
            options.extend(f"Increase {attr} (1 AP)" for attr in attributes)
        if not options:
            self.menu.message(
                "Progression",
                "No purchases available.",
            )
            return
        index = self.menu.choose(
            "Progression",
            options,
            body=(f"{state.unspent_points} PP | {state.unspent_attribute_points} AP",),
        )
        if index is None:
            return
        if index < len(nodes):
            result = purchase_with_choices(player, nodes[index], self.menu)
            if result is None:
                return
        else:
            result = increase_attribute(player, attributes[index - len(nodes)])
        message = result.message
        if getattr(result, "removed_equipment", ()):
            message += "\nReturned to inventory: " + ", ".join(result.removed_equipment)
        self.menu.message("Progression", message)

    def equip_item(self):
        """Select from legal slots using the real inventory and equipment service."""
        character.equip_item(self.player_char, self.menu)

    def inspect(self):
        """Display character data, inventory, equipment and available configuration."""
        player = self.player_char
        options = [
            "Stats and inventory",
            "Equip inventory item",
            "Quest journal",
            "Manage inventory",
            "Manage equipment",
            "Learned abilities",
            "Companions",
        ]
        jump = player.spellbook.get("Skills", {}).get("Jump")
        if callable(getattr(jump, "set_modification", None)):
            options.append("Jump modifications")
        selected = self.menu.choose("Character workspace", options)
        if selected is None:
            return
        action = options[selected]
        if action == "Equip inventory item":
            self.equip_item()
        elif action == "Quest journal":
            rows = []
            for category, quests in player.quest_dict.items():
                for name, quest in quests.items():
                    if not isinstance(quest, dict):
                        continue  # The locker reward ledger is not a quest category.
                    status = (
                        "Turned in"
                        if quest.get("Turned In")
                        else "Completed" if quest.get("Completed") else "Active"
                    )
                    rows.append(f"{category}: {name} ({status})")
            self.menu.message("Quest journal (read-only)", "\n".join(rows) or "No active quests.")
        elif action == "Manage inventory":
            tile = player.world_dict.get(position(player))
            character.inventory(
                player, self.menu, allow_travel=player.in_town() or supported_tile(tile)
            )
        elif action == "Manage equipment":
            character.equipment(player, self.menu)
        elif action == "Learned abilities":
            character.abilities(player, self.menu)
        elif action == "Companions":
            character.companion_roster(player, self.menu)
        elif action == "Jump modifications":
            character.jump_modifications(player, self.menu)
        else:
            inventory = "\n".join(
                f"{name}: {len(stack)}" for name, stack in player.inventory.items()
            )
            self.menu.message(
                "Character",
                "\n".join(
                    [
                        f"{player.name} | {player.race.name} {player.cls.name} | Level {player.player_level()} | Gold {player.gold}",
                        player.status_str(),
                        player.combat_str(),
                        player.equipment_str(),
                        player.resist_str(),
                        inventory or "Empty inventory",
                    ]
                ),
            )

    def town_services(self):
        """Only enter supported services at the authored town coordinate."""
        player = self.player_char
        if not town.available_in_town(player):
            self.menu.message("Town", "You must return to town first.")
            return
        while player.in_town():
            options = [
                "Shops",
                "Barracks storage",
                "Church of Elysia",
                "Enter dungeon (practice descent)",
            ]
            handlers = [town.shopping, town.barracks, town.church]
            if archdruid.grove_unlocked(player):
                options.append("Ancient Grove")
            if BASEMENT_QUEST in player.quest_dict.get("Side", {}):
                options.append("Tavern basement")
            selected = self.menu.choose(
                "Town services",
                options,
                body=(
                    f"Gold {player.gold} | HP {player.health.current}/{player.health.max} MP {player.mana.current}/{player.mana.max}",
                ),
            )
            if selected is None:
                return
            if selected < len(handlers):
                handlers[selected](player, self.menu)
            elif options[selected] == "Ancient Grove":
                town.grove(player, self.menu)
            elif options[selected] == "Enter dungeon (practice descent)":
                target = (TOWN_LOCATION[0], TOWN_LOCATION[1], 1)
                if self.stair_landing_supported(target):
                    player.change_location(*target)
                    player.previous_location = target
                    player.facing = "east"
                    self.last_message = (
                        "Entered the dungeon at the authored entrance (practice; story unchanged)."
                    )
                else:
                    self.menu.message("Dungeon", "Entrance unavailable.")
            elif options[selected] == "Tavern basement":
                if (
                    self.stair_landing_supported(BASEMENT_STAIRS)
                    and self.menu.choose("Enter the tavern basement?", ["Cancel", "Enter"]) == 1
                ):
                    player.change_location(*BASEMENT_STAIRS)
                    player.previous_location = BASEMENT_STAIRS
                    player.facing = "north"
                    self.last_message = "Entered the tavern basement."

    def play(self):
        """Offer a bounded subset of the original game loop, with no campaign writes."""
        player = self.player_char
        navigation = [
            ("Move forward", UiCommand.DUNGEON_MOVE_FORWARD),
            ("Turn left", UiCommand.DUNGEON_TURN_LEFT),
            ("Turn right", UiCommand.DUNGEON_TURN_RIGHT),
            ("Turn around", UiCommand.DUNGEON_TURN_AROUND),
        ]
        was_in_town = False
        while True:
            in_town = player.in_town()
            if in_town and not was_in_town:
                player.town_heal()
                self.last_message = "You rest in town. HP, MP and eligible companions recover."
            was_in_town = in_town
            tile = player.world_dict.get(position(player))
            if type(tile) in GUARDS and not tile.defeated and player.is_alive():
                self.last_message = " | ".join(self.resolve_tile_arrival(tile))
                continue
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
                        "Map (# wall, D door, C chest, P passage, R record, G guard, W warp, ? unported)",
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
            if town.available_in_town(player):
                options.append("Town services")
                handlers.append(self.town_services)
            options.append("End playtest (discard)")
            body = (
                [
                    f"{player.name} | {player.race.name} {player.cls.name} L{player.player_level()}",
                    f"HP {player.health.current}/{player.health.max} MP {player.mana.current}/{player.mana.max}",
                ]
                + (map_lines(player, radius=2) if on_path else [])
                + [
                    f"{'Town' if in_town else INSTANCE_NAMES.get(player.location_z, 'Dungeon')} | Position {position(player)} | Facing {player.facing}",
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
