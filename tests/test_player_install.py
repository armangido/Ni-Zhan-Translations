import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import nzqq_f4_codec as codec  # noqa: E402
import nzqq_tr as tr  # noqa: E402
import player_install as pi  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
V = "v999"
TG_REL = "Config/DefaultTest.ini"
EN_REL = "Localization/CHT/Engine.cht"


def ini_bytes(*pairs):
    body = "[Sec]\r\n" + "".join("%s=%s\r\n" % p for p in pairs)
    return b"\xff\xfe" + body.encode("utf-16-le")


def write_incoming(root, name, entries):
    d = root / "translations" / V / "incoming"
    d.mkdir(parents=True, exist_ok=True)
    rows = [{"file": TG_REL, "section": "Sec", "key": k, "occurrence": 1, "source": s, "english": e}
            for k, s, e in entries]
    (d / (name + ".json")).write_text(json.dumps({"schema": 1, "version": V, "batch": name, "entries": rows}, ensure_ascii=False),
                                      encoding="utf-8")


class ClientRepoCase(unittest.TestCase):
    """A tiny repo + client (one TGame and one Engine F4 file); no tests of its own."""
    @classmethod
    def setUpClass(cls):
        cls.base = Path(tempfile.mkdtemp())
        cls.shared = cls.base / "shared"
        cls.shared.mkdir()
        for sub in ("glossary", "overrides", "archive"):
            shutil.copytree(REPO / sub, cls.shared / sub)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.base, ignore_errors=True)

    def setUp(self):
        self.d = Path(tempfile.mkdtemp(dir=self.base))
        self.root = self.d / "repo"
        self.root.mkdir()
        for sub in ("glossary", "overrides", "archive"):
            (self.root / sub).symlink_to(self.shared / sub)
        (self.root / "versions" / V).mkdir(parents=True)
        self.client = self.d / "client"
        self.tg = self.client / "TGame"
        self.en = self.client / "Engine"
        self.tg_orig = codec.encode(ini_bytes(("A", "你好"), ("B", "再见")))
        self.en_orig = codec.encode(ini_bytes(("Z", "确定")))
        for base, rel, data in ((self.tg, TG_REL, self.tg_orig), (self.en, EN_REL, self.en_orig)):
            (base / rel).parent.mkdir(parents=True, exist_ok=True)
            (base / rel).write_bytes(data)
        self._manifests(self.tg_orig, self.en_orig)
        write_incoming(self.root, "one", [("A", "你好", "Hello")])
        self.old_root = tr.ROOT
        tr.ROOT = self.root
        self.args = ["--game-dir", str(self.tg), "--backup-root", str(self.d / "bk"), "--work-root", str(self.d / "wk")]

    def tearDown(self):
        tr.ROOT = self.old_root
        shutil.rmtree(self.d, ignore_errors=True)

    def _manifests(self, tg, en):
        def m(rel, data):
            return {"schema": 1, "version": V, "files": {rel: {"format": "f4_container", "sha256": tr.digest(data), "size": len(data)}}}
        (self.root / "versions" / V / "manifest.json").write_text(json.dumps(m(TG_REL, tg)))
        (self.root / "versions" / V / "engine-f4-source-manifest.json").write_text(json.dumps(m(EN_REL, en)))

    def run_cmd(self, cmd):
        out = io.StringIO()
        with redirect_stdout(out):
            rc = pi.main([cmd, *self.args])
        return rc, out.getvalue()

    def text(self, base, rel):
        return codec.decode(( base / rel).read_bytes()).decode("utf-16")


