"""My Friends row button and the friend online/offline chat notices."""
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import gfx_writer  # noqa: E402
import nzqq_tr as tr  # noqa: E402
import ui_install  # noqa: E402
from formats import ini  # noqa: E402

REL = "Localization/CHT/TGameGfxUI.cht"
ROW = {"width": 40, "from_font": 14, "font": 12, "shift": -6}


def tag(code, payload):
    return gfx_writer.tag_bytes(code, payload, False)


def field(cid, width=40, font=14):
    flags = 0x8101  # HasText, HasFont, HasFontClass not set
    return (struct.pack("<H", cid) + gfx_writer.rect_bytes([-40, width * 20 - 40, -40, 374])
            + flags.to_bytes(2, "big") + struct.pack("<HH", 1, font * 20) + b"\0text\0")


def sprite(sid, *placed):
    body = b"".join(tag(26, bytes([0x02]) + struct.pack("<HH", depth + 1, cid)) for depth, cid in enumerate(placed))
    return struct.pack("<HH", sid, 1) + body + tag(0, b"")


def export(**names):
    return struct.pack("<H", len(names)) + b"".join(
        struct.pack("<H", cid) + name.encode() + b"\0" for name, cid in names.items())


class SymbolTextTests(unittest.TestCase):
    def setUp(self):
        self.data = (tag(37, field(5)) + tag(37, field(6)) + tag(39, sprite(9, 5, 6)) + tag(39, sprite(10, 6))
                     + tag(56, export(ButtonMore=9)) + tag(0, b""))

    def test_only_fields_of_that_symbol_alone(self):
        self.assertEqual(gfx_writer.symbol_fields(self.data, 0, len(self.data), {"ButtonMore": ROW}), {5: ROW})

    def test_font_and_place_change_once(self):
        ed = gfx_writer.Edits()
        out = gfx_writer.reshape_field(field(5), ROW, ed)
        vals, end = gfx_writer.read_rect(out, 2)
        self.assertEqual((vals[0], vals[1]), (-160, 640))
        self.assertEqual(struct.unpack_from("<H", out, end + 4)[0], 240)
        self.assertEqual(gfx_writer.reshape_field(out, ROW, ed), out)      # no longer the measured field
        other = field(5, width=60)
        self.assertEqual(gfx_writer.reshape_field(other, ROW, ed), other)

    def test_friends_movie_carries_the_row(self):
        t = ui_install.make_translate().for_movie("GeneralPlayerList")
        self.assertEqual(t.symbols["ButtonMore"]["font"], 12)
        self.assertEqual(ui_install.make_translate().for_movie("Input").symbols, {})


class FriendNoticeTests(unittest.TestCase):
    def test_every_notice_piece_is_translated(self):
        _glossary, bindings = tr.dictionary()
        rows = {k: v for k, v in bindings.items() if k[0] == REL and ("FriendO" in k[2] or "TeammateOnline" in k[2]
                                                                     or k[2] == "FriendStatusMessageString")}
        self.assertEqual(len(rows), 3 * 6 + 3)
        for (_f, section, key, _n, source), english in rows.items():
            with self.subTest(section=section, key=key):
                self.assertTrue(ini.valid(source, english), english)


if __name__ == "__main__":
    unittest.main()
