"""Presentation-neutral dungeon locks, chest resolution and floor navigation.

Frontends decide when to show prompts, battle screens and loot, but never
choose the resource costs or movement/loot rules themselves.
"""

from dataclasses import dataclass

from src.core import enemies, items, map_tiles
from src.core.classes import class_rings, promotion_kits
from src.core.constants import dungeon_depth
from src.core.player.config import DIRECTIONS
from src.core.randomness import gameplay_random


@dataclass(frozen=True)
class LockResult:
    """Result of a lock attempt; awaiting confirmation has no side effects."""

    messages: tuple[str, ...] = ()
    changed: bool = False
    needs_confirmation: bool = False


def unlock_chest(player, tile, *, confirmed=None):
    """Apply the existing chest key/skill priority, awaiting consumable consent."""
    if not getattr(tile, "locked", False) or getattr(tile, "open", False):
        return LockResult()
    if "Master Key" in player.special_inventory:
        message = "You unlock the chest with the Master Key!"
        messages = (message,)
    elif "Lockpick" in player.spellbook.get("Skills", []) and items.has_lockpick_kit(player):
        _, kit_message = items.use_lockpick_kit(player)
        messages = ("You skillfully pick the lock!", kit_message)
    elif player.inventory.get("Key"):
        if confirmed is None:
            return LockResult(needs_confirmation=True)
        if not confirmed:
            return LockResult(("The chest remains locked.",))
        player.modify_inventory(player.inventory["Key"][0], subtract=True)
        messages = ("You unlock the chest with a Key!",)
    else:
        return LockResult(
            ("The chest is locked! You need a Key or Lockpick Kit with the Lockpick skill.",)
        )
    tile.locked = False
    return LockResult(messages, changed=True)


def vault_door_visible(player, tile):
    """A concealed vault entrance cannot be interacted with before detection."""
    return bool(
        getattr(tile, "open", False)
        or "Cryptic Key" in player.inventory
        or "Keen Eye" in player.spellbook.get("Skills", [])
    )


def unlock_door(player, tile, *, confirmed=None):
    """Open a door by the authored key/skill rules, with no presentation callbacks."""
    if not hasattr(tile, "locked"):
        return LockResult(("This door cannot be interacted with.",))
    if not tile.locked:
        return LockResult(("The door is already unlocked.",))
    skills = player.spellbook.get("Skills", [])
    master_key = "Master Key" in player.special_inventory
    master_pick = "Master Lockpick" in skills and items.has_lockpick_kit(player)
    hidden = type(tile).__name__ == "OreVaultDoor"
    if hidden:
        if not vault_door_visible(player, tile):
            return LockResult(("There's nothing to interact with here.",))
        if player.inventory.get("Cryptic Key"):
            player.modify_inventory(player.inventory["Cryptic Key"][0], subtract=True)
            messages = (
                "The Cryptic Key turns smoothly in the hidden lock.",
                "The door swings open, revealing the vault beyond!",
            )
        elif master_key and "Keen Eye" in skills:
            messages = ("You unlock and open the hidden door with the Master Key!",)
        elif master_pick and "Keen Eye" in skills:
            _, kit_message = items.use_lockpick_kit(player, master=True)
            messages = ("You skillfully pick the hidden door's lock!", kit_message)
        else:
            return LockResult(
                ("You sense something is hidden here, but you lack the means to open it.",)
            )
        tile.detected = True
    elif master_key:
        messages = ("You unlock and open the door with the Master Key!",)
    elif master_pick:
        _, kit_message = items.use_lockpick_kit(player, master=True)
        messages = ("You skillfully pick the lock and open the door!", kit_message)
    elif player.inventory.get("Old Key"):
        if confirmed is None:
            return LockResult(needs_confirmation=True)
        if not confirmed:
            return LockResult(("The door remains locked.",))
        player.modify_inventory(player.inventory["Old Key"][0], subtract=True)
        messages = ("You unlock and open the door with an Old Key!",)
    else:
        return LockResult(
            (
                "The door is locked! You need an Old Key or Lockpick Kit with the Master Lockpick skill.",
            )
        )
    tile.locked = False
    tile.open = True
    tile.enter = True
    if not hidden:
        tile.blocked = None
    return LockResult(messages, changed=True)


def recover_open_chest(player, tile):
    """Return the one-time recovered lock message, or the ordinary opened notice."""
    if isinstance(tile, map_tiles.LockedChestRoom):
        lock = tile.recover_lock(player)
        if lock is not None:
            return LockResult((f"Recovered {lock.name} from the opened chest.",), changed=True)
    return LockResult(("This chest has already been opened.",))


def chest_mimic(player, tile, tile_type):
    """Resolve the persistent mimic roll and start its encounter, if required."""
    if getattr(tile, "open", False) or getattr(tile, "locked", False):
        return None
    locked = int("Locked" in tile_type)
    plus = int("ChestRoom2" in tile_type)
    funhouse = "FunhouseMimicChest" in tile_type
    outcome = getattr(tile, "mimic_outcome", None)
    if not funhouse and outcome is None:
        outcome = map_tiles.ordinary_chest_spawns_mimic(player, locked=locked, plus=plus)
        tile.mimic_outcome = outcome
    if not (funhouse or outcome):
        return None
    enemy = enemies.Mimic(
        4 if funhouse else player.location_z + locked + plus,
        player_level=player.player_level(),
        funhouse=funhouse,
    )
    enemy.anti_magic_active = player.anti_magic_active
    tile.enemy = enemy
    player.state = "fight"
    return enemy


