"""Character workspace backed by the shared inventory and class services."""

from src.core import character_management, items
from src.core.abilities.descriptions import described_selection_text
from src.core.classes import ability_mechanics, promotion_kits


def quantity_choice(menu, title, limit, *, unit_price=None):
    """Select a bounded positive quantity, with total visible before commitment."""
    if limit <= 0:
        menu.message(title, "No quantity available.")
        return None
    # Storage is unbounded; the usual inventory maximum is 99. Avoid menus
    # with thousands of rows when a copied locker has accumulated supplies.
    value = 1
    while True:
        price = f" | Total {value * unit_price}g" if unit_price is not None else ""
        options = [
            f"Confirm {value}{price}",
            "Increase by 1",
            "Decrease by 1",
            "Increase by 10",
            "Decrease by 10",
            "Maximum",
            "Minimum",
            "Cancel",
        ]
        selected = menu.choose(title, options, body=(f"Quantity {value}/{limit}",))
        if selected is None or selected == 7:
            return None
        if selected == 0:
            return value
        value = min(
            limit,
            max(
                1,
                {1: value + 1, 2: value - 1, 3: value + 10, 4: value - 10, 5: limit, 6: 1}[
                    selected
                ],
            ),
        )


def equip_item(player, menu, item=None):
    candidates = (
        [item] if item is not None else [stack[0] for stack in player.inventory.values() if stack]
    )
    choices = [
        (slot, entry)
        for entry in candidates
        for slot in items.equipment_slots_for_item(entry, player)
    ]
    if not choices:
        menu.message("Equipment", "No equipable inventory items.")
        return
    index = menu.choose("Equip item", [f"{entry.name} -> {slot}" for slot, entry in choices])
    if index is None:
        return
    slot, item = choices[index]
    menu.message(item.name, f"{item}\n\n{player.equip_diff(item, slot)}")
    if (
        menu.choose(
            f"Equip {item.name} in {slot}?",
            ["Cancel", "Equip"],
            body=(f"Current: {player.equipment[slot].name}",),
        )
        == 1
    ):
        result = player.equip(slot, item)
        menu.message(
            "Equipment", f"Equipped {item.name}." if result else "Equipment rejected by the core."
        )


def equipment(player, menu):
    slots = list(player.equipment)
    while True:
        index = menu.choose(
            "Equipment", [f"{slot}: {player.equipment[slot].name}" for slot in slots]
        )
        if index is None:
            return
        slot = slots[index]
        item = player.equipment[slot]
        options = ["Inspect", "Change equipment"]
        if not getattr(item, "unequip", False):
            options.append("Unequip")
        action = menu.choose(slot, options)
        if action == 0:
            menu.message(item.name, str(item))
        elif action == 1:
            choices = [
                stack[0]
                for stack in player.inventory.values()
                if stack and slot in items.equipment_slots_for_item(stack[0], player)
            ]
            index = menu.choose(f"Choose {slot}", [entry.name for entry in choices])
            if index is None:
                continue
            chosen = choices[index]
            menu.message(chosen.name, f"{chosen}\n\n{player.equip_diff(chosen, slot)}")
            if menu.choose(f"Equip {chosen.name}?", ["Cancel", "Equip"]) == 1:
                ok = player.equip(slot, chosen)
                menu.message(
                    "Equipment",
                    f"Equipped {chosen.name}." if ok else "Equipment rejected by the core.",
                )
        elif action is not None and options[action] == "Unequip":
            if menu.choose(f"Unequip {item.name}?", ["Cancel", "Unequip"]) == 1:
                _, message = character_management.remove_equipped_item(player, slot)
                menu.message("Equipment", message)


def inventory(player, menu, *, allow_travel=True):
    """Inspect normal and key inventory; use, equip or discard carried items."""
    while True:
        stacks = [(name, stack) for name, stack in sorted(player.inventory.items()) if stack]
        options = [f"{name} x{len(stack)}" for name, stack in stacks] + ["Key and special items"]
        index = menu.choose(
            "Inventory",
            options,
            body=(f"Weight {player.current_weight()}/{player.max_weight()} | Gold {player.gold}",),
        )
        if index is None:
            return
        if index == len(stacks):
            menu.message(
                "Key and special items (read-only)",
                "\n".join(
                    f"{name} x{len(stack)}" for name, stack in player.special_inventory.items()
                )
                or "None",
            )
            continue
        name, stack = stacks[index]
        item = stack[0]
        actions = ["Inspect"]
        if items.equipment_slots_for_item(item, player):
            actions.append("Equip")
        if character_management.inventory_item_is_usable(item) and (
            allow_travel or item.name != "Sanctuary Scroll"
        ):
            actions.append("Use")
        actions.append("Discard")
        action = menu.choose(name, actions)
        if action is None:
            continue
        if actions[action] == "Inspect":
            menu.message(name, str(item))
        elif actions[action] == "Equip":
            equip_item(player, menu, item)
        elif actions[action] == "Use":
            if menu.choose(f"Use {name}?", ["Cancel", "Use"]) == 1:
                before = player.in_town()
                menu.message(name, character_management.use_inventory_item(player, item))
                if not before and player.in_town():
                    return  # Let the session process authentic town recovery.
        else:
            qty = quantity_choice(menu, f"Discard {name}", len(stack))
            if (
                qty is not None
                and menu.choose(f"Permanently discard {qty}x {name}?", ["Cancel", "Discard"]) == 1
            ):
                _, message = character_management.discard_inventory_item(player, name, qty)
                menu.message("Inventory", message)


