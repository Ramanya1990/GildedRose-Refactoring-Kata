# -*- coding: utf-8 -*-
import pytest

from gilded_rose import GildedRose, Item


def tick(item, days=1):
    """Advance ``item`` by ``days`` daily updates and return it."""
    gr = GildedRose([item])
    for _ in range(days):
        gr.update_quality()
    return item

# ---------------------------------------------------------------------------
# 1. Golden master
# ---------------------------------------------------------------------------

GOLDEN_MASTER_FIXTURE = [
    ("+5 Dexterity Vest", 10, 20),
    ("Aged Brie", 2, 0),
    ("Elixir of the Mongoose", 5, 7),
    ("Sulfuras, Hand of Ragnaros", 0, 80),
    ("Sulfuras, Hand of Ragnaros", -1, 80),
    ("Backstage passes to a TAFKAL80ETC concert", 15, 20),
    ("Backstage passes to a TAFKAL80ETC concert", 10, 49),
    ("Backstage passes to a TAFKAL80ETC concert", 5, 49),
]

GOLDEN_MASTER_OUTPUT = """\
-------- day 0 --------
name, sellIn, quality
+5 Dexterity Vest, 10, 20
Aged Brie, 2, 0
Elixir of the Mongoose, 5, 7
Sulfuras, Hand of Ragnaros, 0, 80
Sulfuras, Hand of Ragnaros, -1, 80
Backstage passes to a TAFKAL80ETC concert, 15, 20
Backstage passes to a TAFKAL80ETC concert, 10, 49
Backstage passes to a TAFKAL80ETC concert, 5, 49

-------- day 1 --------
name, sellIn, quality
+5 Dexterity Vest, 9, 19
Aged Brie, 1, 1
Elixir of the Mongoose, 4, 6
Sulfuras, Hand of Ragnaros, 0, 80
Sulfuras, Hand of Ragnaros, -1, 80
Backstage passes to a TAFKAL80ETC concert, 14, 21
Backstage passes to a TAFKAL80ETC concert, 9, 50
Backstage passes to a TAFKAL80ETC concert, 4, 50
"""

def test_golden_master_first_two_days():
    """Run a representative basket and snapshot the first two days verbatim.

    This locks in the exact behaviour observed from the legacy implementation,
    catching any regression introduced by the refactor.
    """
    items = [Item(*spec) for spec in GOLDEN_MASTER_FIXTURE]
    gr = GildedRose(items)

    lines = []
    for day in range(2):
        lines.append(f"-------- day {day} --------")
        lines.append("name, sellIn, quality")
        for it in items:
            lines.append(repr(it))
        lines.append("")
        gr.update_quality()

    assert "\n".join(lines).rstrip() + "\n" == GOLDEN_MASTER_OUTPUT


def test_golden_master_long_run_is_stable():
    """Run 31 days and check end-state invariants (no negative or >50 except Sulfuras)."""
    items = [Item(*spec) for spec in GOLDEN_MASTER_FIXTURE]
    gr = GildedRose(items)
    for _ in range(31):
        gr.update_quality()

    for it in items:
        if it.name == "Sulfuras, Hand of Ragnaros":
            assert it.quality == 80
        else:
            assert 0 <= it.quality <= 50, f"{it.name} out of bounds: {it.quality}"

# ---------------------------------------------------------------------------
# 2. Normal items
# ---------------------------------------------------------------------------

class TestNormalItem:
    def test_quality_and_sell_in_decrease_by_one_each_day(self):
        item = tick(Item("Cloak", sell_in=5, quality=10))
        assert item.sell_in == 4
        assert item.quality == 9

    def test_quality_degrades_twice_as_fast_after_sell_in(self):
        item = tick(Item("Cloak", sell_in=0, quality=10))
        assert item.sell_in == -1
        assert item.quality == 8  # -2 because already past sell_in

    def test_quality_is_never_negative(self):
        item = tick(Item("Cloak", sell_in=5, quality=0))
        assert item.quality == 0

    def test_quality_does_not_go_negative_when_expired(self):
        item = tick(Item("Cloak", sell_in=-1, quality=1))
        assert item.quality == 0

# ---------------------------------------------------------------------------
# 3. Aged Brie
# ---------------------------------------------------------------------------

class TestAgedBrie:
    def test_increases_in_quality_with_age(self):
        item = tick(Item("Aged Brie", sell_in=5, quality=10))
        assert item.quality == 11
        assert item.sell_in == 4

    def test_increases_twice_as_fast_after_sell_in(self):
        item = tick(Item("Aged Brie", sell_in=0, quality=10))
        assert item.quality == 12

    def test_quality_capped_at_fifty(self):
        item = tick(Item("Aged Brie", sell_in=5, quality=50))
        assert item.quality == 50

    def test_quality_capped_at_fifty_even_when_expired(self):
        item = tick(Item("Aged Brie", sell_in=-1, quality=49))
        assert item.quality == 50


# ---------------------------------------------------------------------------
# 4. Sulfuras
# ---------------------------------------------------------------------------

class TestSulfuras:
    def test_quality_and_sell_in_never_change(self):
        item = tick(Item("Sulfuras, Hand of Ragnaros", sell_in=5, quality=80))
        assert item.sell_in == 5
        assert item.quality == 80

    def test_legendary_quality_preserved_even_when_already_expired(self):
        item = tick(Item("Sulfuras, Hand of Ragnaros", sell_in=-1, quality=80))
        assert item.sell_in == -1
        assert item.quality == 80


# ---------------------------------------------------------------------------
# 5. Backstage passes
# ---------------------------------------------------------------------------

class TestBackstagePasses:
    NAME = "Backstage passes to a TAFKAL80ETC concert"

    def test_increases_by_one_when_more_than_ten_days_remain(self):
        item = tick(Item(self.NAME, sell_in=15, quality=20))
        assert item.quality == 21

    def test_increases_by_two_when_ten_days_or_less_remain(self):
        item = tick(Item(self.NAME, sell_in=10, quality=20))
        assert item.quality == 22

    def test_increases_by_three_when_five_days_or_less_remain(self):
        item = tick(Item(self.NAME, sell_in=5, quality=20))
        assert item.quality == 23

    def test_quality_is_zero_after_the_concert(self):
        item = tick(Item(self.NAME, sell_in=0, quality=49))
        assert item.quality == 0
        assert item.sell_in == -1

    def test_quality_capped_at_fifty(self):
        item = tick(Item(self.NAME, sell_in=5, quality=49))
        assert item.quality == 50

# ---------------------------------------------------------------------------
# 6. Conjured items
# ---------------------------------------------------------------------------

class TestConjuredItem:
    NAME = "Conjured Mana Cake"

    def test_degrades_twice_as_fast_as_normal(self):
        item = tick(Item(self.NAME, sell_in=5, quality=10))
        assert item.quality == 8
        assert item.sell_in == 4

    def test_degrades_four_times_as_fast_after_sell_in(self):
        # Normal items degrade by 2 once expired; conjured therefore by 4.
        item = tick(Item(self.NAME, sell_in=0, quality=10))
        assert item.quality == 6
        assert item.sell_in == -1

    def test_quality_never_negative(self):
        item = tick(Item(self.NAME, sell_in=5, quality=1))
        assert item.quality == 0

    def test_quality_never_negative_when_expired(self):
        item = tick(Item(self.NAME, sell_in=-1, quality=3))
        assert item.quality == 0