"""Aggregate and export statistics from completed combat simulations."""

from __future__ import annotations

import json
import statistics
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from .simulation_models import CombatStats


@dataclass
class BalanceReport:
    """
    Comprehensive report on combat balance from multiple simulations.
    """

    total_battles: int
    results: list[CombatStats]

    def __post_init__(self):
        self._win_rates: dict[str, float] = {}
        self._calculate_metrics()

    def _calculate_metrics(self) -> None:
        """Pre-calculate common metrics."""
        if not self.results:
            return

        # Win rates by class
        wins_by_class = defaultdict(int)
        total_by_class = defaultdict(int)

        for result in self.results:
            wins_by_class[result.winner_class] += 1
            total_by_class[result.winner_class] += 1
            total_by_class[result.loser_class] += 1

        for cls, wins in wins_by_class.items():
            total = total_by_class[cls]
            self._win_rates[cls] = (wins / total) * 100 if total > 0 else 0

    @property
    def win_rates(self) -> dict[str, float]:
        """Win rate percentage by class."""
        return self._win_rates

    @property
    def average_turns(self) -> float:
        """Average number of turns per battle."""
        if not self.results:
            return 0.0
        return statistics.mean(r.turns for r in self.results)

    @property
    def median_turns(self) -> float:
        """Median number of turns per battle."""
        if not self.results:
            return 0.0
        return statistics.median(r.turns for r in self.results)

    @property
    def close_fight_rate(self) -> float:
        """Percentage of fights that were close (< 30% HP remaining)."""
        if not self.results:
            return 0.0
        close_fights = sum(1 for r in self.results if r.was_close)
        return (close_fights / len(self.results)) * 100

    @property
    def stomp_rate(self) -> float:
        """Percentage of fights that were stomps (> 90% HP remaining)."""
        if not self.results:
            return 0.0
        stomps = sum(1 for r in self.results if r.hp_remaining_percent > 90)
        return (stomps / len(self.results)) * 100

    def get_ability_usage(self) -> dict[str, int]:
        """Get total usage count for each ability across all battles."""
        usage = defaultdict(int)
        for result in self.results:
            for ability, count in result.abilities_used.items():
                usage[ability] += count
        return dict(usage)

    def get_most_used_abilities(self, limit: int = 10) -> list[tuple[str, int]]:
        """Get the most frequently used abilities."""
        usage = self.get_ability_usage()
        return sorted(usage.items(), key=lambda x: x[1], reverse=True)[:limit]

    def get_status_effect_frequency(self) -> dict[str, int]:
        """Get frequency of status effects applied across all battles."""
        freq = defaultdict(int)
        for result in self.results:
            for effect, count in result.status_effects_applied.items():
                freq[effect] += count
        return dict(freq)

    def get_class_kit_events(self) -> dict[str, int]:
        """Get aggregate class-kit event counts across all battles."""
        events = defaultdict(int)
        for result in self.results:
            for event_name, count in result.class_kit_events.items():
                events[event_name] += count
        return dict(events)

    def get_action_economy_events(self) -> dict[str, int]:
        """Get aggregate bonus-output/action-economy counts across all battles."""
        events = defaultdict(int)
        for result in self.results:
            for event_name, count in result.action_economy_events.items():
                events[event_name] += count
        return dict(events)

    def get_timeline_diagnostics(self) -> dict[str, int]:
        """Return aggregate readiness-schedule diagnostics across simulations."""
        return {
            "traced_actor_turns": sum(len(result.timeline_trace) for result in self.results),
            "readiness_monotonic_battles": sum(
                result.readiness_is_monotonic for result in self.results
            ),
            "max_consecutive_actor_turns": max(
                (result.max_consecutive_actor_turns for result in self.results),
                default=0,
            ),
        }

    def export_payload(self) -> dict:
        """Export report metrics and raw combat stats for tooling."""
        return {
            "total_battles": self.total_battles,
            "average_turns": self.average_turns,
            "median_turns": self.median_turns,
            "close_fight_rate": self.close_fight_rate,
            "stomp_rate": self.stomp_rate,
            "win_rates": dict(self.win_rates),
            "ability_usage": self.get_ability_usage(),
            "status_effect_frequency": self.get_status_effect_frequency(),
            "class_kit_events": self.get_class_kit_events(),
            "action_economy_events": self.get_action_economy_events(),
            "timeline_diagnostics": self.get_timeline_diagnostics(),
            "outliers": self.identify_outliers(),
            "results": [self._result_payload(result) for result in self.results],
        }

    @staticmethod
    def _result_payload(result: CombatStats) -> dict[str, object]:
        """Convert nested simulation diagnostics to JSON-compatible values."""
        payload = result.__dict__.copy()
        # Campaign receipts own these fields. Preserve the balance report schema.
        for field in (
            "action_counts",
            "damage_by_source",
            "healing_by_side",
            "blocked_damage_by_side",
            "status_events",
        ):
            payload.pop(field)
        payload["timeline_trace"] = [
            diagnostic.export_payload() for diagnostic in result.timeline_trace
        ]
        return payload

    def summary_payload(self, *, ability_limit: int = 5, status_limit: int = 5) -> dict:
        """Export compact report metrics for dashboards and quick balance checks."""
        status_frequency = self.get_status_effect_frequency()
        return {
            "total_battles": self.total_battles,
            "average_turns": self.average_turns,
            "median_turns": self.median_turns,
            "close_fight_rate": self.close_fight_rate,
            "stomp_rate": self.stomp_rate,
            "win_rates": dict(self.win_rates),
            "most_used_abilities": self.get_most_used_abilities(max(0, ability_limit)),
            "most_common_status_effects": sorted(
                status_frequency.items(),
                key=lambda item: item[1],
                reverse=True,
            )[: max(0, status_limit)],
            "class_kit_events": self.get_class_kit_events(),
            "action_economy_events": self.get_action_economy_events(),
            "timeline_diagnostics": self.get_timeline_diagnostics(),
            "outliers": self.identify_outliers(),
        }

    def export_json(self, *, indent: int = 2) -> str:
        """Export the balance report as JSON text."""
        return json.dumps(self.export_payload(), indent=indent, sort_keys=True)

    def export_json_file(self, path: str | Path, *, indent: int = 2) -> Path:
        """Write the balance report JSON to disk and return its path."""
        output_path = Path(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(self.export_json(indent=indent), encoding="utf-8")
        return output_path

    def identify_outliers(self, threshold: float = 2.0) -> dict[str, list]:
        """
        Identify statistical outliers in the data.

        Args:
            threshold: Number of standard deviations to consider an outlier

        Returns:
            Dictionary with 'overpowered' and 'underpowered' classes
        """
        if len(self._win_rates) < 2:
            return {"overpowered": [], "underpowered": []}

        mean_wr = statistics.mean(self._win_rates.values())
        stdev_wr = statistics.stdev(self._win_rates.values())

        overpowered = []
        underpowered = []

        for cls, win_rate in self._win_rates.items():
            z_score = (win_rate - mean_wr) / stdev_wr if stdev_wr > 0 else 0

            if z_score > threshold:
                overpowered.append((cls, win_rate, z_score))
            elif z_score < -threshold:
                underpowered.append((cls, win_rate, z_score))

        return {
            "overpowered": sorted(overpowered, key=lambda x: x[2], reverse=True),
            "underpowered": sorted(underpowered, key=lambda x: x[2]),
        }

    def generate_summary(self) -> str:
        """Generate a text summary of the balance report."""
        lines = [
            "=" * 60,
            "COMBAT BALANCE REPORT",
            "=" * 60,
            f"Total Battles: {self.total_battles}",
            f"Average Turns: {self.average_turns:.2f}",
            f"Median Turns: {self.median_turns:.2f}",
            f"Close Fight Rate: {self.close_fight_rate:.1f}%",
            f"Stomp Rate: {self.stomp_rate:.1f}%",
            "",
            "Win Rates by Class:",
            "-" * 40,
        ]

        for cls, win_rate in sorted(self._win_rates.items(), key=lambda x: x[1], reverse=True):
            lines.append(f"  {cls:20s} {win_rate:6.2f}%")

        outliers = self.identify_outliers()

        if outliers["overpowered"]:
            lines.extend(
                [
                    "",
                    "⚠️  Overpowered Classes:",
                    "-" * 40,
                ]
            )
            for cls, win_rate, z_score in outliers["overpowered"]:
                lines.append(f"  {cls:20s} {win_rate:6.2f}% (z={z_score:.2f})")

        if outliers["underpowered"]:
            lines.extend(
                [
                    "",
                    "⚠️  Underpowered Classes:",
                    "-" * 40,
                ]
            )
            for cls, win_rate, z_score in outliers["underpowered"]:
                lines.append(f"  {cls:20s} {win_rate:6.2f}% (z={z_score:.2f})")

        lines.extend(
            [
                "",
                "Most Used Abilities:",
                "-" * 40,
            ]
        )

        for ability, count in self.get_most_used_abilities(5):
            lines.append(f"  {ability:30s} {count:5d} uses")

        lines.append("=" * 60)

        return "\n".join(lines)
