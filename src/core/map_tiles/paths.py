"""Foundational dungeon paths, walls, and terrain tiles."""

from src.core.randomness import gameplay_random as random

from .. import enemies, items, thieves_guild
from ..combat import CombatEncounter
from ..constants import (
    BASEMENT_BREACH,
    BASEMENT_TUNNEL_ENTRY,
    CONSERVATORY_ENTRANCE,
    CONSERVATORY_EXIT,
    CONSERVATORY_GUARDS,
    CONSERVATORY_RECORDS,
    FOUNDRY_ENTRANCE,
    FOUNDRY_EXIT,
    FOUNDRY_GUARDS,
    FOUNDRY_RECORDS,
    FOUNDRY_RELEASE,
    GROTTO_CHANNEL,
    GROTTO_ENTRANCE,
    GROTTO_EXIT,
    SURVEY_CORRECTED_MARKER,
    SURVEY_ENTRANCE,
    SURVEY_EXIT,
    SURVEY_LEDGER,
    SURVEY_OLD_MARKER,
    WATCHPOST_ENTRANCE,
    WATCHPOST_EXIT,
    dungeon_depth,
)
from .rules import (
    _CARDINAL_DIRECTIONS,
    JESTER_TOKENS_REQUIRED,
    REALM_OF_CAMBION_LEVEL,
    _apply_cambion_antimagic,
    check_fake_wall,
    jester_token_count,
    nature_communion_text,
    quest_biased_random_enemy,
    reveal_cambion_code_clue,
)


class MapTile:

    def __init__(self, x, y, z):
        self.x = x
        self.y = y
        self.z = z
        self.near = False
        self.visited = False  # tells whether the tile has been visited by player_char
        self.enter = True  # keeps player_char from entering walls
        self.special = False
        self.open = False

    def intro_text(self, game):
        intro_str = ""
        if items.can_detect_fake_walls(game.player_char):
            intro_str += check_fake_wall(self, game)
        return intro_str

    def modify_player(self, game):
        raise NotImplementedError()

    def available_actions(self, player_char):
        """Returns all the available actions in this room."""
        raise NotImplementedError()

    def adjacent_visited(self, player_char):
        """Changes visited parameter for 4 adjacent tiles"""
        # reveals 4 spaces in cardinal directions
        see = [True] * 4
        try:
            if "LockedDoor" in str(self):
                if (
                    not self.open
                    and self.blocked == "East"
                    and not player_char.world_dict[(self.x + 1, self.y, self.z)].near
                ):
                    see[0] = False
            player_char.world_dict[(self.x + 1, self.y, self.z)].near = see[0]
        except KeyError:
            pass
        try:
            if "LockedDoor" in str(self):
                if (
                    not self.open
                    and self.blocked == "West"
                    and not player_char.world_dict[(self.x - 1, self.y, self.z)].near
                ):
                    see[1] = False
            player_char.world_dict[(self.x - 1, self.y, self.z)].near = see[1]
        except KeyError:
            pass
        try:
            if "LockedDoor" in str(self) or "FinalBlocker" in str(self):
                if (
                    not self.open
                    and self.blocked == "North"
                    and not player_char.world_dict[(self.x, self.y - 1, self.z)].near
                ):
                    see[2] = False
            player_char.world_dict[(self.x, self.y - 1, self.z)].near = see[2]
        except KeyError:
            pass
        try:
            if "LockedDoor" in str(self):
                if (
                    not self.open
                    and self.blocked == "South"
                    and not player_char.world_dict[(self.x, self.y + 1, self.z)].near
                ):
                    see[3] = False
            player_char.world_dict[(self.x, self.y + 1, self.z)].near = see[3]
        except KeyError:
            pass


class StairsUp(MapTile):

    def intro_text(self, game):
        intro_str = super().intro_text(game)
        intro_str += (
            f"{game.player_char.name} sees a flight of stairs going up.\n" f"(Enter 'u' to use)\n"
        )
        return intro_str

    def modify_player(self, game):
        self.visited = True
        self.adjacent_visited(game.player_char)

    def available_actions(self, player_char):
        return []


class StairsDown(MapTile):

    def intro_text(self, game):
        intro_str = super().intro_text(game)
        intro_str += (
            f"{game.player_char.name} sees a flight of stairs going down.\n" f"(Enter 'j' to use)\n"
        )
        return intro_str

    def modify_player(self, game):
        self.visited = True
        self.adjacent_visited(game.player_char)

    def available_actions(self, player_char):
        return []


