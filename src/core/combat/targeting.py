"""Targeting contracts shared by abilities and the battle engine."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

# Re-export the single actor-relative contract for existing combat imports.
from ..contracts.targeting import TargetLossPolicy as TargetLossPolicy
from ..contracts.targeting import TargetScope as TargetScope

_ACTION_IDS = {
    "Attack": "system.attack",
    "Defend": "system.defend",
    "Flee": "system.flee",
    "Nothing": "system.wait",
    "Cancel Charge": "system.cancel_charge",
    "Pickup Weapon": "system.pickup_weapon",
    "Cast Spell": "ability.cast",
    "Use Skill": "ability.use",
    "Use Item": "item.use",
    "Summon": "companion.summon",
    "Recall": "companion.recall",
    "Support": "companion.support",
    "Companion": "companion.command",
    "Repertoire": "class.repertoire",
    "Totem": "class.totem",
    "Transform": "class.transform",
    "Untransform": "class.untransform",
    "Dismiss Form": "class.dismiss_form",
    "Runic Boost": "class.runic_boost",
    "Tame": "class.tame",
    "Steal As Well": "class.steal_as_well",
}
_ENGINE_ACTIONS = {action_id: command for command, action_id in _ACTION_IDS.items()}


class ActionValidationCode(str, Enum):
    """Machine-readable reason an action intent was rejected."""

    MISSING_TARGET = "missing_target"
    UNKNOWN_TARGET = "unknown_target"
    UNAVAILABLE_TARGET = "dead_or_resolved_target"
    WRONG_TARGET_COUNT = "wrong_target_count"
    WRONG_TARGET_SCOPE = "wrong_target_scope"
    ENEMY_AREA_UNSUPPORTED = "enemy_area_unsupported"
    CONCEALED_TARGET = "concealed_target"
    CHARGE_NOT_READY = "charge_not_ready"
    CHARGE_PENDING = "charge_pending"
    NO_CHARGE_TO_CANCEL = "no_charge_to_cancel"
    FORCED_ACTION_REQUIRED = "forced_action_required"


@dataclass(frozen=True)
class ActionIntent:
    """Immutable ID-based action request; the engine owns the actor."""

    action_id: str
    choice: str | None = None
    target_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.action_id:
            raise ValueError("action_id must not be empty")
        object.__setattr__(self, "action_id", _ACTION_IDS.get(self.action_id, self.action_id))
        object.__setattr__(self, "target_ids", tuple(self.target_ids))

    @property
    def engine_action(self) -> str:
        """Return the internal dispatcher command for this canonical ID."""
        return _ENGINE_ACTIONS.get(self.action_id, self.action_id)
