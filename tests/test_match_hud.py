import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import match_hud  # noqa: E402

try:
    from PIL import Image
    match_hud.font(12)
except (ImportError, ValueError):
    Image = None


class MatchHudDataTests(unittest.TestCase):
    def test_boxes_stay_inside_their_textures_and_english_is_plain(self):
        for rel, textures in match_hud.table().items():
            for name, spec in textures.items():
                w, h = spec["size"]
                for caption in spec["captions"]:
                    if "title" in caption:
                        self.assertTrue(caption["title"].isascii(), (rel, name, caption["title"]))
                        continue
                    text = "".join(t for t, _ in caption["spans"])
                    self.assertTrue(text and text.isascii(), (rel, name, text))
                    for l, t, r, b in caption["erase"] + ([caption["icon"]] if "icon" in caption else []):
                        self.assertTrue(0 < l < r < w and 0 <= t < b <= h, (rel, name, caption["source"]))

    def test_screenshot_panel_is_covered(self):
        textures = match_hud.table()["CookedPC/PVE/AD43_HUD.upk"]
        self.assertIn("Textures.BuyAreaBG", textures)
        self.assertIn("Texture.TaskA_02", textures)


    def test_the_portrait_names_are_covered(self):
        textures = match_hud.table()["CookedPC/UI/TG_InGameHud.upk"]
        self.assertEqual({n: s["captions"][0]["spans"][0][0] for n, s in textures.items()},
                         {"Avatar.Avatar_Gov": "GSDU", "Avatar.Avatar_Reb": "Ranger"})

    def test_a_top_level_texture_is_found(self):
        class Package:
            imports = [{"name": "Texture2D"}]
            exports = [{"name": "BuyBG", "outer": 0, "class_index": -1}]

        self.assertEqual(match_hud.find(Package(), ".BuyBG"), Package.exports)


@unittest.skipUnless(Image, "Pillow and a font are required")
class MatchHudPaintTests(unittest.TestCase):
    def test_every_caption_fits_on_a_blank_picture(self):
        for textures in match_hud.table().values():
            for spec in textures.values():
                w, h = spec["size"]
                _image, boxes = match_hud.repaint(bytes(w * h * 4), w, h, spec["captions"])
                for l, t, r, b in boxes:
                    self.assertTrue(0 <= l < r <= w and 0 <= t < b <= h)

    def test_a_caption_that_cannot_fit_is_refused(self):
        with self.assertRaises(ValueError):
            match_hud.fit([["far too long for this box " * 4, "#fff"]], 20, 40)


if __name__ == "__main__":
    unittest.main()
