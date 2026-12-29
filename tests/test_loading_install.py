import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import loading_install as li  # noqa: E402
import nzqq_tr as tr  # noqa: E402
import player_install as pi  # noqa: E402

V = "v999"
MAPS = "CookedPC/UI/Maps"


def sha(b):
    return hashlib.sha256(b).hexdigest()


class LoadingInstallTests(unittest.TestCase):
    def setUp(self):
        self.td = Path(tempfile.mkdtemp())
        self.game = self.td / "TGame"
        (self.game / MAPS).mkdir(parents=True)
        self.files = {
            "A": b"AAAA-original-A" * 50,       # same-size patch
            "B": b"BBBB-original-B" * 50,       # builder fails -> skipped
            "C": b"CCCC-original-C" * 50,       # changed by a game update -> skipped
            "D": b"DDDD-original-D" * 50,       # grows
            "E": b"EEEE-original-E" * 50,       # not in manifest (needs_review map) -> untouched
        }
        for k, v in self.files.items():
            (self.game / MAPS / ("HUD_Map_%s.upk" % k)).write_bytes(v)
        (self.game / MAPS / "HUD_Map_C.upk").write_bytes(self.files["C"] + b"updated by the game")
        manifest = {"schema": 1, "version": V, "files": {
            "%s/HUD_Map_%s.upk" % (MAPS, k): {"map": k, "size": len(self.files[k]), "sha256": sha(self.files[k])}
            for k in "ABCD"}}
        self.mp = self.td / "loading-manifest.json"
        self.mp.write_text(json.dumps(manifest))
        self.backup = self.td / "backups"

        def builder(rel, raw):
            name = Path(rel).name
            if "HUD_Map_B" in name:
                raise ValueError("read-back check failed")
            if "HUD_Map_D" in name:
                return raw + b"-grown", ["x"]
            return raw.replace(b"original", b"ENGLISH_"), ["x"]
        self.builder = builder
        p = mock.patch.object(li, "manifest_path", lambda version: self.mp)
        p.start()
        self.addCleanup(p.stop)

    def read(self, k):
        return (self.game / MAPS / ("HUD_Map_%s.upk" % k)).read_bytes()

    def test_install_skips_and_uninstall_restores(self):
        n, msgs, summ = li.install(self.game, V, self.backup / "Loading", builder=self.builder, check_fonts=False, log=lambda *a: None)
        self.assertEqual(n, 2)
        self.assertIn(b"ENGLISH_", self.read("A"))
        self.assertEqual(len(self.read("D")), len(self.files["D"]) + 6)
        self.assertEqual(self.read("B"), self.files["B"])                      # builder failed: untouched
        self.assertTrue(self.read("C").endswith(b"updated by the game"))       # hash differs: untouched
        self.assertEqual(self.read("E"), self.files["E"])                      # not in manifest: untouched
        self.assertEqual(len(summ["skipped"]), 2)
        self.assertEqual(len(summ["grown"]), 1)
        self.assertIn("HUD_Map_D.upk", summ["grown"][0])
        reports = list((self.backup / "Loading").glob("report-*.json"))
        self.assertEqual(len(reports), 1)
        self.assertEqual(len(json.loads(reports[0].read_text())["grown"]), 1)
        # uninstall through the player flow (all parts): originals back byte for byte
        updated_c = self.read("C")
        restored, left = pi.do_uninstall(self.game, self.backup, False)
        self.assertEqual(restored, 2)
        self.assertEqual(left, [])
        self.assertEqual(self.read("A"), self.files["A"])
        self.assertEqual(self.read("D"), self.files["D"])
        self.assertEqual(self.read("C"), updated_c)

    def test_second_install_does_not_repatch(self):
        li.install(self.game, V, self.backup / "Loading", builder=self.builder, check_fonts=False, log=lambda *a: None)
        n, msgs, summ = li.install(self.game, V, self.backup / "Loading", builder=self.builder, check_fonts=False, log=lambda *a: None)
        self.assertEqual(n, 0)
        self.assertTrue(any("already patched" in r for _, r in summ["skipped"]))

    def test_a_forgotten_install_of_ours_is_rebuilt_from_its_backup(self):
        root = self.backup / "Loading"
        quiet = dict(check_fonts=False, log=lambda *a: None)
        li.install(self.game, V, root, builder=self.builder, **quiet)
        # the batch says undone, but the game files still hold our text (seen with TGameGfxUI.u)
        for p in root.glob("*/install-log.json"):
            log = tr.load(p)
            log["state"] = "uninstalled"
            tr.save(p, log)

        def newer(rel, raw):
            return raw.replace(b"original", b"BETTER__"), ["x"]
        n, msgs, summ = li.install(self.game, V, root, builder=newer, **quiet)
        self.assertIn(b"BETTER__", self.read("A"))
        self.assertNotIn(b"ENGLISH_", self.read("A"))
        self.assertTrue(self.read("C").endswith(b"updated by the game"))       # not ours: still left alone
        pi.do_uninstall(self.game, self.backup, False)
        self.assertEqual(self.read("A"), self.files["A"])
        self.assertEqual(self.read("D"), self.files["D"])

    def test_game_changed_after_install_is_left_alone(self):
        li.install(self.game, V, self.backup / "Loading", builder=self.builder, check_fonts=False, log=lambda *a: None)
        (self.game / MAPS / "HUD_Map_A.upk").write_bytes(b"game patch")
        restored, left = pi.do_uninstall(self.game, self.backup, False)
        self.assertEqual(restored, 1)
        self.assertEqual(len(left), 1)
        self.assertEqual(self.read("A"), b"game patch")

    def test_missing_manifest_is_harmless(self):
        self.mp.unlink()
        n, msgs, summ = li.install(self.game, V, self.backup / "Loading", builder=self.builder, check_fonts=False)
        self.assertEqual(n, 0)
        self.assertTrue(msgs)

    def test_missing_pillow_or_fonts_skips_cleanly(self):
        with mock.patch.object(li, "_builder", side_effect=ImportError("No module named PIL")):
            n, msgs, _ = li.install(self.game, V, self.backup / "Loading")
        self.assertEqual(n, 0)
        self.assertIn("Pillow", msgs[0])
        self.assertEqual(self.read("A"), self.files["A"])