class PlayerInstallTests(ClientRepoCase):
    def test_unknown_client_version_refused(self):
        (self.tg / TG_REL).write_bytes(codec.encode(ini_bytes(("A", "完全不同"))))
        (self.en / EN_REL).write_bytes(codec.encode(ini_bytes(("Z", "不同"))))
        rc, out = self.run_cmd("install")
        self.assertEqual(rc, 1)
        self.assertIn("not supported yet", out)
        self.assertFalse((self.d / "bk").exists())

    def test_patched_file_is_skipped_and_the_rest_installed(self):
        patched = codec.encode(ini_bytes(("Z", "不同")))
        (self.en / EN_REL).write_bytes(patched)
        extra = self.tg / "Config" / "DefaultNewInPatch.ini"
        extra.write_bytes(codec.encode(ini_bytes(("N", "新"))))
        rc, out = self.run_cmd("install")
        self.assertEqual(rc, 0, out)
        self.assertIn("Engine/" + EN_REL, out)
        self.assertIn("English installed: 1 files", out)
        self.assertIn("A=Hello", self.text(self.tg, TG_REL))
        self.assertEqual((self.en / EN_REL).read_bytes(), patched)
        rc, out = self.run_cmd("update")
        self.assertIn("up to date", out)
        self.assertEqual(self.run_cmd("uninstall")[0], 0)
        self.assertEqual((self.tg / TG_REL).read_bytes(), self.tg_orig)
        self.assertEqual((self.en / EN_REL).read_bytes(), patched)

    def test_install_update_with_new_batch_and_uninstall(self):
        rc, out = self.run_cmd("install")
        self.assertEqual(rc, 0, out)
        self.assertIn("English installed: 2 files", out)
        self.assertNotIn("{", out)
        self.assertIn("Building: 100% (6/6)", out)   # progress lines (not a console, so no \r bar)
        self.assertNotIn("\r", out)
        t = self.text(self.tg, TG_REL)
        self.assertIn("A=Hello", t)
        self.assertIn("B=再见", t)
        state = json.loads((self.d / "bk" / pi.STATE_NAME).read_text())
        self.assertEqual(state["version"], V)
        self.assertEqual(state["incoming"]["count"], 1)
        self.assertIn("commit", state)
        # same inputs: up to date
        rc, out = self.run_cmd("update")
        self.assertEqual(rc, 0)
        self.assertIn("up to date", out)
        rc, out = self.run_cmd("install")
        self.assertIn("already installed", out)
        # owner adds an incoming batch; install (which downloads new translations itself) updates too
        write_incoming(self.root, "two", [("B", "再见", "Goodbye")])
        rc, out = self.run_cmd("install")
        self.assertEqual(rc, 0, out)
        t = self.text(self.tg, TG_REL)
        self.assertIn("A=Hello", t)
        self.assertIn("B=Goodbye", t)
        state = json.loads((self.d / "bk" / pi.STATE_NAME).read_text())
        self.assertEqual(state["incoming"]["count"], 2)
        rc, out = self.run_cmd("uninstall")
        self.assertEqual(rc, 0, out)
        self.assertEqual((self.tg / TG_REL).read_bytes(), self.tg_orig)
        self.assertEqual((self.en / EN_REL).read_bytes(), self.en_orig)
        rc, out = self.run_cmd("uninstall")
        self.assertIn("Nothing to undo", out)

    def test_patch_after_install_keeps_the_other_files_english(self):
        self.assertEqual(self.run_cmd("install")[0], 0)
        patched = codec.encode(ini_bytes(("A", "游戏更新")))
        (self.tg / TG_REL).write_bytes(patched)
        english = (self.en / EN_REL).read_bytes()
        self.assertNotEqual(english, self.en_orig)
        # same translations: nothing to do; newer translations: installed around the patched file
        rc, out = self.run_cmd("update")
        self.assertEqual(rc, 0, out)
        self.assertIn("up to date", out)
        write_incoming(self.root, "two", [("B", "再见", "Goodbye")])
        rc, out = self.run_cmd("update")
        self.assertEqual(rc, 0, out)
        self.assertIn(TG_REL, out)
        self.assertEqual((self.tg / TG_REL).read_bytes(), patched)
        self.assertEqual((self.en / EN_REL).read_bytes(), english)
        # once the repo supports the patched file it is translated too
        self._manifests(patched, self.en_orig)
        write_incoming(self.root, "three", [("A", "游戏更新", "Game update")])
        rc, out = self.run_cmd("update")
        self.assertEqual(rc, 0, out)
        self.assertIn("A=Game update", self.text(self.tg, TG_REL))
        self.assertEqual(self.run_cmd("uninstall")[0], 0)
        self.assertEqual((self.tg / TG_REL).read_bytes(), patched)
        self.assertEqual((self.en / EN_REL).read_bytes(), self.en_orig)

    def test_files_put_back_to_the_original_are_translated_again(self):
        for cmd in ("update", "install"):
            with self.subTest(cmd):
                self.assertEqual(self.run_cmd(cmd)[0], 0)
                (self.tg / TG_REL).write_bytes(self.tg_orig)
                rc, out = self.run_cmd(cmd)
                self.assertEqual(rc, 0, out)
                self.assertIn("A=Hello", self.text(self.tg, TG_REL))
                self.assertIn("Nothing to do", self.run_cmd(cmd)[1])

    def test_records_of_another_game_folder_are_left_alone(self):
        """A second game whose release text equals one of our files is not the game those records are about."""
        bk = self.d / "bk"
        same = codec.encode(ini_bytes(("Z", "OK")))
        other = codec.encode(ini_bytes(("A", "Hello")))
        for part, files in (("Engine", {EN_REL: same}), ("TGame", {TG_REL: other})):
            d = bk / part / "20260101T000000Z"
            d.mkdir(parents=True)
            (d / "install-log.json").write_text(json.dumps({"schema": 1, "version": V, "state": "installed", "files": {
                rel: {"installed_sha256": tr.digest(data), "original_sha256": "0" * 64} for rel, data in files.items()}}))
        (self.root / "versions" / V / "cookedpc-release.json").write_text(json.dumps(
            {"schema": 1, "version": V, "files": {"Engine": {EN_REL: tr.digest(same)}}}))
        (self.en / EN_REL).write_bytes(same)
        before = {p: p.read_bytes() for p in bk.rglob("*") if p.is_file()}
        out = io.StringIO()
        with redirect_stdout(out):
            pi.take_over(self.tg, self.d / "own", bk, False)
        self.assertEqual(out.getvalue(), "")
        self.assertEqual({p: p.read_bytes() for p in bk.rglob("*") if p.is_file()}, before)
        (self.tg / TG_REL).write_bytes(other)
        self.assertTrue(pi.is_for_game(self.tg, bk))

    def test_copy_in_the_game_folder_has_its_own_backups_and_takes_over(self):
        old_env = os.environ.get("LOCALAPPDATA")
        os.environ["LOCALAPPDATA"] = str(self.d / "appdata")
        self.addCleanup(lambda: os.environ.update(LOCALAPPDATA=old_env) if old_env is not None else os.environ.pop("LOCALAPPDATA"))
        self.args = ["--game-dir", str(self.tg)]
        shared = self.d / "appdata" / "NiZhanTranslation" / "backups"
        self.assertEqual(self.run_cmd("install")[0], 0)      # a separate download of this repo
        self.assertTrue((shared / pi.STATE_NAME).is_file())
        english = self.client / "_english"
        shutil.copytree(self.root, english / "translation", symlinks=True)
        (english / "python").mkdir()
        (english / "python" / "python.exe").write_bytes(b"")
        tr.ROOT = english / "translation"
        rc, out = self.run_cmd("install")
        self.assertEqual(rc, 0, out)
        self.assertIn("Replacing it", out)
        self.assertIn("English installed: 2 files", out)
        self.assertEqual(json.loads((shared / pi.STATE_NAME).read_text())["state"], "uninstalled")
        self.assertTrue((english / "backups" / pi.STATE_NAME).is_file())
        self.assertIn("Nothing to do", self.run_cmd("install")[1])
        self.assertEqual(self.run_cmd("uninstall")[0], 0)
        self.assertEqual((self.tg / TG_REL).read_bytes(), self.tg_orig)
        self.assertEqual((self.en / EN_REL).read_bytes(), self.en_orig)

    def test_other_game_version_keeps_the_installed_files(self):
        self.assertEqual(self.run_cmd("install")[0], 0)
        new = [codec.encode(ini_bytes(("A", x))) for x in ("甲", "乙")]
        (self.tg / TG_REL).write_bytes(new[0])
        (self.en / EN_REL).write_bytes(new[1])
        rc, out = self.run_cmd("update")
        self.assertEqual(rc, 1)
        self.assertIn("not supported yet", out)
        self.assertEqual((self.tg / TG_REL).read_bytes(), new[0])


if __name__ == "__main__":
    unittest.main()
