import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import reader


class Prices(unittest.TestCase):
    def test_only_recent_posts(self):
        from datetime import date
        for posted, today, want in (("2026-07-25T10:00:00+0200", (2026, 12, 24), True), ("2026-07-24T10:00:00+0200", (2026, 12, 24), False),
                                    ("2026-10-01T10:00:00+0200", (2027, 2, 28), True), ("2026-09-30T10:00:00+0200", (2027, 2, 28), True),
                                    ("2026-09-28T10:00:00+0200", (2027, 2, 28), False), ("", (2026, 12, 24), False)):
            self.assertEqual(reader.recent(posted, date(*today)), want, posted)

    def test_formats(self):
        for text, want in {
            "R1500": 1500, "R8,700": 8700, "R149 999.00": 149999, "3000": 3000, "R4.4k": 4400,
            "R 2.500": 2500, "R1200.00": 1200, "ZAR 950": 950, "R10k": 10000, "R3799 (Non negotiable)": 3799,
            "Make an offer": None, "": None, "R6500 neg": 6500, "R1500 2 available": 1500, "+- 149": 149,
        }.items():
            self.assertEqual(reader.parse_price(text)[0], want, text)

    def test_several_amounts_are_flagged(self):
        self.assertEqual(reader.parse_price("R8,700 (new is R11,999)"), (8700, True))


class Adverts(unittest.TestCase):
    def test_label_and_value_on_separate_lines(self):
        r = reader.parse_template("<b>Item:</b><br>RTX 3060<br><b>Price:</b><br>R3000<br><b>Condition:</b> Good")
        self.assertEqual((r[0]["item"], r[0]["price"], r[0]["condition"]), ("RTX 3060", "R3000", "Good"))

    def test_several_items(self):
        r = reader.parse_template("Item: A<br>Price: R1<br>Location: PTA<br>Item: B<br>Price: R2")
        self.assertEqual([(x["item"], x["price"], x["location"]) for x in r],
                         [("A", "R1", "PTA"), ("B", "R2", "PTA")])

    def test_wanted_part_is_ignored_and_old_price_dropped(self):
        r = reader.parse_template("Item: A<br>Price: <s>R900</s> R800<br>Item Wanted: B<br>Price: R5")
        self.assertEqual([(x["item"], x["price"]) for x in r], [("A", "R800")])

    def test_table_skips_out_of_stock(self):
        t = ("<table><tr><th>Item:</th><th>Quantity:</th><th>Price:</th></tr>"
             "<tr><td>X</td><td>1</td><td>R749</td></tr><tr><td>Y</td><td>0</td><td>R9</td></tr></table>")
        self.assertEqual([r["item"] for r in reader.parse_tables(t)], ["X"])

    def test_bundle_without_item_prices_is_one_row(self):
        t = {"id": "1", "title": "Whole PC", "tag": "For Sale", "posted": "", "active": "", "link": ""}
        r = reader.listings_for(t, "Combo / full PC", [{"item": "A", "price": "Combo"}, {"item": "B", "price": "Combo"}])
        self.assertEqual([(x["item"], x["price"]) for x in r], [("Whole PC", None)])


if __name__ == "__main__":
    unittest.main()
