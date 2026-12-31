import json
import os
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import help_menu_gfx as h  # noqa: E402
import gfx_writer as gfx  # noqa: E402

HTML = '<p align="left"><font face="$simhei" size="14" color="#ffffff" letterSpacing="0.000000" kerning="1">%s</font></p>'


def tag(code, payload):
    return gfx.tag_bytes(code, payload, False)


def edit_text(cid, char, width=17):
    flags = 0x8000 | 0x0002 | 0x0100 | 0x0008  # text, HTML, font, read-only
    rect = h.write_rect((-40, (width - 2) * 20, -40, 340))
    return struct.pack("<H", cid) + rect + flags.to_bytes(2, "big") + struct.pack("<HH", 1, 280) + b"\0" + \
        (HTML % char).encode("utf-8") + b"\0"


def matrix(x, y):
    nb = max(abs(int(x * 20)).bit_length(), abs(int(y * 20)).bit_length()) + 1
    acc, count = 0, 2  # no scale, no rotate
    acc = (acc << 5) | nb
    count += 5
    for v in (int(x * 20), int(y * 20)):
        acc = (acc << nb) | (v & ((1 << nb) - 1))
        count += nb
    pad = (-count) % 8
    return (acc << pad).to_bytes((count + pad) // 8, "big")


def place(depth, cid, x, y):
    return tag(26, bytes([0x06]) + struct.pack("<HH", depth, cid) + matrix(x, y))


def movie(rows, shared=False):
    """rows: [(y, [(x, char), ...]), ...] placed in one sprite (id 900)."""
    defs, places, cid = b"", b"", 100
    for y, chars in rows:
        for x, ch in chars:
            defs += tag(37, edit_text(cid, ch))
            places += place(cid, cid, x, y)
            if shared:
                places += place(cid + 1000, cid, x, y + 200)
            cid += 1
    sprite = struct.pack("<HH", 900, 1) + places + tag(1, b"") + tag(0, b"")
    body = defs + tag(39, sprite) + tag(1, b"") + tag(0, b"")
    head = b"GFX" + bytes([8]) + b"\0\0\0\0" + h.write_rect((0, 20480, 0, 15360)) + b"\0\x18\x01\0"
    data = head + body
    return data[:4] + struct.pack("<I", len(data)) + data[8:]


def row(y, x0, text, pitch=13):
    return (y, [(x0 + i * pitch, c) for i, c in enumerate(text)])


TABLE = {"静走": "Walk Quietly", "在移动中按shift，不会发出声音，但移动速度减慢": "Press Shift while moving: silent but slower"}


class HelpMenuTests(unittest.TestCase):
    def test_rect_roundtrip(self):
        for vals in ((0, 340, -40, 380), (-40, 6800, -40, 380), (0, 0, 0, 0)):
            self.assertEqual(h.read_rect(h.write_rect(vals), 0)[0], vals)

    def test_line_goes_into_its_first_box(self):
        m = movie([row(100, 301, "静走"), row(100, 624, "在移动中按shift，不会发出声音，但移动速度减慢")])
        payloads, done = h.plan(m, TABLE)
        self.assertEqual({d["source"] for d in done}, set(TABLE))
        new = h.rewrite(m, payloads)
        fields, places = h.scan(new)
        texts = {cid: h.html_text(t) for cid, (_p, t, _r) in fields.items()}
        self.assertEqual(texts[100], "Walk Quietly")
        self.assertEqual(texts[101], "")
        self.assertEqual(texts[102], TABLE["在移动中按shift，不会发出声音，但移动速度减慢"])
        self.assertTrue(all(texts[c] == "" for c in range(103, 100 + len(fields))))
        # the label box reaches the description column, the description to the end of its line
        label = fields[100][2]
        self.assertGreater((label[1] - label[0]) / 20, 250)
        self.assertLess(-2 + (label[1] - label[0]) / 20 + 301, 624)
        self.assertEqual(h.plan(new, TABLE)[0], {})

    def test_unknown_and_latin_lines_are_left_alone(self):
        m = movie([row(100, 301, "未知"), row(140, 301, "B")])
        self.assertEqual(h.plan(m, TABLE)[0], {})

    def test_boxes_placed_twice_are_left_alone(self):
        m = movie([row(100, 301, "静走")], shared=True)
        self.assertEqual(h.plan(m, TABLE)[0], {})

    def test_label_and_description_with_a_narrow_gap_are_split(self):
        m = movie([row(100, 140, "静走在移动中按shift，不会发出声音，但移动速度减慢", pitch=14)])
        payloads, done = h.plan(m, TABLE)
        self.assertEqual(sorted(d["source"] for d in done), sorted(TABLE))

    def test_wrapped_paragraph_is_one_line(self):
        text = "胜利目标：率先达成指定的阵营击杀数，或在指定的时间内完成更多的阵营击杀数。"
        table = {text: "Goal: reach the team kill target first, or have more team kills when time runs out."}
        m = movie([row(209, 85, text[:34], pitch=14), row(226, 155, text[34:], pitch=14)])
        payloads, done = h.plan(m, table)
        self.assertEqual(len(done), 1)
        self.assertEqual(done[0]["rows"], 2)


class HelpMenuDataTests(unittest.TestCase):
    def test_lines_are_short_english(self):
        lines = h.lines()
        self.assertGreaterEqual(len(lines), 21)
        for source, english in lines.items():
            with self.subTest(source=source):
                self.assertTrue(h.HAN.search(source))
                self.assertFalse(h.HAN.search(english))
                self.assertNotIn("<", english)
                # labels fit the narrow 1024x768 item column (about 160 px at size 14),
                # descriptions the description column (about 330 px)
                limit = 22 if len(source) <= 10 else (46 if len(source) < 30 else 92)
                self.assertLessEqual(len(english), limit)

    def test_v155_help_menu_lines_are_known(self):
        game = os.environ.get("NZ_V155_GAME")
        if not game:
            self.skipTest("v155 game required")
        table = h.lines()
        for rel in h.PATHS:
            raw = (Path(game) / rel).read_bytes()
            new, done = h.patch_package(raw, table)
            self.assertGreaterEqual(len(done), 60, rel)
            for export, payload, length, start, count in h.movies(new):
                fields, places = h.scan(payload[start:start + count])
                left = [b["text"] for b in h.find_lines(fields, places) if h.HAN.search(b["text"])]
                self.assertEqual(left, [], rel)


class HelpMenuInstallTests(unittest.TestCase):
    def test_help_lines_run_before_the_glossary_on_both_lobby_packages(self):
        from unittest.mock import patch
        import ui_install
        calls = []
        with patch.object(ui_install.help_menu_gfx, "patch_package", lambda raw: (raw + b"h", [])), \
                patch.object(ui_install.ui_package, "patch_package", lambda raw, tr: (calls.append(raw) or raw, [])), \
                patch.object(ui_install.create_room_gfx, "patch_package", lambda raw: raw), \
                patch.object(ui_install.channel_list_gfx, "patch_package", lambda raw: raw), \
                patch.object(ui_install.quick_game_gfx, "patch_package", lambda raw: raw), \
                patch.object(ui_install.quick_game_gfx, "shrink_package", lambda raw: raw), \
                patch.object(ui_install.room_settings_gfx, "patch_package", lambda raw: raw), \
                patch.object(ui_install.profile_gfx, "patch_package", lambda raw, rel: raw), \
                patch.object(ui_install.find_room_gfx, "patch_package", lambda raw: raw), \
                patch.object(ui_install.room_list_gfx, "patch_package", lambda raw: raw), \
                patch.object(ui_install.end_score_gfx, "patch_package", lambda raw: raw), \
                patch.object(ui_install.depot_fit_gfx, "patch_package", lambda raw, report=None: raw), \
                patch.object(ui_install.ui_texture_captions, "patch_package", lambda raw, rel, report=None: raw):
            for rel in h.PATHS:
                self.assertEqual(ui_install.patch_ui_package(b"x", None, "v155", rel)[0], b"xh")
            self.assertEqual(ui_install.patch_ui_package(b"x", None, "v155", "CookedPC/UI/ShopRoom.upk")[0], b"x")
        self.assertEqual(calls, [b"xh", b"xh", b"x"])


if __name__ == "__main__":
    unittest.main()
