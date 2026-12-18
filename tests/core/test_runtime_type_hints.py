"""Runtime resolution coverage for foundational combat annotations."""

from typing import get_type_hints

from src.core.abilities.spell_types import ResistShadow
from src.core.combat.action_queue import ScheduledAction
from src.core.combat.combat_result import CombatResult, CombatResultGroup
from src.core.data.ability_loader.effect_base import BaseEffectFactoryMixin
from src.core.effects.base import Effect
from src.core.events.event_bus import CombatEvent
from src.core.items.armor import MerlinRobe


def test_foundational_combat_annotations_resolve_at_runtime():
    """Public combat contracts must support runtime annotation inspection."""
    for contract in (CombatEvent, CombatResult, ScheduledAction, Effect.apply, ResistShadow.cast):
        assert get_type_hints(contract)


def test_dependency_audit_annotation_owners_resolve_at_runtime():
    """Repaired unqualified imports resolve to the canonical runtime types."""
    assert get_type_hints(BaseEffectFactoryMixin._create_buff)["return"] is Effect
    assert get_type_hints(BaseEffectFactoryMixin._create_debuff)["return"] is Effect
    assert get_type_hints(MerlinRobe.special_effect)["results"] is CombatResultGroup
