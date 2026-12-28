"""Enemy implementations for the late dungeon and endgame."""

from __future__ import annotations

from src.core.randomness import gameplay_random as random

from .. import abilities, items
from ..character import Character, Combat, Stats, StatusEffect
from ..combat.action_queue import ActionPriority
from .base import (
    Aberration,
    Construct,
    Dragon,
    Elemental,
    Fiend,
    Humanoid,
    Monster,
    Slime,
    Undead,
)


def _bounded_finale_silence():
    """Keep the authored contest but let spellcasters recover their voice."""
    spell = abilities.Silence()
    spell._effects[0].effect.duration = 3
    return spell


def _bounded_terrify():
    """Keep the spell's damage and contest, with at most two Fear ticks."""
    spell = abilities.Terrify()
    fear = spell._effects[0].effect
    fear.duration = 2
    fear.use_crit_bonus = False
    fear.skip_if_active = True
    return spell


# Level 5
class ShadowSerpent(Elemental):

    def __init__(self):
        super().__init__(
            name="Shadow Serpent",
            health=random.randint(130, 180),
            mana=100,
            strength=28,
            intel=18,
            wisdom=15,
            con=22,
            charisma=16,
            dex=23,
            attack=46,
            defense=41,
            magic=46,
            magic_def=40,
            exp=random.randint(780, 1090),
        )
        self.equipment = {
            "Weapon": items.SnakeFang2(),
            "Armor": items.SnakeScales2(),
            "OffHand": items.SnakeFang2(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.gold = random.randint(280, 485)
        self.inventory["Megalixir"] = [items.Megalixir]
        self.inventory["Shadow Venom"] = [items.ShadowVenom]
        self.spellbook = {
            "Spells": {"Corruption": abilities.Corruption()},
            "Skills": {"Double Strike": abilities.DoubleStrike()},
        }
        self.resistance["Shadow"] = 0.9
        self.resistance["Holy"] = -0.75
        self.resistance["Poison"] = 0.25
        self.invisible = True
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
            {"ability": "Double Strike", "priority": ActionPriority.NORMAL},
            {"ability": "Corruption", "priority": ActionPriority.NORMAL},
        ]
        self.level.pro_level = 5
        self.picture = "snake.txt"


class Aboleth(Slime):

    def __init__(self):
        super().__init__(
            name="Aboleth",
            health=random.randint(210, 500),
            mana=120,
            strength=25,
            intel=50,
            wisdom=50,
            con=25,
            charisma=12,
            dex=10,
            attack=32,
            defense=40,
            magic=65,
            magic_def=300,
            exp=random.randint(650, 1230),
        )
        self.equipment = {
            "Weapon": items.NoWeapon(),
            "Armor": items.NoArmor(),
            "OffHand": items.NoOffHand(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.gold = random.randint(130, 750)
        self.spellbook = {
            "Spells": {
                "Disease Breath": abilities.DiseaseBreath(),
                "Enfeeble": abilities.Enfeeble(),
                "Boost": abilities.Boost(),
            },
            "Skills": {"Acid Spit": abilities.AcidSpit()},
        }
        self.resistance["Poison"] = 1.5
        self.status_immunity = ["Poison"]
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.LOW},
            {"ability": "Acid Spit", "priority": ActionPriority.NORMAL},
            {"ability": "Disease Breath", "priority": ActionPriority.NORMAL},
            {"ability": "Enfeeble", "priority": ActionPriority.NORMAL},
            {
                "ability": "Boost",
                "priority": ActionPriority.NORMAL,
                "priority_if": {
                    "self_stat": "Magic",
                    "priority": ActionPriority.SKIP,
                    "else": ActionPriority.NORMAL,
                },
            },
        ]
        self.level.pro_level = 5


class Beholder(Aberration):

    def __init__(self):
        super().__init__(
            name="Beholder",
            health=random.randint(150, 300),
            mana=100,
            strength=25,
            intel=40,
            wisdom=35,
            con=28,
            charisma=20,
            dex=20,
            attack=47,
            defense=45,
            magic=60,
            magic_def=55,
            exp=random.randint(800, 1200),
        )
        self.equipment = {
            "Weapon": items.Gaze(),
            "Armor": items.NoArmor(),
            "OffHand": items.NoOffHand(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.gold = random.randint(300, 500)
        self.spellbook = {
            "Spells": {
                "Magic Missile": abilities.MagicMissile2(),
                "Terrify": _bounded_terrify(),
                "Dispel": abilities.Dispel(),
            },
            "Skills": {
                "Mana Drain": abilities.ManaDrain(),
                "Focused Disintegrate": abilities.FocusedDisintegrate(),
            },
        }
        self.flying = True
        self.status_immunity = ["Death"]
        self.single_use_abilities = {"Focused Disintegrate", "Terrify"}
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
            {"ability": "Magic Missile", "priority": ActionPriority.NORMAL},
            {"ability": "Focused Disintegrate", "priority": ActionPriority.HIGH},
            {"ability": "Terrify", "priority": ActionPriority.NORMAL},
            {
                "ability": "Mana Drain",
                "priority": ActionPriority.NORMAL,
                "priority_if": {
                    "target_has_mana": True,
                    "priority": ActionPriority.NORMAL,
                    "else": ActionPriority.SKIP,
                },
            },
            {
                "ability": "Dispel",
                "priority": ActionPriority.NORMAL,
                "priority_if": {
                    "target_has_positive_effects": True,
                    "priority": ActionPriority.NORMAL,
                    "else": ActionPriority.SKIP,
                },
            },
        ]
        self.level.pro_level = 5
        self.picture = "beholder.txt"

    @property
    def encounter_phase_label(self) -> str | None:
        """Keep the response window visible even after the warning scrolls."""
        ray = self.spellbook["Skills"]["Focused Disintegrate"]
        if ray.charging:
            return f"Ray focusing ({ray.charge_turns})"
        return None


class Behemoth(Aberration):

    def __init__(self):
        super().__init__(
            name="Behemoth",
            health=random.randint(200, 300),
            mana=100,
            strength=38,
            intel=25,
            wisdom=20,
            con=30,
            charisma=18,
            dex=25,
            attack=58,
            defense=51,
            magic=57,
            magic_def=53,
            exp=random.randint(920, 1250),
        )
        self.equipment = {
            "Weapon": items.LionPaw(),
            "Armor": items.AnimalHide2(),
            "OffHand": items.LionPaw(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.gold = random.randint(400, 550)
        self.spellbook = {
            "Spells": {
                "Holy": abilities.Holy3(),
                "Regen": abilities.Regen3(),
                "Berserk": abilities.Berserk(),
            },
            "Skills": {
                "True Strike": abilities.TrueStrike(),
                "Counterspell": abilities.Counterspell(),
            },
        }
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
            {"ability": "True Strike", "priority": ActionPriority.NORMAL},
            {"ability": "Holy", "priority": ActionPriority.NORMAL},
            {"ability": "Berserk", "priority": ActionPriority.NORMAL},
        ]
        self.resistance["Fire"] = 1.0
        self.resistance["Electric"] = 0.75
        self.resistance["Holy"] = 0.75
        self.resistance["Poison"] = 0.75
        self.resistance["Physical"] = 0.5
        self.status_immunity = ["Death", "Stone"]
        self.level.pro_level = 5
        self.picture = "behemoth.txt"

    @property
    def encounter_phase_label(self) -> str:
        return "Meteor may trigger on defeat"

    def special_effects(self, target: Character) -> str:
        """Has a 60% chance to cast Meteor on death"""
        special_str = ""
        if not self.is_alive():
            if random.randint(0, 100) < 60:  # 60% chance to cast
                special_str += f"{self.name} unleashes a powerful attack as it dies.\n"
                special_str += str(abilities.Meteor().cast(self, target=target, special=True))
        return special_str


class Lich(Undead):

    ice_block_recovery_cap = 0.15

    def __init__(self):
        super().__init__(
            name="Lich",
            health=random.randint(210, 300),
            mana=120,
            strength=25,
            intel=35,
            wisdom=40,
            con=20,
            charisma=36,
            dex=22,
            attack=44,
            defense=42,
            magic=63,
            magic_def=70,
            exp=random.randint(880, 1220),
        )
        self.equipment = {
            "Weapon": items.LichHand(),
            "Armor": items.WizardRobe(),
            "OffHand": items.Necronomicon(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.gold = random.randint(400, 530)
        self.inventory["Phylactery"] = [items.Phylactery]
        self.spellbook = {
            "Spells": {
                "Blizzard": abilities.IceBlizzard(),
                "Desoul": abilities.Desoul(),
                "Terrify": _bounded_terrify(),
                "Ice Block": abilities.IceBlock(),
                "Boost": abilities.Boost(),
            },
            "Skills": {"Health/Mana Drain": abilities.HealthManaDrain()},
        }
        self.resistance["Ice"] = 0.9
        # Recovery is a finite, readable window, not a scalable full reset.
        # Keep the ordinary Ice Block spell and other users unchanged.
        self.spellbook["Spells"]["Ice Block"]._effects[0].duration = 2
        self.single_use_abilities = {"Ice Block", "Terrify", "Desoul"}
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
            {"ability": "Blizzard", "priority": ActionPriority.NORMAL},
            {
                "ability": "Desoul",
                "priority": ActionPriority.SKIP,
                "priority_if": {
                    "self_hp_pct_lt": 0.35,
                    "priority": ActionPriority.LOW,
                    "else": ActionPriority.SKIP,
                },
            },
            {
                "ability": "Health/Mana Drain",
                "priority": ActionPriority.NORMAL,
                "priority_if": {
                    "target_has_mana": True,
                    "priority": ActionPriority.NORMAL,
                    "else": ActionPriority.SKIP,
                },
            },
            {"ability": "Terrify", "priority": ActionPriority.NORMAL},
            {
                "ability": "Ice Block",
                "priority": ActionPriority.SKIP,
                "priority_if": [
                    {"condition": "self_hp_pct_lt", "value": 0.1, "priority": ActionPriority.HIGH},
                    {
                        "condition": "self_mana_pct_lt",
                        "value": 0.1,
                        "priority": ActionPriority.HIGH,
                    },
                    {
                        "condition": "self_hp_pct_lt",
                        "value": 0.35,
                        "priority": ActionPriority.NORMAL,
                    },
                    {
                        "condition": "self_mana_pct_lt",
                        "value": 0.15,
                        "priority": ActionPriority.NORMAL,
                    },
                ],
            },
            {
                "ability": "Boost",
                "priority": ActionPriority.NORMAL,
                "priority_if": {
                    "self_stat": "Magic",
                    "priority": ActionPriority.SKIP,
                    "else": ActionPriority.NORMAL,
                },
            },
        ]
        self.level.pro_level = 5
        self.picture = "lich.txt"

    @property
    def encounter_phase_label(self) -> str | None:
        """Expose the remaining recovery ticks in the existing enemy UI."""
        ice = self.magic_effects["Ice Block"]
        if ice.active:
            return f"Reforming ({ice.duration})"
        return None


class Basilisk(Monster):

    def __init__(self):
        super().__init__(
            name="Basilisk",
            health=random.randint(220, 325),
            mana=120,
            strength=29,
            intel=26,
            wisdom=30,
            con=27,
            charisma=17,
            dex=20,
            attack=49,
            defense=46,
            magic=51,
            magic_def=66,
            exp=random.randint(930, 1200),
        )
        self.equipment = {
            "Weapon": items.SnakeFang2(),
            "Armor": items.SnakeScales2(),
            "OffHand": items.SnakeFang2(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.gold = random.randint(380, 520)
        self.inventory["Lizard Venom"] = [items.LizardVenom]
        self.spellbook = {
            "Spells": {"Poison Breath": abilities.PoisonBreath()},
            "Skills": {
                "Slam": abilities.Slam(),
                "Bad Breath": abilities.BadBreath(),
                "Petrifying Gaze": abilities.PetrifyingGaze(),
            },
        }
        self.spellbook["Skills"]["Petrifying Gaze"].cost = 50
        self.single_use_abilities = {"Petrifying Gaze"}
        self.resistance["Poison"] = 0.75
        self.status_immunity = ["Death", "Poison", "Stone"]
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
            {"ability": "Slam", "priority": ActionPriority.NORMAL},
            {"ability": "Bad Breath", "priority": ActionPriority.LOW},
            {"ability": "Petrifying Gaze", "priority": ActionPriority.HIGH, "opening": True},
            {"ability": "Poison Breath", "priority": ActionPriority.NORMAL},
        ]
        self.level.pro_level = 5
        self.picture = "snake.txt"


class MindFlayer(Aberration):
    """
    true sight
    """

    def __init__(self):
        super().__init__(
            name="Mind Flayer",
            health=random.randint(190, 285),
            mana=150,
            strength=28,
            intel=40,
            wisdom=35,
            con=25,
            charisma=22,
            dex=18,
            attack=42,
            defense=38,
            magic=68,
            magic_def=81,
            exp=random.randint(890, 1150),
        )
        self.equipment = {
            "Weapon": items.MithrilshodStaff(),
            "Armor": items.WizardRobe(),
            "OffHand": items.NoOffHand(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.gold = random.randint(450, 600)
        self.spellbook = {
            "Spells": {
                "Doom": abilities.Doom(),
                "Terrify": abilities.Terrify(),
                "Corruption": abilities.Corruption(),
            },
            "Skills": {"Mana Drain": abilities.ManaDrain()},
        }
        self.resistance["Shadow"] = 0.5
        self.resistance["Holy"] = -0.25
        self.status_immunity = ["Death"]
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
            {"ability": "Doom", "priority": ActionPriority.NORMAL},
            {"ability": "Terrify", "priority": ActionPriority.NORMAL},
            {"ability": "Corruption", "priority": ActionPriority.NORMAL},
            {
                "ability": "Mana Drain",
                "priority": ActionPriority.NORMAL,
                "priority_if": {
                    "target_has_mana": True,
                    "priority": ActionPriority.NORMAL,
                    "else": ActionPriority.SKIP,
                },
            },
        ]
        self.level.pro_level = 5
        self.sight = True
        self.picture = "mindflayer.txt"


class Sandworm(Monster):

    def __init__(self):
        super().__init__(
            name="Sandworm",
            health=random.randint(230, 300),
            mana=190,
            strength=34,
            intel=21,
            wisdom=22,
            con=30,
            charisma=20,
            dex=18,
            attack=56,
            defense=49,
            magic=49,
            magic_def=54,
            exp=random.randint(910, 1200),
        )
        self.equipment = {
            "Weapon": items.EarthMaw(),
            "Armor": items.NoArmor(),
            "OffHand": items.NoOffHand(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.gold = random.randint(380, 490)
        self.inventory["Scrap Metal"] = [items.ScrapMetal]
        self.spellbook = {
            "Spells": {"Earthquake": abilities.Earthquake(), "Sandstorm": abilities.Sandstorm()},
            "Skills": {
                "Consume Item": abilities.ConsumeItem(),
                "Tunnel": abilities.Tunnel(),
                "Surface": abilities.Surface(),
            },
        }
        self.resistance["Electric"] = 0.5
        self.resistance["Water"] = -0.25
        self.resistance["Earth"] = 1
        self.resistance["Poison"] = 1
        self.resistance["Physical"] = 0.5
        self.status_immunity = ["Stone"]
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
            {"ability": "Earthquake", "priority": ActionPriority.NORMAL},
            {"ability": "Sandstorm", "priority": ActionPriority.NORMAL},
            {"ability": "Consume Item", "priority": ActionPriority.HIGH},
            {
                "ability": "Tunnel",
                "priority": ActionPriority.LOW,
                "priority_if": {
                    "self_hp_pct_lt": 0.25,
                    "priority": ActionPriority.HIGH,
                    "else": ActionPriority.SKIP,
                },
            },
            {
                "ability": "Surface",
                "priority": ActionPriority.NORMAL,
                "priority_if": {
                    "tunneled": True,
                    "priority": ActionPriority.HIGH,
                    "else": ActionPriority.SKIP,
                },
            },
        ]
        self.level.pro_level = 5
        self.picture = "naga.txt"


class Warforged(Construct):

    def __init__(self):
        super().__init__(
            name="Warforged",
            health=random.randint(230, 300),
            mana=120,
            strength=40,
            intel=20,
            wisdom=16,
            con=33,
            charisma=12,
            dex=10,
            attack=66,
            defense=62,
            magic=45,
            magic_def=39,
            exp=random.randint(880, 1180),
        )
        self.equipment = {
            "Weapon": items.Cannon(),
            "Armor": items.StoneArmor2(),
            "OffHand": items.ForceField3(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.gold = random.randint(380, 490)
        self.inventory["Scrap Metal"] = [items.ScrapMetal]
        self.spellbook = {
            "Spells": {"Silence": _bounded_finale_silence()},
            "Skills": {"Crush": abilities.Crush()},
        }
        self.single_use_abilities = {"Silence"}
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
            {"ability": "Crush", "priority": ActionPriority.LOW},
            {
                "ability": "Silence",
                "priority": ActionPriority.NORMAL,
                "priority_if": {
                    "target_status": "Silence",
                    "priority": ActionPriority.SKIP,
                    "else": ActionPriority.NORMAL,
                },
            },
        ]
        self.level.pro_level = 5
        self.picture = "golem.txt"
        # One finite emergency repair reserve; repeated sub-10% entries may
        # not restart an indefinitely armoured healing loop.
        self.repair_pulses = 2

    @property
    def encounter_phase_label(self) -> str | None:
        """Expose the remaining emergency repair pulses in the combat UI."""
        return f"Repairing ({self.repair_pulses})" if self.turtle else None

    def special_effects(self, target: Character) -> str:
        """Retain the low-health armoured repair, limited to two pulses."""
        if not self.is_alive() or self.incapacitated() or not self.repair_pulses:
            return ""
        message = ""
        if not self.turtle and self.health.current < int(self.health.max * 0.1):
            self.turtle = True
            message += f"{self.name} curls up into a ball for emergency repairs.\n"
        if not self.turtle:
            return message
        heal = min(int(self.health.max * 0.25), self.health.max - self.health.current)
        self.health.current += heal
        self.repair_pulses -= 1
        message += f"{self.name} heals for {heal}.\n"
        if not self.repair_pulses or self.health.current > int(self.health.max * 0.5):
            self.repair_pulses = 0
            self.turtle = False
            message += f"{self.name}'s repair reserve is exhausted; its armor opens.\n"
        return message


class Wyrm(Dragon):

    def __init__(self):
        super().__init__(
            name="Wyrm",
            health=random.randint(320, 400),
            mana=150,
            strength=38,
            intel=28,
            wisdom=30,
            con=28,
            charisma=22,
            dex=23,
            attack=62,
            defense=53,
            magic=55,
            magic_def=59,
            exp=random.randint(920, 1180),
        )
        self.equipment = {
            "Weapon": items.DragonTail2(),
            "Armor": items.DragonScale(),
            "OffHand": items.NoOffHand(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.gold = random.randint(650, 830)
        self.spellbook = {
            "Spells": {"Volcano": abilities.Volcano()},
            "Skills": {
                "Triple Strike": abilities.TripleStrike(),
                "Dragon Breath (Fire)": abilities.DragonBreathFire(),
            },
        }
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
            {"ability": "Triple Strike", "priority": ActionPriority.NORMAL},
            {"ability": "Volcano", "priority": ActionPriority.NORMAL},
            {
                "ability": "Dragon Breath (Fire)",
                "priority": ActionPriority.LOW,
                "delay": 2,
                "telegraph": "drawing in massive amounts of air, magma swirling in its throat",
            },
        ]
        self.level.pro_level = 5
        self.picture = "wyrm.txt"


class Hydra(Monster):

    def __init__(self):
        super().__init__(
            name="Hydra",
            health=random.randint(260, 375),
            mana=150,
            strength=37,
            intel=30,
            wisdom=26,
            con=28,
            charisma=24,
            dex=22,
            attack=60,
            defense=51,
            magic=52,
            magic_def=53,
            exp=random.randint(900, 1150),
        )
        self.equipment = {
            "Weapon": items.Bite2(),
            "Armor": items.DragonScale(),
            "OffHand": items.DragonTail(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.gold = random.randint(400, 550)
        self.spellbook = {
            "Spells": {"Tsunami": abilities.Tsunami()},
            "Skills": {
                "Double Strike": abilities.DoubleStrike(),
                "Dragon Breath (Water)": abilities.DragonBreathWater(),
            },
        }
        self.resistance["Electric"] = -1
        self.resistance["Water"] = 1.5
        self.resistance["Poison"] = 0.75
        self.resistance["Physical"] = 0.25
        self.status_immunity = ["Death", "Stone"]
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
            {"ability": "Double Strike", "priority": ActionPriority.NORMAL},
            {"ability": "Tsunami", "priority": ActionPriority.NORMAL},
            {
                "ability": "Dragon Breath (Water)",
                "priority": ActionPriority.LOW,
                "delay": 2,
                "telegraph": "all heads rearing back, gathering torrential water in their maws",
            },
        ]
        self.level.pro_level = 5
        self.picture = "hydra.txt"


class Wyvern(Dragon):

    def __init__(self):
        super().__init__(
            name="Wyvern",
            health=random.randint(320, 410),
            mana=150,
            strength=35,
            intel=33,
            wisdom=24,
            con=30,
            charisma=25,
            dex=40,
            attack=66,
            defense=50,
            magic=50,
            magic_def=43,
            exp=random.randint(950, 1200),
        )
        self.equipment = {
            "Weapon": items.DragonClaw2(),
            "Armor": items.DragonScale(),
            "OffHand": items.DragonClaw2(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.gold = random.randint(420, 570)
        self.spellbook = {
            "Spells": {"Tornado": abilities.Tornado()},
            "Skills": {
                "Piercing Strike": abilities.PiercingStrike(),
                "Dragon Breath (Wind)": abilities.DragonBreathWind(),
            },
        }
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
            {"ability": "Tornado", "priority": ActionPriority.NORMAL},
            {
                "ability": "Dragon Breath (Wind)",
                "priority": ActionPriority.LOW,
                "delay": 2,
                "telegraph": "inhaling deeply, gathering a powerful gale within",
            },
        ]
        self.flying = True
        self.level.pro_level = 5
        self.picture = "wyvern.txt"

    def special_attack(self, target: Character) -> str:
        return abilities.BreatheFire().use(self, target, typ="Wind")


class Archvile(Fiend):
    """Fiend with cyclic retaliatory armor and a visible opening for melee."""

    def __init__(self):
        super().__init__(
            name="Archvile",
            health=random.randint(360, 460),
            mana=200,
            strength=32,
            intel=31,
            wisdom=35,
            con=38,
            charisma=28,
            dex=32,
            attack=72,
            defense=53,
            magic=52,
            magic_def=58,
            exp=random.randint(1010, 1280),
        )
        self.equipment = {
            "Weapon": items.BattleGauntlet(),
            "Armor": items.DemonArmor2(),
            "OffHand": items.BattleGauntlet(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.gold = random.randint(375, 555)
        self.spellbook = {
            "Spells": {
                "Sleep": abilities.Sleep(),
                "Corruption": abilities.Corruption(),
                "Terrify": abilities.Terrify(),
                "Regen": abilities.Regen2(),
                "Firestorm": abilities.Firestorm(),
            },
            "Skills": {"Parry": abilities.Parry()},
        }
        self.resistance["Fire"] = 1.0
        self.resistance["Ice"] = 0.5
        self.resistance["Electric"] = 0.5
        self.resistance["Poison"] = 1.0
        self.status_immunity.append("Poison")
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
            {"ability": "Firestorm", "priority": ActionPriority.NORMAL},
            {"ability": "Corruption", "priority": ActionPriority.NORMAL},
            {"ability": "Terrify", "priority": ActionPriority.NORMAL},
            {"ability": "Sleep", "priority": ActionPriority.NORMAL},
            {
                "ability": "Regen",
                "priority": ActionPriority.NORMAL,
                "priority_if": [
                    {"condition": "self_hp_pct_lt", "value": 50, "priority": ActionPriority.HIGH},
                    {"condition": "self_status", "value": "Regen", "priority": ActionPriority.LOW},
                ],
            },
        ]
        self.level.pro_level = 5
        self.picture = "archvile.txt"
        self._charged_armor = self.equipment["Armor"]
        self._spent_armor = items.DemonArmor()
        self.shadow_armor_active = True
        self._armor_turns = 0

    @property
    def encounter_phase_label(self) -> str:
        if self.shadow_armor_active:
            return "Shadow armor active — retaliates against melee"
        return "Shadow armor spent — melee opening"

    @property
    def companion_auto_attack_hazard(self) -> bool:
        return self.shadow_armor_active

    def _set_shadow_armor(self, active: bool) -> None:
        self.shadow_armor_active = active
        self._armor_turns = 0
        self.equipment["Armor"] = self._charged_armor if active else self._spent_armor

    def prepare_encounter_turn(self, target: Character | None = None) -> tuple[bool, str]:
        self._armor_turns += 1
        if self.shadow_armor_active and self._armor_turns > 2:
            self._set_shadow_armor(False)
            return True, "The Archvile's shadow armor fades. Strike before it reforms.\n"
        if not self.shadow_armor_active and self._armor_turns > 3:
            self._set_shadow_armor(True)
            return True, "The Archvile's shadow armor reforms; melee attacks retaliate.\n"
        return True, ""

    def effects(self, end: bool = False) -> str | None:
        result = super().effects(end=end)
        if end:
            self._set_shadow_armor(True)
        return result


class Succubus(Fiend):
    """Fiend contract patron focused on charm, curses, and draining sustain."""

    def __init__(self):
        super().__init__(
            name="Succubus",
            health=random.randint(330, 430),
            mana=260,
            strength=22,
            intel=34,
            wisdom=32,
            con=30,
            charisma=48,
            dex=38,
            attack=58,
            defense=50,
            magic=76,
            magic_def=72,
            exp=random.randint(1080, 1360),
        )
        self.equipment = {
            "Weapon": items.DemonClaw(),
            "Armor": items.NoArmor(),
            "OffHand": items.DemonClaw(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.gold = random.randint(450, 700)
        self.spellbook = {
            "Spells": {
                "Sleep": abilities.Sleep(),
                "Terrify": abilities.Terrify(),
                "Corruption": abilities.Corruption(),
            },
            "Skills": {
                "Health Drain": abilities.HealthDrain(),
                "Mana Drain": abilities.ManaDrain(),
            },
        }
        self.resistance["Shadow"] = 0.6
        self.resistance["Holy"] = -0.5
        self.status_immunity = ["Death", "Sleep"]
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.LOW},
            {
                "ability": "Sleep",
                "priority": ActionPriority.NORMAL,
                "priority_if": {
                    "target_incapacitated": True,
                    "priority": ActionPriority.SKIP,
                    "else": ActionPriority.NORMAL,
                },
            },
            {"ability": "Terrify", "priority": ActionPriority.NORMAL},
            {"ability": "Corruption", "priority": ActionPriority.NORMAL},
            {"ability": "Health Drain", "priority": ActionPriority.NORMAL},
            {
                "ability": "Mana Drain",
                "priority": ActionPriority.LOW,
                "priority_if": {
                    "target_has_mana": True,
                    "priority": ActionPriority.LOW,
                    "else": ActionPriority.SKIP,
                },
            },
        ]
        self.level.pro_level = 5
        self.picture = "incubus.txt"


class Maelephant(Fiend):
    """Massive fiend contract patron focused on protection and crushing force."""

    def __init__(self):
        super().__init__(
            name="Maelephant",
            health=random.randint(620, 760),
            mana=220,
            strength=48,
            intel=20,
            wisdom=36,
            con=58,
            charisma=28,
            dex=18,
            attack=96,
            defense=96,
            magic=58,
            magic_def=82,
            exp=random.randint(1450, 1780),
        )
        self.equipment = {
            "Weapon": items.BattleGauntlet(),
            "Armor": items.DemonArmor2(),
            "OffHand": items.NoOffHand(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.gold = random.randint(700, 1100)
        self.spellbook = {
            "Spells": {"Shell": abilities.Shell(), "Terrify": abilities.Terrify()},
            "Skills": {
                "Crush": abilities.Crush(),
                "Stomp": abilities.Stomp(),
                "Goad": abilities.Goad(),
            },
        }
        self.resistance["Physical"] = 0.25
        self.resistance["Shadow"] = 0.5
        self.resistance["Holy"] = -0.5
        self.status_immunity = ["Death", "Stun", "Prone"]
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
            {"ability": "Crush", "priority": ActionPriority.NORMAL},
            {"ability": "Stomp", "priority": ActionPriority.NORMAL},
            {
                "ability": "Shell",
                "priority": ActionPriority.NORMAL,
                "priority_if": {
                    "self_stat": "Magic Defense",
                    "priority": ActionPriority.SKIP,
                    "else": ActionPriority.NORMAL,
                },
            },
            {"ability": "Terrify", "priority": ActionPriority.LOW},
        ]
        self.level.pro_level = 6
        self.picture = "behemoth.txt"


class Balor(Fiend):
    """Greater fiend contract patron; reuses the old devil visual direction."""

    def __init__(self):
        super().__init__(
            name="Balor",
            health=2600,
            mana=650,
            strength=58,
            intel=44,
            wisdom=48,
            con=62,
            charisma=54,
            dex=36,
            attack=148,
            defense=140,
            magic=132,
            magic_def=128,
            exp=0,
        )
        self.equipment = {
            "Weapon": items.DevilBlade(),
            "Armor": items.DevilSkin(),
            "OffHand": items.DevilBlade(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.gold = 40000
        self.inventory["Item"] = [items.random_item(7)]
        self.spellbook = {
            "Spells": {
                "Hellfire": abilities.Hellfire(),
                "Corruption": abilities.Corruption(),
                "Terrify": abilities.Terrify(),
                "Regen": abilities.Regen3(),
            },
            "Skills": {"Crush": abilities.Crush(), "Parry": abilities.Parry()},
        }
        self.resistance = {
            "Fire": 0.75,
            "Ice": 0.25,
            "Electric": 0.5,
            "Water": 0.25,
            "Earth": 0.5,
            "Wind": 0.5,
            "Shadow": 0.75,
            "Holy": -0.5,
            "Poison": 1.0,
            "Physical": 0.5,
        }
        self.status_immunity = ["Death", "Poison", "Stone"]
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
            {"ability": "Hellfire", "priority": ActionPriority.NORMAL},
            {"ability": "Corruption", "priority": ActionPriority.NORMAL},
            {"ability": "Crush", "priority": ActionPriority.NORMAL},
            {
                "ability": "Regen",
                "priority": ActionPriority.LOW,
                "priority_if": [
                    {"condition": "self_hp_pct_lt", "value": 50, "priority": ActionPriority.HIGH},
                    {"condition": "self_status", "value": "Regen", "priority": ActionPriority.LOW},
                ],
            },
        ]
        self.level.pro_level = 7
        self.sight = True
        self.picture = "devil.txt"


class Vesperion(Humanoid):
    """Former Guardian of Voluntas; final boss concept built around choice."""

    RELIC_COUNTERS = {
        "Triangulus": "identity overwrite",
        "Quadrata": "forced order",
        "Hexagonum": "attrition pressure",
        "Luna": "sacrifice manipulation",
        "Polaris": "misdirection",
        "Infinitas": "endurance loops",
    }

    def __init__(self, *, true_final: bool = True):
        super().__init__(
            name="Vesperion",
            health=3600,
            mana=1100,
            strength=52,
            intel=68,
            wisdom=72,
            con=66,
            charisma=78,
            dex=46,
            attack=150,
            defense=165,
            magic=175,
            magic_def=170,
            exp=0,
        )
        self.enemy_typ = "Celestial"
        self.equipment = {
            "Weapon": items.NoWeapon(),
            "Armor": items.NoArmor(),
            "OffHand": items.NoOffHand(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.spellbook = {
            "Spells": {
                "Holy III": abilities.Holy3(),
                "Silence": abilities.Silence(),
                "Ruin": abilities.Ruin(),
                "Oblivion": abilities.Oblivion(),
                "Regen": abilities.Regen3(),
            },
            "Skills": {"Choose Fate": abilities.VesperionChooseFate()},
        }
        self.resistance = {
            "Fire": 0.25,
            "Ice": 0.25,
            "Electric": 0.25,
            "Water": 0.25,
            "Earth": 0.25,
            "Wind": 0.25,
            "Shadow": 0.5,
            "Holy": 0.75,
            "Poison": 1.0,
            "Physical": 0.5,
        }
        self.status_immunity = ["Death", "Poison", "Stone", "Silence", "Berserk"]
        self.action_stack = [
            {"ability": "Choose Fate", "priority": ActionPriority.HIGH},
            {"ability": "Holy III", "priority": ActionPriority.NORMAL},
            {"ability": "Silence", "priority": ActionPriority.NORMAL},
            {"ability": "Ruin", "priority": ActionPriority.NORMAL},
            {"ability": "Oblivion", "priority": ActionPriority.LOW},
            {
                "ability": "Regen",
                "priority": ActionPriority.LOW,
                "priority_if": [
                    {"condition": "self_hp_pct_lt", "value": 45, "priority": ActionPriority.HIGH},
                    {"condition": "self_status", "value": "Regen", "priority": ActionPriority.LOW},
                ],
            },
        ]
        self.level.pro_level = 99
        self.sight = True
        self.picture = "vesperion.txt"
        self._vesperion_pressure_phases_used: set[int] = set()
        self.true_final = true_final
        if true_final:
            self.spellbook["Spells"]["Silence"] = _bounded_finale_silence()
            self.level.pro_level = 9
            self.single_use_abilities = {"Choose Fate", "Silence", "Ruin", "Oblivion", "Regen"}
            self.action_stack[0]["opening"] = True
            self._closed_resistance = dict(self.resistance)
            self._fate_phases_opened = {1}
            self._pattern_phase = 1
            self._set_final_pattern("closed")

    @property
    def encounter_phase_label(self) -> str | None:
        if not self.true_final:
            return None
        name = ("Mercy", "Order", "Evening Star")[self._pattern_phase - 1]
        return f"{name} — exposed" if self.final_pattern == "exposed" else f"{name} — imposing"

    def _set_final_pattern(self, pattern: str) -> None:
        self.final_pattern = pattern
        self._pattern_turns = 0
        closed = pattern == "closed"
        self.combat.attack = 108 if closed else 76
        self.combat.defense = 100 if closed else 42
        self.combat.magic = 108 if closed else 75
        self.combat.magic_def = 96 if closed else 24
        # Magical contact and defense include Wisdom/Charisma, not just the
        # raw magic-defense rating. The Evening Star's will is vulnerable
        # during the same exposed window as its physical defense.
        self.stats.wisdom = 72 if closed else 36
        self.stats.charisma = 78 if closed else 39
        self.resistance.update(self._closed_resistance)
        if not closed:
            for element in self.resistance:
                if element != "Poison":
                    self.resistance[element] = -0.10

    def prepare_encounter_turn(self, target: Character | None = None) -> tuple[bool, str]:
        """Give each true-final pattern a bounded demand and an exposed response."""
        if not self.true_final:
            return True, ""
        phase = self.vesperion_phase()
        if phase != self._pattern_phase:
            self._pattern_phase = phase
            self._set_final_pattern("closed")
            if phase not in self._fate_phases_opened:
                self._fate_phases_opened.add(phase)
                self._used_single_use_abilities.discard("Choose Fate")
            else:
                # Healing back across a threshold cannot reopen an old demand,
                # even if control prevented the most recent opening action.
                self._used_single_use_abilities.add("Choose Fate")
        self._pattern_turns += 1
        if self.final_pattern == "closed" and self._pattern_turns > 2:
            self._set_final_pattern("exposed")
            return False, "The Evening Star falters. Vesperion's defenses are exposed.\n"
        if self.final_pattern == "exposed" and self._pattern_turns > 5:
            self._set_final_pattern("closed")
            return False, "Vesperion gathers the Evening Star into another closed pattern.\n"
        return True, ""

    def effects(self, end: bool = False) -> str | None:
        result = super().effects(end=end)
        if end:
            self._vesperion_pressure_phases_used.clear()
            if self.true_final:
                self._fate_phases_opened = {1}
                self._pattern_phase = 1
                self._set_final_pattern("closed")
        return result

    def vesperion_phase(self) -> int:
        if self.health.max <= 0:
            return 1
        hp_pct = self.health.current / self.health.max
        if hp_pct <= 0.33:
            return 3
        if hp_pct <= 0.66:
            return 2
        return 1

    def relic_counter_for(self, relic_name: str) -> str | None:
        return self.RELIC_COUNTERS.get(relic_name)

    def guardian_counter_active(self, target: Character, guardian: str) -> bool:
        """Return whether a completed Guardian trial can answer Vesperion."""
        story_state = getattr(target, "main_story", {})
        completed = (
            story_state.get("guardian_trials_completed", {})
            if isinstance(story_state, dict)
            else {}
        )
        return isinstance(completed, dict) and bool(completed.get(guardian))

    def apply_phase_pressure(self, target: Character) -> str:
        """Apply once-per-phase final-battle pressure answered by Guardian trials."""
        phase = self.vesperion_phase()
        used = getattr(self, "_vesperion_pressure_phases_used", set())
        if phase in used:
            return ""
        used.add(phase)
        self._vesperion_pressure_phases_used = used

        messages = [self._phase_pressure_intro(phase)]
        if phase == 1:
            messages.extend(self._apply_phase_one_pressure(target))
        elif phase == 2:
            messages.extend(self._apply_phase_two_pressure(target))
        else:
            messages.extend(self._apply_phase_three_pressure(target))
        return "\n".join(message for message in messages if message)

    def _phase_pressure_intro(self, phase: int) -> str:
        if phase == 1:
            return "Vesperion lowers the Evening Star, offering mercy shaped like a closed hand."
        if phase == 2:
            return "Vesperion enters the second pattern: every star becomes a rule, and every rule tries to choose before you can."
        return "Vesperion enters the final pattern, reaching for the private place where choice becomes self."

    def _apply_phase_one_pressure(self, target: Character) -> list[str]:
        messages: list[str] = []
        if self.guardian_counter_active(target, "Hexagonum"):
            messages.append(
                "Hexagonum answers twilight's attrition with living choice that refuses to be managed into stillness."
            )
        else:
            damage = max(1, int(target.health.max * 0.08))
            target.health.current = max(1, target.health.current - damage)
            messages.append(f"Twilight attrition burns {target.name} for {damage} HP.")

        if self.guardian_counter_active(target, "Luna"):
            messages.append(
                "Luna refuses mercy that would make love into a cage; Voluntas leaves compassion free."
            )
        else:
            mana_loss = max(0, min(target.mana.current, int(target.mana.max * 0.08)))
            target.mana.current -= mana_loss
            messages.append(f"Mercy without freedom drains {mana_loss} MP.")
        return messages

    def _apply_phase_two_pressure(self, target: Character) -> list[str]:
        messages: list[str] = []
        if self.guardian_counter_active(target, "Quadrata"):
            messages.append(
                "Quadrata breaks the forced order before law becomes a lock, preserving the right to consent."
            )
        else:
            self._apply_status(target, "Silence", 1)
            messages.append(f"{target.name}'s voice is arranged into silence.")

        if self.guardian_counter_active(target, "Polaris"):
            messages.append(
                "Polaris fixes true north through the false stars without commanding the step; guidance remains an invitation."
            )
        else:
            self._apply_status(target, "Blind", 1)
            messages.append(f"False stars blur {target.name}'s aim.")
        return messages

    def _apply_phase_three_pressure(self, target: Character) -> list[str]:
        messages: list[str] = []
        if self.guardian_counter_active(target, "Triangulus"):
            messages.append(
                "Triangulus holds the chosen self against the overwrite; Voluntas keeps the name yours."
            )
        else:
            self._apply_status(target, "Silence", 2)
            messages.append(f"{target.name}'s chosen name nearly vanishes.")

        if self.guardian_counter_active(target, "Infinitas"):
            messages.append(
                "Infinitas turns the endless loop into another step freely chosen, not an eternity imposed."
            )
        else:
            damage = max(1, int(target.health.max * 0.10))
            target.health.current = max(1, target.health.current - damage)
            messages.append(f"The loop of endurance crushes {target.name} for {damage} HP.")
        return messages

    @staticmethod
    def _apply_status(target: Character, status_name: str, duration: int) -> None:
        if status_name in getattr(target, "status_immunity", []):
            return
        effect = target.status_effects.get(status_name)
        if effect is None:
            return
        effect.active = True
        effect.duration = max(getattr(effect, "duration", 0), duration)


class ReflectionPsychopomp(Humanoid):
    """Liminal self-copy that tests whether the chosen path can hold."""

    def __init__(self):
        super().__init__(
            name="Reflection Psychopomp",
            health=1400,
            mana=450,
            strength=42,
            intel=42,
            wisdom=42,
            con=42,
            charisma=42,
            dex=42,
            attack=80,
            defense=68,
            magic=84,
            magic_def=68,
            exp=0,
        )
        self.enemy_typ = "Liminal"
        self.reflection_psychopomp = True
        self.equipment = {
            "Weapon": items.NoWeapon(),
            "Armor": items.NoArmor(),
            "OffHand": items.NoOffHand(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.spellbook = {
            "Spells": {
                "Holy II": abilities.Holy2(),
                "Silence": _bounded_finale_silence(),
                "Ruin": abilities.Ruin(),
            },
            "Skills": {},
        }
        self.resistance = {
            "Fire": 0.25,
            "Ice": 0.25,
            "Electric": 0.25,
            "Water": 0.25,
            "Earth": 0.25,
            "Wind": 0.25,
            "Shadow": 0.25,
            "Holy": 0.25,
            "Poison": 1.0,
            "Physical": 0.25,
        }
        self.status_immunity = ["Death", "Poison", "Stone", "Berserk"]
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
            {"ability": "Holy II", "priority": ActionPriority.NORMAL},
            {"ability": "Silence", "priority": ActionPriority.NORMAL},
            {"ability": "Ruin", "priority": ActionPriority.NORMAL},
        ]
        self.level.pro_level = 7
        self.single_use_abilities = {"Ruin", "Silence"}
        self._mirror_resistance = dict(self.resistance)
        self._mirror_ratings = (
            self.combat.attack,
            self.combat.defense,
            self.combat.magic,
            self.combat.magic_def,
        )
        self._set_reflection_phase("mirroring")
        self.sight = True
        self.picture = "vesperion.txt"
        self.mirrored_path = {
            "class": None,
            "profile": "hybrid",
            "level": 40,
        }

    def mirror_player(self, player) -> None:
        """Lightly scale the Reflection from the current player without copying the full build."""
        level_value = max(1, int(getattr(getattr(player, "level", None), "level", 40) or 40))
        health_max = max(600, int(getattr(getattr(player, "health", None), "max", 1000) * 0.85))
        mana_max = max(180, int(getattr(getattr(player, "mana", None), "max", 400) * 0.65))
        self.health.max = health_max
        self.health.current = health_max
        self.mana.max = mana_max
        self.mana.current = mana_max
        player_combat = getattr(player, "combat", None)
        for stat in ("attack", "defense", "magic", "magic_def"):
            current = int(getattr(self.combat, stat, 0))
            player_value = getattr(player_combat, stat, getattr(player, stat, current))
            setattr(self.combat, stat, min(95, max(current, int(player_value * 0.60))))
        self.level.level = level_value
        self._mirror_path_profile(player, level_value)
        self._mirror_resistance = dict(self.resistance)
        self._mirror_ratings = (
            self.combat.attack,
            self.combat.defense,
            self.combat.magic,
            self.combat.magic_def,
        )
        self._set_reflection_phase("mirroring")

    def _mirror_path_profile(self, player, level_value: int) -> None:
        player_combat = getattr(player, "combat", None)
        player_stats = getattr(player, "stats", None)
        attack_score = int(getattr(player_combat, "attack", 0)) + int(
            getattr(player_stats, "strength", 0)
        )
        magic_score = (
            int(getattr(player_combat, "magic", 0))
            + int(getattr(player_stats, "intel", 0))
            + int(getattr(player_stats, "wisdom", 0))
        )
        class_name = getattr(getattr(player, "cls", None), "name", None)
        if attack_score >= int(magic_score * 1.2):
            profile = "martial"
            self.resistance["Physical"] = max(self.resistance.get("Physical", 0), 0.4)
            self.action_stack = [
                {"ability": "Attack", "priority": ActionPriority.HIGH},
                {"ability": "Silence", "priority": ActionPriority.NORMAL},
                {"ability": "Ruin", "priority": ActionPriority.NORMAL},
            ]
        elif magic_score >= int(attack_score * 1.2):
            profile = "mystic"
            self.combat.magic = min(95, max(self.combat.magic, int(magic_score * 0.55)))
            self.action_stack = [
                {"ability": "Holy II", "priority": ActionPriority.HIGH},
                {"ability": "Ruin", "priority": ActionPriority.HIGH},
                {"ability": "Silence", "priority": ActionPriority.NORMAL},
            ]
        else:
            profile = "hybrid"
            self.action_stack = [
                {"ability": "Attack", "priority": ActionPriority.NORMAL},
                {"ability": "Holy II", "priority": ActionPriority.NORMAL},
                {"ability": "Silence", "priority": ActionPriority.NORMAL},
                {"ability": "Ruin", "priority": ActionPriority.NORMAL},
            ]
        self.mirrored_path = {
            "class": class_name,
            "profile": profile,
            "level": level_value,
        }

    @property
    def encounter_phase_label(self) -> str:
        return (
            "Mirrored path" if self.reflection_phase == "mirroring" else "Unwritten self — exposed"
        )

    def _set_reflection_phase(self, phase: str) -> None:
        self.reflection_phase = phase
        self._reflection_turns = 0
        attack, defense, magic, magic_def = self._mirror_ratings
        self.resistance.update(self._mirror_resistance)
        if phase == "unwritten":
            attack, defense, magic, magic_def = (
                int(attack * 0.75),
                min(40, defense),
                int(magic * 0.75),
                min(40, magic_def),
            )
            for element in self.resistance:
                if element != "Poison":
                    self.resistance[element] = -0.15
        self.combat.attack = attack
        self.combat.defense = defense
        self.combat.magic = magic
        self.combat.magic_def = magic_def

    def prepare_encounter_turn(self, target: Character | None = None) -> tuple[bool, str]:
        self._reflection_turns += 1
        if self.reflection_phase == "mirroring" and self._reflection_turns > 2:
            self._set_reflection_phase("unwritten")
            return False, "The reflected path falls away; the unwritten self is exposed.\n"
        if self.reflection_phase == "unwritten" and self._reflection_turns > 5:
            self._set_reflection_phase("mirroring")
            return False, "The Reflection gathers the outline of your chosen path again.\n"
        return True, ""

    def effects(self, end: bool = False) -> str | None:
        result = super().effects(end=end)
        if end:
            self._set_reflection_phase("mirroring")
        return result


class GuardianTrialEcho(Humanoid):
    """Retry-safe Liminal combat echo used by combat-heavy Guardian trials."""

    def __init__(self, guardian_name: str, profile: str | None = None):
        self.liminal_trial_guardian = str(guardian_name)
        self.liminal_trial_profile = profile or "echo"
        super().__init__(
            name=f"{self.liminal_trial_guardian} Echo",
            health=900,
            mana=260,
            strength=36,
            intel=36,
            wisdom=36,
            con=36,
            charisma=30,
            dex=34,
            attack=88,
            defense=92,
            magic=96,
            magic_def=94,
            exp=0,
        )
        self.enemy_typ = "Liminal"
        self.guardian_trial_echo = True
        self.gold = 0
        self.equipment = {
            "Weapon": items.NoWeapon(),
            "Armor": items.NoArmor(),
            "OffHand": items.NoOffHand(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.spellbook = {
            "Spells": {"Holy II": abilities.Holy2(), "Ruin": abilities.Ruin()},
            "Skills": {},
        }
        self.resistance = {
            "Fire": 0.15,
            "Ice": 0.15,
            "Electric": 0.15,
            "Water": 0.15,
            "Earth": 0.15,
            "Wind": 0.15,
            "Shadow": 0.15,
            "Holy": 0.15,
            "Poison": 1.0,
            "Physical": 0.15,
        }
        self.status_immunity = ["Death", "Poison", "Stone", "Berserk"]
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
            {"ability": "Holy II", "priority": ActionPriority.NORMAL},
            {"ability": "Ruin", "priority": ActionPriority.NORMAL},
        ]
        if self.liminal_trial_guardian == "Triangulus":
            self.action_stack[0]["priority"] = ActionPriority.HIGH
            self.resistance["Physical"] = 0.25
            self.single_use_abilities = {"Ruin"}
            self.identity_phase = "fixed"
            self._identity_turns = 0
            self._fixed_resistance = dict(self.resistance)
            self._set_identity_phase("fixed")
        elif self.liminal_trial_guardian == "Infinitas":
            self.health.max = 1100
            self.health.current = 1100
            self.resistance["Holy"] = 0.25
            self.single_use_abilities = {"Ruin"}
            self._endurance_resistance = dict(self.resistance)
            self._set_endurance_phase("enduring")
        self.level.pro_level = (
            7 if self.liminal_trial_guardian in {"Triangulus", "Infinitas"} else 38
        )
        self.sight = True
        self.picture = "vesperion.txt"

    @property
    def encounter_phase_label(self) -> str | None:
        if self.liminal_trial_guardian == "Infinitas":
            return (
                "Enduring loop" if self.endurance_phase == "enduring" else "Broken loop — exposed"
            )
        if self.liminal_trial_guardian == "Triangulus":
            return (
                "Fixed identity"
                if self.identity_phase == "fixed"
                else "Fractured identity — exposed"
            )
        return None

    def _set_identity_phase(self, phase: str) -> None:
        self.identity_phase = phase
        self._identity_turns = 0
        fixed = phase == "fixed"
        self.combat.attack = 74 if fixed else 56
        self.combat.defense = 68 if fixed else 35
        self.combat.magic = 72 if fixed else 54
        self.combat.magic_def = 68 if fixed else 35
        self.resistance.update(self._fixed_resistance)
        if not fixed:
            # Every damage path has a response window; poison immunity remains.
            for element in self.resistance:
                if element != "Poison":
                    self.resistance[element] = -0.15

    def _set_endurance_phase(self, phase: str) -> None:
        self.endurance_phase = phase
        self._endurance_turns = 0
        enduring = phase == "enduring"
        self.combat.attack = 76 if enduring else 55
        self.combat.defense = 74 if enduring else 37
        self.combat.magic = 76 if enduring else 52
        self.combat.magic_def = 72 if enduring else 37
        self.resistance.update(self._endurance_resistance)
        if not enduring:
            for element in self.resistance:
                if element != "Poison":
                    self.resistance[element] = -0.15

    def _prepare_endurance_turn(self) -> tuple[bool, str]:
        self._endurance_turns += 1
        if self.endurance_phase == "enduring" and self._endurance_turns > 3:
            self._set_endurance_phase("broken")
            return False, "The endless loop breaks. Strike now, or take a breath to recover.\n"
        if self.endurance_phase == "broken" and self._endurance_turns > 5:
            self._set_endurance_phase("enduring")
            return False, "The Echo gathers itself for another cycle of endurance.\n"
        return True, ""

    def prepare_encounter_turn(self, target: Character | None = None) -> tuple[bool, str]:
        if self.liminal_trial_guardian == "Infinitas":
            return self._prepare_endurance_turn()
        if self.liminal_trial_guardian != "Triangulus":
            return True, ""
        self._identity_turns += 1
        if self.identity_phase == "fixed" and self._identity_turns > 2:
            self._set_identity_phase("fractured")
            return (
                False,
                "The Echo's imposed identity fractures. Strike while its defenses are exposed.\n",
            )
        if self.identity_phase == "fractured" and self._identity_turns > 5:
            self._set_identity_phase("fixed")
            return False, "The Echo gathers its fixed identity again; its defenses return.\n"
        return True, ""

    def effects(self, end: bool = False) -> str | None:
        result = super().effects(end=end)
        if end:
            if self.liminal_trial_guardian == "Triangulus":
                self._set_identity_phase("fixed")
            elif self.liminal_trial_guardian == "Infinitas":
                self._set_endurance_phase("enduring")
        return result


class BrainGorger(Aberration):

    def __init__(self):
        super().__init__(
            name="Brain Gorger",
            health=random.randint(310, 420),
            mana=250,
            strength=27,
            intel=40,
            wisdom=35,
            con=31,
            charisma=25,
            dex=36,
            attack=62,
            defense=47,
            magic=70,
            magic_def=67,
            exp=random.randint(1050, 1310),
        )
        self.status_effects["Blind"] = StatusEffect(True, -1)
        self.equipment = {
            "Weapon": items.Claw3(),
            "Armor": items.NoArmor(),
            "OffHand": items.Claw3(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.gold = random.randint(320, 515)
        self.spellbook = {
            "Spells": {"Terrify": _bounded_terrify(), "Weaken Mind": abilities.WeakenMind()},
            "Skills": {
                "Brain Gorge": abilities.BrainGorge(),
                "Mana Shield": abilities.ManaShield(),
            },
        }
        self.resistance["Fire"] = 0.25
        self.resistance["Ice"] = 0.25
        self.resistance["Electric"] = 0.25
        self.resistance["Water"] = 0.25
        self.resistance["Earth"] = 0.25
        self.resistance["Wind"] = 0.25
        self.resistance["Poison"] = 1.0
        self.status_immunity = ["Poison"]
        # Once dispelled or exhausted, the ward cannot be restored during
        # this encounter. Preserve its usual MP cost and redirection share.
        self.single_use_abilities = {"Terrify", "Mana Shield"}
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
            {"ability": "Brain Gorge", "priority": ActionPriority.NORMAL},
            {"ability": "Weaken Mind", "priority": ActionPriority.NORMAL},
            {"ability": "Terrify", "priority": ActionPriority.NORMAL},
            {
                "ability": "Mana Shield",
                "priority": ActionPriority.HIGH,
                "priority_if": {
                    "self_mana_pct_lt": 0.25,
                    "priority": ActionPriority.SKIP,
                    "else": ActionPriority.HIGH,
                },
            },
        ]
        self.level.pro_level = 5
        self.picture = "braingorger.txt"


class Domingo(Aberration):
    """
    Level 5 Special Boss - guards fifth of six relics (LUNA) required to beat the final boss
    """

    def __init__(self):
        super().__init__(
            name="Domingo",
            health=750,
            mana=240,
            strength=20,
            intel=28,
            wisdom=24,
            con=24,
            charisma=24,
            dex=19,
            attack=38,
            defense=42,
            magic=62,
            magic_def=47,
            exp=40000,
        )
        self.equipment = {
            "Weapon": items.NoWeapon(),
            "Armor": items.NoArmor(),
            "OffHand": items.NoOffHand(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.gold = 25000
        self.spellbook = {
            "Spells": {
                "Magic Missile II": abilities.MagicMissile2(),
                "Desoul": abilities.Desoul(),
                "Boost": abilities.Boost(),
                "Ice Block": abilities.IceBlock(),
            },
            "Skills": {
                "Focused Photon Sphere": abilities.FocusedPhotonSphere(),
                "Mana Shield": abilities.ManaShield2(),
            },
        }
        self.flying = True
        self.resistance = {
            "Fire": 0.25,
            "Ice": 0.25,
            "Electric": 0.25,
            "Water": 0.25,
            "Earth": 1.0,
            "Wind": -0.25,
            "Shadow": 0.25,
            "Holy": 0.25,
            "Poison": 0.25,
            "Physical": 0,
        }
        self.status_immunity = ["Death", "Stone"]
        self.single_use_abilities = {
            "Focused Photon Sphere",
            "Mana Shield",
            "Boost",
            "Desoul",
            "Ice Block",
        }
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
            {"ability": "Magic Missile II", "priority": ActionPriority.NORMAL},
            {"ability": "Focused Photon Sphere", "priority": ActionPriority.HIGH, "opening": True},
            {
                "ability": "Desoul",
                "priority": ActionPriority.SKIP,
                "priority_if": {
                    "self_hp_pct_lt": 0.35,
                    "priority": ActionPriority.LOW,
                    "else": ActionPriority.SKIP,
                },
            },
            {
                "ability": "Boost",
                "priority": ActionPriority.LOW,
                "priority_if": {
                    "self_stat": "Magic",
                    "priority": ActionPriority.LOW,
                    "else": ActionPriority.LOW,
                },
            },
            {
                "ability": "Ice Block",
                "priority": ActionPriority.LOW,
                "priority_if": [
                    {"condition": "self_hp_pct_lt", "value": 0.1, "priority": ActionPriority.HIGH},
                    {
                        "condition": "self_mana_pct_lt",
                        "value": 0.1,
                        "priority": ActionPriority.HIGH,
                    },
                    {
                        "condition": "self_hp_pct_lt",
                        "value": 0.5,
                        "priority": ActionPriority.NORMAL,
                    },
                    {
                        "condition": "self_mana_pct_lt",
                        "value": 0.5,
                        "priority": ActionPriority.NORMAL,
                    },
                ],
            },
            {
                "ability": "Mana Shield",
                "priority": ActionPriority.HIGH,
                "priority_if": {
                    "self_mana_pct_lt": 0.25,
                    "priority": ActionPriority.SKIP,
                    "else": ActionPriority.HIGH,
                },
            },
        ]
        self.level.pro_level = 5
        self.sight = True
        self.picture = "domingo.txt"


class RedDragon(Dragon):
    """
    Level 5 Boss
    Highly resistant to spells and will heal from fire spells
    """

    use_boss_phases = True

    def __init__(self):
        super().__init__(
            name="Red Dragon",
            health=1450 if self.use_boss_phases else 1900,
            mana=300 if self.use_boss_phases else 500,
            strength=48,
            intel=34,
            wisdom=42,
            con=52,
            charisma=38,
            dex=22 if self.use_boss_phases else 32,
            attack=82 if self.use_boss_phases else 118,
            defense=100 if self.use_boss_phases else 124,
            magic=68 if self.use_boss_phases else 96,
            magic_def=115 if self.use_boss_phases else 148,
            exp=80000,
        )
        self.equipment = {
            "Weapon": items.DragonTail2(),
            "Armor": items.DragonScale(),
            "OffHand": items.DragonClaw2(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.gold = 50000
        self.inventory["Item"] = [items.random_item(7)]
        self.spellbook = {
            "Spells": {
                "Regen": abilities.Regen2(),
                "Volcano": abilities.Volcano(),
                "Photon Sphere": abilities.PhotonSphere(),
            },
            "Skills": {
                "Mortal Strike": abilities.MortalStrike2(),
                "Doublecast": abilities.Doublecast(),
                "Dragon Breath (Fire)": abilities.DragonBreathFire(),
            },
        }
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
            {"ability": "Volcano", "priority": ActionPriority.LOW},
            {"ability": "Photon Sphere", "priority": ActionPriority.LOW},
            {"ability": "Regen", "priority": ActionPriority.LOW_HP_ONLY, "hp_threshold": 0.45},
            {"ability": "Mortal Strike", "priority": ActionPriority.LOW},
            {"ability": "Doublecast", "priority": ActionPriority.NORMAL},
            {
                "ability": "Dragon Breath (Fire)",
                "priority": ActionPriority.LOW,
                "delay": 2,
                "telegraph": "inhaling deeply, roaring flames building in its maw",
            },
        ]
        self.flying = True
        self.resistance = {
            "Fire": 1.5,
            "Ice": 0.5,
            "Electric": 0.5,
            "Water": 0.5,
            "Earth": 1.0,
            "Wind": -0.25,
            "Shadow": 0.5,
            "Holy": 0.5,
            "Poison": 0.75,
            "Physical": 0.25,
        }
        self.status_immunity = ["Death", "Poison", "Stone"]
        self.level.pro_level = 5
        self.sight = True
        self.picture = "reddragon.txt"
        if self.use_boss_phases:
            # Boss-only instances: avoid long random tail stuns and uncapped
            # multi-cast healing; keep the shared dragon equipment and spells.
            self.equipment["Weapon"].damage = 44
            self.equipment["Weapon"].special = False
            self.equipment["OffHand"].damage = 32
            regen = self.spellbook["Spells"]["Regen"]
            regen.heal = 0.06
            regen.turns = 2
            breath = self.spellbook["Skills"]["Dragon Breath (Fire)"]
            breath.guardable_charge = True
            breath._effects[0].guardable = True
            breath._telegraph_message = (
                "inhaling deeply; Defend or interrupt before the fire breath"
            )
            self.spellbook["Skills"]["Doublecast"]._effects[0].exclude_spells.append("Regen")
            self.single_use_abilities = {
                "Dragon Breath (Fire)",
                "Regen",
                "Doublecast",
                "Mortal Strike",
            }
            for row in self.action_stack:
                if row["ability"] == "Dragon Breath (Fire)":
                    row.update(opening=True, telegraph=breath._telegraph_message)
            self._all_boss_actions = self.action_stack
            self.flight_phase = "airborne"
            self._phase_turns = 0

    @property
    def encounter_phase_label(self) -> str | None:
        if not self.use_boss_phases:
            return None
        breath = self.spellbook["Skills"]["Dragon Breath (Fire)"]
        if breath.charging:
            return f"Fire breath charging ({breath.charge_turns})"
        return "Airborne" if self.flight_phase == "airborne" else "Grounded — scales exposed"

    def _set_flight_phase(self, phase: str) -> None:
        self.flight_phase = phase
        self._phase_turns = 0
        airborne = phase == "airborne"
        self.flying = airborne
        self.combat.attack = 82 if airborne else 65
        self.combat.defense = 100 if airborne else 50
        self.combat.magic = 68 if airborne else 58
        self.combat.magic_def = 115 if airborne else 50
        self.resistance.update(
            Physical=0.25 if airborne else 0.0,
            Ice=0.5 if airborne else -0.5,
            Water=0.5 if airborne else -0.5,
            Earth=1.0 if airborne else 0.0,
        )
        if airborne:
            self._used_single_use_abilities.discard("Dragon Breath (Fire)")
        # Grounded windows cannot start a new breath. Airborne windows
        # reserve their first legal action for breath, not burst spell chains.
        allowed = (
            {"Attack", "Dragon Breath (Fire)"}
            if airborne
            else {"Attack", "Volcano", "Photon Sphere", "Regen", "Mortal Strike", "Doublecast"}
        )
        self.action_stack = [row for row in self._all_boss_actions if row["ability"] in allowed]

    def prepare_encounter_turn(self, target: Character | None = None) -> tuple[bool, str]:
        if not self.use_boss_phases:
            return True, ""
        breath = self.spellbook["Skills"]["Dragon Breath (Fire)"]
        if self.flight_phase == "airborne":
            if breath.charging:
                return True, ""
            if "Dragon Breath (Fire)" in self._used_single_use_abilities or self._phase_turns >= 2:
                self._set_flight_phase("grounded")
                return (
                    False,
                    "Red Dragon lands, panting. Its exposed scales are vulnerable to physical, ice and water attacks.\n",
                )
            self._phase_turns += 1
            self.action_stack = [
                row
                for row in self._all_boss_actions
                if row["ability"] in {"Attack", "Dragon Breath (Fire)"}
            ]
            return True, ""
        self._phase_turns += 1
        if self._phase_turns > 5:
            self._set_flight_phase("airborne")
            return False, "Red Dragon takes flight; prepare for another fire breath.\n"
        if self._phase_turns == 5:
            return True, "Red Dragon spreads its wings, preparing to take flight.\n"
        return True, ""

    def effects(self, end: bool = False) -> str | None:
        result = super().effects(end=end)
        if end and self.use_boss_phases:
            self._set_flight_phase("airborne")
            self.action_stack = self._all_boss_actions
        return result

    def special_attack(self, target: Character) -> str:
        return abilities.BreatheFire().use(self, target)


class RedDragon2(RedDragon):
    """
    Transform Level 4 creature
    """

    use_boss_phases = False

    def __init__(self):
        super().__init__()
        self.stats = Stats(0, 0, 0, 0, 0, 0)
        self.combat = Combat(0, 0, 0, 0)


class Circe(Humanoid):
    """ """

    def __init__(self):
        super().__init__(
            name="Circe",
            health=800,
            mana=425,
            strength=35,
            intel=51,
            wisdom=44,
            con=31,
            charisma=48,
            dex=36,
            attack=92,
            defense=77,
            magic=101,
            magic_def=99,
            exp=40000,
        )
        self.equipment = {
            "Weapon": items.Khatvanga(),
            "Armor": items.MerlinRobe(),
            "OffHand": items.InfernalGrimoire(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.gold = 18000
        self.inventory["Item"] = [items.random_item(6)]
        self.spellbook = {
            "Spells": {
                "Hex": abilities.Hex(),
                "Sleep": abilities.Sleep(),
                "Enfeeble": abilities.Enfeeble(),
                "Mirror Image": abilities.MirrorImage2(),
                "Magic Missile": abilities.MagicMissile3(),
                "Prismatic Cataclysm": abilities.PrismaticCataclysm(),
            },
            "Skills": {
                "Mana Shield": abilities.ManaShield(),
            },
        }
        self.resistance = {
            "Fire": 0.25,
            "Ice": 0.25,
            "Electric": 0.25,
            "Water": 0.25,
            "Earth": 0.25,
            "Wind": 0.25,
            "Shadow": 0.5,
            "Holy": -0.25,
            "Poison": 0.5,
            "Physical": 0.1,
        }
        self.status_immunity = ["Death", "Stone", "Sleep", "Disarm"]
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.LOW},
            {"ability": "Magic Missile", "priority": ActionPriority.NORMAL},
            {"ability": "Prismatic Cataclysm", "priority": ActionPriority.LOW},
            {"ability": "Hex", "priority": ActionPriority.NORMAL},
            {
                "ability": "Sleep",
                "priority": ActionPriority.NORMAL,
                "priority_if": {
                    "target_status": "Sleep",
                    "priority": ActionPriority.SKIP,
                    "else": ActionPriority.NORMAL,
                },
            },
            {"ability": "Enfeeble", "priority": ActionPriority.NORMAL},
            {"ability": "Mirror Image", "priority": ActionPriority.HIGH},
            {
                "ability": "Mana Shield",
                "priority": ActionPriority.HIGH,
                "priority_if": {
                    "self_mana_pct_lt": 0.2,
                    "priority": ActionPriority.SKIP,
                    "else": ActionPriority.HIGH,
                },
            },
        ]
        self.level.pro_level = 5
        self.sight = True
        self.picture = "nighthag.txt"


class Merzhin(Humanoid):
    """
    Breton name for Merlin; Maid of the Spring gives quest to defeat
    Create additional map for wizard's realm
    Can't die in Realm of Cambion, death will return to UndergroundSpring and reset level
    Special map tiles
    - anti-magic field (can't cast spells and/or skills)
    -
    """

    def __init__(self):
        super().__init__(
            name="Merzhin",
            health=1500,
            mana=2000,
            strength=32,
            intel=61,
            wisdom=58,
            con=28,
            charisma=35,
            dex=32,
            attack=103,
            defense=101,
            magic=140,
            magic_def=164,
            exp=90000,
        )
        self.equipment = {
            "Weapon": items.Khatvanga(),
            "Armor": items.MerlinRobe(),
            "OffHand": items.Vedas(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.gold = 125000
        self.inventory["Codex of Eternity"] = [items.CodexEternity]
        self.inventory["Master Key"] = [items.MasterKey]
        self.spellbook = {
            "Spells": {
                "Mirror Image": abilities.MirrorImage2(),
                "Magic Missile": abilities.MagicMissile3(),
                "Photon Sphere": abilities.PhotonSphere(),
                "Boost": abilities.Boost(),
                "Ruin": abilities.Ruin(),
            },
            "Skills": {
                "Mana Shield": abilities.ManaShield2(),
                "Focused Disintegrate": abilities.FocusedDisintegrate(),
            },
        }
        self.status_immunity = ["Death", "Stone", "Disarm"]
        # Once the player survives or dispels these expensive defenses and
        # burst spells, Merzhin cannot repeatedly restore the same barrier.
        # Magic Missile, Ruin and Attack remain available throughout.
        self.single_use_abilities = {
            "Focused Disintegrate",
            "Boost",
            "Mirror Image",
            "Mana Shield",
            "Photon Sphere",
        }
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
            {"ability": "Magic Missile", "priority": ActionPriority.NORMAL},
            {"ability": "Photon Sphere", "priority": ActionPriority.NORMAL},
            {"ability": "Ruin", "priority": ActionPriority.NORMAL},
            {"ability": "Focused Disintegrate", "priority": ActionPriority.HIGH},
            {
                "ability": "Boost",
                "priority": ActionPriority.NORMAL,
                "priority_if": {
                    "self_stat": "Magic",
                    "priority": ActionPriority.LOW,
                    "else": ActionPriority.NORMAL,
                },
            },
            {"ability": "Mirror Image", "priority": ActionPriority.HIGH},
            {
                "ability": "Mana Shield",
                "priority": ActionPriority.HIGH,
                "priority_if": {
                    "self_mana_pct_lt": 0.25,
                    "priority": ActionPriority.SKIP,
                    "else": ActionPriority.HIGH,
                },
            },
        ]
        self.level.pro_level = 6
        self.sight = True
        self.picture = "merzhin.txt"

    @property
    def encounter_phase_label(self) -> str | None:
        focus = self.spellbook["Skills"]["Focused Disintegrate"]
        if focus.charging:
            return f"Disintegration spell forming ({focus.charge_turns})"
        return None


# Final Boss Guard
class Cerberus(Fiend):
    """
    Level 6 Special Boss - guards sixth and final of six relics (INFINITAS) required to beat the final boss
    """

    def __init__(self):
        super().__init__(
            name="Cerberus",
            health=1800,
            mana=280,
            strength=65,
            intel=28,
            wisdom=45,
            con=60,
            charisma=40,
            dex=25,
            attack=88,
            defense=100,
            magic=86,
            magic_def=100,
            exp=120000,
        )
        self.equipment = {
            "Weapon": items.CerberusBite(),
            "Armor": items.CerberusHide(),
            "OffHand": items.CerberusClaw(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.gold = 100000
        self.inventory["Item"] = [items.random_item(8)]
        self.spellbook = {
            "Spells": {"Regen": abilities.Regen3(), "Shell": abilities.Shell()},
            "Skills": {"Three-Headed Maul": abilities.CerberusMaul(), "Trip": abilities.Trip()},
        }
        self.resistance["Fire"] = 1
        self.resistance["Ice"] = -0.25
        self.resistance["Electric"] = 0.5
        self.resistance["Holy"] = 0.25
        self.resistance["Physical"] = 0.5
        self.status_immunity = ["Death", "Stone"]
        # Encounter-local equipment and spell instances. The cooled hide
        # loses its retaliatory fire during the recovery window.
        self.equipment["Weapon"].damage = 38
        self.equipment["OffHand"].damage = 25
        self._hot_hide = self.equipment["Armor"]
        self._hot_hide.armor = 26
        self._hot_hide.fire_damage = 18
        self._cool_hide = items.CerberusHide()
        self._cool_hide.armor = 10
        self._cool_hide.special = False
        regen = self.spellbook["Spells"]["Regen"]
        regen.heal = 0.05
        regen.turns = 2
        trip = self.spellbook["Skills"]["Trip"]
        trip._duration_stat = None
        trip._duration = 1
        self.single_use_abilities = {"Three-Headed Maul", "Trip", "Regen", "Shell"}
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
            {"ability": "Three-Headed Maul", "priority": ActionPriority.HIGH, "opening": True},
            {"ability": "Trip", "priority": ActionPriority.NORMAL},
            {
                "ability": "Regen",
                "priority": ActionPriority.NORMAL,
                "priority_if": [
                    {"condition": "self_hp_pct_lt", "value": 50, "priority": ActionPriority.HIGH},
                    {"condition": "self_status", "value": "Regen", "priority": ActionPriority.LOW},
                ],
            },
            {
                "ability": "Shell",
                "priority": ActionPriority.NORMAL,
                "priority_if": {
                    "self_status": "Shell",
                    "priority": ActionPriority.SKIP,
                    "else": ActionPriority.NORMAL,
                },
            },
        ]
        self.level.pro_level = 6
        self.sight = True
        self.picture = "cerberus.txt"
        self._all_boss_actions = self.action_stack
        self.maul_phase = "guarding"
        self._phase_turns = 0

    @property
    def encounter_phase_label(self) -> str:
        maul = self.spellbook["Skills"]["Three-Headed Maul"]
        if maul.charging:
            return f"Three-headed maul charging ({maul.charge_turns})"
        return "Heated hide" if self.maul_phase == "guarding" else "Recovering — hide cooled"

    @property
    def companion_auto_attack_hazard(self) -> bool:
        """The heated hide retaliates against automatic companion attacks."""
        return self.maul_phase == "guarding"

    def _set_maul_phase(self, phase: str) -> None:
        self.maul_phase = phase
        self._phase_turns = 0
        guarding = phase == "guarding"
        self.equipment["Armor"] = self._hot_hide if guarding else self._cool_hide
        self.combat.attack = 88 if guarding else 60
        self.combat.defense = 100 if guarding else 52
        self.combat.magic_def = 100 if guarding else 52
        self.resistance.update(
            Physical=0.5 if guarding else 0.0,
            Ice=-0.25 if guarding else -0.5,
            Holy=0.25 if guarding else -0.25,
        )
        if guarding:
            self._used_single_use_abilities.discard("Three-Headed Maul")
        allowed = (
            {"Attack", "Three-Headed Maul", "Trip"} if guarding else {"Attack", "Regen", "Shell"}
        )
        self.action_stack = [row for row in self._all_boss_actions if row["ability"] in allowed]

    def prepare_encounter_turn(self, target: Character | None = None) -> tuple[bool, str]:
        maul = self.spellbook["Skills"]["Three-Headed Maul"]
        if self.maul_phase == "guarding":
            if maul.charging:
                return True, ""
            if "Three-Headed Maul" in self._used_single_use_abilities or self._phase_turns >= 2:
                self._set_maul_phase("recovering")
                return (
                    False,
                    "Cerberus's three heads pant. Its hide cools, losing its fire retaliation; attack now.\n",
                )
            self._phase_turns += 1
            self.action_stack = [
                row
                for row in self._all_boss_actions
                if row["ability"] in {"Attack", "Three-Headed Maul", "Trip"}
            ]
            return True, ""
        self._phase_turns += 1
        if self._phase_turns > 5:
            self._set_maul_phase("guarding")
            return False, "Cerberus's hide reignites; all three heads prepare another maul.\n"
        if self._phase_turns == 5:
            return True, "Flames start to return to Cerberus's hide.\n"
        return True, ""

    def effects(self, end: bool = False) -> str | None:
        result = super().effects(end=end)
        if end:
            self._set_maul_phase("guarding")
            self.action_stack = self._all_boss_actions
        return result


class CambionAcolyte(Fiend):
    """
    Support companion for the Devil boss.

    This is implemented as a "familiar-style" helper: the Devil's
    familiar_turn() delegates to CambionAcolyte.support_turn().
    """

    def __init__(self):
        super().__init__(
            name="Cambion Acolyte",
            health=900,
            mana=500,
            strength=24,
            intel=34,
            wisdom=36,
            con=28,
            charisma=22,
            dex=26,
            attack=55,
            defense=60,
            magic=80,
            magic_def=75,
            exp=0,
        )
        self.equipment = {
            "Weapon": items.RuneStaff(),
            "Armor": items.StuddedLeather(),
            "OffHand": items.NoOffHand(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.spellbook = {
            "Spells": {
                "Regen": abilities.Regen3(),
                "Shell": abilities.Shell(),
                "Boost": abilities.Boost(),
            },
            "Skills": {},
        }
        self.resistance["Shadow"] = 0.5
        self.resistance["Holy"] = -0.25
        self.status_immunity = ["Death", "Stone"]
        self.level.pro_level = 99
        self.picture = "imp.txt"

    @staticmethod
    def _regen_active(ch: Character) -> bool:
        try:
            return bool(ch.magic_effects.get("Regen").active)
        except Exception:
            return False

    @staticmethod
    def _shell_active(ch: Character) -> bool:
        """
        Shell is implemented as a Magic Defense stat buff (see shell.yaml).

        We treat it as active when the target has an active Magic Defense stat effect.
        """
        try:
            return bool(ch.stat_effects.get("Magic Defense").active)
        except Exception:
            return False

    def support_turn(self, *, boss: Character, player: Character) -> str:
        """
        Deterministic support-only logic:
        1) Apply Shell if not active
        2) Apply Regen if boss HP < 70% and Regen not active
        3) Otherwise do nothing
        """
        if boss is None or not getattr(boss, "is_alive", lambda: False)():
            return ""

        # 1) Shell (defensive buff)
        shell = self.spellbook.get("Spells", {}).get("Shell")
        if shell and not self._shell_active(boss):
            if self.mana.current >= getattr(shell, "cost", 0):
                msg = "Cambion Acolyte chants...\n"
                msg += f"{self.name} casts Shell.\n"
                msg += str(shell.cast(self, target=boss))
                return msg

        # 2) Regen (only when needed)
        regen = self.spellbook.get("Spells", {}).get("Regen")
        if regen and boss.health.max and (boss.health.current / boss.health.max) < 0.70:
            if not self._regen_active(boss) and self.mana.current >= getattr(regen, "cost", 0):
                # Heal/HoT spells default to self-target unless fam=True; we want
                # the acolyte to target the boss, while still paying the mana cost.
                self.mana.current -= int(getattr(regen, "cost", 0) or 0)
                msg = "Cambion Acolyte chants...\n"
                msg += f"{self.name} casts Regen.\n"
                msg += str(regen.cast(self, target=boss, special=True, fam=True))
                return msg

        return ""


# Final Boss
class Devil(Fiend):
    """
    Final Boss; highly resistant to spells; immune to weapon damage except ultimate weapons
    Aided in combat by his acolyte.
    Choose Fate ability:
     if Attack is chosen, damage mod is increased (increases attack damage and armor)
     if Hellfire is chosen, spell mod is increased (increase magic, healing, and magic defense)
     if Crush is chosen, both damage and spell mod decrease
    """

    def __init__(self):
        super().__init__(
            name="The Devil",
            health=3500,
            mana=800,
            strength=65,
            intel=48,
            wisdom=60,
            con=70,
            charisma=70,
            dex=40,
            attack=170,
            defense=170,
            magic=150,
            magic_def=140,
            exp=0,
        )
        self.equipment = {
            "Weapon": items.DevilBlade(),
            "Armor": items.DevilSkin(),
            "OffHand": items.DevilBlade(),
            "Ring": items.NoRing(),
            "Pendant": items.NoPendant(),
        }
        self.spellbook = {
            "Spells": {
                "Hellfire": abilities.Hellfire(),
                "Terrify": abilities.Terrify(),
                "Regen": abilities.Regen3(),
            },
            "Skills": {
                "Choose Fate": abilities.ChooseFate(),
                "Crush": abilities.Crush(),
                "Parry": abilities.Parry(),
            },
        }
        self.resistance = {
            "Fire": 0.5,
            "Ice": 0.5,
            "Electric": 0.5,
            "Water": 0.5,
            "Earth": 0.5,
            "Wind": 0.5,
            "Shadow": 0.5,
            "Holy": -0.25,
            "Poison": 1.0,
            "Physical": 1.0,
        }
        self.status_immunity = ["Death", "Poison", "Stone"]
        self.damage_mod = 0
        self.spell_mod = 0
        self.action_stack = [
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
            {"ability": "Choose Fate", "priority": ActionPriority.NORMAL},
            {"ability": "Hellfire", "priority": ActionPriority.NORMAL},
            {"ability": "Terrify", "priority": ActionPriority.NORMAL},
            {
                "ability": "Regen",
                "priority": ActionPriority.NORMAL,
                "priority_if": [
                    {"condition": "self_hp_pct_lt", "value": 50, "priority": ActionPriority.HIGH},
                    {"condition": "self_status", "value": "Regen", "priority": ActionPriority.LOW},
                ],
            },
            {"ability": "Crush", "priority": ActionPriority.LOW},
        ]
        self.level.pro_level = 99
        self.sight = True
        self.picture = "devil.txt"
        # Support companion (acts during companion_turn via familiar_turn()).
        self.acolyte = CambionAcolyte()

    def familiar_turn(self, target: Character) -> str:
        try:
            if hasattr(self, "acolyte") and self.acolyte and self.acolyte.mana.current > 0:
                return self.acolyte.support_turn(boss=self, player=target)
        except Exception:
            pass
        return ""

    def check_mod(
        self,
        mod: str,
        enemy: Character | None = None,
        typ: str | None = None,
        luck_factor: int = 1,
        ultimate: bool = False,
        ignore: bool = False,
    ) -> int | float:
        class_mod = 0
        berserk_per = (
            int(self.status_effects["Berserk"].active) * 0.1
        )  # berserk increases damage by 10%
        disarm_damage_multiplier = 0.5 if self.is_disarmed() else 1.0
        if mod == "weapon":
            weapon_mod = self.equipment["Weapon"].damage * int(not self.is_disarmed())
            weapon_mod += self.stat_effects["Attack"].extra * self.stat_effects["Attack"].active
            total_mod = (weapon_mod + class_mod + self.combat.attack) * disarm_damage_multiplier
            return max(0, int(total_mod * (1 + berserk_per)))
        if mod == "offhand":
            off_mod = self.equipment["OffHand"].damage
            class_mod += self.damage_mod
            off_mod += self.stat_effects["Attack"].extra * self.stat_effects["Attack"].active
            return max(0, int((off_mod + class_mod + self.combat.attack) * (0.75 + berserk_per)))
        if mod == "armor":
            class_mod += self.damage_mod
            armor_mod = self.equipment["Armor"].armor
            armor_mod += self.stat_effects["Defense"].extra * self.stat_effects["Defense"].active
            return max(0, (armor_mod * (not ignore)) + class_mod + self.combat.defense)
        if mod == "magic":
            magic_mod = int(self.stats.intel // 4) * 10
            class_mod += self.spell_mod
            magic_mod += self.stat_effects["Magic"].extra * self.stat_effects["Magic"].active
            return max(0, magic_mod + class_mod + self.combat.magic)
        if mod == "magic def":
            m_def_mod = int(self.stats.wisdom) + (int(self.stats.charisma) // 2)
            class_mod += self.spell_mod
            m_def_mod += (
                self.stat_effects["Magic Defense"].extra * self.stat_effects["Magic Defense"].active
            )
            return max(0, m_def_mod + class_mod + self.combat.magic_def)
        if mod == "heal":
            class_mod += self.spell_mod
            heal_mod = self.stats.wisdom * self.level.pro_level
            heal_mod += self.stat_effects["Magic"].extra * self.stat_effects["Magic"].active
            return max(0, heal_mod + class_mod + self.combat.magic)
        if mod == "resist":
            if ultimate and typ == "Physical":  # ultimate weapons bypass Physical resistance
                return 0.0
            res_mod = self.resistance.get(typ, 0)
            if self.flying:
                if typ == "Wind":
                    res_mod = -0.25
            return res_mod
        if mod == "luck":
            lf = max(1, int(luck_factor))
            base = int(self.stats.charisma) + int(self.stats.wisdom)
            return max(0, (base * 2) // lf)
        if mod == "speed":
            speed_mod = self.stats.dex
            speed_mod += self.stat_effects["Speed"].extra * self.stat_effects["Speed"].active
            return speed_mod
        return 0
