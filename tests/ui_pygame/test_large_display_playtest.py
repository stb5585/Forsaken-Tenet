"""Regression checks for large-display popup, shop and tavern layouts."""

from types import SimpleNamespace

import pygame
import pytest

from src.ui_pygame.display_scaling import DisplayConfiguration, LayoutMetrics
from src.ui_pygame.gui.confirmation_popup import (
    ChoicePopup,
    ConfirmationPopup,
    RewardSelectionPopup,
)
from src.ui_pygame.gui.popup_menus.base import BasePopupMenu
from src.ui_pygame.gui.shop_screen import ShopScreen
from src.ui_pygame.gui.story_scene import StoryChoicePopup
from src.ui_pygame.gui.tavern_patrons import TavernPatronScreen
from src.ui_pygame.gui.town_base import wrap_text_to_pixel_width


def _presenter(size):
    pygame.init()
    metrics = LayoutMetrics(DisplayConfiguration.for_viewport(fullscreen=False, render_size=size))
    return SimpleNamespace(
        screen=pygame.Surface(size),
        width=size[0],
        height=size[1],
        layout_metrics=metrics,
        title_font=pygame.font.Font(None, metrics.font_size(48)),
        large_font=pygame.font.Font(None, metrics.font_size(36)),
        normal_font=pygame.font.Font(None, metrics.font_size(24)),
        small_font=pygame.font.Font(None, metrics.font_size(18)),
    )


@pytest.mark.parametrize("size", [(1024, 768), (1920, 1080), (3840, 2160)])
def test_settings_and_shared_popup_rows_fit_scaled_fonts(size):
    presenter = _presenter(size)
    options = [
        "Desktop (3840 × 2160)",
        "1366 × 768",
        "1920 × 1080",
        "2560 × 1440",
        "Back",
    ]
    popup = ChoicePopup(
        presenter,
        "Resolution",
        options,
        "Choose a resolution for the active display mode.",
    )
    rows = popup.option_rects()
    assert presenter.screen.get_rect().contains(popup.popup_rect)
    assert all(popup.popup_rect.contains(row) for row in rows)
    assert all(row.height >= presenter.normal_font.get_height() for row in rows)
    assert all(
        presenter.normal_font.size(option)[0] <= row.width for option, row in zip(options, rows)
    )
    assert rows[-1].bottom < popup.popup_rect.bottom - presenter.small_font.get_height()
    assert popup._header_top >= popup._title_top + presenter.title_font.get_height()
    assert all(a.bottom <= b.top for a, b in zip(rows, rows[1:]))
    popup.draw_popup(pygame.Surface(size), do_flip=False)

    menu = BasePopupMenu(presenter, None)
    menu.items = ["First", "Second"]
    menu_rows = [rect for _, rect in menu.visible_row_rects()]
    assert menu.line_height >= presenter.normal_font.get_height()
    assert menu_rows[0].bottom <= menu_rows[1].top
    assert menu.list_rect.top >= menu.popup_rect.top + presenter.title_font.get_height()


@pytest.mark.parametrize("size", [(800, 600), (3840, 2160)])
def test_story_choice_follows_selected_row_without_overlapping_footer(size):
    presenter = _presenter(size)
    popup = StoryChoicePopup(
        presenter,
        "Which patrol entry do you inspect?",
        [f"Patrol report {index}. " * 5 for index in range(30)],
    )
    assert 0.50 * size[0] <= popup.popup_rect.width <= 0.56 * size[0]
    assert popup._header_lines == []
    assert popup._footer_lines[0].startswith("Up/Down")
    assert not popup.option_rects()[-1].height
    popup.current_selection = len(popup.options) - 1
    visible = [rect for rect in popup.option_rects() if rect.height]
    assert popup.option_rects()[-1].height
    assert visible[0].top >= popup._options_top
    assert visible[-1].bottom < popup._footer_top
    assert all(before.bottom < after.top for before, after in zip(visible, visible[1:]))
    assert presenter.screen.get_rect().contains(popup.popup_rect)
    popup.draw(do_flip=False)


