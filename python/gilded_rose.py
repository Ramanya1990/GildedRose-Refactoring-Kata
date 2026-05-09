# -*- coding: utf-8 -*-

MIN_QUALITY = 0
MAX_QUALITY = 50
LEGENDARY_QUALITY = 80

AGED_BRIE = "Aged Brie"
SULFURAS = "Sulfuras, Hand of Ragnaros"
BACKSTAGE_PASS = "Backstage passes to a TAFKAL80ETC concert"
CONJURED_PREFIX = "Conjured"

class ItemUpdater(object):
    """Base class. Defines the daily update lifecycle for one item.

    Subclasses override the small hooks below to express each item's rules,
    rather than overriding ``update`` itself.
    """

    def __init__(self, item):
        self.item = item

    def update(self):
        self._update_quality()
        self._update_sell_in()
        if self._is_expired():
            self._handle_expired()
        self._clamp_quality()

    # --- hooks -------------------------------------------------------------

    def _update_quality(self):
        """Daily quality change before the sell-in tick. Default: degrade by 1."""
        self.item.quality -= 1

    def _update_sell_in(self):
        """Tick the sell-in clock. Default: one day closer to expiry."""
        self.item.sell_in -= 1

    def _is_expired(self):
        """True once the sell-by date has passed."""
        return self.item.sell_in < 0

    def _handle_expired(self):
        """Extra adjustment applied on the day after sell-in. Default: degrade by 1 more."""
        self.item.quality -= 1

    def _clamp_quality(self):
        """Keep quality within the legal range for ordinary items."""
        if self.item.quality < MIN_QUALITY:
            self.item.quality = MIN_QUALITY
        elif self.item.quality > MAX_QUALITY:
            self.item.quality = MAX_QUALITY

class NormalItemUpdater(ItemUpdater):
    """Standard goods: degrade by 1, then by 2 once expired."""


class AgedBrieUpdater(ItemUpdater):
    """Aged Brie improves with age, faster once past its sell-in date."""

    def _update_quality(self):
        self.item.quality += 1

    def _handle_expired(self):
        self.item.quality += 1


class SulfurasUpdater(ItemUpdater):
    """Legendary item: never has to be sold and never changes."""

    def update(self):
        # Sulfuras is immutable — no sell_in tick, no quality change, no clamp.
        return


class BackstagePassUpdater(ItemUpdater):
    """Concert passes appreciate as the date nears, then become worthless."""

    def _update_quality(self):
        # NOTE: sell_in is still pre-tick here, matching the legacy semantics.
        self.item.quality += 1
        if self.item.sell_in <= 10:
            self.item.quality += 1
        if self.item.sell_in <= 5:
            self.item.quality += 1

    def _handle_expired(self):
        self.item.quality = 0

class ConjuredItemUpdater(ItemUpdater):
    """Conjured items degrade twice as fast as normal items."""

    def _update_quality(self):
        self.item.quality -= 2

    def _handle_expired(self):
        # Twice the post-expiry penalty of a normal item.
        self.item.quality -= 2


def updater_for(item):
    """Pick the right updater for an item. Falls back to NormalItemUpdater."""
    name = item.name
    if name == AGED_BRIE:
        return AgedBrieUpdater(item)
    if name == SULFURAS:
        return SulfurasUpdater(item)
    if name == BACKSTAGE_PASS:
        return BackstagePassUpdater(item)
    if name.startswith(CONJURED_PREFIX):
        return ConjuredItemUpdater(item)
    return NormalItemUpdater(item)



class GildedRose(object):

    def __init__(self, items):
        self.items = items

    def update_quality(self):
        for item in self.items:
            updater_for(item).update()


class Item:
    def __init__(self, name, sell_in, quality):
        self.name = name
        self.sell_in = sell_in
        self.quality = quality

    def __repr__(self):
        return "%s, %s, %s" % (self.name, self.sell_in, self.quality)
