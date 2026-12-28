import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import match_banners  # noqa: E402
import match_hud  # noqa: E402

try:
    from PIL import Image, ImageDraw
    match_hud.font(12)
except (ImportError, ValueError):
    Image = None


class MatchBannerDataTests(unittest.TestCase):
    def test_keys_are_picture_hashes_and_english_is_plain(self):
        banners = match_banners.table()["banners"]
        self.assertGreater(len(banners), 1000)
        for key, english in banners.items():
            self.assertRegex(key, r"^[0-9a-f]{10}$")
            self.assertTrue(english and english.isascii(), (key, english))


class MatchBannerLabelTests(unittest.TestCase):
    def package(self, text):
        head = struct.pack("<II", 0x3E27A900, 125) + bytes(range(117))
        body = struct.pack("<i", -(len(text) + 1)) + text.encode("utf-16-le") + b"\0\0"
        return head + body + head[8:] + bytes(11)

    def test_label_is_replaced_in_the_same_bytes(self):
        data = self.package("\u63099\u4f7f\u7528")
        report = []
        new = match_banners.relabel(data, {"\u63099\u4f7f\u7528": "Press [9]"}, report)
        self.assertEqual(len(new), len(data))
        self.assertIn(struct.pack("<i", 10) + b"Press [9]\0", new)
        self.assertEqual(report, [])

    def test_missing_label_is_reported(self):
        data = self.package("other")
        report = []
        self.assertEqual(match_banners.relabel(data, {"\u63099\u4f7f\u7528": "Press [9]"}, report), data)
        self.assertEqual(len(report), 1)


@unittest.skipIf(Image is None, "Pillow and a TrueType font required")
class MatchBannerPaintTests(unittest.TestCase):
    def picture(self, *boxes, size=(512, 64), background=(0, 0, 0, 0)):
        image = Image.new("RGBA", size, background)
        draw = ImageDraw.Draw(image)
        for box in boxes:
            draw.rectangle(box, fill=(255, 255, 255, 255))
        return image

    def test_a_listed_gap_places_the_two_parts(self):
        image = self.picture((100, 18, 180, 42), (260, 18, 340, 42))
        left, right = match_banners.layout(image, "Press|to use", gap=[150, 290])
        self.assertEqual((left["x"], right["x"]), (150, 290))

    def test_old_text_is_wiped_and_the_mark_is_kept(self):
        # a thin "!" mark, then four "characters"
        image = self.picture((150, 16, 154, 45), *[(180 + 30 * i, 18, 200 + 30 * i, 42) for i in range(4)])
        caption = match_banners.layout(image, "Go")[0]
        self.assertIn("icon", caption)
        match_banners.paint(image, "Go")
        self.assertEqual(image.getpixel((295, 20))[3], 0)

    def test_gap_stays_empty_for_the_key_picture(self):
        image = self.picture((150, 18, 170, 42), (175, 18, 195, 42), (260, 18, 280, 42), (285, 18, 305, 42))
        left, right = match_banners.layout(image, "Press|to use")
        self.assertEqual((left["align"], right["align"]), ("right", "left"))
        self.assertLess(left["x"], right["x"] - 50)

    def test_button_art_is_kept_around_the_new_word(self):
        image = self.picture((20, 8, 236, 56), background=(0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.rectangle((20, 8, 236, 56), fill=(20, 90, 110, 255))
        draw.rectangle((60, 24, 70, 40), fill=(255, 255, 255, 255))
        match_banners.paint(image, "OK", box=[0.08, 0.12, 0.92, 0.88])
        self.assertEqual(image.getpixel((65, 25)), (20, 90, 110, 255))
        self.assertEqual(image.getpixel((22, 32)), (20, 90, 110, 255))

    def test_words_only_does_not_keep_the_first_character_as_a_mark(self):
        image = self.picture((100, 18, 128, 46), *[(150 + 30 * i, 18, 170 + 30 * i, 42) for i in range(5)])
        caption = match_banners.layout(image, "Press F to use", words=True)[0]
        self.assertNotIn("icon", caption)

    def test_see_through_pale_backdrop(self):
        image = self.picture((200, 20, 300, 44), background=(197, 199, 197, 58))
        caption = match_banners.layout(image, "Ready")[0]
        l, t, r, b = caption["erase"][0]
        self.assertTrue(l <= 200 and r >= 300 and t <= 20 and b >= 44)


if __name__ == "__main__":
    unittest.main()
