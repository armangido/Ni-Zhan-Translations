import importlib.util
import os
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import ue3_texture
import ue3_texture_write as writer
import ui_install
import ui_texture_captions as captions
import upk_protected

ROOT = Path(__file__).resolve().parents[1]
GAME = Path(os.environ.get("NZ_V155_GAME", ""))
PILLOW = importlib.util.find_spec("PIL") is not None
REL = "CookedPC/UI/TGUI_Movies_NewUI.upk"


def banner(w=64, h=16):
    """A blue-to-red gradient with a white 'glyph' block in the middle."""
    out = bytearray()
    for y in range(h):
        for x in range(w):
            if 24 <= x < 40 and 5 <= y < 11:
                out += bytes((250, 250, 250, 255))
            else:
                out += bytes((40 + 3 * x, 60, 160 - 2 * x, 255))
    return bytes(out)


class Dxt1Tests(unittest.TestCase):
    def test_dxt1_blocks_stay_opaque_and_round_trip(self):
        rgba = banner()
        raw = writer.encode_dxt1(64, 16, rgba)
        self.assertEqual(len(raw), 64 * 16 // 2)
        back = ue3_texture.decode_dxt(raw, 64, 16, "PF_DXT1")
        self.assertEqual(set(back[3::4]), {255})
        for i in range(0, len(raw), 8):
            c0, c1 = int.from_bytes(raw[i:i + 2], "little"), int.from_bytes(raw[i + 2:i + 4], "little")
            self.assertTrue(c0 > c1 or raw[i + 4:i + 8] == bytes(4), i)
        err = max(abs(a - b) for a, b in zip(back, rgba))
        self.assertLess(err, 24)


class TableTests(unittest.TestCase):
    def test_banner_entry(self):
        table = captions.table(ROOT)
        self.assertEqual(set(captions.paths(ROOT)), {REL, "CookedPC/UI/TGUI_Movies_NewUI_Two.upk",
                                                     "CookedPC/UI/TG_LobbyHotUpdate.upk",
                                                     "CookedPC/UI/TGUI_Movies.upk",
                                                     "CookedPC/UI/TGUI_Movies_NewUI_Armor.upk",
                                                     "CookedPC/UI/TGUI_Movies_NewUI_TCenter.upk",
                                                     "CookedPC/UI/Library.upk", "CookedPC/UI/Library_New.upk"})
        spec = table[REL]["MultiPlayerRoom_I530"]
        self.assertEqual((spec["source"], spec["english"]), ("玩家列表", "Player List"))
        l, t, r, b = spec["box"]
        gl, gt, gr, gb = spec["glyphs"]
        self.assertTrue(l <= gl < gr <= r and t <= gt < gb <= b)
        self.assertTrue(0 < l and r < spec["size"][0] and 0 <= t and b <= spec["size"][1])
        self.assertEqual(len(spec["mip_sha256"]), 64)

    def test_every_caption_box_holds_its_glyphs(self):
        for name, spec in captions.table(ROOT)[REL].items():
            for c in spec.get("captions", [spec]):
                with self.subTest(name=name, source=c["source"]):
                    l, t, r, b = c["box"]
                    gl, gt, gr, gb = c.get("glyphs", c["box"])
                    self.assertTrue(l <= gl < gr <= r and t <= gt < gb <= b)
                    # a see-through picture that is nothing but lettering, or a stamp cleared inside its frame
                    if c.get("clear") or c.get("erase_polygon"):
                        self.assertTrue(0 <= l and r <= spec["size"][0] and 0 <= t and b <= spec["size"][1])
                    else:
                        self.assertTrue(0 < l and r < spec["size"][0] and 0 <= t and b <= spec["size"][1])
        self.assertEqual(sorted(captions.table(ROOT)[REL]), sorted([*("Background_I" + n for n in "2B5 2B9 2BB 2BD".split()),
                                                             *("ModeGuide_I" + n for n in
                                                               "158 161 163 16C 170 171 174".split()),
                                                             "MultiPlayerRoom_I530", "MultiPlayerRoom_I533",
                                                             "MultiPlayerRoom_I536", "MultiPlayerRoom_I539",
                                                             # the team banners over the player slots
                                                             *("MultiPlayerRoom_I" + n for n in
                                                               "4F1 4F6 4F8 4FB 4FE 500".split()),
                                                             "Background_New_I1CA",
                                                             "NewLibrary_I2DC", "LotteryUI_ID7", "TaskSystem_I46E",
                                                             *("ChannelList_I" + n for n in
                                                                                  "21E 221 4BD 509".split()),
                                                             # card badges; the currency headers and the
                                                             # top-left logo stay as the original (keep-original.json)
                                                             *("AvatarRoom_I" + n for n in "8D 91C".split()),
                                                             "AvatarRoom_ICC",
                                                             # the Prep trap and hero research screen
                                                             *("AvatarRoom_I" + n for n in
                                                               "932 646 62A 962 614 618 61B 61E".split()),
                                                             # the new talent points pop-up
                                                             "MessageBox_I86",
                                                             # the results screen side panel
                                                             "EndGameScoreBoard_I1E3",
                                                             # the kit tags on Depot item cards
                                                             *("Equip_Package%d" % n for n in range(1, 11))]))

    def test_ui_install_patches_the_banner_package(self):
        self.assertIn(REL, captions.paths())
        self.assertIn(REL, ui_install.tr.load(ui_install.manifest_path("v155"))["files"])


@unittest.skipUnless(PILLOW, "Pillow is required to draw captions")
class RepaintTests(unittest.TestCase):
    SPEC = {"english": "Hi", "box": [20, 2, 44, 14], "glyphs": [24, 5, 40, 11], "font_size": 10, "margin": 1}

    def test_only_the_box_changes(self):
        rgba = banner()
        out = captions.repaint(rgba, 64, 16, self.SPEC)
        self.assertEqual(len(out), len(rgba))
        for y in range(16):
            for x in range(64):
                o = (y * 64 + x) * 4
                if not (20 <= x < 44 and 2 <= y < 14):
                    self.assertEqual(out[o:o + 4], rgba[o:o + 4], (x, y))
        # the white block is painted out and replaced by a smaller white label
        whites = sum(1 for o in range(0, len(out), 4) if min(out[o:o + 3]) > 200)
        self.assertGreater(whites, 0)
        self.assertLess(whites, 16 * 6)

    def test_dark_lettering_keeps_its_colour_on_a_light_plate(self):
        rgba = bytearray((230, 210, 170, 255) * (64 * 16))
        for y in range(5, 11):
            for x in range(24, 40):
                rgba[(y * 64 + x) * 4:(y * 64 + x) * 4 + 4] = bytes((60, 40, 10, 255))
        out = captions.repaint(bytes(rgba), 64, 16, dict(self.SPEC, dark=True, shadow=0))
        self.assertGreater(sum(1 for o in range(0, len(out), 4) if out[o] < 150), 0)

    def test_blocks_outside_the_box_are_kept(self):
        rgba = banner()
        raw = writer.encode_dxt1(64, 16, rgba)
        out = captions.repaint(rgba, 64, 16, self.SPEC)
        new = captions._blocks(raw, 64, 16, "PF_DXT1", out, self.SPEC["box"])
        self.assertEqual(len(new), len(raw))
        bw = 16
        for by in range(4):
            for bx in range(bw):
                inside = 5 <= bx <= 10
                o = (by * bw + bx) * 8
                if not inside:
                    self.assertEqual(new[o:o + 8], raw[o:o + 8], (bx, by))

    def test_clear_squeezed_label_replaces_the_whole_picture(self):
        spec = {"english": "Hi", "box": [0, 0, 64, 16], "font_size": 12, "clear": True, "squeeze": 0.5}
        out = captions.repaint(banner(), 64, 16, spec)
        self.assertEqual(out[3], 0)  # the old background is gone
        self.assertGreater(sum(1 for a in out[3::4] if a > 128), 0)

    def test_slanted_label_stays_inside_the_box(self):
        spec = {"english": "Hi", "box": [8, 1, 56, 15], "font_size": 10, "slant": 0.1, "outline": 1}
        rgba = banner()
        out = captions.repaint(rgba, 64, 16, spec)
        for y in range(16):
            for x in range(64):
                if not (8 <= x < 56 and 1 <= y < 15):
                    o = (y * 64 + x) * 4
                    self.assertEqual(out[o:o + 4], rgba[o:o + 4], (x, y))

    def test_stamp_keeps_everything_outside_the_cleared_shape(self):
        spec = {"english": "Hi", "box": [0, 0, 64, 16], "font_size": 9, "squeeze": 1, "margin": 2,
                "erase_polygon": [[4, 2], [58, 2], [58, 13], [4, 13]], "stretch": [1, 1.2]}
        rgba = banner()
        out = captions.repaint(rgba, 64, 16, spec)
        for x in range(64):     # the rows above and below the shape
            for y in (0, 1, 14, 15):
                o = (y * 64 + x) * 4
                self.assertEqual(out[o:o + 4], rgba[o:o + 4], (x, y))
        self.assertEqual(out[(3 * 64 + 5) * 4 + 3], 0)

    def test_badge_wipe_leaves_no_old_lettering(self):
        spec = {"english": "I", "box": [14, 1, 50, 15], "wipe": [20, 2, 44, 14], "smooth": True,
                "font_size": 8, "squeeze": 1, "margin": 1, "colour": [255, 0, 0, 255]}
        out = captions.repaint(banner(), 64, 16, spec)
        self.assertFalse([o for o in range(0, len(out), 4) if min(out[o:o + 3]) > 200])

    def test_too_long_label_is_refused(self):
        with self.assertRaises(ValueError):
            captions.repaint(banner(), 64, 16, dict(self.SPEC, english="A label far too long for the box"))


@unittest.skipUnless((GAME / REL).is_file() and PILLOW, "v155 game and Pillow required")
class GameTests(unittest.TestCase):
    def test_v155_banner(self):
        ui_install.use_oodle(GAME)
        if ue3_texture.oodle is None:
            self.skipTest("Oodle library required")
        raw = (GAME / REL).read_bytes()
        notes = []
        new = captions.patch_package(raw, REL, report=notes)
        self.assertEqual([n for n in notes if n.startswith("MultiPlayer")], ["MultiPlayerRoom_I530: 玩家列表 -> Player List",
                                 "MultiPlayerRoom_I533: 单挑模式 SIGNLE MODE -> Duel Mode",
                                 "MultiPlayerRoom_I536: 机甲-突击者 -> Mech Attackers, 守卫者 -> Defenders",
                                 "MultiPlayerRoom_I539: 队 -> Team, 队 -> Team"])
        self.assertEqual(new[:125], raw[:125])
        self.assertEqual(new[-128:], raw[-128:])
        pkg = upk_protected.parse(new)
        tex = ue3_texture.read_texture(new, pkg, captions._export(pkg, "MultiPlayerRoom_I530"))
        self.assertEqual([m[:2] for m in tex["mips"]], [(1024, 128)])
        for name in ("MultiPlayerRoom_I533", "MultiPlayerRoom_I536", "MultiPlayerRoom_I539"):
            self.assertEqual(ue3_texture.read_texture(new, pkg, captions._export(pkg, name))["format"], "PF_DXT5")
        self.assertEqual(captions.patch_package(new, REL, report=[]), new)  # not the original any more: left alone


if __name__ == "__main__":
    unittest.main()
