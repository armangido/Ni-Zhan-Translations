import io
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import test_player_install as base  # sets up sys.path
import nzqq_f4_codec as codec
import nzqq_tr as tr
import release_text
import self_update as su

SHA = "a" * 40
FILES = {"install.bat": b"new", "update.bat": b"same", "tools/player_install.py": b"p", "tools/self_update.py": b"s",
         "versions/v1/manifest.json": b"{}", "glossary/a.json": b"[]"}


def make_zip(files, commit=SHA, top="repo-main/"):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.comment = commit.encode()
        for name, data in files.items():
            z.writestr(top + name, data)
    return out.getvalue()


class ZipUpdateTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        for rel, data in {"install.bat": b"old", "update.bat": b"same", "glossary/removed.json": b"x",
                          "game-dir.txt": b"C:\\NiZhan\\TGame", "no-ui.txt": b"", "local/mine.txt": b"m"}.items():
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.root / rel).write_bytes(data)

    def run_update(self, *answers):
        out = io.StringIO()
        with mock.patch.object(su, "fetch", side_effect=answers) as f, redirect_stdout(out):
            self.assertEqual(su.main(self.root), 0)
        return out.getvalue(), f.call_count

    def test_downloads_replaces_and_removes_but_keeps_player_files(self):
        self.run_update(SHA.encode(), make_zip(FILES))
        self.assertEqual((self.root / "install.bat").read_bytes(), b"new")
        self.assertFalse((self.root / "glossary/removed.json").exists())
        for rel in ("game-dir.txt", "no-ui.txt", "local/mine.txt"):
            self.assertTrue((self.root / rel).is_file(), rel)
        self.assertEqual((self.root / su.STAMP).read_text(), SHA)
        self.assertEqual(list(self.root.rglob("*.new")), [])

    def test_second_run_downloads_nothing(self):
        self.run_update(SHA.encode(), make_zip(FILES))
        out, calls = self.run_update(SHA.encode())
        self.assertEqual(calls, 1)
        self.assertIn("already have the newest", out)

    def test_works_when_github_does_not_tell_the_commit(self):
        self.run_update(su.UpdateError("limit"), make_zip(FILES))
        self.assertEqual((self.root / su.STAMP).read_text(), SHA)

    def test_bad_downloads_and_no_internet_change_nothing(self):
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        incomplete = {k: v for k, v in FILES.items() if k != "tools/player_install.py"}
        for bad in (su.UpdateError("no internet"), b"<html>", make_zip(FILES)[:-60], make_zip(incomplete),
                    make_zip({**FILES, "../evil.txt": b"e"}), make_zip({**FILES, "glossary/C:evil": b"e"})):
            out, _ = self.run_update(SHA.encode(), bad)
            self.assertIn("Using the version that is already on this PC", out)
            self.assertEqual({p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}, before)

    def test_git_clone_never_uses_the_zip(self):
        (self.root / ".git").mkdir()
        done = mock.Mock(returncode=0)
        with mock.patch.object(su.shutil, "which", return_value="git"), \
                mock.patch.object(su.subprocess, "run", return_value=done) as run:
            _, calls = self.run_update()
        self.assertEqual(calls, 0)
        self.assertEqual(run.call_args[0][0][-2:], ["pull", "--ff-only"])


class ReleaseTextTests(base.ClientRepoCase):
    def setUp(self):
        super().setUp()
        self.old = {"TGame": codec.encode(base.ini_bytes(("A", "Old hello"))),
                    "Engine": codec.encode(base.ini_bytes(("Z", "Old ok")))}
        (self.tg / base.TG_REL).write_bytes(self.old["TGame"])
        (self.en / base.EN_REL).write_bytes(self.old["Engine"])
        tr.save(self.root / "versions" / base.V / release_text.LIST, {
            "schema": 1, "originals_url": "u", "files": {"TGame": {base.TG_REL: tr.digest(self.old["TGame"])},
                                                         "Engine": {base.EN_REL: tr.digest(self.old["Engine"])}}})

    def install(self, data):
        with mock.patch.object(release_text.restore, "__defaults__", (mock.Mock(side_effect=[data]),)):
            return self.run_cmd("install")

    def pack(self, tg):
        return make_zip({"TGame/" + base.TG_REL: tg, "Engine/" + base.EN_REL: self.en_orig}, top="")

    def test_release_client_installs_and_uninstall_gives_the_chinese_originals(self):
        rc, out = self.install(self.pack(self.tg_orig))
        self.assertEqual(rc, 0, out)
        self.assertIn("A=Hello", self.text(self.tg, base.TG_REL))
        self.assertEqual(self.run_cmd("uninstall")[0], 0)
        self.assertEqual((self.tg / base.TG_REL).read_bytes(), self.tg_orig)

    def test_our_own_file_identical_to_the_release_stays_english(self):
        self.assertEqual(self.install(self.pack(self.tg_orig))[0], 0)
        p = self.root / "versions" / base.V / release_text.LIST
        info = tr.load(p)
        info["files"]["TGame"][base.TG_REL] = tr.filehash(self.tg / base.TG_REL)
        tr.save(p, info)
        rc, out = self.install(su.UpdateError("must not download"))
        self.assertEqual(rc, 0, out)
        self.assertIn("A=Hello", self.text(self.tg, base.TG_REL))

    def test_wrong_or_missing_originals_change_nothing(self):
        for bad in (self.pack(b"wrong"), b"<html>", su.UpdateError("no internet")):
            rc, out = self.install(bad)
            self.assertEqual(rc, 1)
            self.assertIn("Nothing was changed", out)
            self.assertEqual((self.tg / base.TG_REL).read_bytes(), self.old["TGame"])
            self.assertEqual((self.en / base.EN_REL).read_bytes(), self.old["Engine"])


if __name__ == "__main__":
    unittest.main()
