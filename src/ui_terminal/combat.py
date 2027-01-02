"""Drive the shared battle lifecycle from an interactive text selector."""

from dataclasses import dataclass

from src.core import companions
from src.core.classes import ability_mechanics, astromancer, bard, demonologist, promotion_kits
from src.core.combat.action_interface import (
    combat_interface_snapshot,
    combat_item_is_usable,
    combat_skill_is_selectable,
    combat_spell_is_selectable,
    contract_terms,
    inscribed_scroll_choices,
    learned_action_presentations,
    living_summon_names,
    spell_theft_choices,
)
from src.core.combat.battle_engine import STOLEN_SCROLL_CHOICE_PREFIX, BattleEngine
from src.core.combat.targeting import ActionIntent, TargetScope
from src.core.combat.visibility import is_revealed_to


class AbandonPlaytest(Exception):
    """Discard the entire in-memory session, never settle an unfinished combat."""


@dataclass(frozen=True)
class MenuAction:
    """Presentation of a core command and its optional choice."""

    label: str
    command: str
    choice: str | None = None
    disabled_reason: str = ""


DIRECT_COMMANDS = (
    "Attack",
    "Defend",
    "Flee",
    "Pickup Weapon",
    "Cancel Charge",
    "Recall",
    "Tame",
    "Dismiss Form",
    "Untransform",
)
SPECIAL_COMMANDS = ("Runic Boost", "Steal As Well", "Companion", "Repertoire", "Support")


@dataclass(frozen=True)
class SelectedAction:
    """Selection data staged until the engine is asked to commit the turn."""

    intent: ActionIntent
    support: bool = False
    weapon: object | None = None
    contract: str | None = None


def _item_actions(actor, *, support_only=False):
    return [
        MenuAction(f"Item: {name} ({len(stack)})", "Use Item", name)
        for name, stack in actor.inventory.items()
        if stack and combat_item_is_usable(stack[0], support_only=support_only)
    ]


def _learned_actions(actor, commands, engine, *, allowed_names=None):
    result = []
    for action in learned_action_presentations(actor, engine=engine):
        if action.engine_action not in commands:
            continue
        book = "Spells" if action.engine_action == "Cast Spell" else "Skills"
        ability = actor.spellbook[book][action.choice]
        if allowed_names is not None and action.choice not in allowed_names:
            continue
        if book == "Spells" and not combat_spell_is_selectable(action.choice, ability):
            continue
        if book == "Skills":
            if action.choice in {
                "Tame",
                "Transform",
                "Steal As Well",
                *ability_mechanics.BEAST_COMPANION_COMMANDS,
            }:
                continue  # These have canonical system commands.
            if not promotion_kits.combat_skill_visible(actor, ability):
                continue
            if getattr(actor, "tunnel", False) and action.choice != "Surface":
                continue
        reason = (action.availability.reason or "Unavailable") if not action.enabled else ""
        if (
            book == "Skills"
            and not reason
            and not combat_skill_is_selectable(
                actor,
                ability,
                getattr(engine, "defender", None),
                is_resolve_skill=BattleEngine._skill_uses_resolve(ability),
            )
        ):
            reason = "Skill requirements are not met"
        result.append(MenuAction(action.display_name, action.engine_action, action.choice, reason))
    return result


def actions_for(engine):
    """Adapt the engine commands, active learned abilities and special selectors."""
    actor = engine.attacker
    commands = set(engine.available_actions)
    result = [MenuAction(command, command) for command in DIRECT_COMMANDS if command in commands]
    result.extend(_learned_actions(actor, commands, engine))
    if "Cast Spell" in commands:
        result.extend(
            MenuAction(f"Scroll: {name}", "Cast Spell", STOLEN_SCROLL_CHOICE_PREFIX + name)
            for name in inscribed_scroll_choices(actor)
        )
    if "Use Item" in commands:
        result.extend(_item_actions(actor))
    if "Summon" in commands:
        result.extend(
            MenuAction(f"Summon: {name}", "Summon", name)
            for name in living_summon_names(engine.player)
        )
    if "Transform" in commands:
        result.extend(
            MenuAction(f"Transform: {form}", "Transform", form)
            for form in engine.player.available_transform_forms()
        )
    result.extend(
        MenuAction(command, command) for command in SPECIAL_COMMANDS if command in commands
    )
    return result


