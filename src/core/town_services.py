"""Shared opening requirements for town services and their quest givers."""

MAGIC_SHOP_MIN_LEVEL = 3
BLACKSMITH_MIN_LEVEL = 5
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
    if giver == "Waitress":
        dream = getattr(player, "quest_dict", {}).get("Main", {}).get("A Bad Dream", {})
        return not dream.get("Turned In") or bool(
            getattr(player, "main_story", {}).get("joffrey_found")
        )
    if giver == "Griswold":
        return blacksmith_is_open(player)
    if giver == "Mara Vale":
        return thieves_guild_is_open(player)
    return True
