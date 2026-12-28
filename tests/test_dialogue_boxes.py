import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import dialogue_boxes  # noqa: E402
import match_hud  # noqa: E402

try:
    from PIL import Image, ImageDraw
    match_hud.font(12)
except (ImportError, ValueError):
    Image = None


class DialogueDataTests(unittest.TestCase):
    def test_keys_are_picture_hashes_and_english_is_plain(self):
        boxes = dialogue_boxes.table()["boxes"]
        self.assertGreater(len(boxes), 700)
        for key, (speaker, english) in boxes.items():
            self.assertRegex(key, r"^[0-9a-f]{10}$")
            self.assertTrue(speaker and english and english.isascii(), (key, english))


@unittest.skipIf(Image is None, "Pillow and a TrueType font required")
class DialoguePaintTests(unittest.TestCase):
    def test_every_line_fits_its_box(self):
        for speaker, english in dialogue_boxes.table()["boxes"].values():
            dialogue_boxes.fit('%s: "%s"' % (speaker, english), 323, 114, 17)

    def test_old_lettering_is_cleared_and_the_frame_is_kept(self):
        image = Image.new("RGBA", (512, 256), (5, 30, 48, 206))
        draw = ImageDraw.Draw(image)
        draw.rectangle((14, 110, 16, 230), fill=(0, 120, 200, 255))
        draw.rectangle((300, 200, 320, 215), fill=(200, 230, 240, 255))
        dialogue_boxes.paint(image, "Q", "Yes.")
        self.assertEqual(image.getpixel((310, 207)), (5, 30, 48, 206))
        self.assertEqual(image.getpixel((15, 150)), (0, 120, 200, 255))


if __name__ == "__main__":
    unittest.main()
