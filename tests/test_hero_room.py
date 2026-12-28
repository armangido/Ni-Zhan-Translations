import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import create_room_gfx as gfx  # noqa: E402
from formats import create_room as room, ini  # noqa: E402


class HeroRoomTests(unittest.TestCase):
    def test_score_requirements_keep_their_tokens(self):
        table = json.loads(room.SCORE_FILE.read_text("utf-8"))
        for source, english in table.items():
            self.assertEqual(sorted(ini.TOKEN.findall(source.replace("<br>", ""))),
                             sorted(ini.TOKEN.findall(english.replace("<br>", ""))), source)
            self.assertFalse(ini.HAN.search(english) or '"' in english, english)

    def test_lines_are_replaced_only_in_localization(self):
        text = "[TGMatchTypeIntructions]\r\n  SuperHeroDefaultName = $ScoreValue$万以上高级英雄 $MapName$\r\n"
        changed, count = room.replace("Localization/CHT/UTGameUI.cht", text)
        self.assertEqual(count, 1)
        self.assertEqual(changed, text.replace("$ScoreValue$万以上高级英雄", "$ScoreValue$0k+ Hero+"))
        self.assertEqual(room.replace("Config/DefaultUI.ini", text), (text, 0))
        # The glossary may have translated the name word for word first.
        literal = text.replace("$ScoreValue$万以上高级英雄", "$ScoreValue$ ten thousand and above advanced heroes")
        self.assertEqual(room.replace("Localization/CHT/UTGameUI.cht", literal), (changed, 1))

    def test_default_room_name_fits_the_box(self):
        # The field holds 30 characters.
        for label in gfx.MAP_LABELS.values():
            self.assertLessEqual(len("400k+ Hero+ " + label), 30, label)


if __name__ == "__main__":
    unittest.main()