@pytest.mark.parametrize("size", [(1024, 768), (3840, 2160)])
def test_shop_columns_and_wrapping_respect_font_metrics(monkeypatch, size):
    presenter = _presenter(size)
    monkeypatch.setattr(
        ShopScreen, "_load_background", lambda self: setattr(self, "background", None)
    )
    view = ShopScreen(presenter, SimpleNamespace(gold=100), "Sell Items")
    view.buy_or_sell = "Sell"
    type_x, item_x, cost_x, owned_x = view._item_column_positions()
    assert type_x + presenter.normal_font.size("Weapon")[0] < item_x
    assert item_x < cost_x < owned_x < view.list_rect.right
    assert view._item_row_height() >= presenter.normal_font.get_height()
    text = "A versatile weapon used in both melee combat and as a thrown spear."
    lines = wrap_text_to_pixel_width(text, presenter.normal_font, view.desc_rect.width - 32)
    assert all(presenter.normal_font.size(line)[0] <= view.desc_rect.width - 32 for line in lines)
    view.item_list = [
        ("Framea", SimpleNamespace(name="Framea", typ="Weapon", description=text), 5, 1)
    ]
    view.draw_item_desc()
    view.draw_shop_list()
    assert view.list_rect.contains(view.item_row_rects()[0][1])


def test_tavern_room_background_rebuilds_after_resize(monkeypatch):
    presenter = _presenter((1024, 768))

    def load_background(view):
        view.background = pygame.Surface((16, 16))
        view.background.fill((70, 85, 100))

    monkeypatch.setattr(TavernPatronScreen, "_load_background", load_background)
    view = TavernPatronScreen(presenter)
    view.options_list = []
    view.width, view.height = (1920, 1080)
    view.screen = pygame.Surface((1920, 1080))
    view.draw_frame()
    assert view._room_background.get_size() == (1920, 1080)
    assert view.screen.get_at((0, 1079))[:3] == (70, 85, 100)


@pytest.mark.parametrize("size", [(800, 600), (3840, 2160)])
def test_patrol_record_and_level_up_reserve_unobstructed_text(size):
    from src.ui_pygame.gui.information_popup import InformationPopup
    from src.ui_pygame.gui.level_up_popup import LevelUpPopup

    presenter = _presenter(size)
    record = InformationPopup(
        presenter,
        "A slate beside the crate reads: Keep the return lantern lit.",
        title="Patrol Record",
    )
    state = record.configure(require_key_release=False)
    state.enter()
    state.render(presenter.screen)
    assert record.title_top + presenter.title_font.get_height() < record.body_rect.top
    assert record.body_rect.bottom < record.footer_top
    assert record.footer_top + presenter.small_font.get_height() < record.popup_rect.bottom

    level = LevelUpPopup(
        presenter,
        dict(
            new_level=10,
            health_gain=72,
            mana_gain=60,
            attack_gain=17,
            defense_gain=10,
            magic_gain=7,
            magic_def_gain=11,
            new_abilities=["+3 progression points"],
            spell_upgrades=[],
            skill_upgrades=[],
        ),
    )
    level.draw_popup()
    assert presenter.screen.get_rect().contains(level.popup_rect)
    assert level.visible_count == len(level.rows)
    assert all(
        text is None
        or (
            text.get_height() < level.line_height
            and text.get_width() <= level.popup_rect.width - 2 * level.padding
        )
        for _, text in level.rows
    )


@pytest.mark.parametrize("size", [(1024, 768), (3840, 2160)])
def test_confirmation_and_reward_dialogs_scale_with_fonts(size):
    presenter = _presenter(size)
    confirmation = ConfirmationPopup(presenter, "Are you sure you want to sell this item?")
    confirmation._sync_display()
    assert confirmation.popup_width >= presenter.normal_font.size("Are you sure")[0]
    assert confirmation._line_height >= presenter.normal_font.get_height()
    assert all(confirmation.popup_rect.contains(rect) for rect in confirmation.button_rects())
    confirmation.draw_popup()
    reward = RewardSelectionPopup(presenter, "Choose a reward", ["One", "Two"], str)
    assert reward.line_height >= presenter.normal_font.get_height()
    assert reward.list_rect.top >= reward.popup_rect.top + presenter.title_font.get_height()
    assert reward.row_rects()[0].bottom <= reward.row_rects()[1].top
    reward.draw_popup(pygame.Surface(size), do_flip=False)


def test_dungeon_hud_rows_do_not_overlap_at_4k(monkeypatch):
    from src.ui_pygame.gui.dungeon_hud import DungeonHUD
    from tests.test_framework import TestGameState

    presenter = _presenter((3840, 2160))
    hud = DungeonHUD(presenter)
    player = TestGameState.create_player(name="Kongol", class_name="Warrior", race_name="Human")
    text_rects = []
    original_screen = presenter.screen

    class ScreenRecorder:
        def get_size(self):
            return original_screen.get_size()

        def blit(self, surface, position):
            rect = surface.get_rect(topleft=position)
            text_rects.append(rect)

    hud.screen = ScreenRecorder()
    monkeypatch.setattr(pygame.draw, "rect", lambda *_args, **_kwargs: None)
    bottom = hud._render_character_info(player, hud._unit(20))
    assert all(first.bottom <= second.top for first, second in zip(text_rects, text_rects[1:]))
    assert text_rects[-1].bottom <= bottom
    text_rects.clear()
    hud._render_resource_bars(player, bottom + hud._unit(20))
    assert len(text_rects) == 2
    assert text_rects[0].bottom <= text_rects[1].top
    assert hud.hud_rect.right >= hud.hud_x + hud._unit(20) + hud._minimap_size()


