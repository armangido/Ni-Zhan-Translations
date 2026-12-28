import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import name_plates  # noqa: E402
import ui_install  # noqa: E402

try:
    from PIL import ImageFont
    ImageFont.truetype("arialbd.ttf", 12)
    FONT = True
except Exception:  # noqa: BLE001
    FONT = False


class NamePlates(unittest.TestCase):
    def setUp(self):
        self.data = name_plates.table()

    def test_titles_are_short_ascii(self):
        for card, english in self.data["plates"].items():
            self.assertTrue(card.isdigit() and english.isascii() and 0 < len(english) <= 24, (card, english))
        self.assertEqual(self.data["plates"]["11030"], "Brass Emblem")
        self.assertEqual(self.data["plates"]["11038"], "Eternal Legend")

    def test_game_keeps_its_own_plates(self):
        # The painted titles were taken out: the installer leaves the name plate package alone.
        files = ui_install.tr.load(ui_install.manifest_path("v155"))["files"]
        self.assertNotIn(self.data["package"], files)

    def test_layouts(self):
        self.assertEqual(name_plates.spec_for(11030, (512, 128), self.data)["box"], [70, 14, 242, 60])
        self.assertEqual(name_plates.spec_for(10000, (256, 64), self.data)["box"], [31, 6, 132, 31])
        self.assertEqual(name_plates.spec_for(10243, (256, 64), self.data)["box"][0], 4)
        self.assertIsNone(name_plates.spec_for(10000, (128, 128), self.data))

    def test_every_title_fits_its_ribbon(self):
        try:
            name_plates.captions._font(12)
        except name_plates.captions.Unavailable:
            self.skipTest("no bold font")
        for card, english in self.data["plates"].items():
            for size in ((256, 64), (512, 128)):
                spec = name_plates.spec_for(int(card), size, self.data)
                points, squeeze = name_plates.lettering_size(spec)
                width = name_plates.captions._font(points).getlength(english) * squeeze
                self.assertLessEqual(width, spec["text"][2] - spec["text"][0] - 4, english)
                self.assertGreaterEqual(points, spec["font_size"] - 6, english)


if __name__ == "__main__":
    unittest.main()
