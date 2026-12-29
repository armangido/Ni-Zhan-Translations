"""The list setters' prefix, run on a small AVM1 stand-in: it must change the game's own array, not a copy."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import create_room_gfx as cr  # noqa: E402


def run(code, variables):
    """Execute the few actions the prefix uses.  Returns the variables it can see afterwards."""
    stack, p = [], 0
    while p < len(code):
        op = code[p]
        p += 1
        data = b""
        if op >= 0x80:
            length = struct.unpack_from("<H", code, p)[0]
            data = code[p + 2:p + 2 + length]
            p += 2 + length
        if op == 0x96:
            q = 0
            while q < len(data):
                kind = data[q]
                q += 1
                if kind == 0:
                    end = data.index(b"\0", q)
                    stack.append(data[q:end].decode("utf-8"))
                    q = end + 1
                else:
                    assert kind == 7, kind
                    stack.append(struct.unpack_from("<i", data, q)[0])
                    q += 4
        elif op == 0x1C:
            stack.append(variables[stack.pop()])
        elif op in (0x1D, 0x3C):
            value = stack.pop()
            variables[stack.pop()] = value
        elif op == 0x4E:
            key, owner = stack.pop(), stack.pop()
            if key == "length":
                stack.append(len(owner))
            elif isinstance(owner, dict):
                stack.append(owner.get(key))
            else:
                stack.append(owner[key])
        elif op == 0x4F:
            value, key, owner = stack.pop(), stack.pop(), stack.pop()
            owner[key] = value
        elif op == 0x43:
            table = {}
            for _ in range(stack.pop()):
                value, key = stack.pop(), stack.pop()
                table[key] = value
            stack.append(table)
        elif op == 0x48:
            right, left = stack.pop(), stack.pop()
            stack.append(left < right)
        elif op == 0x12:
            stack.append(not stack.pop())
        elif op == 0x44:
            stack.append("string" if isinstance(stack.pop(), str) else "undefined")
        elif op == 0x66:
            stack.append(stack.pop() == stack.pop())
        elif op == 0x50:
            stack.append(stack.pop() + 1)
        elif op == 0x9D:
            if stack.pop():
                p += struct.unpack_from("<h", data)[0]
        elif op == 0x99:
            p += struct.unpack_from("<h", data)[0]
        else:
            raise AssertionError("unexpected action 0x%02x" % op)
    assert not stack
    return variables


class ListPrefixTests(unittest.TestCase):
    def test_the_games_own_array_is_translated_in_place(self):
        names = ["塔防战", "unlisted", "生存战"]
        variables = run(cr.setter_prefix("MatchTypeArray", {"塔防战": "Tower Def.", "生存战": "Survival"}),
                        {"MatchTypeArray": names})
        self.assertIs(variables["MatchTypeArray"], names)
        self.assertEqual(names, ["Tower Def.", "unlisted", "Survival"])

    def test_an_empty_list_is_left_empty(self):
        names = []
        run(cr.setter_prefix("MapArray", {"祭坛": "Altar"}), {"MapArray": names})
        self.assertEqual(names, [])


if __name__ == "__main__":
    unittest.main()