def test_accelerated_vignette_preserves_alpha_blend_within_one_channel():
    from src.ui_pygame.gui.dungeon.overlays import OverlayRenderer

    presenter = _presenter((1024, 768))
    renderer = OverlayRenderer(presenter)
    renderer.render_vignette()
    width, height = renderer._get_viewport_size()
    encoded, _divider = renderer._vignette_cache[(width, height)]
    original = encoded.copy()
    original.set_alpha(255)
    baseline = pygame.Surface((width, height))
    accelerated = pygame.Surface((width, height))
    baseline.fill((116, 92, 73))
    accelerated.fill((116, 92, 73))
    baseline.blit(original, (0, 0))
    accelerated.blit(encoded, (0, 0))
    for point in ((0, 0), (width // 2, 0), (width // 2, height // 2), (width - 1, height - 1)):
        assert all(
            abs(a - b) <= 1 for a, b in zip(baseline.get_at(point), accelerated.get_at(point))
        )


def test_dungeon_minimap_stays_below_compass_at_4k(monkeypatch):
    from src.ui_pygame.gui.dungeon_hud import DungeonHUD
    from tests.test_framework import TestGameState

    presenter = _presenter((3840, 2160))
    hud = DungeonHUD(presenter)
    player = TestGameState.create_player(name="Hero", class_name="Warrior", race_name="Human")
    observed = {}
    original_compass = hud._render_compass

    def compass(character, y):
        observed["compass_bottom"] = original_compass(character, y)
        return observed["compass_bottom"]

    def minimap(_character, y, minimap_size):
        observed["map_top"] = y
        observed["map_size"] = minimap_size

    monkeypatch.setattr(hud, "_render_compass", compass)
    monkeypatch.setattr(hud, "_render_minimap", minimap)
    hud.render_hud(player)
    assert observed["map_top"] >= observed["compass_bottom"]
    assert observed["map_top"] + hud._unit(28) + observed["map_size"] <= hud.height


def test_fullscreen_overlay_covers_entire_surface_and_restores_clip():
    from src.ui_pygame.gui.confirmation_popup import draw_fullscreen_overlay

    screen = pygame.Surface((400, 300))
    screen.fill((200, 200, 200))
    clip = pygame.Rect(0, 0, 200, 200)
    screen.set_clip(clip)
    draw_fullscreen_overlay(screen, 180)
    assert screen.get_at((399, 299))[0] < 200
    assert screen.get_clip() == clip


@pytest.mark.parametrize("size", [(1024, 768), (3840, 2160)])
def test_chest_popup_scales_panel_fonts_and_key_rows(size):
    from src.ui_pygame.gui.loot_popup import LootPopup

    presenter = _presenter(size)
    view = LootPopup(presenter.screen, presenter)
    state = view.configure_unlock(background_draw_func=lambda: None)
    state.sync()
    assert view.item_font is presenter.large_font
    assert view.desc_font is presenter.normal_font
    view._render_unlock_prompt("chest", ["Use Key", "Cancel"], 0)
    view.animation_time = view.max_animation_time
    view._render_empty_chest("Chest")
    assert view._unit(600) <= size[0]
    assert view._unit(350) <= size[1]


@pytest.mark.parametrize("size", [(1024, 768), (3840, 2160)])
def test_character_action_rows_start_below_scaled_heading(size):
    from src.ui_pygame.gui.modern_character_screen.equipment import CharacterEquipmentMixin

    presenter = _presenter(size)
    unit = presenter.layout_metrics.unit
    view = SimpleNamespace(
        presenter=presenter,
        large_font=presenter.large_font,
        actions_rect=pygame.Rect(unit(16), unit(600), unit(992), unit(140)),
        menu_options=[
            "Inventory",
            "Quests",
            "Key Items",
            "Bestiary",
            "Abilities",
            "Action Layout",
            "Exit",
        ],
    )
    rows = CharacterEquipmentMixin.action_rects(view)
    heading_bottom = view.actions_rect.top + unit(14) + view.large_font.get_height()
    assert all(row.top >= heading_bottom + unit(10) for row in rows)
    assert all(view.actions_rect.contains(row) for row in rows)
    assert all(left.right <= right.left for left, right in zip(rows, rows[1:]))


@pytest.mark.parametrize("size", [(800, 600), (1366, 768), (3840, 2160)])
def test_creation_details_and_bestiary_header_fit_rendered_text(size):
    from src.core.classes import classes_dict
    from src.core.races import races_dict
    from src.ui_pygame.gui.character_naming import CharacterNamingScreen
    from src.ui_pygame.gui.class_selection import ClassSelectionScreen
    from src.ui_pygame.gui.popup_menus.journals import BestiaryPopupMenu
    from src.ui_pygame.gui.race_selection import RaceSelectionScreen

    presenter = _presenter(size)
    naming = CharacterNamingScreen(presenter, "Human", "Warrior")
    naming.draw_preview()
    portrait = naming.portrait_preview_rect()
    assert naming.preview_rect.contains(portrait)
    assert portrait.height >= presenter.layout_metrics.unit(320)
    assert naming.previous_portrait_rect.right < portrait.left
    assert naming.next_portrait_rect.left > portrait.right
    male, female = naming.sex_button_rects.values()
    assert male.right < female.left
    assert male.top > portrait.bottom
    assert male.width > presenter.normal_font.size("Female")[0]

    bestiary = BestiaryPopupMenu(presenter, None)
    assert bestiary.summary_top() >= bestiary.title_top() + presenter.title_font.get_height()
    assert bestiary.list_rect.top >= bestiary.summary_top() + presenter.small_font.get_height()
    assert bestiary.details_rect.top == bestiary.list_rect.top

    class TextCanvas:
        def __init__(self):
            self.rects = []

        def blit(self, surface, position):
            self.rects.append(surface.get_rect(topleft=position))

    races = RaceSelectionScreen(presenter)
    races.set_races(races_dict)
    classes = ClassSelectionScreen(presenter)
    classes.set_classes("Human", races_dict["Human"](), classes_dict)
    for view, choices, draw in (
        (races, races.races, races.draw_race_details),
        (classes, classes.available_classes, classes.draw_class_details),
    ):
        canvas = TextCanvas()
        presenter.screen = canvas
        for index in range(len(choices)):
            canvas.rects.clear()
            view.current_selection = index
            draw()
            assert canvas.rects
            assert all(view.details_rect.contains(rect) for rect in canvas.rects)
            assert all(
                not left.colliderect(right)
                for index, left in enumerate(canvas.rects)
                for right in canvas.rects[index + 1 :]
            )


def test_story_card_art_has_no_backing_behind_text():
    from src.ui_pygame.gui.presentation_asset_screens import StoryCardSequence

    presenter = _presenter((1366, 768))
    card = StoryCardSequence(presenter, ["The road to Silvana."])
    artwork = pygame.Surface(presenter.screen.get_size())
    artwork.fill((200, 200, 200))
    card.images = [artwork]
    card.draw(force_complete=True)
    assert card.screen.get_at((0, card.height - 1)) == card.screen.get_at((0, card.height - 25))
    assert card.screen.get_at((0, card.height - 1)) == artwork.get_at((0, 0))


@pytest.mark.parametrize("size", [(800, 600), (3840, 2160)])
def test_dungeon_transition_uses_scaled_bar_and_separate_text_rows(monkeypatch, size):
    from src.ui_pygame.gui.dungeon_runtime import DungeonLoadingState

    presenter = _presenter(size)
    state = DungeonLoadingState(
        SimpleNamespace(presenter=presenter, _load_dungeon_background=lambda: None),
        "Returning to the Thirsty Dog",
    )
    rectangles = []
    original = pygame.draw.rect

    def record(surface, color, rect, *args):
        rectangles.append((color, pygame.Rect(rect)))
        return original(surface, color, rect, *args)

    monkeypatch.setattr(pygame.draw, "rect", record)
    state.elapsed = state.duration / 2
    state.render(presenter.screen)

    bar = next(rect for color, rect in rectangles if color == (31, 26, 22))
    fill = next(rect for color, rect in rectangles if color == (218, 165, 32))
    assert bar.height == presenter.layout_metrics.unit(34)
    assert bar.contains(fill)
    assert fill.width == (bar.width - 2 * max(2, presenter.layout_metrics.unit(2))) // 2
    assert bar.top > presenter.title_font.get_height()
    assert bar.bottom + presenter.small_font.get_height() < presenter.height
