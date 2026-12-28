"""update.bat keeps the English map loading screens when nothing about them changed (no 208-map redraw)."""
import hashlib
import io
import json
import shutil
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent / "tools"
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(HERE))
import loading_install as li  # noqa: E402
import player_install as pi  # noqa: E402
import test_player_install as tpi  # noqa: E402  (module import only, so its tests are not collected twice)

MAPS = "CookedPC/UI/Maps"
KEPT = "kept (no redraw)"


def sha(b):
    return hashlib.sha256(b).hexdigest()


class FakeLs:
    @staticmethod
    def font_report():
        return True, []


class UpdateSkipTests(tpi.ClientRepoCase):
    def setUp(self):
        super().setUp()
        self.maps = {"A": b"AAAA-original-A" * 40, "B": b"BBBB-original-B" * 40}
        (self.tg / MAPS).mkdir(parents=True)
        for k, v in self.maps.items():
            (self.tg / MAPS / ("HUD_Map_%s.upk" % k)).write_bytes(v)
        manifest = {"schema": 1, "version": tpi.V, "files": {
            "%s/HUD_Map_%s.upk" % (MAPS, k): {"map": k, "size": len(v), "sha256": sha(v)} for k, v in self.maps.items()}}
        (self.root / "versions" / tpi.V / "loading-manifest.json").write_text(json.dumps(manifest))
        self.drawn = []
        self.inputs = "inputs-1"

        def builder(rel, raw):
            self.drawn.append(rel)
            return raw.replace(b"original", b"ENGLISH_"), ["x"]
        p1 = mock.patch.object(li, "_builder", lambda: (builder, FakeLs))
        p2 = mock.patch.object(li, "input_digest", lambda version, ls=None: self.inputs)
        # the fake builder exists only in this process, so draw on one core
        p3 = mock.patch.dict("os.environ", {"NZQQ_JOBS": "1"})
        for p in (p1, p2, p3):
            p.start()
            self.addCleanup(p.stop)

    def run_args(self, cmd, *extra):
        out = io.StringIO()
        with redirect_stdout(out):
            rc = pi.main([cmd, *self.args, *extra])
        return rc, out.getvalue()

    def map_bytes(self, k):
        return (self.tg / MAPS / ("HUD_Map_%s.upk" % k)).read_bytes()

    def state(self):
        return json.loads((self.d / "bk" / pi.STATE_NAME).read_text())

    def new_translation(self, name="two"):
        """A new translation of B (same batch file, so entries never repeat)."""
        tpi.write_incoming(self.root, "two", [("B", "再见", "Goodbye %s" % name)])

    def install(self):
        rc, out = self.run_args("install")
        self.assertEqual(rc, 0, out)
        self.assertEqual(len(self.drawn), 2)
        self.assertIn(b"ENGLISH_", self.map_bytes("A"))
        self.assertTrue(self.state()["loading_cache"])
        return out

    def test_update_keeps_unchanged_screens_and_uninstall_still_restores(self):
        self.install()
        cache = self.state()["loading_cache"]
        self.new_translation()
        rc, out = self.run_args("update")
        self.assertEqual(rc, 0, out)
        self.assertIn(KEPT, out)
        self.assertIn("unchanged since the last install", out)
        self.assertNotIn("Generating English map loading screens", out)
        self.assertEqual(len(self.drawn), 2)                       # nothing drawn again
        self.assertIn(b"ENGLISH_", self.map_bytes("A"))
        self.assertIn("B=Goodbye two", self.text(self.tg, tpi.TG_REL))   # the text part did update
        st = self.state()
        self.assertEqual(st["loading_cache"], cache)
        self.assertEqual(st["loading"]["installed"], 2)
        # a second translation change: still kept
        self.new_translation("three")
        rc, out = self.run_args("update")
        self.assertEqual(rc, 0, out)
        self.assertIn(KEPT, out)
        self.assertEqual(len(self.drawn), 2)
        # uninstall restores the kept screens too
        rc, out = self.run_args("uninstall")
        self.assertEqual(rc, 0, out)
        for k, v in self.maps.items():
            self.assertEqual(self.map_bytes(k), v)
        # a fresh install always draws them
        rc, out = self.run_args("install")
        self.assertEqual(rc, 0, out)
        self.assertEqual(len(self.drawn), 4)

    def test_changed_inputs_redraw(self):
        self.install()
        self.inputs = "inputs-2"           # e.g. a new English title, new drawing code, other fonts or Pillow
        self.new_translation()
        rc, out = self.run_args("update")
        self.assertEqual(rc, 0, out)
        self.assertNotIn(KEPT, out)
        self.assertIn("Generating English map loading screens", out)
        self.assertEqual(len(self.drawn), 4)
        self.assertEqual(self.state()["loading_cache"]["inputs"], "inputs-2")

    def test_restored_package_is_redrawn(self):
        self.install()
        (self.tg / MAPS / "HUD_Map_A.upk").write_bytes(self.maps["A"])   # e.g. the game's repair put the original back
        self.new_translation()
        rc, out = self.run_args("update")
        self.assertEqual(rc, 0, out)
        self.assertNotIn(KEPT, out)
        self.assertIn(b"ENGLISH_", self.map_bytes("A"))
        self.assertIn(b"ENGLISH_", self.map_bytes("B"))
        self.assertEqual(len(self.drawn), 4)

    def _changed_package_not_kept(self, change):
        self.install()
        change(self.tg / MAPS / "HUD_Map_A.upk")
        self.new_translation()
        rc, out = self.run_args("update")
        self.assertNotIn(KEPT, out)
        # a file changed since the install is left alone, everything else is translated again
        self.assertEqual(rc, 0, out)
        self.assertIn("left alone", out)
        self.assertIn(b"ENGLISH_", self.map_bytes("B"))

    def test_missing_package_is_not_kept(self):
        self._changed_package_not_kept(lambda p: p.unlink())

    def test_replaced_package_is_not_kept(self):
        self._changed_package_not_kept(lambda p: p.write_bytes(b"something else"))

    def test_install_without_record_redraws_once(self):
        self.install()
        st = self.state()
        del st["loading_cache"]           # installed by an older update.bat
        (self.d / "bk" / pi.STATE_NAME).write_text(json.dumps(st))
        self.new_translation()
        rc, out = self.run_args("update")
        self.assertEqual(rc, 0, out)
        self.assertNotIn(KEPT, out)
        self.assertEqual(len(self.drawn), 4)
        self.new_translation("three")
        rc, out = self.run_args("update")
        self.assertIn(KEPT, out)
        self.assertEqual(len(self.drawn), 4)

    def test_unknown_inputs_always_redraw(self):
        self.inputs = None                 # Pillow missing at fingerprint time, no manifest, ...
        rc, out = self.run_args("install")
        self.assertEqual(rc, 0, out)
        self.assertIsNone(self.state()["loading_cache"])
        self.new_translation()
        rc, out = self.run_args("update")
        self.assertEqual(rc, 0, out)
        self.assertNotIn(KEPT, out)
        self.assertEqual(len(self.drawn), 4)

    def test_no_loading_update_removes_them(self):
        self.install()
        self.new_translation()
        rc, out = self.run_args("update", "--no-loading")
        self.assertEqual(rc, 0, out)
        self.assertNotIn(KEPT, out)
        for k, v in self.maps.items():
            self.assertEqual(self.map_bytes(k), v)
        self.assertIsNone(self.state()["loading_cache"])
        # turned back on: drawn again, not kept from the old record
        self.new_translation("three")
        rc, out = self.run_args("update")
        self.assertEqual(rc, 0, out)
        self.assertNotIn(KEPT, out)
        self.assertEqual(len(self.drawn), 4)


