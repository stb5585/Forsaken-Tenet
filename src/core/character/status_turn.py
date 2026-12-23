"""Orchestrate the established owner-relative status tick sequence."""

from __future__ import annotations

from typing import Any

from . import status_tick_damage, status_tick_expiry, status_tick_recovery, status_tick_start
from .status_tick_contract import StatusTickHooks


def tick_effects(character: Any, hooks: StatusTickHooks) -> str:
    """Run one status tick, preserving early stops and subsequent tick ordering."""
    suspended = status_tick_start.tick_stasis(character)
    if suspended is not None:
        return suspended

    status_text, continue_ticking = status_tick_start.tick_opening(character, hooks)
    if not continue_ticking:
        return status_text

    status_text += status_tick_start.tick_prone_recovery(character, hooks)
    status_text += status_tick_damage.tick_poison(character, hooks)
    status_text += status_tick_damage.tick_dot(character, hooks)
    status_text += status_tick_damage.tick_afflictions(character, hooks)
    status_text += status_tick_damage.tick_hallowed_ground(character, hooks)
    status_text += status_tick_damage.tick_bleed(character, hooks)
    # Unlike opening hazards, periodic damage historically does not short-circuit
    # these later ticks. Preserve the ordering, including subsequent recovery.
    status_text += status_tick_expiry.tick_control_expiry(character, hooks)
    status_text += status_tick_expiry.tick_defenses(character, hooks)
    status_tick_expiry.tick_transient_timers(character)
    status_text += status_tick_recovery.tick_regeneration(character, hooks)
    status_text += status_tick_recovery.tick_power_up(character, hooks)
    return status_text
