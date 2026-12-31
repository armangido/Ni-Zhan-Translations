"""The results screen's mode and map line: the prefix on SetOwnerInfo, run on a small AVM1 stand-in."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import end_score_gfx  # noqa: E402


def run(code, owner):
    """Execute the actions the prefix uses, with ObjOwner in register 1."""
    stack, variables, p = [], {}, 0
    while p < len(code):
        op, p = code[p], p + 1
        data = b""
        if op >= 0x80:
            length = struct.unpack_from("<H", code, p)[0]
            data, p = code[p + 2:p + 2 + length], p + 2 + length
        if op == 0x96:
            q = 0
            while q < len(data):
                kind, q = data[q], q + 1
                if kind == 0:
                    end = data.index(b"\0", q)
                    stack.append(data[q:end].decode("utf-8"))
                    q = end + 1
                elif kind == 4:
                    assert data[q] == 1
                    stack.append(owner)
                    q += 1
                else:
                    assert kind == 7, kind
                    stack.append(struct.unpack_from("<i", data, q)[0])
                    q += 4
        elif op == 0x1C:
            stack.append(variables[stack.pop()])
        elif op in (0x1D, 0x3C):
            value = stack.pop()
            variables[stack.pop()] = value
        elif op == 0x42:
            stack.append([stack.pop() for _ in range(stack.pop())])
        elif op == 0x4E:
            key, holder = stack.pop(), stack.pop()
            stack.append(len(holder) if key == "length" else holder[key])
        elif op == 0x4F:
            value, key, holder = stack.pop(), stack.pop(), stack.pop()
            holder[key] = value
        elif op == 0x52:
            name, holder, args = stack.pop(), stack.pop(), [stack.pop() for _ in range(stack.pop())]
            stack.append(holder.split(args[0]) if name == "split" else args[0].join(holder))
        elif op == 0x47:
            right, left = stack.pop(), stack.pop()
            stack.append(left + right)
        elif op == 0x48:
            right, left = stack.pop(), stack.pop()
            stack.append(left < right)
        elif op == 0x12:
            stack.append(not stack.pop())
        elif op == 0x9D:
            if stack.pop():
                p += struct.unpack_from("<h", data)[0]
        elif op == 0x99:
            p += struct.unpack_from("<h", data)[0]
        else:
            raise AssertionError("opcode %#x" % op)
    assert not stack, stack


class PrefixTests(unittest.TestCase):
    def test_mode_and_map_are_swapped_and_the_rest_stays(self):
        owner = {"ModeInfo": "塔防战  Hero  联盟大厦"}
        pairs = [("联盟大厦", "Alliance Mansion"), ("塔防战", "Tower Def."), ("大厦", "Tower")]
        run(end_score_gfx.prefix(pairs), owner)
        self.assertEqual(owner["ModeInfo"], "Tower Def.  Hero  Alliance Mansion")

    def test_the_real_table_fits_one_function(self):
        names = dict(end_score_gfx.names())
        self.assertIn("塔防战", names)
        self.assertIn("联盟大厦", names)
        for _header, length, _sha in end_score_gfx.FUNCTIONS:
            self.assertLess(len(end_score_gfx.prefix()) + length, 0xFFFF)
        owner = {"ModeInfo": "塔防战 Hero 联盟大厦"}
        run(end_score_gfx.prefix(), owner)
        self.assertEqual(owner["ModeInfo"], "%s Hero %s" % (names["塔防战"], names["联盟大厦"]))


if __name__ == "__main__":
    unittest.main()
