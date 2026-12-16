"""Shop-style storage browsing without prices or purchase eligibility filters."""

from .shared_flow import run_screen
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

    def configure(self, options, reset_cursor=False, **kwargs):
        """Build a storage option selector that returns an option index."""
        self.buy_or_sell = None
        self.set_options(options, reset_cursor=reset_cursor)
        state = self.configure_options(**kwargs)
        state.result_transform = lambda value: options.index(value) if value in options else None
        return state

    def navigate(self, options, reset_cursor=False, **kwargs):
        """Present storage options through the shared runtime."""
        return run_screen(self.configure(options, reset_cursor, **kwargs))

    def configure_content(self, rows, **kwargs):
        """Build a transfer selector that returns the original row index."""
        source = getattr(self.player_char, self.collection)
        self.buy_or_sell = "Sell"
        self.item_list = [
            (name, source[name][0], 0, count) if name in source else ("Back", None, 0, 0)
            for name, count in rows
        ]
        self.current_item = min(self.current_item, max(0, len(self.item_list) - 1))
        self.cached_item_index = -1
        self._keep_current_item_visible()
        state = self.configure_items(**kwargs)
        state.result_transform = lambda value: (
            next(index for index, row in enumerate(rows) if row[0] == value[0])
            if value is not None
            else None
        )
        return state

    def navigate_with_content(self, rows, **kwargs):
        """Return a transfer-row index through the shared runtime."""
        return run_screen(self.configure_content(rows, **kwargs))

    def draw_gold(self):
        """Show that storage transfers are free instead of a shop balance."""
        self.draw_semi_transparent_panel(self.gold_rect)
        text = self.normal_font.render("Storage transfers are free", True, self.colors.GOLD)
        self.screen.blit(text, text.get_rect(center=self.gold_rect.center))
