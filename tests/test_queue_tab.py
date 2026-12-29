import hashlib
import json
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import channel_list_gfx as queue
import room_settings_gfx as rooms
import create_room_gfx as room
import gfx_readonly
import nzqq_tr as tr
import ui_install
from formats import ini

HAN = ini.HAN


def function(name, body, v2=True):
    if v2:
        header = name.encode() + b"\0" + struct.pack("<HBHH", 0, 5, 0x69, len(body))
        return b"\x8e" + struct.pack("<H", len(header)) + header + body
    header = name.encode() + b"\0" + struct.pack("<HH", 0, len(body))
    return b"\x9b" + struct.pack("<H", len(header)) + header + body


def tag(code, payload):
    return struct.pack("<HI", (code << 6) | 63, len(payload)) + payload


def movie(code):
    sprite = struct.pack("<HH", 7, 1) + tag(12, code) + b"\0\0"
    body = b"\x00" + struct.pack("<HH", 0x1800, 1) + tag(39, sprite) + b"\0\0"
    data = b"GFX\x08" + struct.pack("<I", 8 + len(body)) + body
    return data


BODIES = {"SetData": b"\x17" * 5, "SetModeData": b"\x17" * 6, "SetSubModeData": b"\x17" * 7, "SetMapData": b"\x17" * 8}


def setters():
    out = {}
    for name, (opcode, field, count, _length, _hashes) in queue.SETTERS.items():
        body = BODIES[name]
        out[name] = (opcode, field, count, len(body), {hashlib.sha256(body).hexdigest()})
    return out


def actions():
    return b"".join(function(name, body, name != "SetData") for name, body in BODIES.items()) + b"\0"


class QueueTabLabelTests(unittest.TestCase):
    def test_lists_use_the_map_and_mode_table(self):
        labels = queue.list_labels()
        for source, label in room.mode_labels().items():
            self.assertEqual(labels[source], label)
        for source, label in room.map_labels().items():
            self.assertEqual(labels[source], label)
        # The four Queue entries and four maps in the owner's screenshot.
        for name in ("时光流金", "僵尸猎场", "塔防战", "变异狂潮", "随机地图", "沙漠迷城流金", "樱之谷流金", "九州龙陵流金"):
            self.assertIn(name, labels)
            self.assertFalse(HAN.search(labels[name]), name)

    def test_category_titles_are_short_english(self):
        categories = queue.category_labels()
        for name in ("推荐玩法", "竞技玩法", "闯关玩法", "对抗玩法"):
            self.assertIn(name, categories)
        for source, english in categories.items():
            self.assertTrue(ini.valid(source, english))
            self.assertLessEqual(len(english), 8, source)

    def test_no_translation_text_in_the_tool(self):
        self.assertFalse(HAN.search((ROOT / "tools/channel_list_gfx.py").read_text("utf-8")))

    def test_prefix_holds_one_table_and_keeps_the_field(self):
        prefix = queue.item_prefix("ItemText", {"随机地图": "Random Map"})
        self.assertIn("随机地图".encode() + b"\0\0Random Map\0", prefix)
        self.assertIn(b"\0ItemText\0", prefix)
        self.assertIn(b"\0TempObjects\0", prefix)
        # ends with a jump back to the loop check, so the original body follows untouched
        self.assertEqual(prefix[-5], 0x99)
        self.assertLess(len(queue.item_prefix("ItemText", queue.list_labels())) + 168, 0xFFFF)


