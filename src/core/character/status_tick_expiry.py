"""Control, defense, stat and transient timer expiration."""

from __future__ import annotations

from typing import Any

from .models import STUN_IMMUNITY_TURNS_AFTER_EXPIRY
from .status_tick_contract import StatusTickHooks


def tick_control_expiry(character: Any, hooks: StatusTickHooks) -> str:
    """Expire disabling effects and advance post-stun immunity."""
    status_text = ""
    for effect_name, expiry_message in (
        ("Cripple", f"{character.name}'s weapon arm recovers.\n"),
        ("Maim", f"{character.name} can use their main hand again.\n"),
    ):
        effect = character.physical_effects.get(effect_name)
        if effect is None or not effect.active or effect.duration < 0:
            continue
        effect.duration -= 1
        if not effect.duration:
            hooks.clear_effect(character, effect_name)
            status_text += expiry_message
    if character.status_effects["Blind"].active:
        character.status_effects["Blind"].duration -= 1
        if not character.status_effects["Blind"].duration:
            status_text += f"{character.name} regains sight and is no longer blind.\n"
            hooks.clear_effect(character, "Blind")
    if character.status_effects["Blind Rage"].active:
        character.status_effects["Blind Rage"].duration -= 1
        if not character.status_effects["Blind Rage"].duration:
            status_text += f"{character.name} calms down.\n"
            hooks.clear_effect(character, "Blind Rage")
    if character.status_effects["Hangover"].active:
        character.status_effects["Hangover"].duration -= 1
        if not character.status_effects["Hangover"].duration:
            status_text += f"{character.name} shakes off the hangover.\n"
            hooks.clear_effect(character, "Hangover")
    if (not character.status_effects["Stun"].active) and character.status_effects["Stun"].extra > 0:
        # Post-stun immunity countdown (stun-lock prevention).
        character.status_effects["Stun"].extra -= 1
    if character.status_effects["Stun"].active:
        character.status_effects["Stun"].duration -= 1
        if not character.status_effects["Stun"].duration:
            status_text += f"{character.name} is no longer stunned.\n"
            if character.status_effects["Stun"].active:
                character._emit_status_event(
                    character, "Stun", applied=False, source="Duration Expired"
                )
            character.status_effects["Stun"].active = False
            character.status_effects["Stun"].duration = 0
            character.status_effects["Stun"].extra = max(
                character.status_effects["Stun"].extra, STUN_IMMUNITY_TURNS_AFTER_EXPIRY
            )
    if character.status_effects["Sleep"].active:
        character.status_effects["Sleep"].duration -= 1
        if not character.status_effects["Sleep"].duration:
            status_text += f"{character.name} is no longer asleep.\n"
            hooks.clear_effect(character, "Sleep")
    fear = character.status_effects["Fear"]
    if fear.active and fear.duration > 0:
        fear.duration -= 1
        if not fear.duration:
            # Fear may have been inflicted by a turn-start hazard, after
            # the engine captured activity. Its last tick still costs this
            # opportunity, including fresh one-tick Fear from that hazard.
            character._fear_expired_this_turn = True
            status_text += f"{character.name}'s fear fades after costing this turn.\n"
            hooks.clear_effect(character, "Fear")
    if (
        character.status_effects["Silence"].active
        and character.status_effects["Silence"].duration > 0
    ):
        character.status_effects["Silence"].duration -= 1
        if not character.status_effects["Silence"].duration:
            status_text += f"{character.name} can speak again.\n"
            hooks.clear_effect(character, "Silence")
    if character.status_effects["Berserk"].active:
        character.status_effects["Berserk"].duration -= 1
        if not character.status_effects["Berserk"].duration:
            status_text += f"{character.name} has regained their composure.\n"
            hooks.clear_effect(character, "Berserk")
    if character.status_effects["Peaceful"].active:
        character.status_effects["Peaceful"].duration -= 1
        if not character.status_effects["Peaceful"].duration:
            status_text += f"{character.name}'s peaceful focus fades.\n"
            hooks.clear_effect(character, "Peaceful")
    return status_text