@dataclass(frozen=True)
class ChestReward:
    """Loot staged for presentation, before the existing inventory grant."""

    item: items.Item | None
    label: str
    rare: bool = False

    def grant(self, player):
        """Grant the displayed reward using the existing inventory service."""
        if self.item is None:
            return ""
        if self.rare:
            player.modify_inventory(self.item, rare=True)
            return f"A shimmering {self.item.name} manifests as the Mimic dissolves!"
        player.modify_inventory(self.item)
        return f"Obtained {self.item.name}!"


def complete_chest(player, tile, tile_type, *, victory=False):
    """Open once, only after required mimic victory, and stage its exact rewards."""
    funhouse = "FunhouseMimicChest" in tile_type
    if (
        getattr(tile, "open", False)
        or getattr(tile, "locked", False)
        or not player.is_alive()
        or ((funhouse or getattr(tile, "mimic_outcome", False)) and not victory)
    ):
        return (), ()
    tile.open = True
    messages = ()
    if isinstance(tile, map_tiles.LockedChestRoom):
        lock = tile.recover_lock(player)
        if lock is not None:
            messages = (f"Recovered {lock.name} from the opened chest.",)
    if getattr(tile, "loot", None) is None:
        tile.generate_loot()
    reward = (
        ChestReward(tile.loot(), "Locked Chest" if "Locked" in tile_type else "Chest")
        if tile.loot
        else ChestReward(None, "Empty Chest")
    )
    rewards = (reward,)
    if funhouse:
        rewards += (ChestReward(items.JesterToken(), "Mimic Reward", rare=True),)
    return messages, rewards


def tile_entry_blocker(tile):
    """Return ordinary terrain/door blocking text, without mutating discovery."""
    if tile is None or not getattr(tile, "enter", True):
        if type(tile).__name__ == "OreVaultDoor" and getattr(tile, "locked", False):
            return "A solid wall blocks your path."
        return "You can't move that way."
    if "Door" in type(tile).__name__ and not getattr(tile, "open", False):
        if getattr(tile, "locked", False):
            return "A locked door blocks your path. (Press O to unlock)"
        if hasattr(tile, "open"):
            return "A closed door blocks your path. (Press O to open)"
    return ""


def sync_realm_effects(player):
    """Clear realm-only MP Lock outside Cambion."""
    if player.location_z != map_tiles.REALM_OF_CAMBION_LEVEL:
        player.anti_magic_active = False


def advance_position(player, dx, dy):
    """Commit an already validated forward step and reveal the destination."""
    player.previous_location = (player.location_x, player.location_y, player.location_z)
    player.location_x += dx
    player.location_y += dy
    sync_realm_effects(player)
    if hasattr(player, "record_step"):
        player.record_step()
    tile = player.world_dict.get((player.location_x, player.location_y, player.location_z))
    if tile:
        tile.visited = True
        tile.adjacent_visited(player)
    return tile


def trap_warning(tile, player, *, rng=gameplay_random):
    """Resolve one warning/disarm attempt through the existing trap rules."""
    return map_tiles.find_trap_warning(tile, player, rng=rng)


def walkable_stair_landing(tile):
    """Match the existing authored landing policy (never another stair or shut door)."""
    if tile is None or any(name in type(tile).__name__ for name in ("StairsUp", "StairsDown")):
        return False
    if not getattr(tile, "enter", True):
        return False
    if "Door" in type(tile).__name__:
        return not getattr(tile, "locked", False) and getattr(tile, "open", True)
    return True


def stair_landing(player, level, *, origin=None):
    """Return the adjacent arrival coordinate, without changing player or tiles."""
    x, y = origin[:2] if origin is not None else (player.location_x, player.location_y)
    facing = player.facing
    directions = ("north", "east", "south", "west")
    i = directions.index(facing)
    # Unique neighbors and the historical forward/right/left/back preference.
    for offset in (0, 1, -1, 2):
        dx, dy = DIRECTIONS[directions[(i + offset) % 4]]["move"]
        position = (x + dx, y + dy, level)
        if walkable_stair_landing(player.world_dict.get(position)):
            return position
    return x, y, level


def stair_destination(player, dz, *, origin=None):
    """Return the current stair/ladder destination, or None for an invalid command."""
    origin = (
        origin if origin is not None else (player.location_x, player.location_y, player.location_z)
    )
    tile = player.world_dict.get(origin)
    tile_type = type(tile).__name__
    suffix = "Up" if dz == -1 else "Down"
    if dz not in (-1, 1) or (
        f"Stairs{suffix}" not in tile_type and f"Ladder{suffix}" not in tile_type
    ):
        return None
    level = origin[2] + dz
    if f"Stairs{suffix}" in tile_type:
        return stair_landing(player, level, origin=origin)
    return origin[0], origin[1], level


def apply_stair_destination(player, destination):
    """Commit the shared landing and usage counter, preserving existing stair effects."""
    x, y, z = destination
    moved_adjacent = (x, y) != (player.location_x, player.location_y)
    player.location_x, player.location_y, player.location_z = destination
    sync_realm_effects(player)
    if hasattr(player, "record_stairs_used"):
        player.record_stairs_used()
    if moved_adjacent:
        tile = player.world_dict[(x, y, z)]
        tile.visited = True
        tile.adjacent_visited(player)


def check_hidden_cache(player):
    """Apply the existing Seeker mapping-cache rule on a real dungeon floor."""
    level = int(player.location_z)
    if dungeon_depth(level) != level:
        return ""
    progress = promotion_kits.level_mapping_progress(player, level)
    return class_rings.award_hidden_cache(player, level, progress)
