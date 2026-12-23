"""The shared in-game Menu for town and dungeon application contexts."""

from . import confirmation_popup
from .runtime_state import RuntimeState, action_result, run_state


class GameMenuState(RuntimeState):
    """Open statistics and settings children on the owning stack."""

    present_frame = False

    def __init__(self, view, game, player, *, in_town, choose=None, background_draw=None):
        super().__init__(view, flush_events=True, require_key_release=True)
        self.game, self.player = game, player
        self.in_town = in_town
        self.choose = choose
        self.background_draw = background_draw
        self.display_changed = False
        self.started = False

    @property
    def options(self):
        """Return contextual actions without exposing ordinary dungeon saves."""
        options = ["Return to Town" if self.in_town else "Resume Exploration"]
        if getattr(self.game, "debug_mode", False):
            options.append("Save Game")
        return [
            *options,
            "Statistics",
            "Settings",
            "Quit to Main Menu" if self.in_town else "Quit Game (No Save)",
        ]

    def advance(self, elapsed_seconds):
        if not self.started:
            self.started = True
            return self.start_flow(self._menu_flow(), self.finish)
        return None

    def _menu_flow(self):
        options = self.options
        if self.choose is not None:
            choice = yield from action_result(
                self.choose("Menu", options, flush_events=True, require_key_release=True)
            )
        else:
            choice = yield confirmation_popup.ChoicePopup(
                self.presenter, "Menu", options
            ).configure(flush_events=True, require_key_release=True)
        if choice is None or choice == 0:
            return "resume"
        selected = options[choice]
        if selected == "Statistics":
            message = self.game.format_gameplay_statistics(self.player)
            yield confirmation_popup.ConfirmationPopup(
                self.presenter, message, show_buttons=False
            ).configure(
                background_draw_func=self._draw_background,
                flush_events=True,
                require_key_release=True,
            )
            return "statistics"
        if selected == "Settings":
            self.display_changed = yield from action_result(
                self.game._display_settings_flow(background_draw_func=self._draw_background)
            )
            return "settings"
        if selected == "Save Game":
            accepted = yield confirmation_popup.ConfirmationPopup(
                self.presenter, "Save your progress?"
            ).configure(
                background_draw_func=self._draw_background,
                flush_events=True,
                require_key_release=True,
            )
            if accepted:
                native_save = getattr(self.game, "_save_game_flow", None)
                if callable(native_save):
                    success = yield from native_save(self._draw_background)
                else:
                    success = self.game.save_game()
                return "saved" if success else "save_failed"
            return "resume"
        message = (
            "Return to the main menu?"
            if self.in_town
            else "Quit without saving? Progress will be lost."
        )
        accepted = yield confirmation_popup.ConfirmationPopup(self.presenter, message).configure(
            background_draw_func=self._draw_background, flush_events=True, require_key_release=True
        )
        return "quit" if accepted else "resume"

    def _draw_background(self):
        self.sync()
        if self.background_draw is not None:
            self.background_draw()

    def render(self, surface):
        """Configured children own menu and modal rendering."""


def show_game_menu(view, game, player, *, in_town, background_draw=None):
    """Run the in-game Menu from an application boundary."""
    return run_state(
        GameMenuState(view, game, player, in_town=in_town, background_draw=background_draw)
    )
