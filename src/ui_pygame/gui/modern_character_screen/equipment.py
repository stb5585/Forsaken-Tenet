"""Equipment behavior for the modern character screen package."""

from __future__ import annotations

import pygame

from src.core.classes import grandmaster
from src.core.combat.action_interface import assign_shortcut, shortcut_presentations
from src.ui_pygame.assets.ability_icon_manager import get_ability_icon_manager

from ..confirmation_popup import ConfirmationPopup, popup_close_clicked
from ..mouse_helpers import hit_index, is_left_click, mouse_position
from ..popup_menus.equipment import EquipmentPopupMenu
from ..popup_menus.inventory import InventoryPopupMenu
from ..popup_menus.journals import BestiaryPopupMenu, QuestPopupMenu
from ..popup_menus.mechanics import SimpleListPopupMenu, TotemAspectsPopupMenu
from ..runtime_state import action_result, run_flow, run_state
from ..town_base import wrap_text_to_pixel_width
from ..workspace_runtime import ActionLayoutState, CharacterWorkspaceState
from .models import EQUIPMENT_SLOT_ORDER, EquipmentSlotSummary, ResistanceSummary


class CharacterEquipmentMixin:

    def _draw_key_values(
        self,
        rows: list[tuple[str, str]],
        rect: pygame.Rect,
        y: int,
        font=None,
        *,
        label_padding: int = 10,
        right_align_values: bool = False,
        row_gap: int = 8,
        bottom_limit: int | None = None,
    ) -> int:
        font = font or self.normal_font
        bottom_limit = bottom_limit if bottom_limit is not None else rect.bottom - 24
        label_width = min(
            220, max((font.size(label)[0] for label, _ in rows), default=80) + label_padding
        )
        x = rect.left + 16
        value_x = x + label_width
        max_value_width = rect.right - value_x - 16
        for label, value in rows:
            self._draw_text(label, font, self.colors.GRAY, x, y, label_width - label_padding)
            value_text = self._fit_text(value, font, max_value_width)
            draw_x = value_x
            if right_align_values:
                value_width = font.size(value_text)[0]
                draw_x = value_x + max(0, max_value_width - value_width)
            self._draw_text(value_text, font, self.colors.WHITE, draw_x, y, max_value_width)
            y += font.get_height() + row_gap
            if y > bottom_limit:
                break
        return y

    def _draw_resistance_group(
        self,
        entries: list[ResistanceSummary],
        rect: pygame.Rect,
        y: int,
        color,
        *,
        font=None,
        row_gap: int = 6,
    ) -> int:
        font = font or self.normal_font
        if not entries:
            self._draw_text("None", font, self.colors.GRAY, rect.left, y, rect.width)
            return y + font.get_height() + row_gap
        row_height = font.get_height() + row_gap
        for entry in entries:
            text = f"{entry.name} ({entry.value * 100:+.0f}%)"
            self._draw_text(text, font, color, rect.left, y, rect.width)
            y += row_height
        return y

    def _draw_equipment_slot_box(
        self, slot: EquipmentSlotSummary, rect: pygame.Rect, *, selected: bool = False
    ) -> None:
        metrics = self.presenter.layout_metrics
        horizontal_padding = metrics.unit(10)
        vertical_padding = metrics.unit(8)
        bg_color = (
            (18, 16, 15)
            if slot.item_name != "(empty)" and slot.implemented
            else self.colors.DARK_GRAY
        )
        border_color = (
            self.colors.GOLD
            if slot.implemented and slot.item_name != "(empty)"
            else self.colors.BORDER_COLOR
        )
        text_color = self.colors.WHITE if slot.implemented else self.colors.GRAY
        pygame.draw.rect(self.screen, bg_color, rect)
        pygame.draw.rect(self.screen, border_color, rect, metrics.stroke(2))
        if selected:
            overlay = pygame.Surface(rect.size, pygame.SRCALPHA)
            overlay.fill((*self.colors.HIGHLIGHT_BG[:3], 95))
            self.screen.blit(overlay, rect)
            inner = rect.inflate(-metrics.unit(6), -metrics.unit(6))
            pygame.draw.rect(self.screen, self.colors.GOLD, inner, metrics.stroke(4))
            pygame.draw.rect(
                self.screen,
                (255, 244, 170),
                inner.inflate(-metrics.unit(8), -metrics.unit(8)),
                metrics.stroke(1),
            )
            corner_len = min(metrics.unit(28), max(metrics.unit(14), rect.width // 7))
            for x1, x2 in (
                (inner.left, inner.left + corner_len),
                (inner.right - corner_len, inner.right),
            ):
                pygame.draw.line(
                    self.screen,
                    (255, 244, 170),
                    (x1, inner.top),
                    (x2, inner.top),
                    metrics.stroke(3),
                )
                pygame.draw.line(
                    self.screen,
                    (255, 244, 170),
                    (x1, inner.bottom),
                    (x2, inner.bottom),
                    metrics.stroke(3),
                )
        x = rect.left + horizontal_padding
        y = rect.top + vertical_padding
        width = rect.width - horizontal_padding * 2
        self._draw_text(slot.slot, self.normal_font, self.colors.GRAY, x, y, width)
        y += self.normal_font.get_height() + metrics.unit(2)
        art_width = min(metrics.unit(76), max(metrics.unit(46), rect.width // 4))
        art_height = max(metrics.unit(52), rect.height - (y - rect.top) - vertical_padding)
        art_rect = pygame.Rect(x, y, art_width, art_height)
        if slot.icon_item is not None:
            self._draw_item_art_backdrop(art_rect)
            render = self.item_render_manager.get_scaled_render(slot.icon_item, art_rect.size)
            self.screen.blit(render, art_rect)
        text_x = art_rect.right + metrics.unit(8)
        text_width = max(metrics.unit(40), rect.right - text_x - horizontal_padding)
        item_name = self._fit_text(slot.item_name, self.normal_font, text_width)
        self._draw_text(item_name, self.normal_font, text_color, text_x, y, text_width)
        y += self.normal_font.get_height() + metrics.unit(4)
        detail_label_width = max(
            (self.small_font.size(f"{label}:")[0] for label, _value in slot.detail_rows[:4]),
            default=0,
        )
        label_width = min(detail_label_width, max(metrics.unit(32), text_width // 2))
        value_x = text_x + label_width + metrics.unit(8)
        value_width = max(metrics.unit(32), rect.right - value_x - horizontal_padding)
        for label, value in slot.detail_rows[:4]:
            self._draw_text(f"{label}:", self.small_font, self.colors.WHITE, text_x, y)
            value_text = self._fit_text(value, self.small_font, value_width)
            rendered_width = self.small_font.size(value_text)[0]
            value_draw_x = value_x + max(0, value_width - rendered_width)
            self._draw_text(
                value_text, self.small_font, self.colors.WHITE, value_draw_x, y, value_width
            )
            y += self.small_font.get_height()
        for buff in slot.buffs[:2]:
            self._draw_text(
                f"Buff: {buff}", self.small_font, self.colors.GOLD, text_x, y, text_width
            )
            y += self.small_font.get_height()

    def _draw_item_art_backdrop(self, rect: pygame.Rect) -> None:
        backdrop = pygame.Surface(rect.size, pygame.SRCALPHA)
        backdrop.fill((0, 0, 0, 150))
        self.screen.blit(backdrop, rect)
        pygame.draw.rect(self.screen, (124, 99, 62), rect, 1)

    def equipment_slot_rects(self, rect: pygame.Rect | None = None) -> dict[str, pygame.Rect]:
        """Return rendered paper-doll rectangles for drawing and hit testing."""
        rect = rect or self.equipment_layout_rect()
        metrics = self.presenter.layout_metrics
        column_gap = metrics.unit(8)
        minimum_gap = metrics.unit(4)
        box_width = min(metrics.unit(260), (rect.width - column_gap * 2) // 3)
        box_height = min(
            metrics.unit(150), max(metrics.unit(52), (rect.height - minimum_gap * 2) // 3)
        )
        center_x = rect.centerx
        row_gap = max(minimum_gap, (rect.height - box_height * 3) // 2)
        top_y = rect.top
        middle_y = top_y + box_height + row_gap
        bottom_y = middle_y + box_height + row_gap
        return {
            "Helmet": pygame.Rect(center_x - box_width // 2, top_y, box_width, box_height),
            "Weapon": pygame.Rect(rect.left, middle_y, box_width, box_height),
            "Armor": pygame.Rect(center_x - box_width // 2, middle_y, box_width, box_height),
            "OffHand": pygame.Rect(rect.right - box_width, middle_y, box_width, box_height),
            "Ring": pygame.Rect(
                center_x - box_width - column_gap // 2, bottom_y, box_width, box_height
            ),
            "Pendant": pygame.Rect(center_x + column_gap // 2, bottom_y, box_width, box_height),
        }

    def equipment_layout_rect(self) -> pygame.Rect:
        """Return the paper-doll layout rect without drawing the surrounding panel."""
        metrics = self.presenter.layout_metrics
        y = (
            self.details_rect.top
            + metrics.unit(14)
            + self.large_font.get_height()
            + metrics.unit(10)
        )
        return pygame.Rect(
            self.details_rect.left + metrics.unit(28),
            y,
            self.details_rect.width - metrics.unit(56),
            self.details_rect.bottom - y - metrics.unit(20),
        )

    def _draw_equipment_paper_doll(
        self, slots: list[EquipmentSlotSummary], rect: pygame.Rect, selected_slot: str
    ) -> None:
        slot_by_name = {slot.slot: slot for slot in slots}
        positions = self.equipment_slot_rects(rect)
        for slot_name in EQUIPMENT_SLOT_ORDER:
            slot = slot_by_name.get(slot_name)
            if slot is not None:
                self._draw_equipment_slot_box(
                    slot,
                    positions[slot_name],
                    selected=slot_name == selected_slot and slot.implemented,
                )

    def draw_equipment_tab(self, player_char):
        self._draw_panel(self.details_rect, "Equipment")
        helper = (
            "Arrows: Select gear  Enter: Change  E/Esc: Back"
            if self.equipment_selector_active
            else "E: Select gear"
        )
        helper_width = self.small_font.size(helper)[0]
        self._draw_text(
            helper,
            self.small_font,
            self.colors.GRAY,
            self.details_rect.right - 16 - min(helper_width, self.details_rect.width - 32),
            self.details_rect.top + 18,
            self.details_rect.width - 32,
        )
        layout_rect = self.equipment_layout_rect()
        slots = self.build_equipment_slots(player_char)
        selected_slot = (
            self.selected_equipment_slot(player_char) if self.equipment_selector_active else ""
        )
        self._draw_equipment_paper_doll(slots, layout_rect, selected_slot)

    def action_rects(self) -> list[pygame.Rect]:
        """Return clickable rectangles for the bottom action menu."""
        y = self.actions_rect.top + 14 + self.large_font.get_height() + 10
        x = self.actions_rect.left + 16
        option_width = max(130, (self.actions_rect.width - 32) // max(1, len(self.menu_options)))
        return [
            pygame.Rect(
                x + index * option_width, y, option_width - 8, self.actions_rect.bottom - y - 12
            )
            for index, _option in enumerate(self.menu_options)
        ]

    def draw_menu(self):
        self._draw_panel(self.actions_rect, "Actions")
        for index, option in enumerate(self.menu_options):
            rect = self.action_rects()[index]
            if index == self.current_selection:
                pygame.draw.rect(self.screen, self.colors.HIGHLIGHT_BG, rect)
                pygame.draw.rect(self.screen, self.colors.GOLD, rect, 1)
            self._draw_text(
                option,
                self.small_font,
                self.colors.GOLD if index == self.current_selection else self.colors.WHITE,
                rect.left + 8,
                rect.centery - self.small_font.get_height() // 2,
                rect.width - 16,
            )

    def draw_all(self, player_char, do_flip=True):
        self._progression_player = player_char
        self.ensure_active_tab_visible(player_char)
        self.draw_background()
        self.draw_tabs(player_char)
        if self.active_tab.key == "character":
            self.draw_character_panel(player_char)
            self.draw_combat_panel(player_char)
        elif self.active_tab.key == "class":
            self.draw_class_tab(player_char)
        elif self.active_tab.key == "equipment":
            self.draw_equipment_tab(player_char)
        elif self.active_tab.key == "progression":
            self.progression_view.show_embedded_navigation_helper = True
            self.progression_view.embedded_navigation_active = self.progression_selector_active
            self.progression_view.draw_embedded(player_char, self.content_rect)
        self.draw_menu()
        if do_flip:
            pygame.display.flip()

    def _open_menu_choice(self, chosen: str, player_char):
        return run_flow(self, self._open_menu_choice_flow(chosen, player_char))

    def _open_menu_choice_flow(self, chosen: str, player_char):
        if chosen == "Inventory":
            popup = InventoryPopupMenu(self.presenter, self)
            yield popup.configure(player_char, flush_events=True, require_key_release=True)
        elif chosen == "Quests":
            popup = QuestPopupMenu(self.presenter, self)
            _ = yield popup.configure(player_char, flush_events=True, require_key_release=True)
        elif chosen == "Key Items":
            special_inv = getattr(player_char, "special_inventory", {})
            if not special_inv:
                self.draw_all(player_char, do_flip=False)
                popup = ConfirmationPopup(
                    self.presenter, "You do not have any key items.", show_buttons=False
                )
                yield popup.configure(
                    background_draw_func=lambda: self.draw_all(player_char, do_flip=False),
                    flush_events=True,
                    require_key_release=True,
                )
            else:
                popup = SimpleListPopupMenu(
                    self.presenter, self, title="Key Items", source_fn=self._get_key_items_list
                )
                _ = yield popup.configure(player_char, flush_events=True, require_key_release=True)
        elif chosen == "Bestiary":
            popup = BestiaryPopupMenu(self.presenter, self)
            _ = yield popup.configure(player_char, flush_events=True, require_key_release=True)
        elif chosen == "Abilities":
            popup = SimpleListPopupMenu(
                self.presenter, self, title="Abilities", source_fn=self._ability_reference_entries
            )
            yield popup.configure(player_char, flush_events=True, require_key_release=True)
        elif chosen in {"Action Layout", "Specials"}:
            yield self.configure_action_layout(player_char)
        elif chosen == "Totem Aspects":
            popup = TotemAspectsPopupMenu(self.presenter, self, title="Totem Aspects")
            _ = yield popup.configure(player_char, flush_events=True, require_key_release=True)
        elif chosen == "Exit Menu":
            return chosen
        return None

    def _base_menu_options(self) -> list[str]:
        return [
            "Inventory",
            "Quests",
            "Key Items",
            "Bestiary",
            "Abilities",
            "Action Layout",
            "Exit Menu",
        ]

    @staticmethod
    def _ability_reference_entries(player_char):
        """Return every learned active and passive ability for the reference view."""
        spellbook = getattr(player_char, "spellbook", {}) or {}
        entries = []
        for category in ("Skills", "Spells"):
            abilities = spellbook.get(category, {}) if isinstance(spellbook, dict) else {}
            if not abilities:
                continue
            entries.append(f"--- {category} ---")
            entries.extend(abilities.values())
        return entries

    def configure_action_layout(self, player_char):
        """Build a dedicated shortcut assignment and drag/drop workspace."""
        return ActionLayoutState(self, player_char)

    def _edit_action_layout(self, player_char):
        return run_state(self.configure_action_layout(player_char))

    def open_selected_equipment_change(self, player_char) -> None:
        slot_name = self.selected_equipment_slot(player_char)
        popup = EquipmentPopupMenu(self.presenter, self)
        popup.build_items(player_char)
        for index, entry in enumerate(popup.items):
            if isinstance(entry, tuple) and entry[0] == slot_name:
                popup.selected_index = index
                popup.on_select(player_char, entry)
                return

    def _confirm_progression_departure(self, target_key: str | None = None):
        return run_flow(self, self._confirm_progression_departure_flow(target_key))

    def _confirm_progression_departure_flow(self, target_key: str | None = None):
        """Guard tab/menu exits while a point distribution is uncommitted."""
        if self.active_tab.key != "progression":
            return True
        if target_key == "progression":
            return True
        return (yield from action_result(self.progression_view.confirm_discard_pending_flow()))

    def configure(self, player_char, flush_events=True, require_key_release=True):
        """Build a character workspace with independent tabs and child dialogs."""
        return CharacterWorkspaceState(
            self, player_char, flush_events=flush_events, require_key_release=require_key_release
        )

    def navigate(self, player_char, flush_events=True, require_key_release=True):
        return run_state(self.configure(player_char, flush_events, require_key_release))

    def _draw_action_workspace(self, state, player_char):
        self.draw_all(player_char, do_flip=False)
        state.popup.draw_background(self.screen.copy())
        panel_padding = state.unit(18)
        header_height = state.unit(80)
        row_height = state.unit(45)
        row_gap = state.unit(5)
        state.panel = state.popup.popup_rect
        state.popup.draw_frame("Enter: Assign   Backspace: Clear   Esc: Close")
        self._draw_text(
            "Drag to a shortcut · Wheel or Up/Down scrolls · Enter assigns · Backspace clears · Esc closes",
            self.small_font,
            self.colors.LIGHT_GRAY,
            state.panel.left + panel_padding,
            state.panel.top + state.unit(48),
            state.panel.width - panel_padding * 2,
        )
        catalog_rect = pygame.Rect(
            state.panel.left + panel_padding,
            state.panel.top + header_height,
            state.panel.width - panel_padding * 2,
            state.panel.height - state.unit(260),
        )
        gap = state.unit(14)
        column_width = (catalog_rect.width - gap) // 2
        state.categories = {
            "Skill": [
                (index, action)
                for index, action in enumerate(state.actions)
                if action.engine_action == "Use Skill"
            ],
            "Spell": [
                (index, action)
                for index, action in enumerate(state.actions)
                if action.engine_action == "Cast Spell"
            ],
        }
        state.action_rows = []
        state.column_rects = {}
        icon_manager = get_ability_icon_manager()
        state.visible_count = max(
            1, (catalog_rect.height - state.unit(34)) // (row_height + row_gap)
        )
        for column, category in enumerate(("Skill", "Spell")):
            column_rect = pygame.Rect(
                catalog_rect.left + column * (column_width + gap),
                catalog_rect.top,
                column_width,
                catalog_rect.height,
            )
            state.column_rects[category] = column_rect
            pygame.draw.rect(self.screen, self.colors.BORDER_COLOR, column_rect, 1)
            self._draw_text(
                f"{category}s",
                self.normal_font,
                self.colors.GOLD,
                column_rect.left + state.unit(8),
                column_rect.top + state.unit(7),
                column_rect.width - state.unit(16),
            )
            entries = state.categories[category]
            selected_in_category = next(
                (
                    position
                    for position, (index, _action) in enumerate(entries)
                    if index == state.selected_action
                ),
                None,
            )
            offset = min(
                state.category_offsets[category], max(0, len(entries) - state.visible_count)
            )
            if selected_in_category is not None:
                if selected_in_category < offset:
                    offset = selected_in_category
                elif selected_in_category >= offset + state.visible_count:
                    offset = selected_in_category - state.visible_count + 1
            state.category_offsets[category] = offset
            y = column_rect.top + state.unit(32)
            for index, action in entries[offset : offset + state.visible_count]:
                rect = pygame.Rect(
                    column_rect.left + state.unit(6),
                    y,
                    column_rect.width - state.unit(12),
                    row_height,
                )
                state.action_rows.append((index, category, rect))
                fill = self.colors.HIGHLIGHT_BG if index == state.selected_action else (29, 29, 35)
                pygame.draw.rect(self.screen, fill, rect, border_radius=4)
                pygame.draw.rect(
                    self.screen,
                    (
                        self.colors.GOLD
                        if index == state.selected_action
                        else self.colors.BORDER_COLOR
                    ),
                    rect,
                    2 if index == state.selected_action else 1,
                    border_radius=4,
                )
                icon_size = state.unit(34)
                icon = pygame.transform.smoothscale(
                    icon_manager.get_icon(action.icon_key), (icon_size, icon_size)
                )
                self.screen.blit(icon, (rect.left + state.unit(6), rect.top + state.unit(5)))
                label = action.display_name.replace(f"{category}: ", "")
                self._draw_text(
                    label,
                    self.small_font,
                    self.colors.WHITE,
                    rect.left + state.unit(46),
                    rect.top + state.unit(7),
                    rect.width - state.unit(52),
                )
                y += row_height + row_gap
            max_offset = max(0, len(entries) - state.visible_count)
            if max_offset:
                track = pygame.Rect(
                    column_rect.right - state.unit(5),
                    column_rect.top + state.unit(34),
                    state.unit(3),
                    column_rect.height - state.unit(40),
                )
                pygame.draw.rect(self.screen, (56, 56, 64), track, border_radius=2)
                thumb_height = max(
                    state.unit(18), int(track.height * min(1.0, state.visible_count / len(entries)))
                )
                thumb_travel = max(0, track.height - thumb_height)
                thumb_top = track.top + round(thumb_travel * offset / max_offset)
                thumb = pygame.Rect(track.left, thumb_top, track.width, thumb_height)
                pygame.draw.rect(self.screen, self.colors.GOLD, thumb, border_radius=2)
                if offset < max_offset:
                    more_text = self.small_font.render("MORE v", True, self.colors.GOLD)
                    self.screen.blit(
                        more_text,
                        more_text.get_rect(
                            right=column_rect.right - state.unit(10),
                            bottom=column_rect.bottom - state.unit(4),
                        ),
                    )
        state.slot_rows = []
        slot_y = state.panel.bottom - state.unit(140)
        self._draw_text(
            "Combat Shortcuts",
            self.normal_font,
            self.colors.GOLD,
            state.panel.left + panel_padding,
            slot_y - state.unit(25),
            state.panel.width - panel_padding * 2,
        )
        slot_width = max(state.unit(72), (state.panel.width - state.unit(48)) // 6)
        for slot in shortcut_presentations(player_char):
            rect = pygame.Rect(
                state.panel.left + panel_padding + slot.index * slot_width,
                slot_y,
                slot_width - state.unit(5),
                state.unit(88),
            )
            state.slot_rows.append(rect)
            if slot.index == state.selected_slot:
                pygame.draw.rect(self.screen, self.colors.HIGHLIGHT_BG, rect)
            pygame.draw.rect(
                self.screen,
                self.colors.GOLD if slot.index == state.selected_slot else self.colors.BORDER_COLOR,
                rect,
                2 if slot.index == state.selected_slot else 1,
                border_radius=4,
            )
            self._draw_text(
                str(slot.index + 1),
                self.small_font,
                self.colors.GOLD,
                rect.left + state.unit(6),
                rect.top + state.unit(5),
                state.unit(18),
            )
            if slot.action is not None:
                icon_size = state.unit(36)
                icon = pygame.transform.smoothscale(
                    icon_manager.get_icon(slot.action.icon_key), (icon_size, icon_size)
                )
                self.screen.blit(
                    icon, icon.get_rect(centerx=rect.centerx, top=rect.top + state.unit(8))
                )
                label = slot.action.shortcut_name
            else:
                label = "Empty"
            self._draw_text(
                label,
                self.small_font,
                self.colors.WHITE if slot.action is not None else self.colors.GRAY,
                rect.left + state.unit(5),
                rect.top + state.unit(51),
                rect.width - state.unit(10),
            )
        hovered_description = ""
        hovered_row_rect = None
        try:
            pointer = pygame.mouse.get_pos()
        except pygame.error:
            pointer = (-1, -1)
        for index, _category, rect in state.action_rows:
            if rect.collidepoint(pointer):
                hovered_description = str(state.actions[index].description or "")
                hovered_row_rect = rect
                break
        if hovered_description and hovered_row_rect is not None:
            tooltip_width = min(state.unit(420), state.panel.width - panel_padding * 2)
            tooltip_padding = state.unit(10)
            tooltip_lines = wrap_text_to_pixel_width(
                hovered_description, self.small_font, tooltip_width - tooltip_padding * 2
            )
            tooltip_line_height = self.small_font.get_height() + state.unit(3)
            tooltip_height = tooltip_padding * 2 + len(tooltip_lines) * tooltip_line_height
            tooltip_left = max(
                state.panel.left + panel_padding,
                min(pointer[0] + state.unit(14), state.panel.right - panel_padding - tooltip_width),
            )
            below_top = hovered_row_rect.bottom + state.unit(8)
            if below_top + tooltip_height <= slot_y - state.unit(8):
                tooltip_top = below_top
            else:
                tooltip_top = hovered_row_rect.top - tooltip_height - state.unit(8)
            tooltip_top = max(
                state.panel.top + header_height,
                min(tooltip_top, slot_y - state.unit(8) - tooltip_height),
            )
            tooltip = pygame.Rect(tooltip_left, tooltip_top, tooltip_width, tooltip_height)
            pygame.draw.rect(self.screen, (20, 20, 26), tooltip, border_radius=4)
            pygame.draw.rect(self.screen, self.colors.BORDER_COLOR, tooltip, 1, border_radius=4)
            text_y = tooltip.top + tooltip_padding
            for line in tooltip_lines:
                text = self.small_font.render(line, True, self.colors.LIGHT_GRAY)
                self.screen.blit(text, (tooltip.left + tooltip_padding, text_y))
                text_y += tooltip_line_height
        if state.dragged_action is not None and state.dragged_position is not None:
            drag_icon = pygame.transform.smoothscale(
                icon_manager.get_icon(state.actions[state.dragged_action].icon_key),
                (state.unit(42), state.unit(42)),
            )
            drag_icon.set_alpha(210)
            self.screen.blit(drag_icon, drag_icon.get_rect(center=state.dragged_position))

    def _handle_action_workspace_event(self, state, event, player_char):
        return run_flow(self, self._handle_action_workspace_event_flow(state, event, player_char))

    def _handle_action_workspace_event_flow(self, state, event, player_char):
        if is_left_click(event) and popup_close_clicked(event, state.panel):
            return True
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                if event.key == pygame.K_BACKSPACE:
                    assign_shortcut(player_char, state.selected_slot, None)
                    return
                return
            if event.key in (pygame.K_UP, pygame.K_w):
                state.selected_action = (state.selected_action - 1) % len(state.actions)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                state.selected_action = (state.selected_action + 1) % len(state.actions)
            elif event.key in (pygame.K_LEFT, pygame.K_a):
                state.selected_slot = (state.selected_slot - 1) % 6
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                state.selected_slot = (state.selected_slot + 1) % 6
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                reference = state.actions[state.selected_action].reference
                if reference is not None:
                    assign_shortcut(player_char, state.selected_slot, reference)
        elif event.type == pygame.MOUSEWHEEL:
            position = pygame.mouse.get_pos()
            for category, column_rect in state.column_rects.items():
                if column_rect.collidepoint(position):
                    entries = state.categories[category]
                    state.category_offsets[category] = max(
                        0,
                        min(
                            max(0, len(entries) - state.visible_count),
                            state.category_offsets[category] - event.y,
                        ),
                    )
                    break
        elif event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            position = mouse_position(event)
            action_index = next(
                (
                    index
                    for index, _category, rect in state.action_rows
                    if rect.collidepoint(position)
                ),
                None,
            )
            slot_index = hit_index(state.slot_rows, position)
            if action_index is not None:
                state.selected_action = action_index
            if event.type == pygame.MOUSEBUTTONDOWN and is_left_click(event):
                if action_index is not None:
                    state.dragged_action = action_index
                    state.dragged_position = position
                elif slot_index is not None:
                    state.selected_slot = slot_index
                    slot_action = shortcut_presentations(player_char)[slot_index].action
                    if slot_action is not None:
                        state.dragged_action = next(
                            (
                                index
                                for index, learned in enumerate(state.actions)
                                if learned.reference == slot_action.reference
                            ),
                            None,
                        )
                        state.dragged_position = position
            elif event.type == pygame.MOUSEMOTION and state.dragged_action is not None:
                state.dragged_position = position
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                if slot_index is not None and state.dragged_action is not None:
                    reference = state.actions[state.dragged_action].reference
                    if reference is not None:
                        assign_shortcut(player_char, slot_index, reference)
                    state.selected_slot = slot_index
                state.dragged_action = None
                state.dragged_position = None
            elif slot_index is not None:
                state.selected_slot = slot_index
        yield from ()

    def _handle_character_workspace_event(self, state, event, player_char):
        return run_flow(
            self, self._handle_character_workspace_event_flow(state, event, player_char)
        )

    def _handle_character_workspace_event_flow(self, state, event, player_char):
        if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            if self.active_tab.key == "progression" and self.content_rect.collidepoint(
                mouse_position(event)
            ):
                self.progression_selector_active = True
                if (yield from action_result(self.progression_view.handle_event_flow(event))):
                    return
            pos = mouse_position(event)
            tab_index = hit_index(self.tab_button_rects(player_char), pos)
            action_index = hit_index(self.action_rects(), pos)
            if action_index is not None and event.type == pygame.MOUSEMOTION:
                self.current_selection = action_index
            elif tab_index is not None and is_left_click(event):
                target_key = self.visible_tabs(player_char)[tab_index].key
                if not (
                    yield from action_result(self._confirm_progression_departure_flow(target_key))
                ):
                    return
                self.select_visible_tab_index(tab_index, player_char)
                if self.active_tab.key != "equipment":
                    self.equipment_selector_active = False
                if self.active_tab.key != "class":
                    self.class_companion_selector_active = False
                return
            elif action_index is not None and is_left_click(event):
                self.current_selection = action_index
                chosen = self.menu_options[self.current_selection]
                if chosen == "Exit Menu" and (
                    not (yield from action_result(self._confirm_progression_departure_flow()))
                ):
                    return
                result = yield from action_result(self._open_menu_choice_flow(chosen, player_char))
                if result:
                    return result
                return
            elif self.active_tab.key == "equipment":
                slot_rects = self.equipment_slot_rects()
                slot_names = list(EQUIPMENT_SLOT_ORDER)
                slot_index = hit_index([slot_rects[name] for name in slot_names], pos)
                if slot_index is not None:
                    self.equipment_selector_active = True
                    self.set_selected_equipment_slot(player_char, slot_names[slot_index])
                    if is_left_click(event):
                        self.open_selected_equipment_change(player_char)
                    return
            elif (
                self.active_tab.key == "class"
                and self.active_mechanic_label(player_char) == "Aerial Tempo"
            ):
                row_index = hit_index(self.jump_mod_row_rects(), pos)
                if row_index is not None:
                    self.selected_jump_mod_index = row_index
                    if is_left_click(event):
                        self._toggle_selected_jump_mod(player_char)
                    return
            elif (
                self.active_tab.key == "class"
                and self.active_mechanic_label(player_char) == "Forms"
            ):
                form_action = next(
                    (
                        label
                        for label, rect in getattr(self, "_form_action_rects", [])
                        if rect.collidepoint(pos)
                    ),
                    None,
                )
                if form_action is not None and is_left_click(event):
                    if form_action == "Dismiss Form":
                        player_char.transform(back=True)
                    elif player_char.select_transform_form(form_action):
                        player_char.transform()
                    return
            elif self.active_tab.key == "class" and (
                not grandmaster.is_weapon_discipline_class(player_char)
            ):
                entries = self.class_companion_entries(player_char)
                tile_index = hit_index(self.class_companion_tile_rects(entries), pos)
                if tile_index is not None:
                    self.class_companion_selector_active = True
                    self.selected_class_companion_index = tile_index
                    if is_left_click(event):
                        yield from action_result(self._open_class_companion_popup_flow(player_char))
                    return
            elif self.active_tab.key == "class" and grandmaster.is_weapon_discipline_class(
                player_char
            ):
                row_index = hit_index(self.weapon_discipline_row_rects(), pos)
                if row_index is not None:
                    self.selected_weapon_discipline_index = row_index
                    if is_left_click(event):
                        yield from action_result(
                            self._open_weapon_discipline_popup_flow(player_char)
                        )
                    return
        if event.type != pygame.KEYDOWN:
            return
        if self.active_tab.key == "progression" and event.key == pygame.K_p:
            self.progression_selector_active = not self.progression_selector_active
            return
        if (
            self.active_tab.key == "progression"
            and self.progression_selector_active
            and (yield from action_result(self.progression_view.handle_event_flow(event)))
        ):
            return
        if event.key == pygame.K_ESCAPE and self.equipment_selector_active:
            self.equipment_selector_active = False
        elif event.key == pygame.K_ESCAPE and self.class_companion_selector_active:
            self.class_companion_selector_active = False
        elif event.key == pygame.K_ESCAPE and self.progression_selector_active:
            self.progression_selector_active = False
        elif event.key == pygame.K_ESCAPE:
            if not (yield from action_result(self._confirm_progression_departure_flow())):
                return
            return "Exit Menu"
        elif event.key == pygame.K_e and self.active_tab.key == "equipment":
            self.equipment_selector_active = not self.equipment_selector_active
        elif event.key == pygame.K_c and self.active_tab.key == "class":
            if self.active_mechanic_label(player_char) == "Totems":
                yield from action_result(self._open_totem_aspects_popup_flow(player_char))
            elif self.active_mechanic_label(player_char) == "Crescendo":
                yield from action_result(self._open_composition_popup_flow(player_char))
            elif not grandmaster.is_weapon_discipline_class(player_char):
                entries = self.class_companion_entries(player_char)
                self.class_companion_selector_active = bool(entries) and (
                    not self.class_companion_selector_active
                )
        elif event.key in (pygame.K_TAB, pygame.K_RIGHT):
            if (
                self.active_tab.key == "equipment"
                and self.equipment_selector_active
                and (event.key == pygame.K_RIGHT)
            ):
                self.move_equipment_selector(player_char, "right")
            elif (
                self.active_tab.key == "class"
                and self.class_companion_selector_active
                and (event.key == pygame.K_RIGHT)
                and self.class_companion_entries(player_char)
            ):
                entries = self.class_companion_entries(player_char)
                self.selected_class_companion_index = min(
                    len(entries) - 1, self.selected_class_companion_index + 1
                )
            else:
                visible = self.visible_tabs(player_char)
                active_index = next(
                    (index for index, tab in enumerate(visible) if tab.key == self.active_tab.key),
                    0,
                )
                target_key = visible[(active_index + 1) % len(visible)].key
                if not (
                    yield from action_result(self._confirm_progression_departure_flow(target_key))
                ):
                    return
                self.move_tab(1, player_char)
        elif event.key == pygame.K_LEFT:
            if self.active_tab.key == "equipment" and self.equipment_selector_active:
                self.move_equipment_selector(player_char, "left")
            elif (
                self.active_tab.key == "class"
                and self.class_companion_selector_active
                and self.class_companion_entries(player_char)
            ):
                self.selected_class_companion_index = max(
                    0, self.selected_class_companion_index - 1
                )
            else:
                visible = self.visible_tabs(player_char)
                active_index = next(
                    (index for index, tab in enumerate(visible) if tab.key == self.active_tab.key),
                    0,
                )
                target_key = visible[(active_index - 1) % len(visible)].key
                if not (
                    yield from action_result(self._confirm_progression_departure_flow(target_key))
                ):
                    return
                self.move_tab(-1, player_char)
        elif event.key == pygame.K_1:
            target_key = self.visible_tabs(player_char)[0].key
            if not (yield from action_result(self._confirm_progression_departure_flow(target_key))):
                return
            self.select_visible_tab_index(0, player_char)
        elif event.key == pygame.K_2:
            target_key = self.visible_tabs(player_char)[1].key
            if not (yield from action_result(self._confirm_progression_departure_flow(target_key))):
                return
            self.select_visible_tab_index(1, player_char)
        elif event.key == pygame.K_3:
            visible = self.visible_tabs(player_char)
            if len(visible) <= 2:
                return
            target_key = visible[2].key
            if not (yield from action_result(self._confirm_progression_departure_flow(target_key))):
                return
            self.select_visible_tab_index(2, player_char)
        elif event.key == pygame.K_UP:
            if self.active_tab.key == "equipment" and self.equipment_selector_active:
                self.move_equipment_selector(player_char, "up")
            elif (
                self.active_tab.key == "class"
                and self.active_mechanic_label(player_char) == "Aerial Tempo"
                and self.jump_mod_entries(player_char)
            ):
                self.selected_jump_mod_index = max(0, self.selected_jump_mod_index - 1)
            elif (
                self.active_tab.key == "class"
                and self.class_companion_selector_active
                and self.class_companion_entries(player_char)
            ):
                self.selected_class_companion_index = max(
                    0, self.selected_class_companion_index - 1
                )
            elif self.active_tab.key == "class" and grandmaster.is_weapon_discipline_class(
                player_char
            ):
                self.selected_weapon_discipline_index = max(
                    0, self.selected_weapon_discipline_index - 1
                )
            else:
                self.current_selection = (self.current_selection - 1) % len(self.menu_options)
        elif event.key == pygame.K_DOWN:
            if self.active_tab.key == "equipment" and self.equipment_selector_active:
                self.move_equipment_selector(player_char, "down")
            elif (
                self.active_tab.key == "class"
                and self.active_mechanic_label(player_char) == "Aerial Tempo"
                and self.jump_mod_entries(player_char)
            ):
                entries = self.jump_mod_entries(player_char)
                self.selected_jump_mod_index = min(
                    len(entries) - 1, self.selected_jump_mod_index + 1
                )
            elif (
                self.active_tab.key == "class"
                and self.class_companion_selector_active
                and self.class_companion_entries(player_char)
            ):
                entries = self.class_companion_entries(player_char)
                self.selected_class_companion_index = min(
                    len(entries) - 1, self.selected_class_companion_index + 1
                )
            elif self.active_tab.key == "class" and grandmaster.is_weapon_discipline_class(
                player_char
            ):
                weapon_types = grandmaster.weapon_discipline_types(player_char)
                self.selected_weapon_discipline_index = min(
                    len(weapon_types) - 1, self.selected_weapon_discipline_index + 1
                )
            else:
                self.current_selection = (self.current_selection + 1) % len(self.menu_options)
        elif (
            event.key == pygame.K_a
            and self.active_tab.key == "class"
            and self.class_companion_selector_active
            and self.class_companion_entries(player_char)
        ):
            self.selected_class_companion_index = max(0, self.selected_class_companion_index - 1)
        elif (
            event.key == pygame.K_d
            and self.active_tab.key == "class"
            and self.class_companion_selector_active
            and self.class_companion_entries(player_char)
        ):
            entries = self.class_companion_entries(player_char)
            self.selected_class_companion_index = min(
                len(entries) - 1, self.selected_class_companion_index + 1
            )
        elif (
            event.key == pygame.K_s
            and self.active_tab.key == "class"
            and self.class_companion_selector_active
        ):
            self._activate_selected_tamed_companion(player_char)
        elif (
            event.key == pygame.K_r
            and self.active_tab.key == "class"
            and self.class_companion_selector_active
        ):
            yield from action_result(self._release_selected_tamed_companion_flow(player_char))
        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
            if self.active_tab.key == "equipment" and self.equipment_selector_active:
                self.open_selected_equipment_change(player_char)
            elif (
                self.active_tab.key == "class"
                and self.active_mechanic_label(player_char) == "Aerial Tempo"
                and self._has_jump_mods(player_char)
            ):
                self._toggle_selected_jump_mod(player_char)
            elif (
                self.active_tab.key == "class"
                and self.active_mechanic_label(player_char) == "Totems"
            ):
                yield from action_result(self._open_totem_aspects_popup_flow(player_char))
            elif (
                self.active_tab.key == "class"
                and self.active_mechanic_label(player_char) == "Crescendo"
            ):
                yield from action_result(self._open_composition_popup_flow(player_char))
            elif (
                self.active_tab.key == "class"
                and self.class_companion_selector_active
                and self.class_companion_entries(player_char)
            ):
                yield from action_result(self._open_class_companion_popup_flow(player_char))
            elif self.active_tab.key == "class" and grandmaster.is_weapon_discipline_class(
                player_char
            ):
                yield from action_result(self._open_weapon_discipline_popup_flow(player_char))
            else:
                chosen = self.menu_options[self.current_selection]
                if chosen == "Exit Menu" and (
                    not (yield from action_result(self._confirm_progression_departure_flow()))
                ):
                    return
                result = yield from action_result(self._open_menu_choice_flow(chosen, player_char))
                if result:
                    return result
