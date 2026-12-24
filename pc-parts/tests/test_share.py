import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import share


def part(**more):
    return {"type": "GPU", "item": "RTX 3080", "link": "https://carbonite.co.za/index.php?threads/x.1/",
            "paid": None, "now": 7500, "listed": True, **more}


class Page(unittest.TestCase):
    def make(self, *parts, total=0, unpriced=0):
        return share.page({"parts": list(parts), "total": total, "unpriced": unpriced, "budget": 98765}, ["CPU", "GPU"])

    def test_parts_links_and_total(self):
        html = self.make(part(), part(type="CPU", item="Ryzen 5", paid=1200), total=8700)
        self.assertIn('href="https://carbonite.co.za/index.php?threads/x.1/"', html)
        self.assertLess(html.index("Ryzen 5"), html.index("RTX 3080"))
        for text in ("R1 200", "R7 500", "R8 700"):
            self.assertIn(text, html)
        self.assertNotIn("98", html.split("<main>")[1])  # the budget stays private

    def test_seller_text_and_links_are_safe(self):
        html = self.make(part(item="<script>x</script>", link="javascript:alert(1)", now=None), unpriced=1)
        self.assertNotIn("<script", html)
        self.assertNotIn("javascript:", html)
        self.assertIn("Ask the seller", html)
        self.assertIn("1 part has no price yet", html)


if __name__ == "__main__":
    unittest.main()