class QueueTabPatchTests(unittest.TestCase):
    def test_every_setter_gets_its_prefix_inside_a_sprite(self):
        data = movie(actions())
        new = queue.patch_movie(data, setters())
        self.assertEqual(struct.unpack_from("<I", new, 4)[0], len(new))
        tags = list(gfx_readonly.nested_tags(new))
        codes = [p for path, code, p in tags if code == 12]
        self.assertEqual(len(codes), 1)
        code = codes[0]
        lists, categories = queue.list_labels(), queue.category_labels()
        for name, body in BODIES.items():
            opcode, field, count = queue.SETTERS[name][:3]
            prefix = queue.item_prefix(field, categories if field == "Title" else lists, count)
            size_at, start = queue.function_header(code, name, opcode)
            self.assertEqual(struct.unpack_from("<H", code, size_at)[0], len(prefix) + len(body))
            self.assertEqual(code[start:start + len(prefix)], prefix)
            self.assertEqual(code[start + len(prefix):start + len(prefix) + len(body)], body)

    def test_category_prefix_counts_four_buttons(self):
        new = queue.patch_movie(movie(actions()), setters())
        code = [p for path, c, p in gfx_readonly.nested_tags(new) if c == 12][0]
        size_at, start = queue.function_header(code, "SetData", 0x9B)
        self.assertEqual(code[start:start + 40].count(b"\0_root\0"), 1)
        self.assertIn(queue.item_prefix("Title", queue.category_labels(), 4), code)

    def test_unknown_bytecode_is_refused(self):
        changed = dict(BODIES, SetMapData=b"\x17" * 8)
        data = movie(b"".join(function(n, b if n != "SetMapData" else b"\x12" * 8, n != "SetData")
                              for n, b in changed.items()) + b"\0")
        with self.assertRaises(ValueError):
            queue.patch_movie(data, setters())

    def test_patched_movie_is_not_patched_twice(self):
        new = queue.patch_movie(movie(actions()), setters())
        with self.assertRaises(ValueError):
            queue.patch_movie(new, setters())

    def test_installer_runs_it_for_the_new_lobby_package_only(self):
        self.assertEqual(queue.PATHS, ("CookedPC/UI/TGUI_Movies_NewUI.upk",))
        self.assertIn("channel_list_gfx.patch_package", (ROOT / "tools/ui_install.py").read_text("utf-8"))


class RoomSettingsTests(unittest.TestCase):
    def setters(self):
        out, bodies = {}, {}
        for i, (name, (opcode, array, kind, _length, _hashes)) in enumerate(rooms.SETTERS.items()):
            body = bytes([0x17]) * (3 + i)
            bodies[name] = body
            out[name] = (opcode, array, kind, len(body), {hashlib.sha256(body).hexdigest()})
        code = b"".join(function(n, b, rooms.SETTERS[n][0] == 0x8E) for n, b in bodies.items()) + b"\0"
        return out, bodies, code

    def test_lists_and_names_get_the_new_room_labels(self):
        self.assertEqual(rooms.labels("modes"), room.mode_labels())
        maps = rooms.labels("maps")
        self.assertEqual(maps["樱之谷流金"], room.map_labels()["樱之谷流金"])
        self.assertEqual(maps["随机地图"], "Random Map")
        # the names in the owner's room screenshot
        for name in ("刀锋乱舞", "躲猫猫", "变异狂潮", "钢铁战士", "变异战", "英雄对决", "僵尸猎杀", "机甲战", "机甲对战",
                     "机战风暴", "坦克战", "疯狂团队战"):
            self.assertFalse(HAN.search(rooms.labels("modes")[name]), name)

    def test_every_setter_gets_its_prefix(self):
        setters, bodies, code = self.setters()
        new = rooms.patch_movie(movie(code), setters)
        patched = [p for path, c, p in gfx_readonly.nested_tags(new) if c == 12][0]
        for name, body in bodies.items():
            prefix = rooms.prefix_for(name)
            size_at, start = queue.function_header(patched, name, rooms.SETTERS[name][0])
            self.assertEqual(struct.unpack_from("<H", patched, size_at)[0], len(prefix) + len(body))
            self.assertEqual(patched[start:start + len(prefix) + len(body)], prefix + body)
        with self.assertRaises(ValueError):
            rooms.patch_movie(new, setters)

    def test_talent_tab_label_is_swapped_on_the_argument(self):
        prefix = rooms.prefix_for("SetSkillModeData")
        self.assertIn("天赋".encode(), prefix)
        self.assertIn(b"\0BtnLabel\0\0Talent\0", prefix)
        # the branch skips exactly the assignment, so other labels reach the original body unchanged
        jump = prefix.index(b"\x9d\x02\x00")
        self.assertEqual(struct.unpack_from("<h", prefix, jump + 3)[0], len(prefix) - jump - 5)

    def test_talent_tab_text_fields_grow_evenly(self):
        writer = rooms.gfx
        field = struct.pack("<H", 9) + writer.rect_bytes(rooms.TAB_RECT) + b"\x00\x00Talents\0"
        other = struct.pack("<H", 10) + writer.rect_bytes([-40, 900, -40, 374]) + b"\x00\x00Talents\0"
        body = b"\x00" + struct.pack("<HH", 0x1800, 1) + tag(37, field) + tag(37, other) + b"\0\0"
        data = b"GFX\x08" + struct.pack("<I", 8 + len(body)) + body
        new = rooms.widen_talent_tab(data, fields=1)
        payloads = [p for _path, c, p in gfx_readonly.nested_tags(new) if c == 37]
        self.assertEqual(writer.read_rect(payloads[0], 2)[0], [-140, 920, -40, 374])
        self.assertEqual(payloads[1], other)
        self.assertEqual(struct.unpack_from("<I", new, 4)[0], len(new))
        with self.assertRaises(ValueError):
            rooms.widen_talent_tab(new, fields=1)

    def test_argument_prefix_rewrites_register_one(self):
        prefix = rooms.argument_prefix({"躲猫猫": "Hide and Seek"})
        self.assertIn("躲猫猫".encode() + b"\0\0Hide and Seek\0", prefix)
        self.assertIn(b"\x96\x02\x00\x04\x01", prefix)          # push r1
        self.assertTrue(prefix.endswith(b"\x87\x01\x00\x01\x17"))  # r1 = value; pop
        self.assertEqual(rooms.PATHS, ("CookedPC/UI/TGUI_Movies_NewUI.upk",))


