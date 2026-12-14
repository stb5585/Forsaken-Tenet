"""Shop-style storage browsing without prices or purchase eligibility filters."""

from .shop_screen import ShopScreen


class StorageScreen(ShopScreen):
    """Browse carried or stored items with their artwork, descriptions, and stats."""

    def __init__(
        self,
        presenter,
        location_name,
        *,
        player_char,
        collection="storage",
        background_image="barracks.jpg",
    ):
        super().__init__(
            presenter,
            player_char,
            location_name,
            background_image=background_image,
            options_list=["Back"],
        )
        self.collection = collection

    def navigate(self, options, reset_cursor=False, **kwargs):
        """Present the locker options using the shared shop layout."""
        self.buy_or_sell = None
        self.set_options(options, reset_cursor=reset_cursor)
        selection = self.navigate_options(**kwargs)
        return options.index(selection) if selection in options else None

    def navigate_with_content(self, rows, **kwargs):
        """Return the selected transfer-row index while showing the actual item."""
        source = getattr(self.player_char, self.collection)
        self.buy_or_sell = "Sell"  # Reuse quantity columns; no costs or shop filtering.
        self.item_list = [
            (name, source[name][0], 0, count) if name in source else ("Back", None, 0, 0)
            for name, count in rows
        ]
        self.current_item = min(self.current_item, max(0, len(self.item_list) - 1))
        self.cached_item_index = -1
        self._keep_current_item_visible()
        selection = self.navigate_items(**kwargs)
        if selection is None:
            return None
        return next(index for index, row in enumerate(rows) if row[0] == selection[0])

    def draw_gold(self):
        """Show that storage transfers are free instead of a shop balance."""
        self.draw_semi_transparent_panel(self.gold_rect)
        text = self.normal_font.render("Storage transfers are free", True, self.colors.GOLD)
        self.screen.blit(text, text.get_rect(center=self.gold_rect.center))