class ManifestTests(unittest.TestCase):
    def test_committed_manifest_only_lists_approved_maps(self):
        mf = json.loads((TOOLS.parent / "versions" / "v155" / "loading-manifest.json").read_text())
        names = json.loads((TOOLS.parent / "translations" / "v155" / "loading-screens.json").read_text())["maps"]
        ui = json.loads((TOOLS.parent / "versions" / "v155" / "ui-manifest.json").read_text())["files"]
        self.assertGreater(len(mf["files"]), 150)
        # Rebuild the manifest whenever the titles change (loading_install.py manifest --game-dir ...): a
        # stale manifest leaves newly named maps Chinese, as happened to 25 maps after the map-name table.
        self.assertEqual(mf.get("names_sha256"), li.names_digest(), "loading-manifest.json is older than loading-screens.json")
        for rel, e in mf["files"].items():
            self.assertFalse(names[e["map"]]["needs_review"], rel)
            self.assertEqual(len(e["sha256"]), 64)
            self.assertNotIn(rel, ui)            # never two parts on one file


class OptOutTests(unittest.TestCase):
    def run_main(self, args, env_extra=None):
        seen = {}

        def fake(game, backup, work, verbose, ui=True, loading=True, scoreboard=True, script=True):
            seen.update(ui=ui, loading=loading, scoreboard=scoreboard, script=script)
            return 0
        td = tempfile.mkdtemp()
        game = Path(td) / "TGame"
        game.mkdir()
        with mock.patch.object(pi, "do_install", fake), mock.patch.dict("os.environ", env_extra or {}):
            pi.main(["install", "--game-dir", str(game), "--backup-root", str(Path(td) / "b"), "--work-root", str(Path(td) / "w")] + args)
        return seen

    def test_flags(self):
        self.assertTrue(self.run_main([])["loading"])
        self.assertFalse(self.run_main(["--no-loading"])["loading"])
        self.assertFalse(self.run_main([], {"NZQQ_NO_LOADING": "1"})["loading"])
        self.assertTrue(self.run_main(["--no-loading"])["ui"])

    def test_scoreboard_opt_out(self):
        self.assertTrue(self.run_main([])["scoreboard"])
        self.assertFalse(self.run_main(["--no-scoreboard"])["scoreboard"])

    def test_script_opt_out(self):
        self.assertTrue(self.run_main([])["script"])
        self.assertFalse(self.run_main(["--no-script"])["script"])
        self.assertIn("Script", pi.PARTS)
        self.assertEqual(pi.part_dirs(Path("/x/TGame"))["Script"], Path("/x/TGame"))

    def test_part_registered(self):
        self.assertIn("Loading", pi.PARTS)
        self.assertEqual(pi.part_dirs(Path("/x/TGame"))["Loading"], Path("/x/TGame"))


if __name__ == "__main__":
    unittest.main()