class LadderUp(MapTile):

    def intro_text(self, game):
        intro_str = super().intro_text(game)
        intro_str += (
            f"{game.player_char.name} sees a sturdy ladder leading up.\n" f"(Enter 'u' to use)\n"
        )
        return intro_str

    def modify_player(self, game):
        self.visited = True
        self.adjacent_visited(game.player_char)

    def available_actions(self, player_char):
        return []


class LadderDown(MapTile):

    def intro_text(self, game):
        intro_str = super().intro_text(game)
        intro_str += (
            f"{game.player_char.name} sees a sturdy ladder leading down.\n" f"(Enter 'j' to use)\n"
        )
        return intro_str

    def modify_player(self, game):
        self.visited = True
        self.adjacent_visited(game.player_char)

    def available_actions(self, player_char):
        return []


def fixed_combat_actions(player_char):
    """Legal actions shared by authored non-fleeing boss and story encounters."""
    if player_char.state != "fight":
        return []
    actions = ["Attack", "Defend", "Use Item"]
    if player_char.usable_abilities("Spells"):
        actions.insert(1, "Cast Spell")
    if player_char.usable_abilities("Skills"):
        actions.insert(1, "Use Skill")
    return player_char.additional_actions(actions)


class SpecialTile(MapTile):

    def __init__(self, x, y, z):
        super().__init__(x, y, z)
        self.special = True
        self.read = False

    def modify_player(self, game):
        self.visited = True
        self.adjacent_visited(game.player_char)

    def special_text(self, game):
        raise NotImplementedError

    def available_actions(self, player_char):
        return []


class InstancePassage(MapTile):
    """A fixed, bidirectional passage with no quest or return-state dependency."""

    endpoints = {}

    def modify_player(self, game):
        self.visited = True
        self.adjacent_visited(game.player_char)

    def available_actions(self, player_char):
        return []

    def traverse(self, player):
        """Move only from a real endpoint to the paired endpoint."""
        source = (self.x, self.y, self.z)
        if source != (player.location_x, player.location_y, player.location_z):
            return False
        if source not in self.endpoints:
            return False
        destination, facing = self.endpoints[source]
        target = player.world_dict.get(destination)
        if not isinstance(target, InstancePassage) or target.endpoints != self.endpoints:
            return False
        player.previous_location = source
        player.location_x, player.location_y, player.location_z = destination
        player.facing = facing
        target.visited = True
        target.adjacent_visited(player)
        return True


class BasementPassage(InstancePassage):
    """Connect the crumbling corner to the burrow beyond the wall."""

    endpoints = {
        BASEMENT_BREACH: (BASEMENT_TUNNEL_ENTRY, "east"),
        BASEMENT_TUNNEL_ENTRY: (BASEMENT_BREACH, "south"),
    }

    def intro_text(self, game):
        if (self.x, self.y, self.z) == BASEMENT_BREACH:
            return "A shelving unit has pulled away from the corner. Press O to inspect it."
        return "The gap leads back to the shelves. Press O to return to the basement."


class BasementStorage(MapTile):
    """Quiet storage space off the tavern stairs."""

    def modify_player(self, game):
        self.visited = True
        self.adjacent_visited(game.player_char)

    def available_actions(self, player_char):
        return []


class BasementShelves(BasementStorage):
    """Keep shelving against the walls of the open storage room."""

    def intro_text(self, game):
        return "Sacks of flour and sealed jars fill the shelves. A sack has been gnawed through."


class BasementStairs(BasementStorage):
    """Return from the tavern basement to town."""

    def intro_text(self, game):
        return "These stairs lead back to the Thirsty Dog. Press O to leave."


class WatchpostPassage(InstancePassage):
    """The marked alcove and its fixed passage to the watchpost."""

    endpoints = {
        WATCHPOST_ENTRANCE: (WATCHPOST_EXIT, "north"),
        WATCHPOST_EXIT: (WATCHPOST_ENTRANCE, "east"),
    }

    def intro_text(self, game):
        return "A battered patrol crest marks the watchpost passage. Press O to enter."


class WatchpostExit(WatchpostPassage):
    """Return to the original floor-two alcove, independent of quest state."""

    def intro_text(self, game):
        return "The passage leads back to the second floor. Press O to leave the watchpost."


class PatrolRecordTile(SpecialTile):
    """Recoverable narrative evidence; its normal read/visited flags persist."""

    def intro_text(self, game):
        return "A patrol record lies here. Press O to read it again."

    def record_text(self):
        raise NotImplementedError

    def special_text(self, game):
        if self.read:
            return ""
        self.read = True
        return self.record_text()


