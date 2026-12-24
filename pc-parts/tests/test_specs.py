import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import specs


def part(kind, item, title=""):
    return {"type": kind, "item": item, "title": title or item}


def levels(*parts):
    out = {"problem": [], "check": [], "ok": [], "todo": []}
    for m in specs.check(list(parts)):
        out[m["level"]].append(m["text"])
    return out


class Reading(unittest.TestCase):
    def test_cpu_sockets(self):
        for text, want in {
            "AMD Ryzen 5 3600": "AM4", "R9 5900XT": "AM4", "Ryzen 7 5700x3D": "AM4", "7950x": "AM5",
            "7900X3D": "AM5", "AMD Ryzen 9 PRO 7945": "AM5", "Ryzen 9 9900X 5.60GHz 12-Core Zen 5": "AM5",
            "Amd 5600x 4.6ghz boost AM4 cpu": "AM4", "ryzen 5 3400G + Cooler": "AM4",
            "AMD RYZEN 5 5500 6-Core 3.6 GHz AM4 CPU": "AM4", "13500t Cpu Only": "LGA1700",
            "I7 10700 cpu only for sale, 8 cores": "LGA1200", "i7 6700 CPU": "LGA1151 (6th/7th gen)",
            "Intel® Core™ i7-8700K Processor": "LGA1151 (8th/9th gen)", "i5 14600KF": "LGA1700",
            "Intel BX8071514700K Core i7-14700K 20-Core": "LGA1700", "Core Ultra 250KF Plus": "LGA1851",
            "Intel Celeron G5905 CPU": "LGA1200", "i7 5820K": None, "i7 4790K": "LGA1150", "i9 9900K": "LGA1151 (8th/9th gen)", "i9 7900X": None, "Threadripper 3960X": None,
        }.items():
            self.assertEqual(specs.cpu(specs.clean(text)).get("socket"), want, text)

    def test_boards(self):
        for text, want in {
            "ASRock A520M-HVS": ("AM4", 4, "mATX"), "Gigabyte B550i Aorus Pro AX": ("AM4", 4, "ITX"),
            "ASUS ROG STRIX X870-I GAMING": ("AM5", 5, "ITX"), "Asus X870e Hero BTF": ("AM5", 5, None),
            "MSI PRO Z690-A WiFi Motherboard (DDR5)": ("LGA1700", 5, None), "MSI Z790 Motherboard": ("LGA1700", None, None),
            "MSI MAG B460 M MORTAR": ("LGA1200", 4, "mATX"), "MSI Pro B650-S Wifi": ("AM5", 5, None),
            "ASUS ROG STRIX B760-G GAMING WIFI DDR5 M-ATX": ("LGA1700", 5, "mATX"),
        }.items():
            s = specs.board(text)
            self.assertEqual((s.get("socket"), s.get("ddr"), s.get("size")), want, text)

    def test_power_supplies(self):
        for text, want in {"Corsair RM1000X": 1000, "Coolmaster GX750": 750, "Corsair CX430": 430,
                           "Super Flower SF-1000F14PE": 1000, "SuperChannel SP450": 450, "M-Link 850w PSU 80plus": 850,
                           "Corsair - RM750x ATX PSU (CP-9020179-NA) - (750W)": 750, "2x Power Supplies": None,
                           "GIGABYTE UD1600PM PGS": 1600}.items():
            self.assertEqual(specs.psu(text).get("watts"), want, text)

    def test_gpus(self):
        for text, want in {"Asus RTX 2080 Turbo 8GB": 225, "RTX3080ti HOF 12GB": 350, "rx 6600xt": 160,
                           "Palit GeForce RTX 4070 SUPER Dual": 220, "Arc A380": 75, "RX580 8GB": 185,
                           "ROG Strix Radeon RX 6600 XT OC": 160, "RTX A1000": None, "ROG Strix 4090 OC White": 450}.items():
            self.assertEqual(specs.gpu(text).get("watts"), want, text)

    def test_accessories(self):
        for item, kind, want in (("ASROCK Z390 PHANTOM + IO Shield", "Motherboard", False), ("Universal IO Shield", "Case", True),
                                 ("Antec NE1000G PSU + Sleeved Extension", "Power supply", False), ("6 x Corsair QL 120 fans", "Cooling", True),
                                 ("Cryorig h5 Ultimate cooler with intel brackets", "Cooling", False)):
            self.assertEqual(bool(specs.specs(part(kind, item)).get("accessory")), want, item)

    def test_cases(self):
        for text, want in {"CH260 Micro-ATX/ITX Chassis": "mATX", "2000D Mini Tower Mini ITX Case": "ITX",
                           "CC560 ARGB V2 ATX Mid Tower": "ATX", "Core P8 Full Tower": "E-ATX", "Lian Li 011": None}.items():
            self.assertEqual(specs.case(text).get("max"), want, text)


