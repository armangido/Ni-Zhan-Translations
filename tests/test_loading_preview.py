import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import loading_preview as lp  # noqa: E402


class OriginalLookupTests(unittest.TestCase):
    def test_game_file_then_installer_backup(self):
        td = Path(tempfile.mkdtemp())
        game, backup = td / "TGame", td / "backups" / "Loading"
        rel = "CookedPC/UI/Maps/HUD_Map_X.upk"
        orig = b"original package"
        (game / rel).parent.mkdir(parents=True)
        (game / rel).write_bytes(orig)
        want = hashlib.sha256(orig).hexdigest()
        self.assertEqual(lp.original_bytes(game, rel, want, backup), (orig, "game"))
        (game / rel).write_bytes(b"english package")          # installed: original only in the backup
        self.assertEqual(lp.original_bytes(game, rel, want, backup), (None, None))
        stamp = backup / "20261221T000000Z"
        (stamp / "original" / rel).parent.mkdir(parents=True)
        (stamp / "original" / rel).write_bytes(orig)
        (stamp / "install-log.json").write_text(json.dumps({"state": "installed", "files": {}}))
        self.assertEqual(lp.original_bytes(game, rel, want, backup), (orig, "backup"))


class PageTests(unittest.TestCase):
    def test_page_lists_maps_and_escapes(self):
        res = [{"map": "Maya_3", "title": "The Altar", "pictures": [
                    {"export": "LoadingWord_Maya_3", "size": "512x128", "zh": "a_zh.png", "en": "a_en.png"}], "error": None},
               {"map": "Bad<1>", "title": "", "pictures": [], "error": "nothing patched: <x>"}]
        out = lp.page(res)
        self.assertIn("2 maps", out)
        self.assertIn('src="a_zh.png"', out)
        self.assertIn('src="a_en.png"', out)
        self.assertIn("The Altar", out)
        self.assertIn("Bad&lt;1&gt;", out)
        self.assertNotIn("<x>", out)
        self.assertIn("max-width:100%", out)


if __name__ == "__main__":
    unittest.main()
