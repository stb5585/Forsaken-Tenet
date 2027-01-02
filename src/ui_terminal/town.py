"""Town services for a living visitor in an isolated terminal playtest."""

from src.core import items, persistent_afflictions, thieves_guild, town_services
from src.core.classes import archdruid, demonologist, dragoon

from .character import equip_item, quantity_choice
from .progression import _vow_choice

PUBLIC_SHOPS = ("Blacksmith", "Alchemist", "Jeweler", "Magic Shop", "Thieves Guild")


def available_in_town(player):
    return player.in_town() and player.is_alive() and player.state == "normal"


def shopping(player, menu):
    """Only public counters; no hidden-shop/backroom access is invented."""
    if not available_in_town(player):
        menu.message("Town shops", "You must be in town.")
        return
    while True:
        index = menu.choose("Town shops", list(PUBLIC_SHOPS))
        if index is None:
            return
        shop = PUBLIC_SHOPS[index]
        shop_visit(player, menu, shop)


def shop_visit(player, menu, shop):
    if not available_in_town(player) or shop not in PUBLIC_SHOPS:
        return
    while True:
        options = ["Buy", "Sell"]
        if shop == "Blacksmith" and "Unobtainium" in player.special_inventory:
            options.append("Craft ultimate weapon")
        if shop == "Jeweler" and dragoon.can_craft_draconite_pendant(player):
            options.append("Craft Draconite Pendant")
        index = menu.choose(shop, options, body=(f"Gold {player.gold}",))
        if index is None:
            return
        action = options[index]
        if action == "Buy":
            buy(player, menu, shop)
        elif action == "Sell":
            sell(player, menu)
        elif action == "Craft ultimate weapon":
            options = items.ultimate_weapon_options_for(player)
            selected = menu.choose("Ultimate weapon", [name for name, _ in options])
            if (
                selected is not None
                and menu.choose(
                    f"Craft {options[selected][0]} using Unobtainium?", ["Cancel", "Craft"]
                )
                == 1
            ):
                _, message = town_services.craft_ultimate_weapon(player, options[selected][0])
                menu.message("Blacksmith", message)
        elif menu.choose("Craft Draconite Pendant?", ["Cancel", "Craft"]) == 1:
            _, message = dragoon.craft_draconite_pendant(player)
            menu.message("Jeweler", message)


def buy(player, menu, shop):
    if not available_in_town(player):
        return
    multiplier = (
        thieves_guild.DISCOUNT_MULTIPLIER
        if shop == "Thieves Guild" and thieves_guild.member(player)
        else 1.0
    )
    while True:
        groups = town_services.public_shop_groups(player, shop)
        rows = {
            name: town_services.buy_rows(player, catalog, multiplier=multiplier)
            for name, catalog in groups.items()
        }
        groups = [name for name, entries in rows.items() if entries]
        if not groups:
            menu.message(shop, "No eligible stock.")
            return
        idx = menu.choose(f"Buy - {shop}", groups, body=(f"Gold {player.gold}",))
        if idx is None:
            return
        group = groups[idx]
        catalog = rows[group]
        selected = menu.choose(
            group,
            [f"{name}: {price}g (own {owned})" for name, _, price, owned in catalog],
            body=(f"Gold {player.gold}",),
        )
        if selected is None:
            continue
        name, item, price, _ = catalog[selected]
        menu.message(name, str(item))
        quantity = quantity_choice(
            menu,
            f"Buy {name} ({price}g each)",
            town_services.purchase_limit(player, item, price),
            unit_price=price,
        )
        if quantity is None:
            continue
        success, message = town_services.purchase_item(player, item, quantity, price)
        menu.message(shop, message)
        if (
            success
            and items.equipment_slots_for_item(item, player)
            and menu.choose("Equip purchase now?", ["Keep in inventory", "Equip now"]) == 1
        ):
            equip_item(player, menu, player.inventory[name][-1])


def sell(player, menu):
    if not available_in_town(player):
        return
    while True:
        stacks = [(name, stack) for name, stack in town_services.sellable_inventory(player).items()]
        if not stacks:
            menu.message("Sell", "No items to sell.")
            return
        quotes = [town_services.sell_price(player, stack[0]) for _, stack in stacks]
        index = menu.choose(
            "Sell",
            [
                f"{name} x{len(stack)} | {price}g each"
                for (name, stack), price in zip(stacks, quotes)
            ],
        )
        if index is None:
            return
        name, stack = stacks[index]
        price = quotes[index]
        quantity = quantity_choice(menu, f"Sell {name}", len(stack), unit_price=price)
        if (
            quantity is not None
            and menu.choose(f"Sell {quantity}x {name} for {price * quantity}g?", ["Cancel", "Sell"])
            == 1
        ):
            _, message = town_services.sell_item(player, stack[0], quantity, price)
            menu.message("Sell", message)