class WatchpostRecordTile(PatrolRecordTile):
    """Records inside the optional watchpost."""

    RECORDS = {
        (2, 2): (
            "Watch orders: 'Hold until relieved. No gate is to open on a civilian's plea.' "
            "Someone has scratched a question into the margin: 'What if relief never comes?'"
        ),
        (6, 2): (
            "Refuge register: twenty-three names, including children. Beside each is the order "
            "'Remain inside for your safety.' A later hand crossed the names out without dates."
        ),
        (10, 2): (
            "Final report: 'I opened the refuge against orders. The watch is ended. "
            "Those who could walk left with me.' The commander has struck out the signature, "
            "but the report was never burned."
        ),
    }

    def record_text(self):
        return self.RECORDS[(self.x, self.y)]


class PatrolEvidenceTile(PatrolRecordTile):
    """Early patrol investigations use the existing repeatable record interaction."""

    RECORDS = {
        (
            6,
            10,
            1,
        ): "A half-empty supply crate bears the patrol tally. The last issue lists rope, lamp oil and spare bandages for three patrols; the returning column is blank.",
        (
            6,
            9,
            1,
        ): "A patrol slate reads: 'Keep the return lantern lit. If anyone is late, leave their supplies here.' Someone has set an empty lamp beneath it.",
        (
            3,
            13,
            1,
        ): "A bent checkpoint sign lists the south and east routes. The line for the sealed chamber has been rubbed away and redrawn twice.",
        (
            3,
            17,
            1,
        ): "A waterlogged patrol sheet describes a hound whose shape changed between watches. The last note reads: 'Eyes unchanged. Watch the eyes.'",
        (
            10,
            18,
            1,
        ): "The checkpoint ledger says the patrol withdrew west of the locked door. A margin note requests a new route survey before anyone pursues the creature.",
        (
            3,
            3,
            2,
        ): "A shallow refuge is marked with the same patrol crest seen above. There are bedrolls, and a tally of people sheltering here rather than marching onward.",
        (
            3,
            5,
            2,
        ): "The refuge ledger records that a patrol was ordered onward, while two exhausted members remained behind. The keeper has written: 'A route is only useful if it gets people home.'",
        (
            2,
            7,
            2,
        ): "Scorch marks cross the wall at shoulder height. The patrol's chalk line turns south; the next mark is blackened.",
        (
            1,
            9,
            2,
        ): "A scrap of the field report records a horse-shaped flame. One scout was sure his companion had caught fire, though his companion stood unharmed.",
        (
            3,
            12,
            2,
        ): "A burned satchel holds the last leg of the survey: the horse was seen beyond the southern passage. The report urges the next traveler to return with provisions before attempting pursuit.",
    }

    def __init__(self, x, y, z, *, record_position=None):
        super().__init__(x, y, z)
        self.record_position = record_position or (x, y, z)

    def record_text(self):
        return self.RECORDS[self.record_position]


class GrottoPassage(InstancePassage):
    """A root-framed opening beside the original Spring passage."""

    endpoints = {
        GROTTO_ENTRANCE: (GROTTO_EXIT, "north"),
        GROTTO_EXIT: (GROTTO_ENTRANCE, "north"),
    }

    def intro_text(self, game):
        return (
            "A narrow opening between living roots leads to the Rootbound Grotto. Press O to enter."
        )


class GrottoExit(GrottoPassage):
    """Return to the third-floor approach without opening the Spring door."""

    def intro_text(self, game):
        return "The root-framed passage leads back to the third floor. Press O to leave."


class GrottoPoolTile(SpecialTile):
    """The dry basin reveals the ecosystem's dependence on flowing water."""

    def intro_text(self, game):
        if game.player_char.world_dict[GROTTO_CHANNEL].read:
            return "Water trickles toward the basin again. Tiny green shoots cling to the roots."
        return "The basin is dry; pale roots reach down toward the empty waterline."

    def special_text(self, game):
        if self.read:
            return ""
        self.read = True
        if game.player_char.world_dict[GROTTO_CHANNEL].read:
            return (
                "Water has returned to the basin. Small creatures shelter among the living "
                "roots. Claw marks and the old waterline show how the Wendigo's passing "
                "drove the creatures into this refuge."
            )
        return (
            "Small creatures shelter among the roots. Claw marks score the banks, and the "
            "waterline shows where the channel used to feed the basin. The Wendigo's "
            "passing has driven creatures here; loose stones choke the stream farther in."
        )


