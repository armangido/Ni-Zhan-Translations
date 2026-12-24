import hashlib
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import create_room_gfx as room
import label_width
import quick_game_gfx as quick
from formats import ini


def run(code, variables):
    """Just enough AVM1 to execute the prefix."""
    stack, pc = [], 0
    while pc < len(code):
        op = code[pc]
        pc += 1
        data = b""
        if op >= 0x80:
            size = struct.unpack_from("<H", code, pc)[0]
            data = code[pc + 2:pc + 2 + size]
            pc += 2 + size
        if op == 0x96:
            i = 0
            while i < len(data):
                if data[i] == 0:
                    end = data.index(0, i + 1)
                    stack.append(data[i + 1:end].decode())
                    i = end + 1
                else:
                    stack.append(struct.unpack_from("<i", data, i + 1)[0])
                    i += 5
        elif op == 0x1C:
            stack.append(variables.get(stack.pop()))
        elif op in (0x1D, 0x3C):
            value = stack.pop()
            variables[stack.pop()] = value
        elif op == 0x43:
            pairs = [(stack.pop(), stack.pop()) for _ in range(stack.pop())]
            stack.append({key: value for value, key in pairs})
        elif op == 0x4E:
            key, target = stack.pop(), stack.pop()
            if key == "length":
                stack.append(None if target is None else len(target))
            elif isinstance(target, list):
                stack.append(target[key] if 0 <= key < len(target) else None)
            else:
                stack.append(None if target is None else target.get(key))
        elif op == 0x4F:
            value, key, target = stack.pop(), stack.pop(), stack.pop()
            target[key] = value
        elif op == 0x52:
            name, target = stack.pop(), stack.pop()
            args = [stack.pop() for _ in range(stack.pop())]
            stack.append(target.split(args[0]) if name == "split" else args[0].join(target))
        elif op == 0x48:
            b, a = stack.pop(), stack.pop()
            stack.append(None if a is None or b is None else a < b)
        elif op == 0x66:
            b, a = stack.pop(), stack.pop()
            stack.append(type(a) is type(b) and a == b)
        elif op == 0x12:
            stack.append(not stack.pop())
        elif op == 0x44:
            stack.append("string" if isinstance(stack.pop(), str) else "other")
        elif op == 0x50:
            stack.append(stack.pop() + 1)
        elif op == 0x9D:
            if stack.pop():
                pc += struct.unpack("<h", data)[0]
        elif op == 0x99:
            pc += struct.unpack("<h", data)[0]
        else:
            raise AssertionError("unknown action %#x" % op)
    return variables


class QuickMenuTests(unittest.TestCase):
    def test_prefix_translates_rows_maps_and_submenu(self):
        state = run(quick.prefix(), {
            "SubModeArr": ["僵尸猎场", "特殊战", "新爆破"],
            "SubMaps": ["影溯·大都会(Normal)", "生死瞬间", "暗月荒镇(普通)"],
            "Three_level_Maps": [["研究中心", "英雄路", "飞雪谷"], [], ["新海滨小镇(All)", "not listed"]],
            "Mode": "团队战",
            "Map": "新大马士革",
        })
        modes, maps = room.mode_labels(), room.map_labels()
        self.assertEqual(state["SubModeArr"], [modes["僵尸猎场"], "Special", modes["新爆破"]])
        self.assertEqual(state["SubMaps"], ["%s(N)" % maps["影溯·大都会"], maps["生死瞬间"],
                                            "%s(N)" % maps["暗月荒镇"]])
        self.assertEqual(state["Three_level_Maps"],
                         [[maps[n] for n in ("研究中心", "英雄路", "飞雪谷")], [],
                          [maps["新海滨小镇"] + "(All)", "not listed"]])
        self.assertEqual((state["Mode"], state["Map"]), (modes["团队战"], maps["新大马士革"]))

    def test_missing_values_are_left_alone(self):
        state = run(quick.prefix(), {"SubModeArr": [3, None], "Mode": None})
        self.assertEqual(state["SubModeArr"], [3, None])
        self.assertIsNone(state["Mode"])

    def test_every_name_in_the_menu_table_is_english_and_fits(self):
        table = quick.labels()
        for source in list(room.mode_labels()) + list(room.map_labels()):
            self.assertFalse(ini.HAN.search(table[source]), source)
        # 16px text: the mode column is about 6.5 em, the map column about 9.4 em with its tag.
        for source in room.mode_labels():
            self.assertLessEqual(label_width.width_units(table[source]), 700, source)
        for source in room.map_labels():
            self.assertLessEqual(label_width.width_units(table[source] + "(N)"), 940, source)

    def test_patch_extends_the_update_function_once(self):
        body = b"\x17" * 9
        header = b"UpdateQuickGameUI\0" + struct.pack("<HH", 0, len(body))
        code = b"\x9b" + struct.pack("<H", len(header)) + header + body + b"\0"
        hashes = {hashlib.sha256(body).hexdigest()}
        new = quick.patch_actions(code, len(body), hashes)
        self.assertEqual(new[-len(body) - 1:-1], body)
        self.assertIn(quick.prefix(), new)
        with self.assertRaises(ValueError):
            quick.patch_actions(new, len(body), hashes)

    def test_text_fields_shrink_without_moving_anything(self):
        html = b'<font size="18">x</font>\0'
        field = struct.pack("<H", 1) + b"\x00" + struct.pack(">H", 0x8100) + struct.pack("<HH", 3, 360) + html
        body = b"\x00" + struct.pack("<HH", 0x1800, 1) + struct.pack("<HI", (37 << 6) | 63, len(field)) + field
        data = b"GFX\x08" + struct.pack("<I", 8 + len(body) + 2) + body + b"\0\0"
        new, count = quick.shrink_text(data)
        self.assertEqual((count, len(new)), (1, len(data)))
        self.assertIn(b'size="16"', new)
        self.assertIn(struct.pack("<HH", 3, 320), new)

    def test_installer_runs_it_for_the_new_lobby_package(self):
        self.assertEqual(quick.PATHS, ("CookedPC/UI/TGUI_Movies_NewUI.upk",))
        source = (ROOT / "tools/ui_install.py").read_text("utf-8")
        self.assertIn("quick_game_gfx.shrink_package", source)
        self.assertIn("quick_game_gfx.patch_package", source)


if __name__ == "__main__":
    unittest.main()