def _choose_option(menu, title, options, *, labels=None):
    """Choose an authored option without silently taking a default on cancellation."""
    if not options:
        menu.message(title, "No options available.")
        return None
    index = menu.choose(title, labels if labels is not None else list(options))
    return options[index] if index is not None else None


def _support_action(engine, menu):
    actor = engine.player
    commands = set(engine.summoner_support_actions())
    actions = _learned_actions(
        actor, commands, engine, allowed_names=engine.summoner_support_skill_names()
    )
    if "Use Item" in commands:
        actions.extend(_item_actions(actor, support_only=True))
    if "Recall" in commands:
        actions.append(MenuAction("Recall", "Recall"))
    choice = _choose_option(
        menu,
        "Xenid support",
        actions,
        labels=[
            a.label + (f" [{a.disabled_reason}]" if a.disabled_reason else "") for a in actions
        ],
    )
    if choice and choice.disabled_reason:
        menu.message("Unavailable", choice.disabled_reason)
        return None
    return choice


def _special_choice(engine, menu, action):
    actor = engine.attacker
    command = action.command
    if command == "Runic Boost":
        return _choose_option(menu, command, astromancer.boostable_spells(actor))
    if command == "Steal As Well":
        return _choose_option(menu, command, spell_theft_choices(actor))
    if command == "Companion":
        return _choose_option(
            menu, command, ability_mechanics.available_beast_companion_commands(actor)
        )
    if command == "Repertoire":
        songs = bard.mastered_repertoire_songs(actor)
        return _choose_option(
            menu,
            command,
            songs,
            labels=[f"{song} ({bard.REPERTOIRE_MP_COSTS[song]} MP)" for song in songs],
        )
    return action.choice


def _select_target(engine, menu, actor, command, choice, *, support=False):
    """Choose a visible opponent and use the engine's stable focus/intent contract."""
    if support:
        scope = engine.target_scope_for_action(command, choice, actor=actor)
    else:
        scope = engine.target_scope_for_action(command, choice)
    if scope != TargetScope.SINGLE_OPPONENT:
        return True, getattr(engine, "defender", None)
    living = engine.encounter.living_members
    visible = [member for member in living if is_revealed_to(actor, member.enemy)]
    if not visible:
        menu.message("Unavailable", "No revealed opponent can be targeted.")
        return False, None
    if len(visible) > 1:
        selected = menu.choose("Choose opponent", [member.display_label for member in visible])
        if selected is None:
            return False, None
        target = visible[selected]
    else:
        target = visible[0]
    engine.set_focus_target(target.combatant_id)
    return True, target.enemy


def _select_secondary(actor, target, menu, command, choice):
    """Stage secondary parameters or permanently confirm a previously unbound Calling."""
    weapon = contract = None
    if command == "Use Skill" and choice == "Weapon Swap":
        skill = actor.spellbook["Skills"][choice]
        weapons = skill.available_weapons(actor)
        weapon = _choose_option(menu, "Select weapon", weapons, labels=[w.name for w in weapons])
        if weapon is None:
            return None
    elif command == "Use Skill" and choice == "Call Contract":
        contract = _choose_option(menu, "Ask fiend", demonologist.available_intents(actor))
        if contract is None:
            return None
        quote = demonologist.quote_contract(actor, target, contract)
        if not quote.get("ok") or not demonologist.can_pay_quote(actor, quote):
            menu.message("Contract refused", quote.get("reason") or "You cannot pay that price.")
            return None
        # Read the full quote in a scrollable report, even on a short SSH pane.
        menu.message("Contract terms", "\n".join(contract_terms(quote)))
        if menu.choose("Accept contract?", ["Refuse", "Accept"]) != 1:
            return None
    elif command == "Cast Spell":
        spell = actor.spellbook.get("Spells", {}).get(choice)
        category = getattr(spell, "category", "")
        if (
            category
            and getattr(getattr(actor, "cls", None), "name", "") == "Thaumaturgist"
            and not companions.chosen_xenid(actor, category)
        ):
            name = _choose_option(
                menu, f"Choose {category} Xenid", companions.XENID_PAIRS.get(category, ())
            )
            if name is None or menu.choose(f"Permanently bind {name}?", ["Cancel", "Bind"]) != 1:
                return None
            success, message = companions.choose_xenid(actor, category, name)
            menu.message("Calling", message)
            if not success:
                return None
    return weapon, contract


