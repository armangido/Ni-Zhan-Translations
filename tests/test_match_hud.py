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
                    if "word" in caption or "badge" in caption or "crest" in caption:
                        english = caption.get("word") or caption.get("badge") or caption["crest"]
                        self.assertTrue(english and english.isascii(), (rel, name, english))
                        l, t, r, b = caption["box"]
                        self.assertTrue(0 <= l < r <= w and 0 <= t < b <= h, (rel, name, caption["source"]))
                        continue
                    text = "".join(t for t, _ in caption["spans"])
                    self.assertTrue(text and text.isascii(), (rel, name, text))
                    for l, t, r, b in (caption["erase"] + ([caption["icon"]] if "icon" in caption else [])
                                       + ([caption["plate"]["box"]] if "plate" in caption else [])):
                        self.assertTrue(0 < l < r < w and 0 <= t < b <= h, (rel, name, caption["source"]))

    def test_screenshot_panel_is_covered(self):
        textures = match_hud.table()["CookedPC/PVE/AD43_HUD.upk"]
        self.assertIn("Textures.BuyAreaBG", textures)
        self.assertIn("Texture.TaskA_02", textures)


    def test_the_revive_coin_popup_is_covered(self):
        textures = match_hud.table()["CookedPC/PVE/PVEHUD.upk"]
        for name in ("ReviveCoinTipBG", "MissionFailed", "MKeyToRetry", "UseForReinitMoneyAndProcess", "ReviveCoin"):
            self.assertIn("ReviveCoin." + name, textures)

    def test_the_portrait_names_are_covered(self):
        textures = match_hud.table()["CookedPC/UI/TG_InGameHud.upk"]
        self.assertEqual({n: s["captions"][0]["spans"][0][0] for n, s in textures.items() if n.startswith("Avatar.")},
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

    def test_wiped_lettering_is_reported_so_it_is_written_back(self):
        spec = match_hud.table()["CookedPC/PVE/PVEHUD.upk"]["ReviveCoin.MKeyToRevive"]
        (w, h), caption = spec["size"], spec["captions"][0]
        _image, boxes = match_hud.repaint(bytes(w * h * 4), w, h, spec["captions"])
        for box in caption["wipe"]:
            self.assertIn(tuple(box), boxes)

    def test_a_popup_word_replaces_the_old_one_where_it_stood(self):
        spec = match_hud.table()["CookedPC/Effects/HudEffect/HUD_Effects_3.upk"]["Tex.T_HUD_AD8_Bullet01"]
        caption, (w, h) = spec["captions"][0], spec["size"]
        old = Image.new("RGBA", (w, h))
        old.paste((255, 0, 0, 255), (0, 0, w, h))          # nothing of this may be left
        image, _ = match_hud.repaint(old.tobytes(), w, h, [caption])
        self.assertEqual(image.getpixel((0, 0))[3], 0)
        left, top, right, bottom = image.getchannel("A").point(lambda a: 255 if a > 200 else 0).getbbox()
        box = caption["box"]
        self.assertLessEqual(abs((left + right) - (box[0] + box[2])), 4)
        self.assertLessEqual(abs((bottom - top) - (box[3] - box[1])), 6)

    def test_the_big_monster_popups_are_english_and_their_flashes_stay_white(self):
        textures = match_hud.table()["CookedPC/Effects/HudEffect/HUD_Effects_BigMonster.upk"]
        self.assertEqual(textures["Tex.T_HUD_Cartridge_1"]["captions"][0]["word"], "AMMO")
        for name in ("Tex.T_HUD_Hit_02", "Tex.T_VFX_ROT_MechaHit_06"):
            spec = textures[name]
            w, h = spec["size"]
            old = bytes((200, 40, 40, 255)) * (w * h)
            image, _ = match_hud.repaint(old, w, h, spec["captions"])
            corner = image.getpixel((0, 0))
            self.assertEqual(corner, (0, 0, 0, 255) if "backing" in spec["captions"][0] else (255, 255, 255, 0))
            box = image.convert("L").getbbox() if "backing" in spec["captions"][0] else image.getchannel("A").getbbox()
            self.assertTrue(box and box[2] > box[0])

    def test_a_crest_clears_the_old_word_and_keeps_the_blades(self):
        spec = match_hud.table()["CookedPC/UI/TG_InGameHud.upk"]["Textures.T_fuchou_01"]
        caption, (w, h) = spec["captions"][0], spec["size"]
        old = Image.new("RGBA", (w, h))
        old.paste((0, 0, 255, 255), (115, 112, 448, 240))       # the old word: nothing this blue may be left
        old.paste((255, 100, 100, 255), (40, 40, 100, 60))      # a blade well away from it
        image, _ = match_hud.repaint(old.tobytes(), w, h, [caption])
        self.assertEqual(image.getpixel((60, 50)), (255, 100, 100, 255))
        self.assertFalse([1 for r, g, b, a in image.getdata() if b > 200 and r < 60 and a > 120])

    def test_a_badge_keeps_the_art_outside_its_name(self):
        spec = match_hud.table()["CookedPC/PVE/PVEHUD.upk"]["Textures.T_PVE_HUD_Skills_02A"]
        caption, (w, h) = spec["captions"][0], spec["size"]
        old = Image.new("RGBA", (w, h), (90, 40, 160, 255))
        image, boxes = match_hud.repaint(old.tobytes(), w, h, [caption])
        self.assertEqual(image.getpixel((128, 60)), (90, 40, 160, 255))
        self.assertNotEqual(image.tobytes(), old.tobytes())

    def test_a_mirrored_caption_is_the_same_picture_back_to_front(self):
        spec = match_hud.table()["CookedPC/PVE/IFHUD.upk"]["Textures.T_VFX_HUD_Store"]
        caption, (w, h) = spec["captions"][0], spec["size"]
        self.assertTrue(caption["mirror"])  # the original Chinese in this picture is stored back to front
        plain = {k: v for k, v in caption.items() if k != "mirror"}
        # lettering off centre, so that a box left unmirrored would miss it
        old = Image.new("RGBA", (w, h))
        old.paste((255, 255, 255, 255), (20, 16, 80, 48))
        upright, _ = match_hud.repaint(old.transpose(Image.FLIP_LEFT_RIGHT).tobytes(), w, h, [plain])
        mirrored, boxes = match_hud.repaint(old.tobytes(), w, h, [caption])
        self.assertEqual(mirrored.tobytes(), upright.transpose(Image.FLIP_LEFT_RIGHT).tobytes())
        ink = mirrored.getbbox()
        self.assertTrue(any(l <= ink[0] and t <= ink[1] and r >= ink[2] and b >= ink[3] for l, t, r, b in boxes))

    def test_a_plate_is_rebuilt_with_its_shaded_middle(self):
        def picture(x, y):  # sides shaded by row, a darker see-through patch in the middle of each row
            dip = max(0, 20 - abs(x - 32)) * (y + 8) / 40
            return (round(100 + y - dip), 60, 0, round(250 - 3 * dip))

        clean = Image.new("RGBA", (64, 32))
        clean.putdata([picture(x, y) for y in range(32) for x in range(64)])
        lettered = clean.copy()
        lettered.paste((255, 255, 255, 255), (16, 10, 30, 22))
        match_hud._plate(lettered, {"box": [13, 8, 52, 24], "across": [12, 52, 32], "rows": [4, 5, 26, 27]})
        worst = max(abs(a - b) for a, b in zip(lettered.tobytes(), clean.tobytes()))
        self.assertLessEqual(worst, 3)

    def test_a_box_on_a_sign_face_is_smoothed_away(self):
        face = Image.new("RGBA", (64, 40), (100, 60, 0, 255))
        face.paste((160, 100, 0, 200), (20, 10, 44, 30))
        left, top, right, bottom = match_hud._soften(face, {"rows": [8, 32], "edge": 8, "slope": 0.5})
        self.assertEqual({p[:3] for p in face.crop((left, top, right, bottom)).getdata()}, {(100, 60, 0)})
        self.assertEqual(face.getpixel((32, 20))[3], 200)  # the see-through patch stays

    def test_a_caption_that_cannot_fit_is_refused(self):
        with self.assertRaises(ValueError):
            match_hud.fit([["far too long for this box " * 4, "#fff"]], 20, 40)


if __name__ == "__main__":
    unittest.main()
