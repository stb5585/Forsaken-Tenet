"""Interactive and Realm of Cambion map tiles."""

from dataclasses import dataclass

from src.core.randomness import gameplay_random as random

from .. import items
from ..classes import dragoon, footpad
from .paths import EmptyCavePath, SpecialTile
from .rules import (
    CAMBION_ALARM_ENEMY,
    CAMBION_PORTAL_FLAVOR,
    CAMBION_PORTAL_MAP,
    CAMBION_ROTATOR_FLAVOR,
    CAMBION_SWITCH_CODE,
    CHALICE_QUEST_NAME,
    _apply_cambion_antimagic,
    _ensure_cambion_state,
    _ensure_chalice_progress,
    _enterable_adjacent_positions,
    _queue_cambion_message,
    cambion_anti_magic_active,
    disable_cambion_anti_magic,
    nature_communion_text,
    return_to_underground_spring,
    reveal_cambion_code_clue,
    sync_chalice_map_description,
)


class UndergroundSpring(SpecialTile):
    """
    Drinking from the spring unlocks the sword Excaliper 2:B19
    Fuath remains the unique boss of the spring and is not a Xenid choice.
    Retrieve Excaliper item to summon Maid of the Spring, Nimue (quest giver)
    Special interaction (maybe reward?) if you craft Excalibur and return
    """

    def __init__(self, x, y, z):
        super().__init__(x, y, z)
        self.drink = False
        self.nimue = False
        self.enemy = None
        self.defeated = False

    def special_text(self, game):
        pass

    def available_actions(self, player_char):
        if player_char.state == "fight":
            action_list = ["Attack", "Use Item"]
            if player_char.usable_abilities("Spells"):
                action_list.insert(1, "Cast Spell")
            if player_char.usable_abilities("Skills"):
                action_list.insert(1, "Use Skill")
            action_list.insert(1, "Defend")
            if player_char.is_disarmed():
                action_list.insert(2, "Pickup Weapon")
            action_list = player_char.additional_actions(action_list)
            return action_list
        return []


@dataclass(frozen=True)
class BoulderOptions:
    """Current boulder rewards after applying the existing save backfill."""

    sword: bool
    map_ready: bool
    read: bool


def boulder_options(player, tile) -> BoulderOptions:
    """Return eligible reward steps; do not award items until their notices finish."""
    progress = _ensure_chalice_progress(player.quest_dict.get("Side", {}).get(CHALICE_QUEST_NAME))
    map_ready = bool(progress and progress.get("Hooded") and not progress.get("Map"))
    if "Excaliper" in player.special_inventory and not getattr(tile, "read", False):
        tile.read = True
    read = bool(getattr(tile, "read", False))
    spring = player.world_dict.get((4, 9, 3))
    return BoulderOptions(not read and bool(getattr(spring, "drink", False)), map_ready, read)


def claim_boulder_sword(player, tile):
    """Grant Excaliper once, only after the spring has been drunk from."""
    if not boulder_options(player, tile).sword:
        return False
    player.modify_inventory(items.Excaliper(), rare=True)
    tile.read = True
    return True


def claim_boulder_map(player, tile):
    """Grant and synchronize the existing Chalice map stage once."""
    options = boulder_options(player, tile)
    if not (options.map_ready and options.read):
        return False
    progress = _ensure_chalice_progress(player.quest_dict.get("Side", {}).get(CHALICE_QUEST_NAME))
    player.modify_inventory(items.ChaliceMap(), rare=True, quest=True)
    progress["Map"] = True
    sync_chalice_map_description(player)
    player.quest_dict["Side"][CHALICE_QUEST_NAME][
        "Help Text"
    ] = "Bring the map to the Sergeant at the barracks for help deciphering it."
    return True


class Boulder(SpecialTile):

    def __init__(self, x, y, z):
        super().__init__(x, y, z)
        self.enter = False

    def intro_text(self, game):
        intro_str = super().intro_text(game)
        if not self.read:
            intro_str += "You see a boulder that seems very out of place.\n"
        else:
            intro_str += "There's that boulder where you found that sword...and broke it.\n"
        return intro_str

    def modify_player(self, game):
        pass

    def special_text(self, game):
        player = game.player_char
        earth_message = nature_communion_text(player, "Earth")
        options = boulder_options(player, self)
        if options.sword:
            game.special_event("Boulder")
            claim_boulder_sword(player, self)
        options = boulder_options(player, self)
        if options.map_ready and options.read:
            game.special_event("Chalice Map")
            claim_boulder_map(player, self)
        return earth_message


