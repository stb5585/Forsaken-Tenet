"""Data returned by one simulated battle, independent of the engine."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class CombatStats:
    """Statistics from a single combat encounter."""

    winner: str
    loser: str
    winner_class: str
    loser_class: str
    winner_level: int
    loser_level: int
    turns: int
    winner_hp_remaining: int
    winner_hp_max: int
    total_damage_dealt: int
    # Incoming player-character event damage (direct and damaging status ticks).
    total_damage_taken: int
    abilities_used: dict[str, int] = field(default_factory=dict)
    status_effects_applied: dict[str, int] = field(default_factory=dict)
    class_kit_events: dict[str, int] = field(default_factory=dict)
    action_economy_events: dict[str, int] = field(default_factory=dict)
    critical_hits: int = 0
    misses: int = 0
    rounds: int = 0
    actor_turns: int = 0
    roster: tuple[str, ...] = ()
    enemy_hp_remaining: dict[str, int] = field(default_factory=dict)
    player_mana_remaining: int = 0
    player_hp_remaining: int = 0
    player_hp_max: int = 0
    resolutions: tuple[str | None, ...] = ()
    # Player inventory items consumed by executed item/scroll actions.
    consumables_used: int = 0
    damage_by_combatant: dict[str, int] = field(default_factory=dict)
    reward_experience: int = 0
    reward_gold: int = 0
    action_sequence: tuple[str, ...] = ()
    repeated_non_progress_actions: int = 0
    max_non_progress_streak: int = 0
    invalid_intents: int = 0
    max_turns_reached: bool = False
    timeline_trace: tuple[TimelineTurnDiagnostic, ...] = ()
    final_readiness: dict[str, float] = field(default_factory=dict)
    readiness_is_monotonic: bool = True
    max_consecutive_actor_turns: int = 0
    action_counts: dict[str, int] = field(default_factory=dict)
    damage_by_source: dict[str, int] = field(default_factory=dict)
    healing_by_side: dict[str, int] = field(default_factory=dict)
    blocked_damage_by_side: dict[str, int] = field(default_factory=dict)
    status_events: dict[str, int] = field(default_factory=dict)

    @property
    def hp_remaining_percent(self) -> float:
        """Percentage of HP remaining for winner."""
        if self.winner_hp_max == 0:
            return 0.0
        return (self.winner_hp_remaining / self.winner_hp_max) * 100

    @property
    def was_close(self) -> bool:
        """Was this a close fight? (winner had < 30% HP)"""
        return self.hp_remaining_percent < 30


@dataclass(frozen=True)
class TimelineTurnDiagnostic:
    """One scheduled actor opportunity captured by a combat simulation."""

    actor_id: str
    ready_at: float
    round_number: int
    actor_turn_id: int
    can_act: bool
    action: str | None = None
    committed: bool | None = None
    forced: bool = False

    def export_payload(self) -> dict[str, object]:
        """Return a JSON-compatible diagnostic record."""
        return {
            "actor_id": self.actor_id,
            "ready_at": self.ready_at,
            "round_number": self.round_number,
            "actor_turn_id": self.actor_turn_id,
            "can_act": self.can_act,
            "action": self.action,
            "committed": self.committed,
            "forced": self.forced,
        }
