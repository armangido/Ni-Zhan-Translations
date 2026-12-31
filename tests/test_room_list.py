"""Custom Room list: the mode, map and status columns."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import create_room_gfx as cr  # noqa: E402
import player_install  # noqa: E402
import room_list_gfx as rooms  # noqa: E402


class RoomListTests(unittest.TestCase):
    def test_columns_use_the_shared_table_and_short_status_words(self):
        tables = dict(rooms.columns())
        self.assertEqual(tables["style"]["塔防战"], cr.mode_labels()["塔防战"])
        self.assertEqual(tables["map"]["联盟大厦"], cr.map_labels()["联盟大厦"])
        self.assertEqual(tables["status"]["可加入"], "Join")
        self.assertEqual(tables["status"]["Can be added"], "Join")
        for english in tables["status"].values():
            self.assertLessEqual(len(english), 7)

    def test_prefix_reads_each_column_from_the_movie_and_fits(self):
        prefix = rooms.prefix()
        for array, _labels in rooms.columns():
            self.assertIn(cr.push(array) + cr.GET_MEMBER, prefix)
        self.assertLess(len(prefix) + rooms.BODY_LENGTH, 0x10000)

    def test_installer_redoes_the_ui_piece_when_the_patch_changes(self):
        self.assertIn("tools/room_list_gfx.py", player_install.ONLY["ui"])

    def test_refuses_other_bytecode(self):
        body = b"\0" * rooms.BODY_LENGTH
        name = b"reSetRoomList\0\0\0\x3d\x29\0" + struct.pack("<H", len(body))
        code = b"\x8e" + struct.pack("<H", len(name)) + name + body
        with self.assertRaises(ValueError):
            rooms.cl.prefix_function(code, rooms.FUNCTION, 0x8E, rooms.BODY_LENGTH, rooms.BODY_SHA256S, rooms.prefix())


if __name__ == "__main__":
    unittest.main()