class Fit(unittest.TestCase):
    def test_good_build(self):
        r = levels(part("CPU", "Ryzen 5 5600X"), part("Motherboard", "MSI B550M ATX M-ATX"), part("Memory", "16GB DDR4"),
                   part("GPU", "RTX 3060"), part("Power supply", "Corsair 650W"), part("Case", "ATX Mid Tower"),
                   part("Storage", "1TB SSD"), part("Cooling", "Tower cooler AM4"))
        self.assertEqual((r["problem"], r["todo"]), ([], []))

    def test_problems(self):
        cases = [
            ((("CPU", "Ryzen 5 5600"), ("Motherboard", "Z790")), "needs AM4"),
            ((("CPU", "i7 6700"), ("Motherboard", "Z390")), "LGA1151"),
            ((("CPU", "Ryzen 7 1700"), ("Motherboard", "B550M")), "older Ryzen"),
            ((("Motherboard", "B650M"), ("Memory", "16GB DDR4")), "needs DDR5"),
            ((("Memory", "8GB DDR4 SODIMM"),), "laptop"),
            ((("Motherboard", "B760 ATX DDR5"), ("Case", "Mini-ITX")), "only takes"),
            ((("CPU", "i9 14900K"), ("GPU", "RTX 4090"), ("Power supply", "450W")), "450 W"),
            ((("CPU", "i5 12400F"),), "no built-in graphics"),
            ((("Motherboard", "Faulty MSI B650"),), "faulty"),
        ]
        for parts, words in cases:
            got = " ".join(levels(*(part(*p) for p in parts))["problem"])
            self.assertIn(words, got, parts)

    def test_unknown_is_never_ok(self):
        r = levels(part("CPU", "Mystery chip"), part("Motherboard", "Some board"))
        self.assertEqual((r["ok"], r["problem"]), ([], []))
        self.assertTrue(r["check"])

    def test_conflicts_replace_single_parts(self):
        build = [part("CPU", "Ryzen 5 5600X"), part("Motherboard", "B550M")]
        self.assertTrue(specs.conflicts(build, part("CPU", "i5 12400")))
        self.assertFalse(specs.conflicts(build, part("CPU", "Ryzen 7 5800X")))


class Wanted(unittest.TestCase):
    def row(self, kind, item, price=1000, **more):
        return {**part(kind, item), "price": price, "key": item, **more}

    def test_memory_details(self):
        for text, want in {
            "KLEVV 16GB kit (8GB x2) 4266MT/s DDR4": (4, 16, 4266), "2 x 32gb 6000mhz cl40": (None, 64, 6000),
            "SK Hynix 16GB 2Rx8 PC4 - 2666V": (4, 16, 2666), "Kimtigo 4GB DDR4 21300": (4, 4, None),
            "32GB (2x16GB) DDR4-3600MHz": (4, 32, 3600), "24gb ( 1*16gb / 1*8gb)": (None, 24, None),
        }.items():
            s = specs.memory(text)
            self.assertEqual((s.get("ddr"), s.get("gb"), s.get("speed")), want, text)

    def test_gpu_and_drive_details(self):
        for text, want in {"RTX3080ti HOF 12GB": ("RTX 3080 Ti", 12), "Red Devil RX 6800 XT": ("RX 6800 XT", 16),
                           "RTX 5060 Ti Dual 8GB GDDR7": ("RTX 5060 Ti", 8), "RTX 5060 Ti": ("RTX 5060 Ti", None)}.items():
            s = specs.gpu(text)
            self.assertEqual((s.get("model"), s.get("vram")), want, text)
        for text, want in {"1tb WD CH SN530": ("NVMe SSD", 1000), "860 EVO 1TB 2.5 Inch SATA SSD": ("SATA SSD", 1000),
                           "4TB Seagate Barracuda HDD": ("Hard drive", 4000), "240GB/480GB SSD": ("SSD", None)}.items():
            s = specs.storage(text)
            self.assertEqual((s.get("kind"), s.get("gb")), want, text)

    def test_meets(self):
        for kind, item, wants, want in (
            ("CPU", "Ryzen 5 5600", {"socket": "AM4"}, "yes"), ("CPU", "Ryzen 5 5600", {"socket": "AM5"}, "no"),
            ("CPU", "Mystery chip", {"socket": "AM4"}, "check"), ("CPU", "i5 12400F", {"gpu": "none"}, "no"),
            ("CPU", "Ryzen 5 5600", {"max": {"CPU": 900}}, "no"),
            ("Memory", "16GB DDR4 3200MHz", {"socket": "AM5"}, "no"), ("Memory", "16GB DDR4 3200MHz", {"ram_speed": 3600}, "no"),
            ("Memory", "16GB DDR4", {"ram_speed": 3200}, "check"), ("Memory", "16GB DDR4 SODIMM", {}, "no"),
            ("GPU", "RTX 3080 10GB", {"gpu": "RTX 3080"}, "yes"), ("GPU", "RTX 3080 Ti", {"gpu": "RTX 3080"}, "no"),
            ("GPU", "RX 6600", {"gpu": ["NVIDIA"]}, "no"), ("GPU", "RX 6600", {"gpu": ["NVIDIA", "RX 6600"]}, "yes"),
            ("GPU", "RTX 3080", {"gpu": ["RTX 3070", "RTX 3080"]}, "yes"), ("GPU", "RTX 3080", {"gpu": ["none"]}, "no"),
            ("Power supply", "Corsair 550W", {"gpu": ["RTX 3080", "RTX 3060"]}, "yes"), ("Power supply", "Corsair 450W", {"gpu": "RTX 3080"}, "no"),
            ("Power supply", "(SOLD) 850W PSU", {}, "no"),
        ):
            self.assertEqual(specs.meets(self.row(kind, item), wants)[0], want, (kind, item, wants))

    def test_suggested_set_fits(self):
        rows = [self.row("CPU", "i7 6700", 100), self.row("CPU", "Ryzen 5 5600", 1500), self.row("Motherboard", "B550M", 900),
                self.row("Motherboard", "Z790 DDR5", 800), self.row("Memory", "16GB DDR5", 400), self.row("Memory", "16GB DDR4", 500),
                self.row("GPU", "RTX 3080", 7000), self.row("Power supply", "450W", 200), self.row("Power supply", "850W", 900)]
        picks, _ = specs.suggest([], rows, {"gpu": "RTX 3080"})
        self.assertEqual({r["key"] for r in picks}, {"RTX 3080", "Ryzen 5 5600", "B550M", "16GB DDR4", "850W"})


if __name__ == "__main__":
    unittest.main()
