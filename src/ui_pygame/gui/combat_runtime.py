"""Combat-specific encounter, decision, animation, and presentation states.

The existing manager prepares intents and delegates every rule to BattleEngine.
These states own waiting and input; none resolves attacks from render or resume.
"""

from collections.abc import Generator

import pygame

from src.ui_common.input import UiCommand

from .runtime_state import RuntimeState, action_result, workspace_event


def combat_action_result(manager, value):
    """Finish a domain step and drain its queued synchronous engine visuals."""
    flow = action_result(value)
    result = None
    try:
        while True:
            try:
                child = flow.send(result)
            except StopIteration as done:
                queue = getattr(manager, "_runtime_presentations", [])
                while queue:
                    presentation = queue.pop(0)
                    presentation.queued_combat_presentation = True
                    yield presentation
                return done.value
            # Present effects before the next hold or decision, while their
            # timestamps still match the HP/log change from the engine step.
            queue = getattr(manager, "_runtime_presentations", [])
            if not getattr(child, "queued_combat_presentation", False):
                while queue:
                    presentation = queue.pop(0)
                    presentation.queued_combat_presentation = True
                    yield presentation
            result = yield child
    finally:
        flow.close()


class CombatState(RuntimeState):
    """Rebind combat collaborators without recreating the battle engine."""

    def reflow(self):
        view = self.view.combat_view
        view.screen = self.presenter.screen
        refresh = getattr(view, "refresh_layout", None)
        if callable(refresh):
            refresh()
        self.view._combat_background = None


class CombatInputState(CombatState):
    """Suspend combat while its dedicated selection policy receives input."""

    CONTINUE = object()

    def __init__(self, manager, draw, handle):
        super().__init__(manager, flush_events=True, require_key_release=True)
        self.draw, self.handle = draw, handle

    def enter(self):
        super().enter()
        self.draw()

    def on_input(self, event):
        native = workspace_event(event)
        if (
            isinstance(self, CombatTurnState)
            and event.source.startswith("controller:")
            and event.control is not None
            and event.control < 100
        ):
            # Combat keeps its authored X/Y and shoulder-button bindings; menus use
            # the runtime's general confirm/cancel/delete/page commands.
            kind = pygame.JOYBUTTONUP if event.pressed is False else pygame.JOYBUTTONDOWN
            native = pygame.event.Event(kind, button=event.control)
        if native is None:
            return None
        value = self.handle(native)
        if isinstance(value, Generator):
            return self.start_flow(combat_action_result(self.view, value), self._complete)
        return self._complete(value)

    def _complete(self, result):
        return None if result is self.CONTINUE else self.finish(result)

    def render(self, surface):
        self.sync()
        self.view.screen = surface
        self.draw()


class CombatTurnState(CombatInputState):
    """Own action/focus selection for one player decision, preserving intent rules."""


class CombatPauseState(CombatState):
    """Wait in presentation time while keeping log scrolling and quit responsive."""

    def __init__(self, manager, player_char, enemy, seconds):
        super().__init__(manager)
        self.player_char, self.enemy = player_char, enemy
        self.remaining = max(0.0, seconds)
        self.presented = False

    def on_input(self, event):
        native = workspace_event(event)
        if native is not None:
            self.view._handle_combat_log_scroll_event(native)
        return None

    def advance(self, elapsed_seconds):
        self.remaining -= elapsed_seconds
        return self.finish() if self.presented and self.remaining <= 0 else None

    def render(self, surface):
        self.sync()
        self.view.screen = surface
        if self.player_char is not None and self.enemy is not None:
            self.view._render_combat_frame(self.player_char, self.enemy, [], -1)
        elif self.view._combat_background is not None:
            surface.blit(self.view._combat_background, (0, 0))
        self.presented = True


class SlotRevealState(CombatState):
    """Reveal a previously rolled Slot Machine result without rerolling on redraw."""

    def __init__(self, manager, spin, draw):
        super().__init__(manager, require_key_release=True)
        self.spin, self.draw = spin, draw
        self.elapsed = 0.0

    def advance(self, elapsed_seconds):
        self.elapsed += elapsed_seconds
        return None

    def on_input(self, event):
        if self.elapsed < (26 + 34 + 42) / 90:
            return None
        if event.pressed and (
            event.command in (UiCommand.CONFIRM, UiCommand.CANCEL) or event.button == 1
        ):
            return self.finish(self.spin)
        return None

    def render(self, surface):
        self.sync()
        self.view.screen = surface
        frames = self.elapsed * 90
        count = 1 if frames < 26 else 2 if frames < 60 else 3
        self.draw(count, final=frames >= 102)


class CombatEncounterState(CombatState):
    """Sequence engine turns and outcome bookkeeping through child decisions/holds."""

    present_frame = False

    def __init__(self, manager, player_char, enemy, tile, *, encounter=None):
        super().__init__(manager)
        self.player_char, self.enemy, self.tile, self.encounter = (
            player_char,
            enemy,
            tile,
            encounter,
        )
        self.started = False

    def enter(self):
        self.view._runtime_player = self.player_char
        self.view._runtime_enemy = self.enemy or self.encounter.primary_enemy
        self.view._runtime_presentations = []
        self.view._runtime_combat_active = True
        super().enter()

    def advance(self, elapsed_seconds):
        if not self.started:
            self.started = True
            return self.start_flow(
                combat_action_result(
                    self.view,
                    self.view.start_combat_flow(
                        self.player_char, self.enemy, self.tile, encounter=self.encounter
                    ),
                ),
                self.finish,
            )
        return None

    def render(self, surface):
        """Decision and timed child states render the combat view."""

    def exit(self):
        try:
            super().exit()
        finally:
            self.view.running = False
            self.view._runtime_combat_active = False
            self.view._runtime_presentations = []


class CombatDamageFlashState(CombatPauseState):
    """Draw the damage veil over live combat frames without a component-owned loop."""

    def __init__(self, manager, player_char, enemy):
        super().__init__(manager, player_char, enemy, 0.12)

    def render(self, surface):
        super().render(surface)
        veil = pygame.Surface(
            (self.view.combat_view.combat_width, self.view.combat_view.combat_height),
            pygame.SRCALPHA,
        )
        veil.fill((160, 28, 20, round(82 * max(0, self.remaining) / 0.12)))
        surface.blit(veil, (0, 0))
