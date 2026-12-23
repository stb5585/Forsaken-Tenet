"""Story presentation data shared by scene views and runtime states."""

from __future__ import annotations

from dataclasses import dataclass

from src.core.npc_names import npc_display_name

PLAYER_PORTRAIT_KEY = "__player_portrait__"


@dataclass(frozen=True)
class StoryBeat:
    """One displayed line or narration block in a storyline scene."""

    speaker: str
    text: str
    portrait_name: str | None = None

    @property
    def display_speaker(self) -> str:
        """Show military titles without changing staging or player identity."""
        if self.portrait_name == PLAYER_PORTRAIT_KEY:
            return self.speaker
        return npc_display_name(self.speaker)

    @property
    def portrait(self) -> str | None:
        """Return the NPC-art lookup name for this beat."""
        if self.portrait_name is not None:
            return self.portrait_name or None
        if self.speaker == "Narrator":
            return None
        return self.speaker
