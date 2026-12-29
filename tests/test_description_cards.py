import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import description_cards as cards  # noqa: E402
import match_hud  # noqa: E402

try:
    from PIL import Image, ImageDraw
    match_hud.font(12)
except (ImportError, ValueError):
    Image = None


class CardDataTests(unittest.TestCase):
    def test_keys_are_picture_hashes_and_kinds_are_known(self):
        boxes = cards.table()["boxes"]
        self.assertGreater(len(boxes), 150)
        for key, spec in boxes.items():
            self.assertRegex(key, r"^[0-9a-f]{10}$")
            self.assertIn(spec["type"], cards.KINDS)


@unittest.skipIf(Image is None, "Pillow and a TrueType font required")
class CardPaintTests(unittest.TestCase):
    def panel(self, size, box):
        image = Image.new("RGBA", size, (0, 0, 0, 0))
        ImageDraw.Draw(image).rectangle(box, fill=(10, 30, 40, 230), outline=(0, 140, 170, 255))
        return image

    def test_every_trap_and_monster_text_fits_its_panel(self):
        for spec in cards.table()["boxes"].values():
            if spec["type"] in ("trap", "monster"):
                cards.paint(self.panel((256, 128), (2, 2, 252, 124)), spec)

    def test_every_skill_bubble_text_fits_and_narrow_bubbles_are_widened(self):
        specs = [s for s in cards.table()["boxes"].values() if s["type"] == "bubble"]
        self.assertGreater(len(specs), 20)
        for spec in specs:
            # the narrowest bubbles in the game: 150 wide for two lines, the whole picture for one
            size, right = ((256, 32), 250) if len(spec["body"]) <= 46 else ((256, 64), 150)
            image = Image.new("RGBA", size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(image)
            draw.rectangle((0, 0, right - 1, size[1] - 10), fill=(30, 30, 35, 230))
            draw.rectangle((15, 6, right - 12, size[1] - 16), fill=(255, 255, 255, 255))  # the Chinese
            cards.paint(image, spec)
            self.assertGreater(image.getchannel("A").getbbox()[2], 245, spec["body"])

    def test_every_badge_text_fits_its_box(self):
        specs = [s for s in cards.table()["boxes"].values() if s["type"] == "badge"]
        self.assertGreater(len(specs), 100)
        for spec in specs:
            left, top, right, bottom = spec["box"]
            size = (512, 128) if right > 256 else (128, 128) if right == 140 else (256, 256) if bottom > 140 else (256, 128)
            image = Image.new("RGBA", size, (90, 40, 20, 255))
            cards.paint(image, spec)

    def test_old_lettering_goes_and_the_border_stays(self):
        image = self.panel((256, 128), (2, 2, 252, 124))
        ImageDraw.Draw(image).rectangle((200, 100, 240, 110), fill=(255, 255, 255, 255))
        cards.paint(image, {"type": "monster", "body": "Bursts."})
        self.assertEqual(image.getpixel((220, 105)), (10, 30, 40, 230))
        self.assertEqual(image.getpixel((2, 60)), (0, 140, 170, 255))


if __name__ == "__main__":
    unittest.main()
