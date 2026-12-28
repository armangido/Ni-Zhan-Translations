"""update.bat redoes only the pieces whose inputs or files changed."""
import ast
import json
import shutil
import unittest
from pathlib import Path
from unittest import mock

from test_player_install import REPO, TG_REL, ClientRepoCase, V, pi, write_incoming

TOOLS = REPO / "tools"


class Kept(ClientRepoCase):
    def setUp(self):
        super().setUp()
        # a private copy, so a test may change it
        (self.root / "overrides").unlink()
        shutil.copytree(self.shared / "overrides", self.root / "overrides")
        self.assertEqual(self.run_cmd("install")[0], 0)

    def change(self, rel):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes((p.read_bytes() if p.is_file() else b"{}") + b"\n")

    def update(self, *extra):
        with mock.patch.object(pi, "build", wraps=pi.build) as build:
            self.args += extra
            rc, out = self.run_cmd("update")
            del self.args[len(self.args) - len(extra):]
        self.assertEqual(rc, 0, out)
        self.assertIn("A=Hello", self.text(self.tg, TG_REL))
        return build.called, out

    def test_picture_only_change_keeps_the_text(self):
        english = (self.tg / TG_REL).read_bytes()
        self.change("overrides/description-cards.json")
        built, out = self.update()
        self.assertFalse(built, out)
        self.assertIn("so kept: game text, UI packages, script labels.", out)
        self.assertIn("Redoing: in-game pictures.", out)
        self.assertEqual((self.tg / TG_REL).read_bytes(), english)
        self.assertIn("Nothing to do", self.run_cmd("update")[1])

    def test_new_translations_rebuild_the_text(self):
        write_incoming(self.root, "two", [("B", "再见", "Goodbye")])
        built, out = self.update()
        self.assertTrue(built, out)
        self.assertIn("B=Goodbye", self.text(self.tg, TG_REL))

    def test_unlisted_file_and_restored_game_file_rebuild(self):
        self.change("overrides/something-new.json")
        self.assertTrue(self.update()[0])
        (self.tg / TG_REL).write_bytes(self.tg_orig)
        self.assertTrue(self.update()[0])

    def test_force_redoes_everything(self):
        built, out = self.update("--force")
        self.assertTrue(built, out)
        self.assertNotIn("so kept", out)


def imported(name):
    tree = ast.parse((TOOLS / (name + ".py")).read_text(encoding="utf-8"))
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            out |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module:
            out.add(n.module.split(".")[0])
    return {m for m in out if (TOOLS / (m + ".py")).is_file()}


class OnlyLists(unittest.TestCase):
    """A file listed as read by one piece must really be out of reach of the others."""
    ROOTS = {"text": ("nzqq_tr", "export_f4_localizations", "pack_private_f4", "incoming", "release_text"),
             "ui": ("ui_install",), "pictures": ("scoreboard_texture",), "script": ("script_strings",)}

    def closure(self, piece):
        seen, todo = set(), list(self.ROOTS[piece])
        while todo:
            m = todo.pop()
            if m not in seen:
                seen.add(m)
                if m != "scoreboard_texture" or piece == "pictures":   # others only borrow its caption_font
                    todo += imported(m)
        return seen

    def test_listed_files_exist(self):
        for names in pi.ONLY.values():
            for rel in names:
                self.assertTrue((REPO / rel).is_file(), rel)

    def test_no_other_piece_uses_them(self):
        for owner, names in pi.ONLY.items():
            for other in pi.PIECES:
                if other == owner:
                    continue
                modules = self.closure(other)
                if other != "pictures":
                    modules = modules - {"scoreboard_texture"}
                else:
                    modules = modules - {"ui_texture_captions"}   # only its _blocks helper is used, not its table
                source = "".join((TOOLS / (m + ".py")).read_text(encoding="utf-8") for m in modules)
                for rel in names:
                    if rel.startswith("tools/"):
                        self.assertNotIn(Path(rel).stem, modules, "%s is also used by %s" % (rel, other))
                    else:
                        name = Path(rel).name
                        self.assertFalse(name in source, "%s is also read by %s" % (rel, other))


if __name__ == "__main__":
    unittest.main()