def execute_selection(engine, selection):
    """Use the real intent/support APIs and clear legacy transient parameters on every exit."""
    actor = engine.player if selection.support else engine.attacker
    intent = selection.intent
    skill = (
        actor.spellbook.get("Skills", {}).get(intent.choice)
        if intent.engine_action == "Use Skill"
        else None
    )
    if selection.weapon is not None:
        skill.selected_weapon = selection.weapon
    if selection.contract is not None:
        skill.pending_intent = selection.contract
    try:
        if selection.support:
            return engine.execute_summoner_support_action(intent.engine_action, intent.choice)
        return engine.execute_intent(intent)
    finally:
        if selection.weapon is not None:
            skill.selected_weapon = None
        if selection.contract is not None:
            skill.pending_intent = None


def _combat_body(engine, messages):
    """Give the tester resources, stable target labels and recent engine results."""
    actor = engine.attacker
    player = engine.player
    snapshot = combat_interface_snapshot(engine, player)
    rows = [
        f"{player.name} | HP {player.health.current}/{player.health.max} MP {player.mana.current}/{player.mana.max}",
        f"Turn {engine.total_started_actor_turns} | Acting: {actor.name}",
    ]
    if actor is not player:
        rows.append(
            f"{actor.name} | HP {actor.health.current}/{actor.health.max} MP {actor.mana.current}/{actor.mana.max}"
        )
    for member in engine.encounter.members:
        if member.resolution:
            rows.append(f"{member.display_label}: {member.resolution.value}")
            continue
        if not is_revealed_to(actor, member.enemy):
            rows.append("Concealed opponent")
            continue
        target = member.enemy
        # This is explicitly a developer inspector, not a player-facing parity HUD.
        focus = (
            " [Focus]"
            if len(engine.encounter.members) > 1 and member.combatant_id == engine.focus_target_id
            else ""
        )
        rows.append(
            f"{member.display_label}{focus}: HP {target.health.current}/{target.health.max}"
        )
    rows.extend(f"{entry.label}: {entry.state_text}" for entry in snapshot.resources)
    deferred = (
        set(engine.available_actions)
        - set(DIRECT_COMMANDS)
        - {*SPECIAL_COMMANDS, "Cast Spell", "Use Skill", "Use Item", "Summon", "Transform"}
    )
    if deferred:
        rows.append("Additional selectors not ported: " + ", ".join(sorted(deferred)))
    rows.extend(messages[-3:])
    return rows