class Portal(EmptyCavePath):
    """
    Returns player from the Realm of Cambion to the Underground Spring
    """

    def __init__(self, x, y, z):
        super().__init__(x, y, z)

    def intro_text(self, game):
        intro_str = super().intro_text(game)
        intro_str += (
            "A shimmering portal flickers here, reflecting impossible corridors in its surface.\n"
        )
        return intro_str

    def modify_player(self, game):
        self.visited = True
        player_char = game.player_char
        self.adjacent_visited(player_char)
        reveal_cambion_code_clue(player_char, (self.x, self.y, self.z))
        pos = (self.x, self.y, self.z)
        if pos in CAMBION_PORTAL_MAP:
            destination = CAMBION_PORTAL_MAP[pos]
            player_char.previous_location = pos
            player_char.location_x, player_char.location_y, player_char.location_z = destination
            destination_tile = player_char.world_dict.get(destination)
            if destination_tile:
                destination_tile.visited = True
                destination_tile.adjacent_visited(player_char)
            _queue_cambion_message(
                player_char,
                CAMBION_PORTAL_FLAVOR.get(
                    pos,
                    "Space folds in on itself and spits you out elsewhere in the realm.",
                ),
            )
            return
        return_to_underground_spring(player_char)


class Rotator(EmptyCavePath):
    """
    Spins the player around and pushes them into one of the adjacent enterable spaces
    """

    def __init__(self, x, y, z):
        super().__init__(x, y, z)

    def intro_text(self, game):
        intro_str = super().intro_text(game)
        intro_str += (
            "The floor hums beneath your feet, as if some hidden mechanism is waiting to trigger.\n"
        )
        return intro_str

    def modify_player(self, game):
        self.visited = True
        player_char = game.player_char
        previous = getattr(player_char, "previous_location", None)
        reveal_cambion_code_clue(player_char, (self.x, self.y, self.z))

        options = _enterable_adjacent_positions(player_char.world_dict, self.x, self.y, self.z)
        if not options:
            self.adjacent_visited(player_char)
            return

        filtered = [entry for entry in options if entry[1] != previous]
        if filtered:
            options = filtered

        direction, destination = random.choice(options)
        player_char.previous_location = (self.x, self.y, self.z)
        player_char.facing = direction
        player_char.location_x, player_char.location_y, player_char.location_z = destination

        destination_tile = player_char.world_dict.get(destination)
        if destination_tile:
            destination_tile.visited = True
            destination_tile.adjacent_visited(player_char)
        _queue_cambion_message(
            player_char, "The room spins violently and throws you down a different passage."
        )
        _queue_cambion_message(
            player_char, CAMBION_ROTATOR_FLAVOR[cambion_anti_magic_active(player_char)]
        )


class Trap(EmptyCavePath):
    """ """

    def __init__(self, x, y, z):
        super().__init__(x, y, z)

    def intro_text(self, game):
        return super().intro_text(game)

    def modify_player(self, game):
        super().modify_player(game)
        player_char = game.player_char
        reveal_cambion_code_clue(player_char, (self.x, self.y, self.z))
        damage = min(player_char.health.current - 1, random.randint(10, 28))
        damage, avoidance_message = footpad.trap_damage(player_char, damage)
        if damage > 0:
            player_char.health.current -= damage
            _queue_cambion_message(
                player_char, f"A hidden trap snaps shut, dealing {damage} damage!"
            )
        if avoidance_message:
            _queue_cambion_message(player_char, avoidance_message)


class AntiMagicSwitch(EmptyCavePath):
    """ """

    def __init__(self, x, y, z):
        super().__init__(x, y, z)
        self.enemy = None

    def intro_text(self, game):
        intro_str = super().intro_text(game)
        if cambion_anti_magic_active(game.player_char):
            intro_str += "A humming terminal pulses here, bound to the realm's MP Lock field.\n"
        else:
            intro_str += "The terminal sits dark and silent. The MP Lock field is down.\n"
        return intro_str

    def modify_player(self, game):
        self.visited = True
        self.adjacent_visited(game.player_char)

    def has_kaelenon_branch(self, game):
        return dragoon.has_pending_terminal_branch(game.player_char)

    def resolve_kaelenon_branch(self, game):
        message = dragoon.resolve_terminal_branch(game.player_char)
        if message:
            _queue_cambion_message(game.player_char, message)
            return True
        return False

    def attempt_disable(self, game, code: str | None):
        player_char = game.player_char
        if self.resolve_kaelenon_branch(game):
            return True
        state = _ensure_cambion_state(player_char)
        if not state["anti_magic_active"]:
            _queue_cambion_message(
                player_char,
                "The terminal displays: SHIELD OFFLINE. The realm feels less certain without its hum.",
            )
            return True

        if str(code).strip() == CAMBION_SWITCH_CODE:
            disable_cambion_anti_magic(player_char)
            _queue_cambion_message(
                player_char,
                "The terminal accepts the code. The MP Lock field collapses, and distant portals flare in reply.",
            )
            return True

        state["alarm_count"] += 1
        self.enemy = CAMBION_ALARM_ENEMY()
        _apply_cambion_antimagic(self, player_char, self.enemy)
        player_char.state = "fight"
        _queue_cambion_message(
            player_char, "The terminal flashes red. An alarm sounds and a guardian attacks!"
        )
        return False