class FingerprintTests(unittest.TestCase):
    def setUp(self):
        self.td = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.td, True)
        self.game = self.td / "TGame"
        (self.game / MAPS).mkdir(parents=True)
        self.pkg = self.game / MAPS / "HUD_Map_A.upk"
        self.pkg.write_bytes(b"original")
        self.mp = self.td / "loading-manifest.json"
        self.mp.write_text(json.dumps({"schema": 1, "files": {MAPS + "/HUD_Map_A.upk": {"map": "A", "sha256": sha(b"original")}}}))
        p = mock.patch.object(li, "manifest_path", lambda version: self.mp)
        p.start()
        self.addCleanup(p.stop)
        self.names = self.td / "loading-screens.json"
        self.names.write_text('{"maps": {"A": {"title": "Alpha"}}}')
        self.style = self.td / "loading-style.json"
        self.style.write_text('{"params": {}}')
        self.subs = self.td / "loading-subtitles.json"
        self.subs.write_text('{"lines": {"zh": "Mode - line"}, "pictures": {"A/LoadingWord_A": "zh"}}')
        self.fonts = self.td / "fonts"
        self.fonts.mkdir()
        for f in ("timesbd.ttf", "arialn.ttf", "arialnb.ttf"):
            (self.fonts / f).write_bytes(b"font " + f.encode())

        def find(cands):
            for c in cands:
                if (self.fonts / c).is_file():
                    return str(self.fonts / c)
            raise FileNotFoundError(c)
        self.ls = types.SimpleNamespace(NAMES=str(self.names), STYLE=str(self.style), SUBTITLES=str(self.subs), PANELS=str(self.td / "loading-panels.json"),
                                        TITLE_FONTS=["timesbd.ttf", "times.ttf"],
                                        SUB_FONTS=["arialn.ttf", "arial.ttf"], SMALL_FONTS=["arialnb.ttf", "arialbd.ttf"], _font=find)

    def digest(self):
        return li.input_digest("v155", self.ls)

    def test_same_inputs_same_digest(self):
        self.assertEqual(self.digest(), self.digest())
        self.assertEqual(len(self.digest()), 64)

    def test_each_input_changes_the_digest(self):
        changes = {
            "title": lambda: self.names.write_text('{"maps": {"A": {"title": "Alpha 2"}}}'),
            "style": lambda: self.style.write_text('{"params": {"outline": 4}}'),
            "mode line": lambda: self.subs.write_text('{"lines": {"zh": "Mode - other"}, "pictures": {"A/LoadingWord_A": "zh"}}'),
            "manifest (game version)": lambda: self.mp.write_text(self.mp.read_text().replace(sha(b"original"), sha(b"v156"))),
            "font bytes": lambda: (self.fonts / "arialn.ttf").write_bytes(b"other font"),
            "substitute font": lambda: ((self.fonts / "timesbd.ttf").unlink(), (self.fonts / "times.ttf").write_bytes(b"t")),
            "font missing": lambda: (self.fonts / "arialnb.ttf").unlink(),
        }
        seen = {self.digest()}
        for label, change in changes.items():
            change()
            d = self.digest()
            self.assertNotIn(d, seen, label)
            seen.add(d)

    def test_pillow_version_changes_the_digest(self):
        a = self.digest()
        with mock.patch.object(li, "_renderer_info", lambda: "pillow 99 freetype 9"):
            self.assertNotEqual(self.digest(), a)

    def test_drawing_code_changes_the_digest(self):
        copy = self.td / "tools"
        shutil.copytree(TOOLS, copy, ignore=shutil.ignore_patterns("__pycache__"))
        with mock.patch.object(li, "TOOLS", copy):
            a = self.digest()
            for m in ("loading_render", "ue3_texture_write", "lzo1x", "loading_install"):
                with open(copy / (m + ".py"), "a", encoding="utf-8") as f:
                    f.write("\n# changed\n")
                b = self.digest()
                self.assertNotEqual(a, b, m)
                a = b
            # code that never changes a pixel does not force a redraw
            with open(copy / "nzqq_tr.py", "a", encoding="utf-8") as f:
                f.write("\n# changed\n")
            self.assertEqual(self.digest(), a)

    def test_renderer_modules_follow_imports(self):
        mods = li.renderer_modules()
        for m in ("loading_screens", "loading_render", "upk_protected", "ue3_texture", "ue3_texture_write", "lzo1x"):
            self.assertIn(m, mods)
        self.assertNotIn("nzqq_tr", mods)
        self.assertNotIn("transactions", mods)

    def test_no_manifest_means_unknown(self):
        self.mp.unlink()
        self.assertIsNone(self.digest())
        self.assertIsNone(li.disk_fingerprint(self.game, "v155"))
        self.assertIsNone(li.cache_key(self.game, "v155", self.ls))

    def test_disk_fingerprint_sees_every_change(self):
        a = li.disk_fingerprint(self.game, "v155")
        self.pkg.write_bytes(b"patched")
        b = li.disk_fingerprint(self.game, "v155")
        self.pkg.unlink()
        c = li.disk_fingerprint(self.game, "v155")
        self.assertEqual(len({a, b, c}), 3)
        self.pkg.write_bytes(b"original")
        self.assertEqual(li.disk_fingerprint(self.game, "v155"), a)


if __name__ == "__main__":
    unittest.main()
