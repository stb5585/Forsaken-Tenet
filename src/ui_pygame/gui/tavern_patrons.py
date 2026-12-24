"""Select present tavern patrons directly within the room."""

import pygame

from src.core.npc_names import npc_display_name

from .location_menu import LocationMenuScreen


class TavernPatronScreen(LocationMenuScreen):
    """Compose available patrons at stable room positions with guarded selection."""

    # Positions remain fixed when patrons arrive or leave: x, feet y, art height.
    STAGING = {
        "Oren": (0.13, 0.56, 0.43),
        "Liora": (0.28, 0.88, 0.46),
        "Pell": (0.44, 0.60, 0.40),
        "Tavin": (0.59, 0.91, 0.43),
        "Tavin’s notes": (0.59, 0.91, 0.12),
        "Joffrey": (0.74, 0.60, 0.44),
        "Duty Soldier": (0.74, 0.60, 0.44),
        "Hooded Figure": (0.90, 0.87, 0.48),
    }

    def __init__(self, presenter):
        super().__init__(presenter, "The Thirsty Dog — Patrons", background_image="tavern.jpg")
        self._staged_art_cache = {}
        self._room_background = (
            pygame.transform.smoothscale(self.background, self.room_rect().size)
            if self.background is not None
            else None
        )

    def room_rect(self) -> pygame.Rect:
        """Fill the viewport with the tavern instead of adding letterbox margins."""
        return pygame.Rect(0, 0, self.width, self.height)

    def _patron_art_rect(self, name: str) -> pygame.Rect:
        room = self.room_rect()
        x, feet, height = self.STAGING[name]
        rect = pygame.Rect(0, 0, int(room.width * 0.19), int(room.height * height))
        rect.midbottom = (room.left + int(room.width * x), room.top + int(room.height * feet))
        return rect

    def option_rects(self, options: list[str] | None = None) -> list[pygame.Rect]:
        """Return patron hotspots and the separate Back control."""
        options = self.options_list if options is None else options
        room = self.room_rect()
        label_height = self.normal_font.get_height() + self.presenter.layout_metrics.unit(10)
        rects = []
        for name in options:
            if name == "Back":
                rect = pygame.Rect(0, 0, self.presenter.layout_metrics.unit(110), label_height)
                rect.bottomright = (self.width - 12, self.height - 8)
            else:
                art = self._patron_art_rect(name)
                rect = pygame.Rect(0, art.top, int(room.width * 0.14), art.height)
                rect.centerx = art.centerx
            rects.append(rect)
        return rects

    def configure(
        self,
        options,
        reset_cursor: bool = True,
        flush_events: bool = False,
        require_key_release: bool = False,
    ):
        """Retain the selected patron's identity as the room population changes."""
        if not reset_cursor and self.options_list:
            previous = self.options_list[self.current_option]
            if previous in options:
                self.current_option = options.index(previous)
        return super().configure(
            options,
            reset_cursor=reset_cursor,
            flush_events=flush_events,
            require_key_release=require_key_release,
        )

    def _move_option_selection(self, key: int) -> bool:
        """Choose the nearest patron in the arrow direction, wrapping at room edges."""
        directions = {
            pygame.K_LEFT: (-1, 0),
            pygame.K_RIGHT: (1, 0),
            pygame.K_UP: (0, -1),
            pygame.K_DOWN: (0, 1),
        }
        if key not in directions or not self.options_list:
            return False
        dx, dy = directions[key]
        rects = self.option_rects()
        origin = rects[self.current_option].center
        candidates = []
        for index, rect in enumerate(rects):
            if index == self.current_option:
                continue
            offset_x, offset_y = rect.centerx - origin[0], rect.centery - origin[1]
            forward = offset_x * dx + offset_y * dy
            sideways = abs(offset_x * dy - offset_y * dx)
            if forward > 0:
                candidates.append((forward + sideways * 2, index))
        if candidates:
            self.current_option = min(candidates)[1]
        else:
            self.current_option = min(
                range(len(rects)),
                key=lambda index: rects[index].centerx * dx + rects[index].centery * dy,
            )
        return True

    def _draw_patron(self, name: str) -> None:
        art_rect = self._patron_art_rect(name)
        selected = (
            0 <= self.current_option < len(self.options_list)
            and self.options_list[self.current_option] == name
        )
        if name == "Tavin’s notes":
            paper = art_rect.inflate(-art_rect.width // 3, 0)
            pygame.draw.rect(self.screen, (187, 164, 114) if selected else (73, 64, 45), paper)
            for fraction in (0.3, 0.5, 0.7):
                y = paper.top + int(paper.height * fraction)
                pygame.draw.line(
                    self.screen, (65, 47, 31), (paper.left + 5, y), (paper.right - 5, y)
                )
            return
        npc_name = "Soldier" if name == "Duty Soldier" else name
        source = self.npc_portrait_surface(npc_name=npc_name)
        if source is None:
            return  # The hotspot remains keyboard-selectable if artwork is unavailable.
        key = (npc_name, art_rect.size)
        if key not in self._staged_art_cache:
            bounds = source.get_bounding_rect()
            if not bounds.width or not bounds.height:
                return  # Empty artwork uses the same navigable-hotspot fallback.
            trimmed = source.subsurface(bounds)
            scale = min(
                art_rect.width / trimmed.get_width(), art_rect.height / trimmed.get_height()
            )
            fitted = pygame.transform.smoothscale(
                trimmed,
                (
                    max(1, int(trimmed.get_width() * scale)),
                    max(1, int(trimmed.get_height() * scale)),
                ),
            )
            dimmed = fitted.copy()
            dimmed.fill((100, 100, 100, 255), special_flags=pygame.BLEND_RGBA_MULT)
            self._staged_art_cache[key] = (fitted, dimmed)
        art = self._staged_art_cache[key][0 if selected else 1]
        self.screen.blit(art, art.get_rect(midbottom=art_rect.midbottom))

    def draw_frame(self, *, do_flip: bool = False):
        """Draw the room and only those patrons currently available for conversation."""
        self.screen.fill((15, 11, 9))
        room = self.room_rect()
        if self.background is not None and (
            self._room_background is None or self._room_background.get_size() != room.size
        ):
            self._room_background = pygame.transform.smoothscale(self.background, room.size)
        if self._room_background is not None:
            self.screen.blit(self._room_background, room)
        # Draw farther patrons first to keep foreground figures in front.
        for name in sorted(
            (name for name in self.options_list if name != "Back"),
            key=lambda name: self.STAGING[name][1],
        ):
            self._draw_patron(name)
        self.draw_top()
        if "Back" in self.options_list:
            back_index = self.options_list.index("Back")
            back_rect = self.option_rects()[back_index]
            self.draw_semi_transparent_panel(back_rect)
            selected = self.current_option == back_index
            if selected:
                pygame.draw.rect(self.screen, self.colors.GOLD, back_rect, 2)
            text = self.normal_font.render(
                "Back", True, self.colors.GOLD if selected else self.colors.WHITE
            )
            self.screen.blit(text, text.get_rect(center=back_rect.center))
        hint = self.small_font.render(
            "Arrows: select   Enter / Click: talk   Esc: back", True, self.colors.WHITE
        )
        self.screen.blit(hint, (12, self.height - hint.get_height() - 12))
        if do_flip:
            pygame.display.flip()

    def display_quest_text(self, quest_text, *, npc_name: str | None = None, image_path: str = ""):
        """Keep the normal dialogue presentation after selecting someone in the room."""
        title = (
            f"The Thirsty Dog — {npc_display_name(npc_name)}" if npc_name else self.location_name
        )
        dialogue = LocationMenuScreen(self.presenter, title, background_image="tavern.jpg")
        dialogue.display_quest_text(
            quest_text,
            npc_name="Soldier" if npc_name == "Duty Soldier" else npc_name,
            image_path=image_path,
        )