def tick_defenses(character: Any, hooks: StatusTickHooks) -> str:
    """Advance Defend, wards, resistances and stat effects."""
    status_text = ""
    if character.status_effects["Defend"].active:
        if (
            hooks.has_skill(character, "Defensive Regen")
            and character.health.current < character.health.max
        ):
            heal = max(1, int(character.health.max * 0.05))
            heal = min(heal, character.health.max - character.health.current)
            character.health.current += heal
            status_text += f"{character.name}'s defensive focus restores {heal} health.\n"
            status_text += hooks.record_defensive_regen(character, heal)
        character.status_effects["Defend"].duration -= 1
        if not character.status_effects["Defend"].duration:
            status_text += f"{character.name} lowers their guard.\n"
            hooks.clear_effect(character, "Defend")
    if character.status_effects["Steal Success"].active:
        character.status_effects["Steal Success"].duration -= 1
        if not character.status_effects["Steal Success"].duration:
            hooks.clear_effect(character, "Steal Success")
    if character.magic_effects["Reflect"].active:
        character.magic_effects["Reflect"].duration -= 1
        if not character.magic_effects["Reflect"].duration:
            status_text += f"{character.name} is no longer reflecting magic.\n"
            hooks.clear_effect(character, "Reflect")
    for element in ["Fire", "Ice", "Electric", "Water", "Earth", "Wind"]:
        effect_name = f"Resist {element}"
        if character.magic_effects[effect_name].active:
            character.magic_effects[effect_name].duration -= 1
            if not character.magic_effects[effect_name].duration:
                status_text += f"{character.name}'s {element.lower()} resistance fades.\n"
                hooks.clear_effect(character, effect_name)
    if character.magic_effects["Stone Skin"].active:
        character.magic_effects["Stone Skin"].duration -= 1
        if not character.magic_effects["Stone Skin"].duration:
            status_text += f"{character.name}'s stone skin crumbles away.\n"
            hooks.clear_effect(character, "Stone Skin")
    if character.magic_effects["Nature Shield"].active:
        character.magic_effects["Nature Shield"].duration -= 1
        if (
            character.magic_effects["Nature Shield"].extra <= 0
            or not character.magic_effects["Nature Shield"].duration
        ):
            status_text += f"{character.name}'s nature shield fades.\n"
            hooks.clear_effect(character, "Nature Shield")
    if character.magic_effects["Tree of Life"].active:
        heal = max(1, int(character.health.max * 0.33))
        heal = min(heal, character.health.max - character.health.current)
        character.health.current += heal
        status_text += f"Tree of Life restores {heal} health to {character.name}.\n"
        if heal > 0:
            character._emit_status_tick_event(
                character, "Tree of Life", heal, "healing", source="Tree of Life"
            )
        character.magic_effects["Tree of Life"].duration -= 1
        if not character.magic_effects["Tree of Life"].duration:
            status_text += f"{character.name} returns from the Tree of Life.\n"
            hooks.clear_effect(character, "Tree of Life")
    if character.magic_effects["Totem"].active:
        character.magic_effects["Totem"].duration -= 1
        if not character.magic_effects["Totem"].duration:
            status_text += f"{character.name}'s totem crumbles to dust.\n"
            hooks.clear_effect(character, "Totem")
    if character.magic_effects["Astral Shift"].active:
        character.magic_effects["Astral Shift"].duration -= 1
        if not character.magic_effects["Astral Shift"].duration:
            status_text += f"{character.name} fully returns from the astral plane.\n"
            hooks.clear_effect(character, "Astral Shift")
    for stat in ["Attack", "Defense", "Magic", "Magic Defense", "Speed"]:
        if character.stat_effects[stat].active:
            character.stat_effects[stat].duration -= 1
            if not character.stat_effects[stat].duration:
                hooks.clear_effect(character, stat)
    return status_text


def tick_transient_timers(character: Any) -> None:
    """Advance encounter-local attribute timers."""
    for attr in ("_guard_suppressed",):
        value = int(getattr(character, attr, 0) or 0)
        if value > 0:
            setattr(character, attr, max(0, value - 1))
    for attr in (
        "shadow_curtain_turns",
        "warlock_eclipse_turns",
        "mystical_vitality_turns",
        "demon_grease_turns",
        "soul_vessel_turns",
    ):
        value = int(getattr(character, attr, 0) or 0)
        if value > 0:
            setattr(character, attr, value - 1)
    for attr in ("_reavers_mark", "_riposte_line", "_brace_art"):
        state = getattr(character, attr, None)
        if isinstance(state, dict):
            state["turns"] = int(state.get("turns", 0) or 0) - 1
            if state["turns"] <= 0:
                try:
                    delattr(character, attr)
                except AttributeError:
                    pass
    soul_siphon = getattr(character, "soul_siphon", None)
    if isinstance(soul_siphon, dict):
        soul_siphon["turns"] = int(soul_siphon.get("turns", 0) or 0) - 1
        if soul_siphon["turns"] <= 0:
            delattr(character, "soul_siphon")
