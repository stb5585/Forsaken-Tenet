"""Explicit deterministic contact-result fixtures for combat behavior tests."""

from src.core.combat.contact import ContactResult, FailureAttribution


def fixed_contact(*, hit: bool = True, attribution: FailureAttribution = FailureAttribution.MISS):
    """Return a resolver stub that respects explicit always-hit requests."""

    def resolve(*_args, always_hit=False, **_kwargs):
        if always_hit:
            return ContactResult(hit=True, chance=1.0, roll=None, always_hit=True)
        return ContactResult(
            hit=hit,
            chance=float(hit),
            roll=0.0 if hit else 0.99,
            attribution=None if hit else attribution,
        )

    return resolve
