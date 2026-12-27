"""Shared opening requirements for town services and their quest givers."""

MAGIC_SHOP_MIN_LEVEL = 3
BLACKSMITH_MIN_LEVEL = 3
JEWELER_MIN_LEVEL = 10
THIEVES_GUILD_MIN_LEVEL = 10


def _player_level(player) -> int:
    level = getattr(player, "player_level", None)
    return level() if callable(level) else 0


def blacksmith_is_open(player) -> bool:
    """Return whether Griswold can receive visitors."""
    return _player_level(player) >= BLACKSMITH_MIN_LEVEL


def magic_shop_is_open(player) -> bool:
    """Return whether Seraphine can receive visitors at the Magic Shop."""
    return _player_level(player) >= MAGIC_SHOP_MIN_LEVEL


def jeweler_is_open(player) -> bool:
    """Return whether the Jeweler can receive visitors."""
    return _player_level(player) >= JEWELER_MIN_LEVEL


def thieves_guild_is_open(player) -> bool:
    """Keep the public Guild counter behind its original level requirement."""
    return _player_level(player) >= THIEVES_GUILD_MIN_LEVEL


def quest_giver_is_available(player, giver: str) -> bool:
    """Prevent offers and town leads from pointing at a closed counter."""
    if giver == "Seraphine Voss":
        return magic_shop_is_open(player)
    if giver == "Jeweler":
        return jeweler_is_open(player)
    if giver == "Griswold":
        return blacksmith_is_open(player)
    if giver == "Mara Vale":
        return thieves_guild_is_open(player)
    return True


def cure_church_curses(player) -> str:
    """Offer the existing free Church cure only to a living town visitor."""
    from . import persistent_afflictions

    if not player.in_town() or not player.is_alive():
        return "Cure Curses requires a living visitor at the Church.\n"
    return persistent_afflictions.cure_curses(player)