def barracks(player, menu):
    """Visit the quartermaster and real storage; no quest reward is invented."""
    if not available_in_town(player):
        return
    granted = town_services.grant_milestone_storage_rewards(player)
    if granted:
        menu.message("Quartermaster", "Milestone supplies: " + ", ".join(granted))
    while True:
        index = menu.choose("Barracks locker", ["Store items", "Retrieve items", "Inspect locker"])
        if index is None:
            return
        if index == 2:
            menu.message(
                "Locker",
                "\n".join(f"{name} x{len(stack)}" for name, stack in player.storage.items())
                or "Empty",
            )
            continue
        retrieve = index == 1
        source = player.storage if retrieve else player.inventory
        names = [name for name, stack in source.items() if stack]
        selected = menu.choose(
            "Retrieve" if retrieve else "Store", [f"{name} x{len(source[name])}" for name in names]
        )
        if selected is None:
            continue
        name = names[selected]
        quantity = quantity_choice(
            menu,
            f"{'Retrieve' if retrieve else 'Store'} {name}",
            town_services.storage_limit(player, name, retrieve=retrieve),
        )
        if quantity is not None:
            _, message = town_services.transfer_storage(player, name, quantity, retrieve=retrieve)
            menu.message("Locker", message)


def church(player, menu):
    if not available_in_town(player):
        return
    while True:
        options = []
        if any(
            entry.get("active") for entry in persistent_afflictions.ensure_curses(player).values()
        ):
            options.append("Cure Curses")
        if town_services.legacy_vow_available(player):
            options.append("Swear Paladin Vow")
        if demonologist.is_demonologist(player):
            options.append("Hidden Crypt")
        if not options:
            menu.message(
                "Church of Elysia",
                "No available services. Campaign saving and quest dialogue are not ported.",
            )
            return
        index = menu.choose("Church of Elysia", options)
        if index is None:
            return
        if options[index] == "Cure Curses":
            if menu.choose("Cure active curses?", ["Cancel", "Cure"]) == 1:
                menu.message("Church", town_services.cure_church_curses(player))
        elif options[index] == "Swear Paladin Vow":
            choice = _vow_choice(menu)
            if choice:
                _, message = player.choose_paladin_vow(choice["vow"])
                menu.message("Church", message)
        else:
            crypt(player, menu)


def crypt(player, menu):
    if not available_in_town(player) or not demonologist.is_demonologist(player):
        return
    while True:
        unlocked = player.refresh_demonologist_contracts()
        state = player.demonologist_contracts
        options = ["Review Contracts"]
        if unlocked:
            options.append("Bind Patron")
        if demonologist.ring_can_awaken(player):
            options.append("Awaken Class Ring")
        index = menu.choose("Hidden Church Crypt", options)
        if index is None:
            return
        if options[index] == "Review Contracts":
            menu.message(
                "Contracts",
                f"Unlocked: {', '.join(unlocked) or 'None'}\nActive: {state.get('active_patron') or 'None'}",
            )
        elif options[index] == "Bind Patron":
            selected = menu.choose("Bind which patron?", unlocked)
            if (
                selected is not None
                and menu.choose(f"Bind {unlocked[selected]}?", ["Cancel", "Bind"]) == 1
            ):
                success = demonologist.bind_patron(player, unlocked[selected])
                menu.message(
                    "Contracts",
                    (
                        f"{unlocked[selected]} is now your active contract."
                        if success
                        else "Contract unavailable."
                    ),
                )
        elif menu.choose("Awaken Class Ring and seal your familiar?", ["Cancel", "Awaken"]) == 1:
            _, message = demonologist.awaken_ring(player)
            menu.message("Crypt", message)


def grove(player, menu):
    if not available_in_town(player) or not archdruid.grove_unlocked(player):
        return
    while True:
        state = player.ensure_archdruid_attunement()
        options = ["Review Balance"] + [
            affinity for affinity in archdruid.AFFINITIES if not state["aspects"][affinity]
        ]
        index = menu.choose("Ancient Grove", options)
        if index is None:
            return
        if index == 0:
            menu.message(
                "Balance",
                "\n".join(
                    f"{affinity}: {state['attunement'][affinity]}"
                    for affinity in archdruid.AFFINITIES
                )
                + f"\nAspects: {archdruid.aspect_summary(player)}",
            )
        else:
            affinity = options[index]
            if menu.choose(f"Perform {affinity} ritual?", ["Cancel", "Perform"]) == 1:
                _, message = town_services.perform_grove_ritual(player, affinity)
                menu.message("Ancient Grove", message)
