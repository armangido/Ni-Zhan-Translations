import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import name_plates  # noqa: E402
import ui_install  # noqa: E402

class NamePlates(unittest.TestCase):
    def setUp(self):
        self.data = name_plates.table()

    def test_titles_are_short_ascii(self):
        for card, english in self.data["plates"].items():
            self.assertTrue(card.isdigit() and english.isascii() and 0 < len(english) <= 24, (card, english))
        self.assertEqual(self.data["plates"]["11030"], "Brass Emblem")
        self.assertEqual(self.data["plates"]["11038"], "Eternal Legend")

    def test_package_is_listed_for_the_installer(self):
        files = ui_install.tr.load(ui_install.manifest_path("v155"))["files"]
        self.assertIn(self.data["package"], files)

    def test_layouts(self):
        self.assertEqual(name_plates.spec_for(11030, (512, 128), self.data)["box"], [70, 12, 320, 62])
        self.assertEqual(name_plates.spec_for(10000, (256, 64), self.data)["box"], [31, 6, 160, 31])
        self.assertEqual(name_plates.spec_for(10243, (256, 64), self.data)["box"][0], 4)
        self.assertIsNone(name_plates.spec_for(10000, (128, 128), self.data))


class Erase(unittest.TestCase):
    """A slanted striped ribbon with white strokes on it: the strokes go and the stripes stay."""
    W, H = 256, 64

    def ribbon(self, strokes):
        rgba = bytearray()
        for y in range(self.H):
            for x in range(self.W):
                shade = 50 if (x + y) % 16 < 8 else 80       # stripes running up to the right
                if strokes and 10 <= y < 26 and 40 <= x < 110 and x % 7 < 3:
                    shade = 240
                rgba += bytes((shade, shade, shade, 255))
        return bytes(rgba)

    def test_the_background_comes_back(self):
        spec = name_plates.spec_for(10000, (256, 64), name_plates.table())
        clean = self.ribbon(False)
        out = name_plates.erase(self.ribbon(True), self.W, self.H, spec)
        off = [abs(out[i] - clean[i]) for y in range(10, 26) for i in [(y * self.W + x) * 4 for x in range(40, 110)]]
        self.assertLess(max(off), 40)
        self.assertLess(sum(off) / len(off), 10)

    def test_a_plate_without_lettering_is_left_alone(self):
        spec = name_plates.spec_for(10000, (256, 64), name_plates.table())
        flat = bytes((60, 60, 60, 255)) * (self.W * self.H)
        self.assertEqual(name_plates.erase(flat, self.W, self.H, spec), flat)


if __name__ == "__main__":
    unittest.main()
