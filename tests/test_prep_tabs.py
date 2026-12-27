import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from formats import prep_tabs  # noqa: E402


class PrepTabs(unittest.TestCase):
    def test_only_listed_fields_in_their_section(self):
        text = ('[UTGame.TGATDGrowSystemData]\r\n.X=(ToolName="收割者",Other="收割者")\r\n'
                '; ToolName="收割者"\r\n[Else]\r\n.X=(ToolName="收割者")\r\n')
        new, count = prep_tabs.replace("Config/DefaultUI.ini", text)
        self.assertEqual(count, 1)
        self.assertEqual(new, text.replace('ToolName="收割者",', 'ToolName="Reaper",', 1))

    def test_other_files_are_left_alone(self):
        self.assertEqual(prep_tabs.replace("Config/DefaultGame.ini", "x"), ("x", 0))

    def test_english_is_ascii(self):
        for fields in prep_tabs.table()["fields"].values():
            for rows in fields.values():
                for english in rows.values():
                    self.assertTrue(english.isascii() and '"' not in english, english)


if __name__ == "__main__":
    unittest.main()
