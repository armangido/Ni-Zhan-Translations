import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import name_plates  # noqa: E402
import ui_install  # noqa: E402

class NamePlates(unittest.TestCase):
    def setUp(self):
        self.data = name_plates.table()

    def test_titles_are_short_ascii(self):
        for card, english in self.data["plates"].items():
            self.assertTrue(card.isdigit() and english.isascii() and 0 < len(english) <= 24, (card, english))
        self.assertEqual(self.data["plates"]["11030"], "Brass Emblem")
        self.assertEqual(self.data["plates"]["11038"], "Eternal Legend")

    def test_package_is_listed_for_the_installer(self):
        files = ui_install.tr.load(ui_install.manifest_path("v155"))["files"]
        self.assertIn(self.data["package"], files)


if __name__ == "__main__":
    unittest.main()