class GrottoChannelTile(SpecialTile):
    """A deliberate interaction redirects water without cutting living roots."""

    def intro_text(self, game):
        if self.read:
            return "Clear water runs between the stones and living roots."
        return "Loose stones choke the watercourse. Press O to clear a path around the roots."

    def special_text(self, game):
        # Arrival alone never restores the channel.
        return ""

    def restore(self, player):
        """Move debris only while standing at the authored channel; persist the result."""
        if (self.x, self.y, self.z) != GROTTO_CHANNEL or GROTTO_CHANNEL != (
            player.location_x,
            player.location_y,
            player.location_z,
        ):
            return ""
        if self.read:
            return "The channel is already clear. The water flows freely."
        self.read = True
        self.visited = True
        return (
            "You shift the loose stones rather than sever the roots. Water slips through "
            "the new opening toward the dry basin. The frightened creatures have shelter "
            "again, and the roots remain intact."
        )


class ConservatoryPassage(InstancePassage):
    """The marked entrance to the Hollow Conservatory."""

    endpoints = {
        CONSERVATORY_ENTRANCE: (CONSERVATORY_EXIT, "north"),
        CONSERVATORY_EXIT: (CONSERVATORY_ENTRANCE, "east"),
    }

    def intro_text(self, game):
        return "A cracked stone arch entwined with roots leads to the Hollow Conservatory. Press O to enter."


class ConservatoryExit(ConservatoryPassage):
    def intro_text(self, game):
        return "The arch leads back to the third floor. Press O to leave."


class FoundryPassage(InstancePassage):
    """The Silent Foundry entrance, separate from the Funhouse."""

    endpoints = {
        FOUNDRY_ENTRANCE: (FOUNDRY_EXIT, "north"),
        FOUNDRY_EXIT: (FOUNDRY_ENTRANCE, "east"),
    }

    def intro_text(self, game):
        return "A soot-blackened maker's crest marks the Silent Foundry. Press O to enter."


class FoundryExit(FoundryPassage):
    def intro_text(self, game):
        return "The workshop passage leads back to the fourth floor. Press O to leave."


class SurveyPassage(InstancePassage):
    """Connect the floor-five approach to the Polaris Survey Station."""

    endpoints = {
        SURVEY_ENTRANCE: (SURVEY_EXIT, "north"),
        SURVEY_EXIT: (SURVEY_ENTRANCE, "east"),
    }

    def intro_text(self, game):
        if (self.x, self.y, self.z) == SURVEY_EXIT:
            return "The passage leads back to the fifth floor. Press O to leave."
        return "A faded survey crest marks the Polaris Survey Station. Press O to enter."


class SurveyExit(SurveyPassage):
    """Mark the station's return passage in the map."""


class InstanceRecordTile(SpecialTile):
    """An inspectable record with persistent, position-specific evidence."""

    dialogue_title = "Field Record"
    records = {}
    requirements = {}

    def intro_text(self, game):
        return f"{self.dialogue_title} lies here. Press O to examine it."

    def inspect_record(self, player):
        pos = (self.x, self.y, self.z)
        if pos != (player.location_x, player.location_y, player.location_z):
            return ""
        if any(
            not getattr(player.world_dict.get(guard), "defeated", False)
            for guard in self.requirements.get(pos, ())
        ):
            return "Clear the dangerous passage before examining this record."
        self.read = True
        self.visited = True
        return self.records[pos]

    def special_text(self, game):
        if self.read:
            return ""
        return self.inspect_record(game.player_char)


class SurveyRecordTile(InstanceRecordTile):
    """Record explicit inspections of the station's survey marks."""

    dialogue_title = "Survey Record"
    records = {
        SURVEY_LEDGER: (
            "The ledger's painted arrow sends patrols west. A later hand wrote: "
            "'The west wall shifted. Follow the paired chisel marks east to the revised post.'"
        ),
        SURVEY_OLD_MARKER: (
            "The painted arrow ends at broken masonry. Its directions were accurate once."
        ),
        SURVEY_CORRECTED_MARKER: (
            "Two cuts mark a fresh survey plate. It records the blocked west passage and "
            "the safer approach east. The last surveyor left space for the next patrol's corrections."
        ),
    }

    def inspect_record(self, player):
        pos = (self.x, self.y, self.z)
        if pos != (player.location_x, player.location_y, player.location_z):
            return ""
        if pos == SURVEY_CORRECTED_MARKER and not player.world_dict[SURVEY_LEDGER].read:
            return "The paired cuts refer to an entry in the survey ledger. Read the ledger first."
        return super().inspect_record(player)

    def special_text(self, game):
        return ""


