import json
import os
import random
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
try:
    import loading_screens as LS  # noqa: E402
except ImportError as exc:      # Pillow is only needed for the optional loading screens
    raise unittest.SkipTest("Pillow not installed: %s" % exc)
import lzo1x  # noqa: E402
import ue3_texture as T  # noqa: E402
import ue3_texture_write as W  # noqa: E402
import upk_protected  # noqa: E402

try:
    import PIL  # noqa: F401
    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False

GAME = os.environ.get("NZ_V155_GAME", LS.DEFAULT_GAME)
PKG = os.path.join(GAME, "CookedPC", "UI", "Maps", "HUD_Map_Maya_3.upk")


class LzoCompressTests(unittest.TestCase):
    def test_roundtrip(self):
        rnd = random.Random(7)
        samples = [b"", b"a", b"abc", b"abcabcabc" * 100, bytes(65536), bytes(rnd.randrange(256) for _ in range(500))]
        for _ in range(30):
            parts = []
            for _ in range(rnd.randrange(1, 40)):
                chunk = bytes(rnd.randrange(4) for _ in range(rnd.randrange(1, 60)))
                parts.append(chunk * rnd.randrange(1, 12))
            samples.append(b"".join(parts))
        for s in samples:
            self.assertEqual(lzo1x.decompress(lzo1x.compress(s), len(s)), s)


