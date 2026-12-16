"""Storage keeps shop-style item inspection independent of transfer eligibility."""

from src.core import items
from src.ui_pygame.gui import storage_screen
from tests.test_framework import TestGameState
from tests.ui_pygame.test_story_scene import _presenter


def test_storage_browses_actual_charged_items_without_buying_or_removing_them(monkeypatch):
    monkeypatch.setattr(storage_screen.StorageScreen, "_load_background", lambda self: None)
    player = TestGameState.create_player()
    bladder = items.WaterBladder(charges=9)
    key = items.BrassKey()
    player.storage = {bladder.name: [bladder], key.name: [key]}
    screen = storage_screen.StorageScreen(
        _presenter(1024, 720), "Retrieve Items", player_char=player
    )
    rows = [(bladder.name, 1), (key.name, 1), ("Back", 0)]
    seen = []

    def select(**_kwargs):
        seen.append(screen.selected_item_for_artwork())
        return screen.item_list[0]

    state = screen.configure_content(rows)
    assert state.result_transform(select()) == 0
    assert seen == [bladder]
    assert "Sips remaining: 9" in seen[0].description
    assert screen.item_list[1][1] is key  # Includes quest/zero-rarity items without filters.
    assert player.storage[bladder.name] == [bladder]
    assert bladder.charges == 9