class LobbyFitTests(unittest.TestCase):
    def test_room_buttons_are_short(self):
        reviewed = tr.load(ROOT / "glossary" / "v155-ui-reviewed-batch300.json")
        self.assertEqual(reviewed["MultiPlayerRoom.kickPlayer_btn.踢出玩家"], "MultiPlayerRoom.kickPlayer_btn.Kick")
        self.assertEqual(reviewed["MultiPlayerRoom.InviteFriend_btn.邀请玩家"], "MultiPlayerRoom.InviteFriend_btn.Invite")
        bindings = {row["key"]: row["english"] for row in tr.load(ROOT / "overrides" / "bindings.json")}
        self.assertLessEqual(len(bindings["PreMatchScoreName"]), 9)
        self.assertLessEqual(len(ui_install.movie_overrides()["Chat"]["招募"]), 5)

    def test_previous_match_button_is_short(self):
        movies = ui_install.movie_overrides()
        self.assertLessEqual(len(movies["ChannelList"]["上局战绩"]), 7)

    def test_quick_start_and_mode_description_fit(self):
        catalog = tr.load(ROOT / "glossary" / "catalog.json")
        self.assertLessEqual(len(catalog["快速开始(F3)"]), 13)
        self.assertIn("(F3)", catalog["快速开始(F3)"])
        line = catalog["时光流金，重温往昔之约。\\z大部分道具的增伤效果在此模式中不会生效。\\n"].split("\\z")[1]
        self.assertLessEqual(len(line.replace("\\n", "")), 47)

    def test_reconnect_popup_fits(self):
        # The popup line showed 41 characters before cutting off; the dots animate.
        catalog = tr.load(ROOT / "glossary" / "catalog.json")
        for dots in ("", ".", "..", "..."):
            english = catalog["网络断开，正在重新连接中，请稍候" + dots]
            self.assertLessEqual(len(english), 36)
            self.assertTrue(english.endswith("reconnecting" + dots))


if __name__ == "__main__":
    unittest.main()