class Dxt5Tests(unittest.TestCase):
    def test_roundtrip_error_small(self):
        w, h = 64, 32
        px = bytearray()
        for y in range(h):
            for x in range(w):
                a = 255 if (x // 8 + y // 8) % 2 else 0
                px += bytes((x * 4, 200 - y * 4, 120, a))
        raw = W.encode_dxt5(w, h, bytes(px))
        self.assertEqual(len(raw), w * h)
        back = T.decode_dxt(raw, w, h, "PF_DXT5")
        alpha_err = sum(abs(px[i] - back[i]) for i in range(3, len(px), 4)) / (w * h)
        self.assertLess(alpha_err, 2)
        vis = [i for i in range(0, len(px), 4) if px[i + 3]]
        col_err = sum(abs(px[i + c] - back[i + c]) for i in vis for c in range(3)) / (3 * len(vis))
        self.assertLess(col_err, 12)


class StyleTests(unittest.TestCase):
    def test_style_defaults_and_per_map(self):
        st = LS.load_style()
        self.assertEqual(len(st["per_map"]) > 50, True)
        d = LS.params_for("Not_An_AF_Map", st)
        self.assertEqual(d["fill_stops"], st["default"]["title"] if "title" in st["default"] else st["default"]["fill_stops"])
        m = LS.params_for("Maya_3", st)
        self.assertEqual(len(m["fill_stops"]), len(d["fill_stops"]))
        self.assertIsInstance(m["title_xy"], tuple)

    def test_wrap_and_font_dir(self):
        self.assertEqual(LS.wrap_chars("Survival - Defend the center from Cyborgs attack.", 46),
                         ["Survival - Defend the center from Cyborgs", "attack."])
        LS.set_font_dir("/nonexistent")
        self.assertTrue(LS._font(LS.TITLE_FONTS).endswith(".ttf"))
        LS.set_font_dir("")


class NamesTests(unittest.TestCase):
    def test_all_maps_named(self):
        d = json.load(open(LS.NAMES, encoding="utf-8"))["maps"]
        self.assertEqual(len(d), 322)
        blob = json.dumps(d)
        for typo in ("Assmebly", "Destory", "explored by Ranger"):
            self.assertNotIn(typo, blob)
        self.assertEqual(d["Maya_3"]["title"], "The Altar")
        self.assertTrue(all(v["title"] for v in d.values()))
        self.assertTrue(any(v["needs_review"] for v in d.values()))


@unittest.skipUnless(os.path.exists(PKG) and HAVE_PIL, "needs the v155 game dir and Pillow")
class PackageRoundTrip(unittest.TestCase):
    def test_maya3_patch_decodes_back(self):
        data = open(PKG, "rb").read()
        with tempfile.TemporaryDirectory() as td:
            png = os.path.join(td, "w.png")
            LS.render("The Altar", "Survival - Defend the center from Cyborgs attack.", png)
            rgba = LS.read_rgba(png)
            new = W.replace_texture(data, "LoadingWord_Maya_3", rgba)
        self.assertEqual(len(new), len(data))
        pkg = upk_protected.parse(new)
        old = upk_protected.parse(data)
        # The patched export keeps its offset but its SerialSize must be the real length (no zero padding:
        # the engine aborts with "Serial size mismatch").  Every other export entry is unchanged.
        self.assertEqual([(e["name"], e["offset"]) for e in pkg.exports], [(e["name"], e["offset"]) for e in old.exports])
        for e0, e1 in zip(old.exports, pkg.exports):
            if e0["name"] != "LoadingWord_Maya_3":
                self.assertEqual(e0["size"], e1["size"])
            else:
                self.assertLessEqual(e1["size"], e0["size"])
                self.assertEqual(new[e1["offset"] + e1["size"]:e0["offset"] + e0["size"]].strip(b"\0"), b"")
        for e0, e1 in zip(old.exports, pkg.exports):      # other exports untouched
            if e0["name"] != "LoadingWord_Maya_3":
                self.assertEqual(data[e0["offset"]:e0["offset"] + e0["size"]], new[e1["offset"]:e1["offset"] + e1["size"]])
        self.assertEqual(data[:125], new[:125])
        self.assertEqual(data[-128:], new[-128:])
        e = next(x for x in pkg.exports if x["name"] == "LoadingWord_Maya_3")
        tex = T.read_texture(new, pkg, e)
        self.assertEqual((tex["format"], tex["width"], tex["height"]), ("PF_DXT5", 512, 128))
        w, h, got = T.decode(tex)
        n = 512 * 128
        alpha_err = sum(abs(rgba[4 * i + 3] - got[4 * i + 3]) for i in range(n)) / n
        vis = [i for i in range(n) if rgba[4 * i + 3] > 32]
        col_err = sum(abs(rgba[4 * i + c] - got[4 * i + c]) for i in vis for c in range(3)) / (3 * len(vis))
        self.assertLess(alpha_err, 2.5)        # DXT5 loss only
        self.assertLess(col_err, 14)


PKG100 = os.path.join(GAME, "CookedPC", "UI", "Maps", "HUD_Map_Capital_100.upk")


@unittest.skipUnless(os.path.exists(PKG100) and HAVE_PIL, "needs the v155 game dir and Pillow")
class SmallStyleRoundTrip(unittest.TestCase):
    def test_capital100_256x32(self):
        data = open(PKG100, "rb").read()
        with tempfile.TemporaryDirectory() as td:
            png = os.path.join(td, "s.png")
            LS.render_small("Dragon Tomb", png)
            rgba = LS.read_rgba(png)
            new = W.replace_texture(data, "LoadingWord_Capital_100", rgba, 256, 32)
        pkg = upk_protected.parse(new)
        e = next(x for x in pkg.exports if x["name"] == "LoadingWord_Capital_100")
        tex = T.read_texture(new, pkg, e)
        self.assertEqual((tex["width"], tex["height"]), (256, 32))
        _, _, got = T.decode(tex)
        n = 256 * 32
        self.assertLess(sum(abs(rgba[4 * i + 3] - got[4 * i + 3]) for i in range(n)) / n, 3)
        bg = next(x for x in pkg.exports if x["name"] == "LoadingBG_Capital_100")
        old_bg = next(x for x in upk_protected.parse(data).exports if x["name"] == "LoadingBG_Capital_100")
        self.assertEqual(new[bg["offset"]:bg["offset"] + bg["size"]], data[old_bg["offset"]:old_bg["offset"] + old_bg["size"]])


class TitleForTests(unittest.TestCase):
    NAMES = {
        "Factory_50": {"title": "Demon Hunter Challenge", "subtitle": "Hunt - sub", "variants": {
            "Factory_50_A": {"title": "Elite Enforcer"}, "Factory_50_B": {"title": "Tina", "subtitle": "own"}}},
        "Capital_100": {"title": "Dragon Tomb", "subtitle": ""},
        "Capital_90": {"title": "Sakura Valley", "subtitle": ""},
        "HJ": {"title": "Gilded", "subtitle": ""},
    }

    def test_variants_per_picture(self):
        self.assertEqual(LS.title_for(self.NAMES, "Factory_50", "LoadingWord_Factory_50_A"), ("Elite Enforcer", "Hunt - sub"))
        self.assertEqual(LS.title_for(self.NAMES, "Factory_50", "LoadingWord_Factory_50_B"), ("Tina", "own"))
        self.assertEqual(LS.title_for(self.NAMES, "Factory_50", "LoadingWord_Factory_50_Z"),
                         ("Demon Hunter Challenge", "Hunt - sub"))

    def test_hj_gilded_and_hardcore(self):
        self.assertEqual(LS.title_for(self.NAMES, "HJ", "LoadingWord_Capital_100")[0], "Dragon Tomb (Gilded)")
        self.assertEqual(LS.title_for(self.NAMES, "HJ", "LoadingWord_Capital_90_H")[0], "Sakura Valley (Hardcore)")
        self.assertEqual(LS.title_for(self.NAMES, "Capital_100", "LoadingWord_Capital_100_H")[0], "Dragon Tomb (Hardcore)")

    def test_committed_variants_match_pictures(self):
        d = json.load(open(LS.NAMES, encoding="utf-8"))["maps"]
        self.assertEqual(sorted(d["Factory_50"]["variants"]), ["Factory_50_%s" % c for c in "ABCDEF"])
        self.assertIn("Seashore_IM", d["Seashore"]["variants"])
        for k, v in d.items():
            if v["source"] == "fallback-from-file-name":
                self.assertTrue(v["needs_review"], k)
                self.assertIn("no LoadingWord title picture", v.get("review_reason", ""), k)


class ComposeLargeTests(unittest.TestCase):
    @staticmethod
    def solid(w, h, px):
        return bytes(px) * (w * h)

    def test_tall_picture_keeps_panels(self):
        title = self.solid(512, 128, (1, 2, 3, 4))
        old = bytearray(self.solid(512, 512, (9, 9, 9, 9)))
        out = LS.compose_large(title, bytes(old), (512, 512))      # no gap: block is the full 128 rows
        self.assertEqual(len(out), 512 * 512 * 4)
        self.assertEqual(out[:512 * 128 * 4], title)
        self.assertEqual(out[512 * 128 * 4:], old[512 * 128 * 4:])
        old[95 * 2048:103 * 2048] = bytes(8 * 2048)                # the v155 gap above the first panel
        self.assertEqual(LS.title_band(bytes(old), 512, 512), 95)
        out = LS.compose_large(title, bytes(old), (512, 512))
        self.assertEqual(out[:95 * 2048], title[:95 * 2048])
        self.assertEqual(out[95 * 2048:], bytes(old[95 * 2048:]))  # first panel row (103) kept whole

    def test_thin_strip_and_wide_picture_cleared(self):
        title = self.solid(512, 128, (1, 2, 3, 4))
        out = LS.compose_large(title, self.solid(512, 136, (9, 9, 9, 9)), (512, 136))
        self.assertEqual(out[:512 * 128 * 4], title)
        self.assertEqual(out[512 * 128 * 4:].strip(b"\0"), b"")
        out = LS.compose_large(title, self.solid(1024, 128, (9, 9, 9, 9)), (1024, 128))
        for y in (0, 64, 127):
            row = out[y * 1024 * 4:(y + 1) * 1024 * 4]
            self.assertEqual(row[:2048], title[y * 2048:(y + 1) * 2048])
            self.assertEqual(row[2048:].strip(b"\0"), b"")

    def test_sizes(self):
        self.assertTrue(LS.is_large((512, 512)))
        self.assertTrue(LS.is_large((1024, 128)))
        self.assertFalse(LS.is_large((512, 128)))
        self.assertFalse(LS.is_large((256, 32)))
        self.assertFalse(LS.is_large((256, 256)))


def _pkg(name):
    return os.path.join(GAME, "CookedPC", "UI", "Maps", "HUD_Map_%s.upk" % name)


@unittest.skipUnless(os.path.exists(_pkg("Factory_280")) and HAVE_PIL, "needs the v155 game dir and Pillow")
class GamePackageCases(unittest.TestCase):
    """Packages the first manifest could not build (the 2026-12-21 check of the 114 Chinese loading screens)."""

    def build(self, name):
        data = open(_pkg(name), "rb").read()
        new, patched, skipped = LS.build_bytes(name, data)
        return data, new, patched, skipped

    def test_repeated_name_patches_the_real_texture(self):
        data, new, patched, skipped = self.build("Factory_280")      # stub + real LoadingWord_Factory_280
        self.assertEqual(patched, ["LoadingWord_Factory_280"])
        pos = [i for i, e in enumerate(upk_protected.parse(data).exports) if e["name"] == "LoadingWord_Factory_280"]
        self.assertEqual(len(pos), 2)
        with self.assertRaises(ValueError):
            W.replace_texture(data, "LoadingWord_Factory_280", bytes(512 * 128 * 4), position=pos[0] - 1 if pos[0] else 1)

    def test_tall_picture(self):
        data, new, patched, _ = self.build("Capital_111")              # 512x512 with trap-hint panels
        pkg = upk_protected.parse(new)
        e = next(x for x in pkg.exports if x["name"] == "LoadingWord_Capital_111")
        tex = T.read_texture(new, pkg, e)
        self.assertEqual((tex["width"], tex["height"]), (512, 512))


@unittest.skipUnless(os.path.exists(_pkg("Asia_CAT1_PBR")) and HAVE_PIL and os.environ.get("NZ_OODLE_LIB"),
                     "needs the v155 game dir, Pillow and an Oodle library (NZ_OODLE_LIB)")
class OodlePackageCase(unittest.TestCase):
    def test_oodle_title_written_back(self):
        import oodle
        old = T.oodle
        T.oodle = oodle.load()
        try:
            data = open(_pkg("Asia_CAT1_PBR"), "rb").read()
            new, patched, _ = LS.build_bytes("Asia_CAT1_PBR", data)
        finally:
            T.oodle = old
        self.assertEqual(patched, ["LoadingWord_Asia_CAT1_PBR"])
        pkg = upk_protected.parse(new)
        e = next(x for x in pkg.exports if x["name"] == "LoadingWord_Asia_CAT1_PBR")
        self.assertEqual(T.read_texture(new, pkg, e)["width"], 512)     # LZO now: readable without Oodle


class SubtitleTableTests(unittest.TestCase):
    def test_picture_line_wins(self):
        names = {"Ship_4": {"title": "Aircraft Carrier", "subtitle": "TDM line"}}
        subs = {"Ship_4/LoadingWord_Ship_4_Pistol": "Pistol line", "Ship_4/LoadingWord_Tutorial": ""}
        self.assertEqual(LS.title_for(names, "Ship_4", "LoadingWord_Ship_4", subs), ("Aircraft Carrier", "TDM line"))
        self.assertEqual(LS.title_for(names, "Ship_4", "LoadingWord_Ship_4_Pistol", subs), ("Aircraft Carrier", "Pistol line"))
        self.assertEqual(LS.title_for(names, "Ship_4", "LoadingWord_Tutorial", subs), ("Aircraft Carrier", ""))

    def test_committed_table(self):
        d = json.load(open(LS.SUBTITLES, encoding="utf-8"))
        names = LS.load_names()
        self.assertGreater(len(d["pictures"]), 250)
        for key, zh in d["pictures"].items():
            m, export = key.split("/", 1)
            self.assertIn(m, names, key)
            self.assertTrue(export.lower().startswith("loadingword"), key)
            self.assertIn(zh, d["lines"], key)
        for zh, en in d["lines"].items():
            self.assertEqual(bool(zh), bool(en), zh)
            lines = LS.wrap_chars(en, LS.SUB_MAX_CHARS)
            self.assertLessEqual(len(lines), 2, en)
            self.assertTrue(all(len(t) <= 48 for t in lines), en)
        self.assertEqual(LS.load_subtitles()["Abyss/LoadingWord_Abyss"],
                         "Tower Defense - Deploy traps to prevent the base from being destroyed.")


class PanelTests(unittest.TestCase):
    def test_committed_panels(self):
        panels = LS.load_panels()
        self.assertEqual(len(panels), 9)
        short = LS.load_subtitles(short=True)
        for key, rows in panels.items():
            self.assertIn(key, short)
            self.assertLessEqual(len(short[key]), 52, key)       # one line in the 95-row title block
            for r in rows:
                x0, y0, x1, y1 = r["box"]
                self.assertTrue(0 <= x0 < x1 <= 512 and 95 <= y0 < y1 <= 512, key)
                self.assertTrue(r["en"] and r["zh"], key)

    @unittest.skipUnless(HAVE_PIL, "needs Pillow")
    def test_paint_refills_box_and_draws_text(self):
        w, h = 512, 256
        img = bytearray()
        for y in range(h):
            for x in range(w):
                img += bytes((x // 2, x // 2, x // 2, 255))            # horizontal gradient panel
        for y in range(150, 160):                                       # "Chinese text"
            for x in range(120, 200):
                img[(y * w + x) * 4:(y * w + x) * 4 + 4] = bytes((250, 230, 190, 255))
        try:
            LS._font(LS.SMALL_FONTS)
        except FileNotFoundError:
            self.skipTest("no font")
        out = LS.paint_panels(bytes(img), (w, h), [{"en": "Hi", "box": [110, 145, 300, 165]}])
        px = lambda x, y: out[(y * w + x) * 4:(y * w + x) * 4 + 4]
        self.assertEqual(px(250, 155)[:3], bytes((125, 125, 125)))     # old text gone, gradient restored
        self.assertEqual(px(400, 155), img[(155 * w + 400) * 4:(155 * w + 400) * 4 + 4])   # outside untouched


if __name__ == "__main__":
    unittest.main()
