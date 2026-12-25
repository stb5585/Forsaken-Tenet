"""Construct single-battle scenarios and fresh inputs for simulation batches."""

from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.core.character import Character
    from src.core.combat import CombatEncounter
    from src.core.combat.battle_engine import BattleEngine
    from src.core.player import Player
    from src.core.randomness import RandomSource


class SimulationTile:
    """Minimal tile surface required by the real battle engine."""

    def __init__(self, player: Player, primary_enemy: Character, include_flee: bool):
        self.player = player
        self.enemy = primary_enemy
        self.defeated = False
        self.include_flee = include_flee

    def available_actions(self, _player: Player) -> list[str]:
        actions = ["Attack", "Cast Spell", "Use Skill", "Defend", "Use Item"]
        if self.include_flee:
            actions.append("Flee")
        if getattr(self.player, "summons", None):
            actions.append("Summon")
            actions.append("Recall")
        # Totem/Transform are top-level BattleEngine actions.
        if "Totem" in getattr(self.player, "spellbook", {}).get("Skills", {}):
            actions.append("Totem")
        if "Transform" in getattr(self.player, "spellbook", {}).get("Skills", {}):
            actions.append("Transform")
            actions.append("Untransform")
        return actions

    def __str__(self) -> str:
        return "SimTile"


@dataclass(frozen=True)
class SimulationScenario:
    """Validated player and hostile roster, retaining legacy constructor mode."""

    player: Player
    encounter: CombatEncounter
    using_legacy_enemy: bool
    include_flee: bool
    primary_enemy: Character
    paired_policy: bool

    @classmethod
    def create(
        cls,
        player: Player,
        enemy: Character | None,
        encounter: CombatEncounter | None,
        *,
        include_flee: bool,
    ) -> SimulationScenario:
        from src.core.combat import CombatEncounter

        using_legacy_enemy = encounter is None
        if (enemy is None) == (encounter is None):
            raise ValueError("Supply exactly one of char2 or encounter.")
        if encounter is None:
            assert enemy is not None
            encounter = CombatEncounter.singleton(enemy)
        elif not isinstance(encounter, CombatEncounter):
            raise TypeError("encounter must be a CombatEncounter.")
        # The original policy mode and primary enemy are fixed before startup.
        return cls(
            player,
            encounter,
            using_legacy_enemy,
            include_flee,
            encounter.primary_enemy,
            len(encounter.members) > 1,
        )

    def before_action(self, engine: BattleEngine) -> bool:
        """Allow an opt-in scripted pre-action effect to end an opportunity."""
        return True

    def resolve_scripted_post_turn(self, engine: BattleEngine) -> bool:
        """Check scripted transitions after companion and end-turn effects."""
        return False

    def is_non_victory_transition(self) -> bool:
        """Whether a scripted stop is neither a win nor a loss."""
        return False

    def settle_battle(self, engine: BattleEngine) -> object:
        """Settle combat through the ordinary engine unless explicitly overridden."""
        return engine.end_battle()

    def resolve_scripted_threshold(self, engine: BattleEngine) -> bool:
        """Ordinary balance battles have no scripted surrender threshold."""
        return False

    def create_engine(self, rng: RandomSource) -> BattleEngine:
        # Import at runtime, preserving the simulator's existing engine boundary.
        from src.core.combat.battle_engine import BattleEngine

        tile = SimulationTile(self.player, self.primary_enemy, self.include_flee)
        if self.using_legacy_enemy:
            return BattleEngine(player=self.player, enemy=self.primary_enemy, tile=tile, rng=rng)
        return BattleEngine(player=self.player, encounter=self.encounter, tile=tile, rng=rng)


def fresh_battle_input(value):
    """Create or deep-copy one input inside the caller's seeded RNG scope."""
    return value() if callable(value) else copy.deepcopy(value)
