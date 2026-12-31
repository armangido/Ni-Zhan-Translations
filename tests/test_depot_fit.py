import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import depot_fit_gfx as fit
import gfx_writer as gfx
import label_width
import ui_install


def field(cid, size, html):
    rect = gfx.rect_bytes([-40, 6800, -40, 400])
    flags = struct.pack(">H", 0x8100 | 0x0200)          # text, font id, html
    body = struct.pack("<H", cid) + rect + flags + struct.pack("<HH", 1, size * 20) + b"\0" + html + b"\0"
    return gfx.tag_bytes(37, body, False)


def sprite(cid, child, name):
    place = bytes([0x22]) + struct.pack("<HH", 1, child) + name + b"\0"
    body = struct.pack("<HH", cid, 1) + gfx.tag_bytes(26, place, False) + gfx.tag_bytes(0, b"", False)
    return gfx.tag_bytes(39, body, False)


def movie(*tags):
    body = gfx.rect_bytes([0, 100, 0, 100]) + b"\0\x1e\x01\0" + b"".join(tags) + gfx.tag_bytes(0, b"", False)
    return b"GFX\x09" + struct.pack("<I", 8 + len(body)) + body


class DepotFitTests(unittest.TestCase):
    def test_only_the_named_field_gets_smaller_and_taller(self):
        export = struct.pack("<HH", 1, 2) + b"ItemTip_Library\0"
        source = movie(field(1, 24, b'<font size="24">x</font>'), field(3, 24, b"other"),
                       sprite(2, 1, b"WeaponName"), gfx.tag_bytes(56, export, False))
        out, done = fit.fit_movie(source, fit.FITS["NewLibrary"])
        self.assertEqual(done, ["ItemTip_Library.WeaponName"])
        self.assertEqual(struct.unpack_from("<I", out, 4)[0], len(out))
        self.assertIn(b'size="18"', out)
        self.assertIn(field(3, 24, b"other"), out)
        first = gfx.split_tags(out, gfx._rect_end(out, 8) + 4, len(out))[0]
        rect, _ = gfx.read_rect(out[first[2]:first[3]], 2)
        self.assertEqual(rect[3] - rect[2], 50 * 20)

    def test_a_field_of_another_size_is_left_alone(self):
        export = struct.pack("<HH", 1, 2) + b"LabelSetName\0"
        source = movie(field(1, 14, b"x"), sprite(2, 1, b"textField"), gfx.tag_bytes(56, export, False))
        self.assertEqual(fit.fit_movie(source, fit.FITS["AvatarRoom"]), (source, []))

    def test_store_card_names_get_smaller(self):
        export = struct.pack("<HH", 1, 2) + b"LabelName\0"
        source = movie(field(1, 18, b'<font size="18">x</font>'), sprite(2, 1, b"Name"), gfx.tag_bytes(56, export, False))
        out, done = fit.fit_movie(source, fit.FITS["ShopRoom"])
        self.assertEqual(done, ["LabelName.Name"])
        self.assertIn(b'size="14"', out)
        first = gfx.split_tags(out, gfx._rect_end(out, 8) + 4, len(out))[0]
        payload = out[first[2]:first[3]]
        rect, at = gfx.read_rect(payload, 2)
        self.assertEqual(rect[3] - rect[2], 34 * 20)
        self.assertEqual(int.from_bytes(payload[at:at + 2], "big") & 0x6000, 0x6000)   # wraps
        # The old UI's Store keeps its own size.
        old_ui = movie(field(1, 16, b"x"), sprite(2, 1, b"Name"), gfx.tag_bytes(56, export, False))
        self.assertEqual(fit.fit_movie(old_ui, fit.FITS["ShopRoom"]), (old_ui, []))

    def test_card_buttons_are_short(self):
        depot = ui_install.make_translate().for_movie("AvatarRoom")
        for source, english in (("部署", "Set"), ("镶嵌", "Gem"), ("魂匣", "Soul")):
            self.assertEqual(depot(source), english)
            self.assertLessEqual(label_width.width_units(english), label_width.width_units("Grow"))


if __name__ == "__main__":
    unittest.main()
