"""Drive the shared battle lifecycle from an interactive text selector."""

from dataclasses import dataclass

from src.core.combat.action_interface import (
    combat_interface_snapshot,
    combat_item_is_usable,
    learned_action_presentations,
)
from src.core.combat.battle_engine import BattleEngine
from src.core.combat.targeting import TargetScope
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
# These choices require a second frontend-specific selection that is not yet ported.
DEFERRED_SKILLS = {"Weapon Swap", "Call Contract", "Slot Machine"}
DEFERRED_SPELLS = {"Teleport", "Set Teleport"}


def actions_for(engine):
    """Adapt the engine's available commands and learned ability catalog, not rules."""
    actor = engine.attacker
    commands = set(engine.available_actions)
    result = [MenuAction(command, command) for command in DIRECT_COMMANDS if command in commands]
    for action in learned_action_presentations(actor, engine=engine):
        if action.engine_action not in commands:
            continue
        book = "Spells" if action.engine_action == "Cast Spell" else "Skills"
        ability = actor.spellbook[book][action.choice]
        deferred = (
            action.choice in (DEFERRED_SPELLS if book == "Spells" else DEFERRED_SKILLS)
            or bool(
                getattr(ability, "category", "")
                and getattr(getattr(actor, "cls", None), "name", "") == "Thaumaturgist"
            )
            or (getattr(ability, "subtyp", None) == "Movement" and action.choice != "Volitation")
        )
        reason = (
            "Additional selection not ported"
            if deferred
            else ((action.availability.reason or "Unavailable") if not action.enabled else "")
        )
        result.append(MenuAction(action.display_name, action.engine_action, action.choice, reason))
    if "Use Item" in commands:
        result.extend(
            MenuAction(f"Item: {name} ({len(stack)})", "Use Item", name)
            for name, stack in actor.inventory.items()
            if stack and combat_item_is_usable(stack[0])
        )
    if "Summon" in commands:
        result.extend(
            MenuAction(f"Summon: {name}", "Summon", name) for name in engine.player.summons
        )
    if "Transform" in commands:
        result.extend(
            MenuAction(f"Transform: {form}", "Transform", form)
            for form in engine.player.available_transform_forms()
        )
    return result


def _combat_body(engine, messages):
    """Give the tester resources, stable target labels and recent engine results."""
    actor = engine.attacker
    player = engine.player
    snapshot = combat_interface_snapshot(engine, player)
    rows = [
        f"{player.name} | HP {player.health.current}/{player.health.max} MP {player.mana.current}/{player.mana.max}",
        f"Turn {engine.total_started_actor_turns} | Acting: {actor.name}",
    ]
    for member in engine.encounter.members:
        if member.resolution:
            rows.append(f"{member.display_label}: {member.resolution.value}")
            continue
        if not is_revealed_to(actor, member.enemy):
            rows.append("Concealed opponent")
            continue
        target = member.enemy
        # This is explicitly a developer inspector, not a player-facing parity HUD.
        rows.append(f"{member.display_label}: HP {target.health.current}/{target.health.max}")
    rows.extend(f"{entry.label}: {entry.state_text}" for entry in snapshot.resources)
    deferred = (
        set(engine.available_actions)
        - set(DIRECT_COMMANDS)
        - {"Cast Spell", "Use Skill", "Use Item", "Summon", "Transform"}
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
        labels += ["Read combat log", "Abandon playtest (discard progress)"]
        selected = menu.choose(
            "Combat - choose action", labels, body=_combat_body(engine, messages)
        )
        if selected is None or selected == len(actions) + 1:
            if menu.choose("Discard this entire playtest?", ["Keep playing", "Discard"]) == 1:
                raise AbandonPlaytest
            continue
        if selected == len(actions):
            menu.message("Combat log", "\n".join(messages))
            continue
        action = actions[selected]
        if action.disabled_reason:
            menu.message("Unavailable", action.disabled_reason)
            continue
        if (
            engine.target_scope_for_action(action.command, action.choice)
            == TargetScope.SINGLE_OPPONENT
        ):
            living = engine.encounter.living_members
            if len(living) > 1:
                index = menu.choose(
                    "Choose opponent",
                    [
                        (
                            member.display_label
                            if is_revealed_to(engine.attacker, member.enemy)
                            else "Concealed opponent"
                        )
                        for member in living
                    ],
                )
                if index is None:
                    continue
                engine.set_focus_target(living[index].combatant_id)
        return engine.prepare_intent(action.command, action.choice)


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
                    if forced:
                        intent = forced.intent
                        assert intent is not None
                    elif engine.is_player_turn():
                        intent = _select_intent(engine, menu, messages)
                    else:
                        intent = engine.prepare_intent(*engine.get_enemy_action())
                    result = engine.execute_intent(intent)
                    record(result.message)
                    if result.committed:
                        break
                    if forced or not engine.is_player_turn():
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
    if outcome.result == "defeat":
        record(getattr(player, "last_death_message", ""))
    # The exploration caller restores a live fixed guard after escape, if applicable.
    tile.enemy = None
    player.state = "normal"
    menu.message(f"Combat result: {outcome.result}", "\n".join(messages))
    return outcome
