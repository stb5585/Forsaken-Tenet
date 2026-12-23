"""Deterministic child states for focused domain-action unit tests."""

from src.ui_pygame.screen_runtime import ScreenTransition


class CompletedScreen:
    """Return a scripted child result without collecting events or rendering."""

    def __init__(self, result):
        self.result = result

    def enter(self):
        pass

    def handle_input(self, event):
        return None

    def update(self, elapsed):
        return ScreenTransition.pop(self.result)

    def render(self, surface):
        pass

    def resume(self, result=None):
        pass

    def exit(self):
        pass


def drive_action(view, action):
    """Exercise domain generators with scripted child states in unit tests."""
    result = None
    while True:
        try:
            child = action.send(result)
        except StopIteration as done:
            return done.value
        assert isinstance(child, CompletedScreen)
        result = child.result


def drive_runtime_flow(view, flow):
    """Drive domain continuations with scripted children, independently of SDL timing."""
    from collections.abc import Generator

    if not isinstance(flow, Generator):
        return flow
    result = None
    while True:
        try:
            child = flow.send(result)
        except StopIteration as done:
            return done.value
        result = drive_child(child)


def drive_child(child, **kwargs):
    """Run a policy unit test without a second display loop or real-time waits."""
    import pygame

    from src.ui_pygame.gui.combat_runtime import (
        CombatEncounterState,
        CombatInputState,
        CombatPauseState,
        SlotRevealState,
    )
    from src.ui_pygame.gui.game_menu import GameMenuState

    if isinstance(child, GameMenuState):
        return drive_runtime_flow(child.view, child._menu_flow())

    if isinstance(child, CompletedScreen):
        return child.result
    if isinstance(child, CombatEncounterState):
        child.view._runtime_player = child.player_char
        child.view._runtime_enemy = child.enemy or child.encounter.primary_enemy
        return drive_runtime_flow(
            child.view,
            child.view.start_combat_flow(
                child.player_char, child.enemy, child.tile, encounter=child.encounter
            ),
        )
    if isinstance(child, CombatPauseState):
        for _ in range(max(1, round(child.remaining * 60))):
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    raise SystemExit
                child.view._handle_combat_log_scroll_event(event)
            child.render(child.presenter.screen)
        return None
    if isinstance(child, SlotRevealState):
        child.draw(3, final=True)
        return child.spin

    if isinstance(child, CombatInputState):
        from src.ui_pygame.screen_runtime import TransitionKind, normalize_event

        child.enter()

        def apply(transition):
            if transition is None:
                return False, None
            if transition.kind is TransitionKind.POP:
                return True, transition.result
            assert transition.kind is TransitionKind.PUSH
            child.resume(drive_child(transition.screen))
            return False, None

        for _ in range(100):
            child.draw()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    raise SystemExit
                normalized = normalize_event(event, (child.view.width, child.view.height))
                done, value = (
                    apply(child.handle_input(normalized))
                    if normalized is not None
                    else (False, None)
                )
                if done:
                    child.exit()
                    return value
            done, value = apply(child.update(1 / 60))
            if done:
                child.exit()
                return value
        raise AssertionError("scripted combat decision did not complete")
    from src.ui_pygame.gui.story_runtime import StoryConversationChoiceState

    if isinstance(child, StoryConversationChoiceState):
        return drive_runtime_flow(child.view, child._choose())
    from src.ui_pygame.gui.runtime_state import LegacyCallState, RuntimeState

    if isinstance(child, LegacyCallState):
        return child.execute()

    if isinstance(child, RuntimeState):
        from unittest.mock import patch

        from src.ui_pygame.screen_runtime import ScreenRuntime

        base_clock = pygame.time.Clock()

        class Clock:
            def tick(self, fps):
                return base_clock.tick(fps) or 100

        runtime = ScreenRuntime(child.presenter.screen, child, clock=Clock())
        with patch.object(pygame.display, "flip", lambda: None):
            for _ in range(200):
                if not runtime.run_frame():
                    if runtime.quit_requested and getattr(child, "quit_closes_application", True):
                        raise SystemExit
                    return child.result
        runtime.quit()
        raise AssertionError("scripted dedicated screen did not complete")
    raise AssertionError(f"unexpected real UI child in a domain unit test: {type(child).__name__}")
