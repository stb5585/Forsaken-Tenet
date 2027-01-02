"""Shared inventory workspace operations over the current player model."""

from . import items


def inventory_item_is_usable(item):
    """Items offered by the out-of-combat inventory workspace."""
    return getattr(item, "subtyp", None) in {
        "Health",
        "Mana",
        "Elixir",
        "Stat",
        "Crossbow Bolts",
    } or getattr(item, "name", "") in {"Sanctuary Scroll", "Water Bladder"}


def use_inventory_item(player, item):
    """Use a carried item through its existing effect and consumption method."""
    if not inventory_item_is_usable(item) or not player.inventory.get(item.name):
        return "That item is not available for use."
    return player.inventory[item.name][0].use(player)


def discard_inventory_item(player, name, quantity=1):
    """Discard only an owned quantity, preserving access and weight accounting."""
    stack = player.inventory.get(name, ())
    if not 0 < quantity <= len(stack):
        return False, "That quantity is not available to discard."
    player.modify_inventory(stack[0], num=quantity, subtract=True)
    return True, f"Discarded {quantity}x {name}."


def remove_equipped_item(player, slot):
    """Unequip through Player.equip, respecting transformations and capacity."""
    equipped = player.equipment.get(slot)
    if equipped is None or getattr(equipped, "unequip", False):
        return False, "That slot is already empty."
    if len(player.inventory.get(equipped.name, ())) >= 99:
        return False, f"No inventory room for {equipped.name}."
    if not player.equip(slot, items.remove_equipment(slot)):
        return False, "Equipment cannot be changed right now."
    return True, f"Unequipped {equipped.name}."