def abilities(player, menu):
    """Inspect learned techniques without making up a cast or spending resources."""
    entries = [
        ability
        for category in ("Spells", "Skills")
        for ability in player.spellbook.get(category, {}).values()
    ]
    index = menu.choose("Learned abilities", [entry.name for entry in entries])
    if index is None:
        return
    ability = entries[index]
    menu.message(ability.name, described_selection_text(player, ability))


def companion_roster(player, menu):
    """Inspect actual familiar/summon resources and manage the tamed roster."""
    while True:
        state = ability_mechanics.snapshot_tamed_companion(player)
        roster = state.get("companions", [])
        entries = [
            f"{ability_mechanics.tamed_companion_display_name(entry)}"
            + (" [Active]" if index == state.get("active_index") else "")
            for index, entry in enumerate(roster)
        ]
        entities = []
        familiar = getattr(player, "familiar", None)
        if familiar is not None and getattr(familiar, "spec", None) != "Tamed":
            entities.append(familiar)
        entities.extend(player.summons.values())
        options = entries + [
            f"{entity.name} (HP {entity.health.current}/{entity.health.max})" for entity in entities
        ]
        if not options:
            menu.message("Companions", "No companions or summons.")
            return
        index = menu.choose("Companions", options)
        if index is None:
            return
        if index >= len(roster):
            entity = entities[index - len(roster)]
            menu.message(
                entity.name,
                f"{entity.inspect()}\nHP {entity.health.current}/{entity.health.max} | MP {entity.mana.current}/{entity.mana.max}",
            )
            continue
        entry = roster[index]
        name = ability_mechanics.tamed_companion_display_name(entry)
        action = menu.choose(name, ["Inspect", "Activate", "Rename", "Release"])
        if action == 0:
            resources = entry.get("resources", {})
            resource_rows = [
                f"{label} {resource['current']}/{resource['max']}"
                for key, label in (("health", "HP"), ("mana", "MP"))
                if (resource := resources.get(key))
            ]
            menu.message(
                name,
                f"{entry.get('species', entry.get('name'))}\n"
                f"{' | '.join(resource_rows) or 'HP/MP fully recovered'}\n"
                f"Bond: {promotion_kits.companion_bond_rank(entry.get('bond', 0))}\n"
                f"{ability_mechanics.tamed_special_description(entry.get('special_ability'))}",
            )
        elif action == 1:
            menu.message(name, ability_mechanics.activate_tamed_companion(player, index))
        elif action == 2:
            nickname = menu.text("Companion name", default=entry.get("custom_name") or "")
            if nickname is not None:
                ability_mechanics.rename_tamed_companion(player, nickname, index)
        elif action == 3 and menu.choose(f"Release {name}?", ["Cancel", "Release"]) == 1:
            menu.message(name, ability_mechanics.release_tamed_companion(player, index))


def jump_modifications(player, menu):
    jump = player.spellbook.get("Skills", {}).get("Jump")
    if not callable(getattr(jump, "set_modification", None)):
        menu.message("Jump modifications", "Jump not learned.")
        return
    while True:
        names = list(jump.get_unlocked_modifications())
        index = menu.choose(
            "Jump modifications",
            [f"{name} [{'Active' if jump.modifications[name] else 'Inactive'}]" for name in names],
            body=(f"Active {jump.get_active_count()}/{jump.get_max_active_modifications(player)}",),
        )
        if index is None:
            return
        name = names[index]
        success, message = jump.set_modification(name, not jump.modifications[name], player)
        menu.message(
            "Jump modifications",
            message
            or (
                f"{name}: {'Active' if jump.modifications[name] else 'Inactive'}"
                if success
                else "Modification rejected."
            ),
        )
