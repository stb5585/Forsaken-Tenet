"""Canonical creation shared by graphical and terminal playtesting frontends."""

from src.core import items
from src.core.character import Combat, Level, Resource, Stats
from src.core.classes import classes_dict
from src.core.races import races_dict


def create_player_character(
    race_name,
    class_name,
    name="Hero",
    sex="Male",
    portrait_variant=0,
    *,
    race_catalog=None,
    class_catalog=None,
):
    """Build a new player using the authored race and class starting rules."""
    race_catalog = races_dict if race_catalog is None else race_catalog
    class_catalog = classes_dict if class_catalog is None else class_catalog
    from src.core.player import Player

    race_ctor = race_catalog.get(race_name)
    class_entry = class_catalog.get(class_name, {})
    class_ctor = class_entry.get("class") if isinstance(class_entry, dict) else None

    if race_ctor is None:
        race_name, race_ctor = next(iter(race_catalog.items()))
    race = race_ctor()

    if class_ctor is None:
        class_name = race.cls_res["Base"][0]
        class_ctor = class_catalog[class_name]["class"]
    char_class = class_ctor()

    location_x, location_y, location_z = (5, 10, 0)
    stats_tuple = tuple(
        map(
            lambda x, y: x + y,
            (race.strength, race.intel, race.wisdom, race.con, race.charisma, race.dex),
            (
                char_class.str_plus,
                char_class.int_plus,
                char_class.wis_plus,
                char_class.con_plus,
                char_class.cha_plus,
                char_class.dex_plus,
            ),
        )
    )
    hp = stats_tuple[3] * 2
    mp = stats_tuple[1] * 2
    attack = race.base_attack + char_class.att_plus
    defense = race.base_defense + char_class.def_plus
    magic = race.base_magic + char_class.magic_plus
    magic_def = race.base_magic_def + char_class.magic_def_plus
    gold = stats_tuple[4] * 25

    player_char = Player(
        location_x,
        location_y,
        location_z,
        level=Level(),
        health=Resource(hp, hp),
        mana=Resource(mp, mp),
        stats=Stats(
            stats_tuple[0],
            stats_tuple[1],
            stats_tuple[2],
            stats_tuple[3],
            stats_tuple[4],
            stats_tuple[5],
        ),
        combat=Combat(attack=attack, defense=defense, magic=magic, magic_def=magic_def),
        gold=gold,
        resistance=race.resistance,
    )
    player_char.name = name or "Hero"
    player_char.sex = sex or "Male"
    player_char.portrait_variant = int(portrait_variant or 0)
    player_char.race = race
    player_char.cls = char_class
    player_char.transform_type = char_class
    player_char.equipment = char_class.equipment

    from src.core.progression import initialize_progression

    initialize_progression(player_char)

    player_char.storage["Health Potion"] = [items.HealthPotion() for _ in range(5)]
    player_char.storage["Mana Potion"] = [items.ManaPotion() for _ in range(2)]
    player_char.load_tiles()
    return player_char
