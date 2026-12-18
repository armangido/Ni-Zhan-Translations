import hashlib
import json
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import create_room_gfx as gfx
import ui_install
from formats import create_room as room, ini

HAN = ini.HAN


class MapListTests(unittest.TestCase):
    def test_map_labels_come_from_the_table(self):
        table = json.loads(gfx.MODE_TABLE.read_text("utf-8"))
        self.assertEqual(set(gfx.MAP_LABELS) >= set(table["maps"]), True)
        for source, english in table["maps"].items():
            self.assertEqual(gfx.MAP_LABELS[source], table["short_labels"]["maps"].get(source, english))
        self.assertFalse(HAN.search((ROOT / "tools/create_room_gfx.py").read_text("utf-8")))

    def test_every_tgmapmapping_name_has_a_label(self):
        # Five MapName values from DefaultEngine.ini TGMapMappings shown in the owner's screenshots.
        for name in ("星海虫影", "钢铁森林", "天际城", "装配中心", "祭坛"):
            self.assertIn(name, gfx.MAP_LABELS)
            self.assertFalse(HAN.search(gfx.MAP_LABELS[name]))

    def test_prefix_is_one_lookup_table_and_fits_an_action(self):
        prefix = gfx.setter_prefix(gfx.MAP_ARRAY, gfx.MAP_LABELS)
        self.assertLess(len(prefix) + gfx.BODY_LENGTH, 0xFFFF)
        self.assertIn(gfx.INIT_OBJECT, prefix)
        for source, label in list(gfx.MAP_LABELS.items())[:20]:
            self.assertIn(source.encode() + b"\0\0" + label.encode() + b"\0", prefix)

    def test_top_level_functions_refuse_top_level_branches(self):
        func = b"\x9b" + struct.pack("<H", 6) + b"f\0\0\0" + struct.pack("<H", 1) + b"\x17"
        self.assertEqual(gfx.top_level_functions(func), [0])
        with self.assertRaises(ValueError):
            gfx.top_level_functions(func + b"\x99\x02\x00\x00\x00")


class DefaultRoomNameTests(unittest.TestCase):
    def test_default_room_names_translate_by_source_hash(self):
        source = "集结防守！生存的大考验！"
        raw = f"[{room.HELP_SECTION}]\r\n8193DefaultName = {source}\r\n4098DefaultName = \r\n"
        result, edits = room.replace(room.HELP_FILE, raw)
        self.assertEqual(edits, 1)
        self.assertIn("8193DefaultName = Rally and Defend! Survive!\r\n", result)
        table = room.help_translations()
        self.assertEqual(table["8193DefaultName"]["source_sha256"], hashlib.sha256(source.encode()).hexdigest())
        changed = raw.replace(source, "集结防守！")
        self.assertEqual(room.replace(room.HELP_FILE, changed), (changed, 0))

    def test_spectator_counts_drop_the_suffix(self):
        line = 'TGObserverCountMappings = (PlayerCounts=("2人","8人","14人"),CountValues=(2,8,14))\r\n'
        result, edits = room.replace(room.ENGINE, "[UTGame.TGOnlineLogic]\r\n" + line)
        self.assertEqual(edits, 3)
        self.assertIn('PlayerCounts=("2","8","14")', result)


class MovieShortLabelTests(unittest.TestCase):
    def test_movie_labels_apply_only_in_their_movie(self):
        movies = ui_install.movie_overrides()
        translate = ui_install.make_translate({"军衔": "Rank"})
        self.assertEqual(translate("军衔"), "Rank")
        self.assertEqual(translate.for_movie("GeneralPlayerList")("军衔"), movies["GeneralPlayerList"]["军衔"])
        self.assertEqual(translate.for_movie("PersonalMatch")("军衔"), "Rank")
        self.assertEqual(translate.for_movie("GeneralPlayerList").label("军衔"), movies["GeneralPlayerList"]["军衔"])

    def test_movie_labels_are_short_english(self):
        for movie, table in ui_install.movie_overrides().items():
            for source, english in table.items():
                with self.subTest(movie=movie, source=source):
                    self.assertTrue(ini.valid(source, english))
                    self.assertLess(len(english), len(source) * 2 + 1)


if __name__ == "__main__":
    unittest.main()
