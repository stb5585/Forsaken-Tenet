"""Per-battle event, action and timeline metrics; no gameplay decisions."""

from __future__ import annotations

import logging
from collections import defaultdict, deque
from typing import TYPE_CHECKING

from src.core.events.event_bus import EventType, GameEvent

from .simulation_models import TimelineTurnDiagnostic

if TYPE_CHECKING:
    from src.core.combat import ActionIntent, CombatEncounter
    from src.core.combat.battle_engine.models import ActionResult
    from src.core.events.event_bus import EventBus
    from src.core.player import Player

# Retain the established simulator log category for malformed analytics events.
logger = logging.getLogger("tools.analytics.combat_simulator")


_CLASS_KIT_TERMS = (
    "aerial tempo",
    "arcane larceny",
    "aegis weave",
    "aspect harmony",
    "backlash",
    "battle scars",
    "blade charge",
    "bloodied momentum",
    "case journal",
    "cheat death",
    "conduit",
    "enchanted assault",
    "foundation",
    "spellbind",
    "weave",
    "conviction",
    "corruption",
    "crescendo",
    "death mark",
    "devotion",
    "divine intervention",
    "dragon essence",
    "eclipse",
    "encore",
    "foresight",
    "fortune",
    "harmony bonus",
    "ki",
    "loaded dice",
    "misfortune",
    "oath",
    "ordered blessings",
    "prayer",
    "repertoire",
    "revelation",
    "resolve",
    "shared recovery",
    "stolen charge",
    "threaded cast",
    "totem resonance",
    "umbral debt",
    "vow affirmation",
)

_CLASS_KIT_EVENT_KEYWORDS = {
    "meter_gain": ("gains", "stores", "rises", "represents", "bond grows"),
    "meter_cap": ("capped", "cap"),
    "meter_spend": ("spends", "cashes in", "releases"),
    "preservation": ("preserves", "preservation"),
    "cleanup": ("clears", "fades", "expires"),
    "payoff": ("payoff", "follow-through", "burst", "coda", "surge", "force", "empowers"),
}

_ACTION_ECONOMY_KEYWORDS = {
    "totem_output": ("totem pulses", "totem surge", "force "),
    "song_coda": ("coda", "encore"),
    "summon_output": ("summon", "invokes", "conduit command"),
    "companion_output": ("companion", "pack strike", "guard partner", "harry prey", "mend wounds"),
    "multi_output": ("doublecast", "fourfold surge", "threaded cast"),
    "passive_echo": ("shared recovery", "echo", "intervention", "counter", "riposte"),
}


def _merge_counts(target: dict[str, int], source: dict[str, int]) -> None:
    for key, value in source.items():
        target[key] += int(value or 0)


def _classify_class_kit_text(value: object) -> dict[str, int]:
    text = str(value or "").lower()
    if not text or not any(term in text for term in _CLASS_KIT_TERMS):
        return {}
    counts: dict[str, int] = {}
    for bucket, needles in _CLASS_KIT_EVENT_KEYWORDS.items():
        if any(needle in text for needle in needles):
            counts[bucket] = counts.get(bucket, 0) + 1
    if not counts:
        counts["mention"] = 1
    return counts


def _classify_action_economy_text(value: object) -> dict[str, int]:
    text = str(value or "").lower()
    if not text:
        return {}
    counts: dict[str, int] = {}
    for bucket, needles in _ACTION_ECONOMY_KEYWORDS.items():
        if any(needle in text for needle in needles):
            counts[bucket] = counts.get(bucket, 0) + 1
    return counts


_EVENT_TYPES = (
    EventType.SPELL_CAST,
    EventType.SKILL_USE,
    EventType.ATTACK,
    EventType.STATUS_APPLIED,
    EventType.STATUS_REMOVED,
    EventType.HEALING_DONE,
    EventType.BLOCK,
    EventType.CRITICAL_HIT,
    EventType.MISS,
    EventType.DAMAGE_DEALT,
    EventType.STATUS_TICK,
    EventType.ITEM_USE,
)


