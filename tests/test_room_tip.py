"""The Headshots Only tip: its orange words move to the empty lines of the English text."""
import json
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import gfx_writer  # noqa: E402
import room_settings_gfx as rooms  # noqa: E402


def field(cid, width_px, height_px, text):
    rect = gfx_writer.rect_bytes([-40, width_px * 20 - 40, -40, height_px * 20 - 40])
    return gfx_writer.tag_bytes(37, struct.pack("<H", cid) + rect + (0xAD00).to_bytes(2, "big")
                                + struct.pack("<HH", 2, 400) + b"\0" + text.encode("utf-8") + b"\0", True)


def place(depth, cid, move, scale=None):
    twips = (round(move[0] * 20), round(move[1] * 20))
    return gfx_writer.tag_bytes(26, b"\x06" + struct.pack("<HH", depth, cid) + rooms._matrix_bytes(scale, twips),
                                False)


def movie(body=rooms.TIP_BODY):
    """The tip's sprite with the placements of the v155 MultiPlayerRoom movie."""
    box = (round(10.183 * 65536), round(0.923 * 65536))
    short = (round(6.001 * 65536), box[1])
    inside = (place(3, 2208, (27.05, 90.5)) + place(4, 2211, (62, 112), box) + place(6, 2211, (342, 112), short)
              + place(8, 2212, (37, 114.4)) + place(9, 2213, (326.95, 113.8)) + struct.pack("<H", 0))
    # elsewhere in the movie: a rotated item (matrix with a rotate part), which must not be read
    rotated = gfx_writer.tag_bytes(26, b"\x06" + struct.pack("<HH", 1, 5) + b"\x40\x00", False)
    tags = (field(2208, 400, 117, body) + field(2212, 165, 25, "Headshots Only") + field(2213, 100, 25, "headshots")
            + gfx_writer.tag_bytes(39, struct.pack("<HH", 2214, 1) + inside, True)
            + gfx_writer.tag_bytes(39, struct.pack("<HH", 90, 1) + rotated + struct.pack("<H", 0), True)
            + struct.pack("<H", 0))
    head = b"GFX\x0a" + bytes(4) + gfx_writer.rect_bytes([0, 100, 0, 100]) + bytes(4)
    out = bytearray(head + tags)
    struct.pack_into("<I", out, 4, len(out))
    return bytes(out)


def placements(data):
    for code, _h, start, end, _l in gfx_writer.split_tags(data, rooms._start(data), len(data)):
        if code == 39:
            sprite = data[start:end]
            return {struct.unpack_from("<H", sprite, s + 1)[0]: (struct.unpack_from("<H", sprite, s + 3)[0],
                    rooms._read_matrix(sprite[s + 5:e]))
                    for c, _h2, s, e, _l2 in gfx_writer.split_tags(sprite, 4, len(sprite)) if c == 26}


class RoomTipTests(unittest.TestCase):
    def test_words_sit_centred_on_the_empty_lines(self):
        out = rooms.patch_tip(movie())
        self.assertEqual(struct.unpack_from("<I", out, 4)[0], len(out))
        at = {depth: (cid, scale, (x / 20, y / 20)) for depth, (cid, (scale, (x, y))) in placements(out).items()}
        rects = {}
        for code, _h, start, end, _l in gfx_writer.split_tags(out, rooms._start(out), len(out)):
            if code == 37:
                cid, rect, _text = rooms._field(out[start:end])
                rects[cid] = [v / 20 for v in rect]
        centre = 27.05 + 198
        for depth, box, line_y in ((8, 4, 114.4), (9, 6, 114.4 + 2 * 23.9)):
            cid, _scale, (x, y) = at[depth]
            self.assertAlmostEqual(x + (rects[cid][0] + rects[cid][1]) / 2, centre, delta=0.1)
            self.assertAlmostEqual(y, line_y, delta=0.1)
            _cid, scale, (bx, by) = at[box]
            self.assertAlmostEqual(bx + 11 * scale[0] / 65536 / 2, centre, delta=0.1)
            self.assertAlmostEqual(by, line_y - 2.4, delta=0.1)

    def test_a_second_run_and_other_text_change_nothing(self):
        other = movie(body="Some other tip")
        self.assertEqual(rooms.patch_tip(other), other)
        once = rooms.patch_tip(movie())
        self.assertEqual(rooms.patch_tip(once), once)

    def test_text_matches_the_shipped_translation(self):
        gfx = json.loads((ROOT / "overrides" / "ui-gfx.json").read_text(encoding="utf-8"))
        self.assertIn(rooms.TIP_BODY, gfx.values())
        self.assertEqual({gfx["“爆头模式”"], gfx["“爆头”"]}, set(rooms.TIP_WORDS))
        lines = rooms.TIP_BODY.split("\r")
        for line, _box, _field in rooms.TIP_WORDS.values():
            self.assertEqual(lines[line], "")


if __name__ == "__main__":
    unittest.main()
