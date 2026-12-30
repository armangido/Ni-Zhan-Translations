"""Settings window (SystemSettings movie): wider key labels, drawn Chinese labels swapped for text, short words."""
import json
import struct
import sys
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx_readonly  # noqa: E402
import gfx_writer  # noqa: E402
import label_width  # noqa: E402
import ui_install  # noqa: E402


def edit_text(cid, rect, text, align):
    flags = 0x8D31  # HasText ReadOnly HasTextColor HasFont / HasLayout NoSelect UseOutlines
    layout = bytes([align]) + bytes(6) + (40).to_bytes(2, "little")
    return (cid.to_bytes(2, "little") + gfx_writer.rect_bytes(rect) + flags.to_bytes(2, "big") + (7).to_bytes(2, "little")
            + (400).to_bytes(2, "little") + b"\x9a\xd0\xff\xff" + layout + b"\0" + text.encode() + b"\0")


def static_text(cid, glyphs, tx=0):
    """DefineText: identity matrix plus a translation, one record in font 7 at 20 px, 16-bit glyph indices."""
    bits = "0" + "0" + format(16, "05b") + format(tx & 0xFFFF, "016b") + format(0, "016b")
    bits += "0" * (-len(bits) % 8)
    matrix = int(bits, 2).to_bytes(len(bits) // 8, "big")
    rec = bytes([0x8F]) + (7).to_bytes(2, "little") + b"\x9a\xd0\xff" + (0).to_bytes(2, "little") + (360).to_bytes(2, "little")
    rec += (400).to_bytes(2, "little") + bytes([len(glyphs)])
    g = "".join(format(x, "016b") + format(400, "016b") for x in glyphs)
    rec += int(g, 2).to_bytes(len(g) // 8, "big")
    return cid.to_bytes(2, "little") + gfx_writer.rect_bytes([47, 1363, -19, 410]) + matrix + bytes([16, 16]) + rec + b"\0"


def movie(*tags):
    body = gfx_writer.rect_bytes([0, 38400, 0, 21600]) + b"\x00\x18\x01\x00"
    for code, payload in tags:
        body += gfx_writer.tag_bytes(code, payload, False)
    body += b"\0\0"
    return b"FWS\x0a" + struct.pack("<I", len(body) + 8) + body


def fields(data):
    out = {}
    for _, tag, p in gfx_readonly.nested_tags(data):
        if tag == 37:
            rect, _ = gfx_writer.read_rect(p, 2)
            out[int.from_bytes(p[:2], "little")] = (rect, gfx_readonly.edit_text(p).initial_text)
    return out


class RectTests(unittest.TestCase):
    def test_rect_round_trips_negative_values(self):
        for vals in ([0, 0, 0, 0], [-40, 990, -19, 410], [-4000, 4662, -17, 5012]):
            with self.subTest(vals=vals):
                raw = gfx_writer.rect_bytes(vals)
                self.assertEqual(gfx_writer.read_rect(raw, 0), (vals, len(raw)))


class FieldWidthTests(unittest.TestCase):
    def translate(self, widths):
        t = ui_install.make_translate({"跳跃": "Jump", "雷达": "Radar"}).for_movie("SystemSettings")
        t.widths = widths
        return t

    def test_right_aligned_label_grows_left_and_keeps_its_right_edge(self):
        data = movie((37, edit_text(406, [-40, 1030, -40, 500], "跳跃", 1)))
        new, ed = gfx_writer.edit_movie(data, self.translate({"跳跃": [53.5, 70]}))
        rect, text = fields(new)[406]
        self.assertEqual(text, "Jump")
        self.assertEqual(rect, [1030 - 1400, 1030, -40, 500])
        self.assertEqual(ed.resized, [("跳跃", 53.5, 70)])

    def test_left_aligned_or_already_wide_labels_stay(self):
        data = movie((37, edit_text(505, [-40, 870, -40, 500], "跳跃", 0)),
                     (37, edit_text(292, [-40, 2000, -40, 500], "雷达", 1)))
        new, ed = gfx_writer.edit_movie(data, self.translate({"跳跃": [43.5, 70], "雷达": [102, 80]}))
        got = fields(new)
        self.assertEqual(got[505], ([-40, 870, -40, 500], "Jump"))
        self.assertEqual(got[292], ([-40, 2000, -40, 500], "Radar"))
        self.assertEqual(ed.resized, [])

    def test_only_settings_labels_are_widened(self):
        widths = ui_install.field_width_overrides()
        self.assertEqual(set(widths), {"SystemSettings"})
        for source, (measured, px) in widths["SystemSettings"].items():
            with self.subTest(source=source):
                self.assertTrue(gfx_writer.gfx_has_han(source))
                self.assertTrue(measured < px <= 200)

    def test_old_ui_layout_is_left_alone(self):
        # TGUI_Movies has the same movie with narrower boxes; only the measured layout grows.
        data = movie((37, edit_text(406, [-40, 740, -40, 500], "跳跃", 1)))
        new, ed = gfx_writer.edit_movie(data, self.translate({"跳跃": [53.5, 70]}))
        self.assertEqual(fields(new)[406], ([-40, 740, -40, 500], "Jump"))
        self.assertEqual(ed.resized, [])
        self.assertEqual(ui_install.make_translate({}).for_movie("ShopRoom").widths, {})


class StaticTextTests(unittest.TestCase):
    def test_drawn_label_becomes_an_english_field_with_the_same_id(self):
        glyphs = [4966, 5874, 18601, 16254, 6383]
        data = movie((11, static_text(397, glyphs)), (11, static_text(399, [1, 2])))
        t = ui_install.make_translate({}).for_movie("SystemSettings")
        new, ed = gfx_writer.edit_movie(data, t)
        got = fields(new)
        self.assertEqual(set(got), {397})                    # the unlisted static text is untouched
        rect, text = got[397]
        self.assertEqual(text, ui_install.static_text_overrides()["SystemSettings"][" ".join(map(str, glyphs))]["english"])
        self.assertEqual(rect[1], 1363 + 40)                  # right edge where the glyphs ended
        self.assertEqual(rect[1] - 40 - rect[0], 118 * 20)
        self.assertIn(("DefineText", "快捷键调整", text), ed.done)
        tags = [t for _, t, _ in gfx_readonly.nested_tags(new)]
        self.assertEqual(tags.count(11), 1)
        again, _ = gfx_writer.edit_movie(new, lambda s: None)
        self.assertEqual(again, new)

    def test_translation_moves_the_field_with_the_text_matrix(self):
        data = movie((11, static_text(260, [1280, 3892, 26], tx=600)))
        new, _ = gfx_writer.edit_movie(data, ui_install.make_translate({}).for_movie("SystemSettings"))
        rect, text = fields(new)[260]
        self.assertEqual(text, "Message:")
        self.assertEqual(rect[1], 1363 + 600 + 40)

    def test_static_entries_are_ascii_and_match_their_glyph_count(self):
        for key, row in ui_install.static_text_overrides()["SystemSettings"].items():
            with self.subTest(source=row["source"]):
                self.assertEqual(len(key.split()), len(row["source"]))
                self.assertTrue(row["english"].isascii())
                # 20 px font: the English fits the new field with room to spare
                self.assertLessEqual(label_width.width_units(row["english"]) * 20 / 100, row["width"] * 0.85)
                self.assertTrue(60 <= row["width"] <= 200)


class ParagraphTests(unittest.TestCase):
    def test_mode_descriptions_wrap_from_the_drawn_left_edge(self):
        rows = ui_install.static_text_overrides()["ModeGuide"]
        self.assertEqual(len(rows), 3)
        for key, row in rows.items():
            with self.subTest(source=row["source"]):
                glyphs = [int(g) for g in key.split()]
                self.assertEqual(len(glyphs), len(row["source"]))
                self.assertTrue(row["english"].isascii())
                # 18 px bold SimHei is 9 px a letter: whole words still fit the four lines
                self.assertLessEqual(len(textwrap.wrap(row["english"], row["width"] // 9)), row["lines"])
                data = movie((11, static_text(358, glyphs)))
                new, ed = gfx_writer.edit_movie(data, ui_install.make_translate({}).for_movie("ModeGuide"))
                rect, text = fields(new)[358]
                self.assertEqual(text, row["english"])
                self.assertEqual(rect[1] - rect[0], row["width"] * 20 + 80)
                self.assertGreaterEqual(rect[3] - rect[2], row["lines"] * 360)
                self.assertEqual(len(ed.done), 1)


class SettingsWordingTests(unittest.TestCase):
    def setUp(self):
        self.t = ui_install.make_translate().for_movie("SystemSettings")

    def test_volume_slider_labels_use_the_short_movie_words(self):
        html = ('<p align="center"><font face="$simhei_bold" size="60" color="#ffffff" letterSpacing="0.000000" '
                'kerning="1"><b>整体音量</b></font></p>')
        self.assertEqual(self.t(html), html.replace("整体音量", "Master"))
        self.assertEqual(self.t(html.replace("整体音量", "背景音乐")), html.replace("整体音量", "Music"))
        catalog = ui_install.make_translate()(html)
        self.assertNotIn("Master<", catalog or "")

    def test_cut_off_settings_words(self):
        for source, english in (("问题反馈", "Report"), ("衰减", "Dn"), ("增加", "Up"), ("鼠标平滑", "Smooth"),
                                ("技能冷却时显示", "On Cooldown"), ("鼠标前滚", "Whl Up")):
            with self.subTest(source=source):
                self.assertEqual(self.t(source), english)
        self.assertNotEqual(ui_install.make_translate()("问题反馈"), "Report")


class PinPageTests(unittest.TestCase):
    """PIN page of Settings and the PIN dialogs it opens (SecondPassword), owner screenshot 2026-12-24."""

    def test_pin_buttons_are_short(self):
        t = ui_install.make_translate().for_movie("SystemSettings")
        for source, english in (("取消二级密码", "Disable PIN"), ("修改二级密码", "Change PIN"),
                                ("强行解除二级密码", "Force Remove PIN"), ("开启二级密码", "Enable PIN")):
            with self.subTest(source=source):
                self.assertEqual(t(source), english)
                self.assertLessEqual(label_width.width_units(english), label_width.width_units("Forcibly remove the"))  # shown whole in the owner's screenshot

    def test_pin_notes_fit_their_lines(self):
        t = ui_install.make_translate().for_movie("SystemSettings")
        one_line = {"以上敏感操作在该账号登录期间只需要成功认证1次，后则不需要再次认证。": 690,
                    "温馨提示：强行解除二级密码会在 7天 后自动生效。": 535 / 22 * 20 * 0.85}
        for source, width in one_line.items():
            with self.subTest(source=source):
                self.assertLessEqual(label_width.width_units(t(source)) * 20 / 100, width * 0.85)
        self.assertEqual(t("强行解除二级密码剩余时间: <font color='#68e6d6'>"), "PIN removal in: <font color='#68e6d6'>")

    def test_pin_dialog_titles_and_locks_use_the_movie_words(self):
        t = ui_install.make_translate().for_movie("SecondPassword")
        html = ('<p align="left"><font face="$simhei_bold" size="28" color="#9ad0ff" letterSpacing="0.000000" '
                'kerning="1"><b>修改二级密码</b></font></p>')
        self.assertEqual(t(html), html.replace("修改二级密码", "Change PIN"))
        self.assertEqual(t(html.replace("修改二级密码", "开启神兵安全锁")), html.replace("修改二级密码", "Divine Arms"))


if __name__ == "__main__":
    unittest.main()


class FieldBoxTests(unittest.TestCase):
    """ui-field-box.json: the Depot cards' red not-tradable label moves off the time-left line."""

    def test_untradable_label_gets_its_new_box_and_right_alignment(self):
        import struct as _s
        import gfx_writer
        # DefineEditText 139 as in v155 AvatarRoom: 104 px wide, left-aligned, red, initial text 不可交易
        rect = gfx_writer.rect_bytes([-40, 2040, -40, 374])
        body = (_s.pack("<H", 139) + rect + bytes.fromhex("ed214e004001ff0000ff00000000000000280000")
                + "不可交易".encode() + b"\0")
        translate = ui_install.make_translate({}).for_movie("AvatarRoom")
        ed = gfx_writer.Edits()
        out = gfx_writer.edit_text_payload(body, translate, ed, True)
        vals, at = gfx_writer.read_rect(out, 2)
        row = ui_install.field_box_overrides()["AvatarRoom"]["不可交易"]
        self.assertEqual(vals, [int(round(v * 20)) for v in row["box"]])
        self.assertEqual(out[at + 2 + 2 + 2 + 4], 1)            # layout align: right
        self.assertTrue(out.endswith(b"No Trade\0"))
        self.assertLessEqual(len("No Trade") * 8, row["box"][1] - row["box"][0])   # 16 px font, half-width Latin

    def test_other_widths_are_left_alone(self):
        import struct as _s
        import gfx_writer
        rect = gfx_writer.rect_bytes([-40, 3000, -40, 374])
        body = (_s.pack("<H", 9) + rect + bytes.fromhex("ed214e004001ff0000ff00000000000000280000")
                + "不可交易".encode() + b"\0")
        translate = ui_install.make_translate({}).for_movie("AvatarRoom")
        ed = gfx_writer.Edits()
        out = gfx_writer.edit_text_payload(body, translate, ed, True)
        self.assertEqual(gfx_writer.read_rect(out, 2)[0], [-40, 3000, -40, 374])