class SimulationMetrics:
    """Own the mutable accounting state for one battle only."""

    def __init__(self, player: Player, encounter: CombatEncounter):
        self.player = player
        self.encounter = encounter
        self.abilities_used: dict[str, int] = defaultdict(int)
        self.status_applied: dict[str, int] = defaultdict(int)
        self.status_events: dict[str, int] = defaultdict(int)
        self.healing_by_side: dict[str, int] = defaultdict(int)
        self.blocked_damage_by_side: dict[str, int] = defaultdict(int)
        self.crits = 0
        self.misses = 0
        self.damage_by_actor: dict[str, int] = defaultdict(int)
        self.damage_by_combatant: dict[str, int] = defaultdict(int)
        self.class_kit_events: dict[str, int] = defaultdict(int)
        self.action_economy_events: dict[str, int] = defaultdict(int)
        self.consumables_used = 0
        self.total_damage_taken = 0
        self.pending_item_uses: dict[str, int] = {}
        self.action_sequence: list[str] = []
        self.timeline_trace: deque[TimelineTurnDiagnostic] = deque(maxlen=80)
        self.readiness_is_monotonic = True
        self.previous_ready_at: float | None = None
        self.previous_actor_id: str | None = None
        self.consecutive_actor_turns = 0
        self.max_consecutive_actor_turns = 0
        self.repeated_non_progress_actions = 0
        self.max_non_progress_streak = 0
        self.non_progress_streak = 0
        self.prior_non_progress_action: str | None = None
        self.invalid_intents = 0
        self.member_labels = {
            member.combatant_id: member.display_label for member in encounter.members
        }
        self.target_labels = {
            id(member.enemy): member.display_label for member in encounter.members
        }

    def subscribe(self, event_bus: EventBus) -> None:
        for event_type in _EVENT_TYPES:
            event_bus.subscribe(event_type, self.on_event)

    def unsubscribe(self, event_bus: EventBus) -> None:
        for event_type in _EVENT_TYPES:
            event_bus.unsubscribe(event_type, self.on_event)

    def record_analytics_text(self, value: object) -> None:
        _merge_counts(self.class_kit_events, _classify_class_kit_text(value))
        _merge_counts(self.action_economy_events, _classify_action_economy_text(value))

    def record_opportunity(self, actor_id: str, ready_at: float) -> None:
        if self.previous_ready_at is not None and ready_at < self.previous_ready_at:
            self.readiness_is_monotonic = False
        self.previous_ready_at = ready_at
        if actor_id == self.previous_actor_id:
            self.consecutive_actor_turns += 1
        else:
            self.consecutive_actor_turns = 1
        self.previous_actor_id = actor_id
        self.max_consecutive_actor_turns = max(
            self.max_consecutive_actor_turns, self.consecutive_actor_turns
        )

    def health_snapshot(self) -> tuple[int, tuple[int, ...]]:
        return (
            int(self.player.health.current),
            tuple(int(member.enemy.health.current) for member in self.encounter.members),
        )

    def begin_action(self, actor_id: str, intent: ActionIntent) -> str:
        self.record_analytics_text(intent.action_id)
        if intent.choice:
            self.record_analytics_text(intent.choice)
        action_label = f"{intent.action_id}:{intent.choice}" if intent.choice else intent.action_id
        action_label = f"{actor_id}={action_label}"
        self.action_sequence.append(action_label)
        self.pending_item_uses.clear()
        return action_label

    def complete_action(
        self, action_result: ActionResult, action_label: str, hp_before: tuple[int, tuple[int, ...]]
    ) -> bool:
        # Measure actual consumption, not selected intents or pre-use events.
        self.consumables_used += sum(
            max(0, count - len(self.player.inventory.get(name, ())))
            for name, count in self.pending_item_uses.items()
        )
        self.pending_item_uses.clear()
        if not getattr(action_result, "committed", True):
            self.invalid_intents += 1
        committed = bool(getattr(action_result, "committed", True))
        hp_after = self.health_snapshot()
        if hp_after == hp_before and action_label == self.prior_non_progress_action:
            self.repeated_non_progress_actions += 1
            self.non_progress_streak += 1
        elif hp_after == hp_before:
            self.non_progress_streak = 1
        else:
            self.non_progress_streak = 0
        self.prior_non_progress_action = action_label if hp_after == hp_before else None
        self.max_non_progress_streak = max(self.max_non_progress_streak, self.non_progress_streak)
        self.record_analytics_text(getattr(action_result, "message", ""))
        return committed

    def record_timeline(self, diagnostic: TimelineTurnDiagnostic) -> None:
        self.timeline_trace.append(diagnostic)

    def on_event(self, ev: GameEvent) -> None:
        """Accumulate emitted event data without changing gameplay state."""
        try:
            if ev.type == EventType.SPELL_CAST:
                nm = ev.data.get("spell_name")
                if nm:
                    self.abilities_used[str(nm)] += 1
                    self.record_analytics_text(nm)
            elif ev.type == EventType.SKILL_USE:
                nm = ev.data.get("skill_name")
                if nm:
                    self.abilities_used[str(nm)] += 1
                    self.record_analytics_text(nm)
            elif ev.type == EventType.ATTACK:
                self.abilities_used["Attack"] += 1
            elif ev.type in (EventType.STATUS_APPLIED, EventType.STATUS_REMOVED):
                nm = ev.data.get("status_name")
                if nm:
                    side = self.side(getattr(ev, "target", None))
                    duration = ev.data.get("duration", 0)
                    self.status_events[f"{side}:{ev.type.name}:{nm}:{duration}"] += 1
                    if ev.type == EventType.STATUS_APPLIED:
                        self.status_applied[str(nm)] += 1
            elif ev.type == EventType.HEALING_DONE:
                self.healing_by_side[self.side(getattr(ev, "target", None))] += int(
                    ev.data.get("amount", 0)
                )
            elif ev.type == EventType.BLOCK:
                self.blocked_damage_by_side[self.side(getattr(ev, "actor", None))] += int(
                    ev.data.get("damage_blocked", 0)
                )
            elif ev.type == EventType.CRITICAL_HIT:
                self.crits += 1
            elif ev.type == EventType.MISS:
                self.misses += 1
            elif ev.type == EventType.DAMAGE_DEALT:
                actor = ev.data.get("actor")
                dmg = int(ev.data.get("damage", 0) or 0)
                if actor and dmg > 0:
                    self.damage_by_actor[str(actor)] += dmg
                target_id = ev.data.get("target_combatant_id") or ev.data.get("target_id")
                target = getattr(ev, "target", None)
                if target is self.player:
                    self.total_damage_taken += max(0, dmg)
                label = (
                    self.target_labels.get(id(target))
                    if target is not None
                    else self.member_labels.get(target_id)
                )
                if label is not None and dmg > 0:
                    self.damage_by_combatant[label] += dmg
            elif ev.type == EventType.STATUS_TICK:
                if getattr(ev, "target", None) is self.player and ev.data.get("kind") == "damage":
                    self.total_damage_taken += max(0, int(ev.data.get("amount", 0) or 0))
            elif ev.type == EventType.ITEM_USE and getattr(ev, "actor", None) is self.player:
                # ITEM_USE is emitted before use(), which can refuse to consume the item.
                name = ev.data.get("item_name")
                if name:
                    self.pending_item_uses.setdefault(
                        name, len(self.player.inventory.get(name, ()))
                    )
        except (AttributeError, KeyError, TypeError, ValueError) as exc:
            logger.warning("Ignoring malformed simulator analytics event: %s", exc)

    def side(self, actor: object) -> str:
        if actor is self.player:
            return "player"
        return "enemy" if id(actor) in self.target_labels else "other"
