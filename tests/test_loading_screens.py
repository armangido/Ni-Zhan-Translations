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


if __name__ == "__main__":
    unittest.main()