def _select_intent(engine, menu, messages):
    """Wait until a human submits one legal-target intent or discards the session."""
    while True:
        actions = actions_for(engine)
        labels = [
            action.label + (f" [{action.disabled_reason}]" if action.disabled_reason else "")
            for action in actions
        ]
        focus_options = [
            member
            for member in engine.encounter.living_members
            if is_revealed_to(engine.attacker, member.enemy)
        ]
        can_focus = len(focus_options) > 1
        if can_focus:
            labels.append("Focus opponent (no turn)")
        log_index = len(labels)
        labels += ["Read combat log", "Abandon playtest (discard progress)"]
        selected = menu.choose(
            "Combat - choose action", labels, body=_combat_body(engine, messages)
        )
        if selected is None or selected == log_index + 1:
            if menu.choose("Discard this entire playtest?", ["Keep playing", "Discard"]) == 1:
                raise AbandonPlaytest
            continue
        if selected == log_index:
            menu.message("Combat log", "\n".join(messages))
            continue
        if can_focus and selected == len(actions):
            index = menu.choose(
                "Focus opponent", [member.display_label for member in focus_options]
            )
            if index is not None:
                engine.set_focus_target(focus_options[index].combatant_id)
            continue
        action = actions[selected]
        if action.disabled_reason:
            menu.message("Unavailable", action.disabled_reason)
            continue
        support = action.command == "Support"
        if support:
            action = _support_action(engine, menu)
            if action is None:
                continue
        actor = engine.player if support else engine.attacker
        choice = _special_choice(engine, menu, action)
        if action.command in SPECIAL_COMMANDS and choice is None:
            continue
        proceed, target = _select_target(
            engine, menu, actor, action.command, choice, support=support
        )
        if not proceed:
            continue
        secondary = _select_secondary(actor, target, menu, action.command, choice)
        if secondary is None:
            continue
        weapon, contract = secondary
        # Owner support prepares its intent with the correct actor inside the engine.
        intent = (
            ActionIntent(action_id=action.command, choice=choice)
            if support
            else engine.prepare_intent(action.command, choice)
        )
        return SelectedAction(intent, support, weapon, contract)


def run_combat(player, tile, menu, *, game=None):
    """Play one real encounter; cancellation throws away the whole session."""
    enemy = tile.enemy
    if enemy is None:
        raise ValueError("Combat requires an existing tile enemy")
    encounter = getattr(enemy, "_runtime_combat_encounter", None)
    engine = BattleEngine(
        player,
        tile=tile,
        game=game,
        **({"encounter": encounter} if encounter is not None else {"enemy": enemy}),
    )
    engine.start_battle()
    messages = []

    def record(message):
        messages.extend(line for line in str(message or "").splitlines() if line.strip())

    while engine.battle_continues():
        pre = engine.pre_turn()
        record(pre.effects_text)
        if not pre.can_act:
            record(pre.inactive_reason)
        elif engine.battle_continues():
            forced = engine.get_forced_action()
            if forced and forced.cancelled:
                record(forced.cancel_message)
            else:
                while True:
                    player_turn = engine.is_player_turn()
                    if forced:
                        intent = forced.intent
                        assert intent is not None
                    elif engine.is_player_turn():
                        selection = _select_intent(engine, menu, messages)
                        result = execute_selection(engine, selection)
                        intent = None
                    else:
                        intent = engine.prepare_intent(*engine.get_enemy_action())
                    if intent is not None:
                        result = engine.execute_intent(intent)
                    record(result.message)
                    if result.committed:
                        break
                    if forced or not player_turn:
                        # Do not rerun pre_turn/status effects or substitute an AI action.
                        menu.message(
                            "Engine action rejected; session discarded", "\n".join(messages)
                        )
                        raise AbandonPlaytest
        if not engine.flee:
            record(engine.companion_turn())
            for message in engine.post_turn().messages:
                record(message)
        if engine.battle_continues():
            engine.swap_turns()
    outcome = engine.end_battle()
    record(outcome.message)
    if any(getattr(member.enemy, "tamed_by_player", False) for member in engine.encounter.members):
        nickname = menu.text("Name tamed companion (optional)", default="")
        if nickname:
            ability_mechanics.rename_tamed_companion(player, nickname)
    if outcome.result == "defeat":
        record(getattr(player, "last_death_message", ""))
    # The exploration caller restores a live fixed guard after escape, if applicable.
    tile.enemy = None
    player.state = "normal"
    menu.message(f"Combat result: {outcome.result}", "\n".join(messages))
    return outcome