class ConservatoryRecordTile(InstanceRecordTile):
    dialogue_title = "Naturalist's Notes"
    records = dict(
        zip(
            CONSERVATORY_RECORDS,
            (
                "A gardener's slate lists moss that feeds on crystal light, insects that scatter its spores, "
                "and roots that shelter both. A second hand added: 'No harvest until the small ones have fed.'",
                "Claw marks and a dark trail lead away from a makeshift nest. The notes describe creatures "
                "driven from their usual ranges by the Wendigo, sharing the same shelter rather than fighting for it.",
                "The final observation is scratched into a crystal housing: 'They leave the weak enough to eat. "
                "When the hunters pass, the smallest warn the rest. Hunger is not the only law of this place.'",
            ),
        )
    )
    requirements = {
        CONSERVATORY_RECORDS[1]: CONSERVATORY_GUARDS[:1],
        CONSERVATORY_RECORDS[2]: CONSERVATORY_GUARDS,
    }


class FoundryRecordTile(InstanceRecordTile):
    dialogue_title = "Foundry Ledger"
    records = dict(
        zip(
            FOUNDRY_RECORDS,
            (
                "The maker's register describes small assistants built to tend the forge. A later entry "
                "orders their rest cycles disabled so that the workshop can meet its quota.",
                "A cracked instruction plate reads: 'Service is compulsory. No assistant may stop until "
                "released by its maker.' Someone has marked a manual release in the final chamber.",
            ),
        )
    )
    requirements = {FOUNDRY_RECORDS[1]: FOUNDRY_GUARDS[:1]}


class FoundryReleaseTile(SpecialTile):
    """Restore a damaged assistant's ability to stop; do not create a combat ally."""

    def intro_text(self, game):
        if self.read:
            return "The little construct rests beside the disconnected command mechanism."
        return "A damaged construct strains against its command mechanism. Press O to release it."

    def special_text(self, game):
        return ""

    def release(self, player):
        if FOUNDRY_RELEASE != (self.x, self.y, self.z) or FOUNDRY_RELEASE != (
            player.location_x,
            player.location_y,
            player.location_z,
        ):
            return ""
        if self.read:
            return "The command mechanism remains disconnected. The construct is at rest."
        if not all(
            getattr(player.world_dict.get(pos), "defeated", False) for pos in FOUNDRY_GUARDS
        ):
            return "The workshop's defenders must be cleared before the mechanism can be released."
        if not all(getattr(player.world_dict.get(pos), "read", False) for pos in FOUNDRY_RECORDS):
            return "The old ledgers may explain how to disconnect this mechanism safely."
        self.read = True
        self.visited = True
        return (
            "Following the maker's notes, you mend the cracked release latch and disengage the "
            "command mechanism. The little construct sets down its hammer. Its motor falls silent "
            "for the first time in years. It is free to stop."
        )


class Wall(MapTile):

    def __init__(self, x, y, z):
        super().__init__(x, y, z)
        self.enter = False

    def modify_player(self, game):
        self.visited = True
        self.adjacent_visited(game.player_char)

    def available_actions(self, player_char):
        """Returns all the available actions in this room."""
        return []


class BasementShelfWall(Wall):
    """A stone storage wall fitted with timber shelving."""


class BasementBurrowWall(Wall):
    """An earthen boundary between tunnel bends."""


class FakeWall(Wall):

    def __init__(self, x, y, z):
        super().__init__(x, y, z)
        self.enter = True

    def available_actions(self, player_char):
        return []


class ThievesGuildTrialFakeWall(FakeWall):
    """False wall that only opens once the Thieves Guild initiation is active."""

    def __init__(self, x, y, z):
        super().__init__(x, y, z)
        self.enter = False

    def detectable_for(self, player_char):
        state = thieves_guild.ensure_state(player_char)
        return bool(state.get("trial_started") and state.get("trial_branch"))

    def sync_for_player(self, player_char):
        self.enter = self.detectable_for(player_char)

    def available_actions(self, player_char):
        self.sync_for_player(player_char)
        if not self.enter:
            return []
        return super().available_actions(player_char)

    def intro_text(self, game):
        self.sync_for_player(game.player_char)
        if not self.enter:
            return ""
        return super().intro_text(game)

    def modify_player(self, game):
        self.sync_for_player(game.player_char)
        if not self.enter:
            return
        super().modify_player(game)


