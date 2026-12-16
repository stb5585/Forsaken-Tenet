"""Dedicated character, progression-draft, and shortcut-editing state machines."""

from src.core.combat.action_interface import learned_action_presentations
from src.ui_common.input import UiCommand

from .popup_menus.base import BasePopupMenu
from .runtime_state import RuntimeState, action_result, workspace_event
from .shared_flow import sync_view


class ProgressionWorkspaceState(RuntimeState):
    """Keep the progression draft intact until an explicit apply or discard action."""

    def reflow(self):
        self.view.draw_all(do_flip=False)

    def on_input(self, event):
        if event.pressed and event.command is UiCommand.CANCEL:
            return self.start_flow(
                self.view.confirm_discard_pending_flow(),
                lambda discard: self.finish() if discard else None,
            )
        native = workspace_event(event)
        if native is not None:
            return self.start_flow(self.view.handle_event_flow(native))
        return None

    def render(self, surface):
        self.sync()
        self.view.screen = surface
        self.view.draw_all(do_flip=False)


class CharacterWorkspaceState(RuntimeState):
    """Own tab navigation and suspend for inventory, class, and progression children."""

    def __init__(self, view, player_char, **guards):
        super().__init__(view, **guards)
        self.player_char = player_char
        self.started_in_town = player_char.in_town()

    def enter(self):
        view = self.view
        view._progression_player = self.player_char
        view.progression_view.player_char = self.player_char
        view.menu_options = view._base_menu_options()
        if view._has_totem_aspects(self.player_char):
            view.menu_options.insert(-1, "Totem Aspects")
        view.current_selection = min(view.current_selection, len(view.menu_options) - 1)
        super().enter()

    def reflow(self):
        view = self.view
        view.calculate_rects()
        sync_view(view.progression_view)
        view.ensure_active_tab_visible(self.player_char)
        view.draw_all(self.player_char, do_flip=False)

    def on_input(self, event):
        native = workspace_event(event)
        if native is not None:
            return self.start_flow(
                self.view._handle_character_workspace_event_flow(self, native, self.player_char),
                lambda result: self.finish(result) if result is not None else None,
            )
        return None

    def advance(self, elapsed_seconds):
        if not self.started_in_town and self.player_char.in_town():
            return self.finish("Exit Menu")
        return None

    def render(self, surface):
        self.sync()
        self.view.screen = surface
        self.view.ensure_active_tab_visible(self.player_char)
        self.view.draw_all(self.player_char, do_flip=False)


class ActionLayoutState(RuntimeState):
    """Own shortcut selection and drag state while core services own assignments."""

    def __init__(self, view, player_char):
        super().__init__(view, flush_events=True, require_key_release=True)
        self.player_char = player_char
        self.actions = learned_action_presentations(player_char)
        self.selected_action = self.selected_slot = 0
        self.category_offsets = {"Skill": 0, "Spell": 0}
        self.dragged_action = self.dragged_position = None
        self.popup = BasePopupMenu(view.presenter, view, title="Action Layout")
        self.metrics = getattr(view.presenter, "layout_metrics", None)
        self.unit = self.metrics.unit if self.metrics is not None else int

    def reflow(self):
        sync_view(self.popup)
        self.popup._layout()
        self.metrics = getattr(self.presenter, "layout_metrics", None)
        self.unit = self.metrics.unit if self.metrics is not None else int
        # A resize invalidates the geometry of an in-flight drag, never its assignment.
        self.dragged_action = self.dragged_position = None
        if self.actions:
            self.view._draw_action_workspace(self, self.player_char)

    def on_input(self, event):
        if event.pressed and event.command is UiCommand.CANCEL:
            return self.finish()
        native = workspace_event(event)
        if native is not None and self.actions:
            return self.start_flow(
                action_result(
                    self.view._handle_action_workspace_event_flow(self, native, self.player_char)
                ),
                lambda result: self.finish() if result else None,
            )
        return None

    def advance(self, elapsed_seconds):
        return self.finish() if not self.actions else None

    def render(self, surface):
        self.sync()
        self.view.screen = surface
        self.popup.screen = surface
        if self.actions:
            self.view._draw_action_workspace(self, self.player_char)
