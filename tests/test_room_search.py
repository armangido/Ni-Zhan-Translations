"""Room search window, Random Map picker, chat tags and narrow talent / filter labels."""
import json
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import channel_list_gfx as queue  # noqa: E402
import create_room_gfx as cr  # noqa: E402
import find_room_gfx as find  # noqa: E402
import gfx_writer  # noqa: E402
import ui_install  # noqa: E402
import ue3_texture_write as writer  # noqa: E402
from formats import chat_tags, create_room  # noqa: E402


def field(flags, height_px, text, width_px=69.6):
    """A DefineEditText payload: id, rect, flags, font id, height, variable name, text."""
    rect = gfx_writer.rect_bytes([-40, -40 + int(round(width_px * 20)), -40, 376])
    return (struct.pack("<H", 1) + rect + flags.to_bytes(2, "big") + struct.pack("<HH", 2, height_px * 20)
            + b"\0" + text.encode("utf-8") + b"\0")


class DropdownTests(unittest.TestCase):
    def test_lists_use_the_map_and_mode_table_and_any(self):
        self.assertEqual(find.labels("maps")["不限"], "Any")
        self.assertEqual(find.labels("maps")["暗月荒镇"], cr.map_labels()["暗月荒镇"])
        self.assertEqual(find.labels("modes")["新爆破"], cr.mode_labels()["新爆破"])

    def test_each_setter_gets_a_prefix_that_fits(self):
        for name, (_op, _array, _kind, length, _hashes) in find.SETTERS.items():
            self.assertLess(len(find.prefix_for(name)) + length, 0x10000, name)

    def test_picker_names_fit_the_cards(self):
        labels = queue.picker_labels()
        self.assertEqual(labels["时光流金"], "Golden Time")
        for source in ("沙漠迷城流金", "樱之谷流金", "九州龙陵流金", "捧月沟流金"):
            self.assertLessEqual(len(labels[source]), queue.PICKER_MAX, source)
        self.assertLess(len(queue.picker_prefix(labels)) + queue.PICKER_LENGTH, 0x10000)


class NarrowLabelTests(unittest.TestCase):
    def test_talent_name_wraps_on_two_lines(self):
        translate = ui_install.make_translate({"天赋名称": "Talent"}).for_movie("AvatarRoom")
        ed = gfx_writer.Edits()
        out = gfx_writer.edit_text_payload(field(0x8100, 15, "天赋名称"), translate, ed, True)
        vals, end = gfx_writer.read_rect(out, 2)
        self.assertEqual((vals[1] - vals[0], vals[3] - vals[2]), (1600, 680))
        self.assertEqual(int.from_bytes(out[end:end + 2], "big"), 0x8100 | 0x6000)
        self.assertEqual(struct.unpack_from("<H", out, end + 4)[0], 240)

    def test_other_widths_keep_their_box(self):
        translate = ui_install.make_translate({"天赋名称": "Talent"}).for_movie("AvatarRoom")
        source = field(0x8100, 15, "天赋名称", width_px=99)
        out = gfx_writer.edit_text_payload(source, translate, gfx_writer.Edits(), True)
        self.assertEqual(gfx_writer.read_rect(out, 2)[0], gfx_writer.read_rect(source, 2)[0])

    def test_filter_labels_shrink(self):
        translate = ui_install.make_translate({}).for_movie("findRoomList")
        out = gfx_writer.edit_text_payload(field(0x8100, 20, "模式"), translate, gfx_writer.Edits(), True)
        _vals, end = gfx_writer.read_rect(out, 2)
        self.assertEqual(struct.unpack_from("<H", out, end + 4)[0], 320)


class ConfigTests(unittest.TestCase):
    def test_chat_tags_change_only_in_the_chat_manager(self):
        text = ('[UTGame.TGOnlineChatManager]\r\n.ChatTypes=[系统]\r\n'
                '.ChatTypeInfoArray=(Channel=CHAT_LOBBY, ChannelName="[大厅]", ChannelTextColor="#FFFFFF")\r\n'
                '[Other.Section]\r\n.ChatTypes=[系统]\r\n')
        out, n = chat_tags.replace(chat_tags.FILE, text)
        self.assertEqual(n, 2)
        self.assertIn('.ChatTypes=[System]\r\n.ChatTypeInfoArray=(Channel=CHAT_LOBBY, ChannelName="[Lobby]"', out)
        self.assertTrue(out.endswith(".ChatTypes=[系统]\r\n"))
        self.assertEqual(chat_tags.replace("Config/DefaultGame.ini", text), (text, 0))

    def test_prep_tabs_are_translated(self):
        line = ('[UTGame.TGOnlineLocalPlayerData]\nTGResearchMenuArray = (nBindType = 0, MenuValueArray = (9,10),'
                'MenuNameArray =("猎场","宠物觉醒"))\n')
        out, n = create_room.replace(create_room.COMMON, line)
        self.assertEqual(n, 2)
        self.assertIn('MenuNameArray =("Hunt","Pets"))', out)


class PictureTests(unittest.TestCase):
    def test_uncompressed_pictures_are_written_blue_first(self):
        self.assertEqual(writer.encode("PF_A8R8G8B8", 1, 1, bytes((1, 2, 3, 4))), bytes((3, 2, 1, 4)))


if __name__ == "__main__":
    unittest.main()