class CavePath(MapTile):

    def __init__(self, x, y, z):
        super().__init__(x, y, z)
        self.enemy = None
        self.trap_type = None
        self.trap_triggered = False
        self.trap_warned = False
        self.trap_forced_initiative = False
        self.gathering_resource = None
        self.gathering_available = False
        self.gathering_harvested = False

    def modify_player(self, game):
        self.visited = True
        self.adjacent_visited(game.player_char)
        from .traps import trigger_tile_trap

        trigger_tile_trap(self, game.player_char)
        if self.z == REALM_OF_CAMBION_LEVEL:
            reveal_cambion_code_clue(game.player_char, (self.x, self.y, self.z))
        class_name = getattr(getattr(game.player_char, "cls", None), "name", "")
        familiar = getattr(game.player_char, "familiar", None)
        if class_name in ["Warlock", "Shadowcaster", "Demonologist"] and familiar is not None:
            if familiar.race == "Jinkin" and familiar.level.pro_level == 3:
                if not random.randint(
                    0, int(20 - game.player_char.check_mod("luck", luck_factor=10))
                ):
                    bonus = int("Master Locator" in game.player_char.spellbook.get("Skills", {}))
                    rand_item = items.random_item(dungeon_depth(self.z) + bonus)()
                    game.player_char.modify_inventory(rand_item, 1)
        # Scale random encounter rate down if player greatly outlevels the area
        try:
            if hasattr(game.player_char, "player_level") and callable(
                game.player_char.player_level
            ):
                player_level = game.player_char.player_level()
            else:
                player_level = game.player_char.level.level
        except Exception:
            player_level = 1

        expected_level = max(1, (dungeon_depth(self.z) + 1) * 10)
        level_diff = max(0, player_level - expected_level)

        extra_roll = min(10, level_diff // 5)

        encounter_roll_max = 4 + extra_roll
        try:
            from ..classes import bard, footpad, mage_mechanics, paladin

            multiplier = (
                paladin.encounter_rate_multiplier(game.player_char)
                * bard.encounter_rate_multiplier(game.player_char)
                * footpad.encounter_rate_multiplier(game.player_char)
                * mage_mechanics.torchlight_encounter_multiplier(game.player_char)
            )
            encounter_slots = max(1, int(round((encounter_roll_max + 1) / multiplier)))
            encounter_roll_max = max(0, encounter_slots - 1)
        except Exception:
            pass

        if all(
            [not random.randint(0, encounter_roll_max), self.enemy is None, game._random_combat]
        ):
            self.enter_combat(game.player_char)
            try:
                from ..classes import pathfinder

                if pathfinder.animal_avoids_encounter(
                    game.player_char,
                    self.enemy,
                ):
                    self.enemy = None
                    game.player_char.state = "normal"
            except Exception:
                pass
            self.detectable_random_encounter = self.enemy is not None

    def available_actions(self, player_char):
        if player_char.state == "fight":
            action_list = ["Attack", "Use Item", "Flee"]
            if player_char.usable_abilities("Spells"):
                action_list.insert(1, "Cast Spell")
            if player_char.usable_abilities("Skills"):
                action_list.insert(1, "Use Skill")
            action_list.insert(1, "Defend")
            if player_char.is_disarmed():
                action_list.insert(2, "Pickup Weapon")
            action_list = player_char.additional_actions(action_list)
            return action_list
        return []

    def enter_combat(self, player_char):
        raise NotImplementedError


class EmptyCavePath(CavePath):
    """
    Cave Path with no random enemies
    """

    def modify_player(self, game):
        return super().modify_player(game)

    def enter_combat(self, player_char):
        pass


class DecorativeCavePath(EmptyCavePath):
    """Traversable visual hook for future dungeon interaction systems."""

    description = ""

    def intro_text(self, game):
        intro_str = super().intro_text(game)
        if self.description:
            intro_str += f"{self.description}\n"
        return intro_str


class RubbleTile(DecorativeCavePath):
    description = "Loose rubble and crumbling stone choke the edges of this passage."


class RootGrowthTile(DecorativeCavePath):
    description = "Pale roots and clinging lichen thread through the old stone."


class FungusPatchTile(DecorativeCavePath):
    description = "A damp patch of fungus gives off a faint bitter smell."


class CrystalClusterTile(DecorativeCavePath):
    description = "A cluster of crystals catches the dungeon gloom with a quiet inner shine."


class BonePileTile(DecorativeCavePath):
    description = "Bones, sinew, and scraps of fur have gathered in the dust."


class BrokenGearTile(DecorativeCavePath):
    description = "Broken equipment lies scattered here, too ruined to use for now."


class StrangeDraftTile(EmptyCavePath):
    """Floor 3 wind communion hallway for Shaman/Soulcatcher."""

    def intro_text(self, game):
        intro_str = super().intro_text(game)
        intro_str += "A strange draft threads through this passage without any visible source.\n"
        return intro_str

    def special_text(self, game):
        from ..classes import nature_totems

        if not nature_totems.is_nature_totem_class(game.player_char):
            return ""
        return nature_communion_text(game.player_char, "Wind")


class BasementTunnel(CavePath):
    """Roll a singleton from the burrow's own encounter pool."""

    def enter_combat(self, player_char):
        # Keep rare Wererats in the deeper bends and out of low-level routes.
        wererat = self.y >= 5 and player_char.player_level() >= 7 and random.random() < 0.08
        self.enemy = enemies.Wererat(young=True) if wererat else enemies.GiantRat()
        player_char.state = "fight"


class CavePath0(CavePath):

    def modify_player(self, game, popup_class=None):
        super().modify_player(game)
        if "Bring Him Home" in game.player_char.quest_dict["Side"]:
            if not game.player_char.quest_dict["Side"]["Bring Him Home"]["Completed"]:
                if not random.randint(0, 20 - game.player_char.check_mod("luck", luck_factor=10)):
                    game.special_event("Timmy")
                    game.player_char.quest_dict["Side"]["Bring Him Home"]["Completed"] = True
                    game.player_char.to_town()
                    return
        if "Ticket to Ride" in game.player_char.quest_dict["Side"]:
            if not game.player_char.quest_dict["Side"]["Ticket to Ride"]["Completed"]:
                if not random.randint(0, 20 - game.player_char.check_mod("luck", luck_factor=5)):
                    quest_message = "You find a piece of the raffle ticket.\n"
                    game.player_char.modify_inventory(items.TicketPiece(), rare=True)
                    quest_message += game.player_char.quests(item=items.TicketPiece())
                    if popup_class and game.presenter is not None:
                        # Pygame version - show quest notification as a popup
                        dungeon_bg = game.presenter.screen.copy()
                        popup = popup_class(game.presenter, quest_message, show_buttons=False)
                        popup.show(
                            background_draw_func=lambda: game.presenter.screen.blit(
                                dungeon_bg, (0, 0)
                            ),
                            flush_events=True,
                            require_key_release=True,
                            min_display_ms=300,
                        )

    def enter_combat(self, player_char):
        self.enemy = quest_biased_random_enemy(player_char, "0")
        _apply_cambion_antimagic(self, player_char, self.enemy)
        player_char.state = "fight"


class CavePath1(CavePath):

    @property
    def rookie_body_marker(self):
        return (self.x, self.y, self.z) == (8, 8, 1)

    def _dropped_rookie_body_here(self, player_char):
        rookie_quest = player_char.quest_dict.get("Side", {}).get("Rookie Mistake")
        if not rookie_quest:
            return False
        dropped_at = rookie_quest.get("Body Dropped At")
        return (
            list(dropped_at or []) == [self.x, self.y, self.z]
            and "Dead Soldier" not in player_char.special_inventory
        )

    def _should_trigger_rookie_event(self, player_char):
        rookie_quest = player_char.quest_dict.get("Side", {}).get("Rookie Mistake")
        return bool(
            self.rookie_body_marker
            and rookie_quest
            and not rookie_quest.get("Completed")
            and not rookie_quest.get("Body Dropped At")
        )

    def modify_player(self, game, popup_class=None):
        if self._dropped_rookie_body_here(game.player_char):
            self.visited = True
            self.adjacent_visited(game.player_char)
            rookie_item = items.DeadSoldier()
            game.player_char.modify_inventory(rookie_item, rare=True)
            rookie_quest = game.player_char.quest_dict["Side"]["Rookie Mistake"]
            rookie_quest["Completed"] = True
            rookie_quest.pop("Body Dropped At", None)
            self.dropped_rookie_body = False
            self.read = True
            return
        if self._should_trigger_rookie_event(game.player_char):
            self.visited = True
            self.adjacent_visited(game.player_char)
            game.special_event("Rookie")
            rookie_item = items.DeadSoldier()
            game.player_char.modify_inventory(rookie_item, rare=True)
            quest_message = "You found the rookie! He's dead...\n"
            game.player_char.quest_dict["Side"]["Rookie Mistake"]["Completed"] = True
            quest_message += "You have completed the quest Rookie Mistake.\n"
            self.read = True
            self._enter_rookie_combat(game.player_char)
            return
        super().modify_player(game)

    def _enter_rookie_combat(self, player_char):
        zombies = [enemies.Zombie(), enemies.Zombie()]
        encounter = CombatEncounter.from_enemies(zombies)
        self.enemy = encounter.primary_enemy
        self.enemy._runtime_combat_encounter = encounter
        for zombie in zombies:
            _apply_cambion_antimagic(self, player_char, zombie)
        player_char.state = "fight"

    def enter_combat(self, player_char):
        self.enemy = quest_biased_random_enemy(player_char, str(self.z))
        _apply_cambion_antimagic(self, player_char, self.enemy)
        player_char.state = "fight"


class CavePath2(CavePath):

    def encounter_level(self) -> str:
        """Use the local floor's encounter band for both ordinary difficulty tiers."""
        return str(max(0, self.z))

    def danger_sense_text(self, player_char) -> str:
        """Describe the stronger encounter when the explorer can read the warning signs."""
        if self.z <= 0:
            return ""
        skills = getattr(player_char, "spellbook", {}).get("Skills", {})
        wisdom = int(getattr(getattr(player_char, "stats", None), "wisdom", 0) or 0)
        if "Keen Eye" not in skills and not items.has_oculus(player_char) and wisdom < 13:
            return ""
        return (
            "Your instincts warn that the creatures ahead are stronger than others on this floor."
        )

    def enter_combat(self, player_char):
        self.enemy = quest_biased_random_enemy(
            player_char, self.encounter_level(), empowered=1 <= self.z <= 6
        )
        _apply_cambion_antimagic(self, player_char, self.enemy)
        player_char.state = "fight"


class FunhouseEmptyPath(EmptyCavePath):

    def __init__(self, x, y, z):
        super().__init__(x, y, z)
        self.read = False

    def _boss_direction(self, player_char):
        for (dx, dy), direction in _CARDINAL_DIRECTIONS.items():
            tile = player_char.world_dict.get((self.x + dx, self.y + dy, self.z))
            if tile is None:
                continue
            if type(tile).__name__ != "JesterBossRoom":
                continue
            if getattr(tile, "defeated", False):
                return None
            return direction
        return None

    def intro_text(self, game):
        intro_str = super().intro_text(game)
        blocked = self._boss_direction(game.player_char)
        if blocked and jester_token_count(game.player_char) < JESTER_TOKENS_REQUIRED:
            intro_str += "A shimmering force field seals off the Jester's sanctum.\n"
        elif blocked:
            intro_str += "The force field flickers and fades before you.\n"
        return intro_str

    def available_actions(self, player_char):
        blocked = self._boss_direction(player_char)
        if blocked and jester_token_count(player_char) < JESTER_TOKENS_REQUIRED:
            return []
        return super().available_actions(player_char)

    def special_text(self, game):
        blocked = self._boss_direction(game.player_char)
        if not blocked:
            return None
        token_count = jester_token_count(game.player_char)
        if token_count < JESTER_TOKENS_REQUIRED:
            self.read = False
            return "A crackling force field bars the way to the Jester."
        if not self.read:
            self.read = True
            return "Your Jester Tokens resonate and the force field drops."
        return None


class FunhousePath(CavePath):

    def __init__(self, x, y, z):
        super().__init__(x, y, z)

    def enter_combat(self, player_char):
        self.enemy = enemies.funhouse_enemy()
        player_char.state = "fight"


class FunhouseWall(FakeWall):
    """A deceptive wall tile that disorients the player when entered."""

    def __init__(self, x, y, z):
        super().__init__(x, y, z)
        self.blocked = None

    def intro_text(self, game):
        intro_str = super().intro_text(game)
        intro_str += (
            f"{game.player_char.name} sees only endless reflections and twisted corridors.\n"
        )
        intro_str += "Which way is forward?\n"
        return intro_str

    def modify_player(self, game):
        self.visited = True
        self.adjacent_visited(game.player_char)
        # Disorient the player: reverse their facing direction
        reverse_map = {"north": "south", "south": "north", "east": "west", "west": "east"}
        original_facing = game.player_char.facing
        game.player_char.facing = reverse_map.get(original_facing, original_facing)

    def available_actions(self, player_char):
        return []


class FunhouseBoundaryWall(Wall):
    """An impassable exterior wall for funhouse map boundaries."""

    pass


class BossPath(CavePath):

    def enter_combat(self, player_char):
        self.enemy = random.choice(
            [enemies.Minotaur(), enemies.Barghest(), enemies.Pseudodragon(), enemies.Nightmare()]
        )
        player_char.state = "fight"


class SandwormLair(EmptyCavePath):

    def modify_player(self, game):
        super().modify_player(game)


class FirePath(EmptyCavePath):

    def enter_combat(self, player_char):
        """Begin the FirePath-exclusive Flame Wisp encounter."""
        self.enemy = enemies.FlameWisp()
        player_char.state = "fight"

    def modify_player(self, game):
        super().modify_player(game)
        if not game.player_char.flying:
            resist = game.player_char.check_mod("resist", typ="Fire")
            health_10per = max(0, int(game.player_char.health.max * 0.1 * (1 - resist)))
            damage = random.randint(health_10per // 2, health_10per)
            game.player_char.health.current = max(0, game.player_char.health.current - damage)


class FirePathSpecial(FirePath):
    """A fire path containing a nature-communion interaction."""

    def special_text(self, game):
        return nature_communion_text(game.player_char, "Fire")

    def modify_player(self, game):
        super().modify_player(game)
