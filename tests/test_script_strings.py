import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import lzo1x
import player_install
import script_strings as ss

ROOT = Path(__file__).resolve().parents[1]
GAME = Path(os.environ.get("NZ_V155_GAME", ""))
REL = "CookedPC/TGameGfxUI.u"


def let_unicode(index, text):
    # Tag2NameArray[index] = "text";  (EX_Let, EX_DynArrayElement, IntConstByte, local, EX_UnicodeStringConst)
    return b"\x0f\x10\x2c" + bytes([index]) + b"\x48\xa2\x1c\x00\x00\x34" + text.encode("utf-16-le") + b"\0\0"


def synthetic_package(code, block=64):
    """Protected header + one compressed chunk of small blocks + mirrored footer, like v155 TGameGfxUI.u."""
    header_size = 40
    summary = bytes(range(8, header_size))
    blocks = [code[i:i + block] for i in range(0, len(code), block)]
    comp = [lzo1x.compress(b) for b in blocks]
    chunk = struct.pack("<4I", ss.CHUNK_TAG, block, sum(map(len, comp)), len(code))
    chunk += b"".join(struct.pack("<II", len(c), len(b)) for c, b in zip(comp, blocks)) + b"".join(comp)
    head = struct.pack("<II", 0x3E27A900, header_size) + summary
    return head + chunk + summary + bytes(11)


class ScriptStringTests(unittest.TestCase):
    def test_replacement_keeps_every_code_offset(self):
        code = (b"\x0b" * 30 + let_unicode(3, "说明_闯关") + b"\x0f\x10\x2c\x03\x48\xa1\x1c\x00\x00\x1f0_1\x00"
                + let_unicode(5, "收到的礼物_发送的礼物") + b"\x04\x0b\x53" + bytes(range(256)) * 2)
        raw = synthetic_package(code)
        new, counts = ss.patch(raw, {"说明_闯关": "Info_PvE", "收到的礼物_发送的礼物": "Received_Sent"})
        self.assertEqual(counts, {"说明_闯关": 1, "收到的礼物_发送的礼物": 1})
        self.assertEqual(len(new), len(raw))
        self.assertEqual(new[:40], raw[:40])
        self.assertEqual(new[-43:], raw[-43:])
        plain = ss.decompress(new)
        self.assertEqual(len(plain), len(code))
        self.assertIn(b"\x48\xa2\x1c\x00\x00\x1fInfo_PvE\x00\x0b\x0b\x0b\x0f", plain)
        self.assertIn(b"\x1fReceived_Sent\x00" + b"\x0b" * 10 + b"\x04\x0b\x53", plain)
        self.assertNotIn("说明".encode("utf-16-le"), plain)
        # everything else in the code is untouched
        self.assertEqual(plain.replace(b"\x1fInfo_PvE\x00\x0b\x0b\x0b", b"X" * 13)[:30], code[:30])

    def test_function_argument_is_padded_with_spaces(self):
        # WeaponProperity.SetString("PowerLabel", "威力") -> the constant is followed by EX_EndFunctionParms.
        call = b"\x19\x00\x80\xc1\x00\x00\x1d\x00\x00\x00\x00\x00\x00\x1c\xb6\xf5\xff\xff\x1fPowerLabel\x00"
        code = b"\x0b" * 8 + call + b"\x34" + "威力".encode("utf-16-le") + b"\x00\x00\x16\x04\x0b\x53"
        new, counts = ss.patch(synthetic_package(code), {"威力": "DMG"})
        self.assertEqual(counts, {"威力": 1})
        plain = ss.decompress(new)
        self.assertEqual(len(plain), len(code))
        self.assertIn(b"\x1fPowerLabel\x00\x1fDMG  \x00\x16\x04", plain)
        self.assertNotIn(b"DMG\x00\x0b", plain)

    def test_nothing_to_replace_returns_the_same_bytes(self):
        raw = synthetic_package(let_unicode(1, "全部") * 3)
        new, counts = ss.patch(raw, {"说明_闯关": "Info_PvE"})
        self.assertEqual(new, raw)
        self.assertEqual(counts, {"说明_闯关": 0})

    def test_too_long_or_non_ascii_is_refused(self):
        raw = synthetic_package(let_unicode(3, "说明_闯关"))
        with self.assertRaises(ss.Unsupported):
            ss.patch(raw, {"说明_闯关": "Information_PvE"})
        with self.assertRaises(ss.Unsupported):
            ss.patch(raw, {"说明_闯关": "Infó_PvE"})

    def test_unknown_layout_is_refused(self):
        raw = bytearray(synthetic_package(let_unicode(3, "说明_闯关")))
        raw[-20] ^= 0xFF  # footer no longer mirrors the header
        with self.assertRaises(ss.Unsupported):
            ss.chunks(bytes(raw))

    def test_labels_match_the_depot_sub_tab_captions(self):
        captions = player_install.tr.load(ROOT / "overrides" / "depot-captions.json")
        words = {}

        def walk(node):
            if isinstance(node, dict):
                for k, v in node.items():
                    if isinstance(v, str):
                        words.setdefault(k, v)
                    walk(v)
            elif isinstance(node, list):
                for v in node:
                    walk(v)
        walk(captions)
        for source, english in ss.strings_for(REL, ROOT).items():
            with self.subTest(source=source):
                if "_" in source:
                    self.assertEqual(english.split("_"), [words[s] for s in source.split("_")])
                ss.encode(source, english)  # fits its slot

    def test_install_and_uninstall_restore_sha256(self):
        original = synthetic_package(b"\x0b" * 10 + let_unicode(3, "说明_闯关") + let_unicode(5, "收到的礼物_发送的礼物"))
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            game, backups = root / "TGame", root / "backups"
            path = game / REL
            path.parent.mkdir(parents=True)
            path.write_bytes(original)
            tr = player_install.tr
            sha = tr.digest(original)
            (root / "versions/v155").mkdir(parents=True)
            tr.save(root / "versions/v155/script-manifest.json", {"files": {REL: {"sha256": sha, "size": len(original)}}})
            (root / "overrides").mkdir()
            tr.save(root / "overrides/script-strings.json",
                    {"files": {REL: {"说明_闯关": "Info_PvE", "收到的礼物_发送的礼物": "Received_Sent"}}})
            with patch.object(tr, "ROOT", root):
                count, messages, _ = ss.install(game, "v155", backups / "Script")
            self.assertEqual(count, 1, messages)
            self.assertIn(b"Info_PvE", ss.decompress(path.read_bytes()))
            self.assertEqual(player_install.do_uninstall(game, backups, False), (1, []))
            self.assertEqual(tr.digest(path.read_bytes()), sha)

    @unittest.skipUnless((GAME / REL).is_file(), "v155 game required")
    def test_v155_package(self):
        original = (GAME / REL).read_bytes()
        self.assertEqual(player_install.tr.digest(original),
                         player_install.tr.load(ROOT / "versions/v155/script-manifest.json")["files"][REL]["sha256"])
        wrapped = ss.wrapped_for(REL, ROOT)
        new, counts = ss.patch(original, ss.strings_for(REL, ROOT), None, wrapped)
        # The item cards' kit badge is built once.
        self.assertEqual({s: counts.pop(s) for s in wrapped}, {"[背包": 1})
        # Sub-tab lists are set once; each weapon stat label twice (Depot and Store compare popups).
        self.assertEqual(counts, {s: (1 if "_" in s else 2) for s in counts})
        self.assertEqual(len(new), len(original))
        plain = ss.decompress(new)
        # function arguments: padded with spaces, never EX_Nothing (that hangs the game);
        # Spd stands for both fire rate and melee speed.
        for english, times in (("Dmg", 2), ("Spd", 4), ("Acc", 2), ("Wt", 2), ("Sta", 2), ("Mag", 2)):
            self.assertEqual(plain.count(b"\x1f" + english.ljust(5).encode() + b"\x00\x16"), times, english)
        # "[Kit " $ string(N) $ "] ": the number expression moved one byte, nothing else changed.
        self.assertEqual(plain.count(b"\x70\x70\x1f [Kit \x00" + BADGE_NUMBER + b"\x1f] \x00\x16\x16"), 1)
        self.assertNotIn(b"\x34[\x00" + "背包".encode("utf-16-le"), plain)


def unicode_fstring(text):
    return struct.pack("<i", -(len(text) + 1)) + text.encode("utf-16-le") + b"\0\0"


def plain_package(body):
    """Protected header + uncompressed package body + mirrored footer, like v155 UTGame.u."""
    header_size = 40
    summary = bytes(range(8, header_size))
    head = struct.pack("<II", 0x3E27A900, header_size) + summary
    return head + struct.pack("<I", 0x9E2A83C1 ^ 1) + body + summary + bytes(11)


class ChatTagTests(unittest.TestCase):
    REL = "CookedPC/UTGame.u"

    def test_string_defaults_keep_their_byte_size(self):
        # StrProperty tag (size 14) holding "[系统]", then an array of two channel tags.
        body = (b"\xb7\x2b\0\0\0\0\0\0\xcf\xea\0\0\0\0\0\0" + struct.pack("<Q", 14) + unicode_fstring("[系统]")
                + struct.pack("<i", 2) + unicode_fstring("[系统]") + unicode_fstring("[大厅]") + b"\x01" * 50)
        raw = plain_package(body)
        new, counts = ss.patch(raw, {"[系统]": "[System]", "[大厅]": "[Lobby]"})
        self.assertEqual(counts, {"[系统]": 2, "[大厅]": 1})
        self.assertEqual(len(new), len(raw))
        self.assertEqual(new.count(struct.pack("<i", 10) + b"[System] \0"), 2)
        self.assertIn(struct.pack("<i", 10) + b"[Lobby]  \0", new)
        self.assertEqual(new[:48], raw[:48])
        self.assertEqual(new[-43:], raw[-43:])
        self.assertEqual(ss.patch(new, {"[系统]": "[System]"}), (new, {"[系统]": 0}))

    def test_string_default_too_long_is_refused(self):
        with self.assertRaises(ss.Unsupported):
            ss.encode_fstring("[系统]", "[System!!!]")
        with self.assertRaises(ss.Unsupported):
            ss.encode_fstring("[系统]", "[系统]")

    def test_every_chat_tag_fits(self):
        table = ss.strings_for(self.REL, ROOT)
        self.assertEqual(table["[系统]"], "[System]")
        for source, english in table.items():
            old, new = ss.encode_fstring(source, english)
            self.assertEqual(len(old), len(new), source)

    @unittest.skipUnless((GAME / "CookedPC/UTGame.u").is_file(), "v155 game required")
    def test_v155_chat_tags(self):
        original = (GAME / self.REL).read_bytes()
        self.assertEqual(player_install.tr.digest(original),
                         player_install.tr.load(ROOT / "versions/v155/script-manifest.json")["files"][self.REL]["sha256"])
        new, counts = ss.patch(original, ss.strings_for(self.REL, ROOT))
        self.assertEqual(counts["[系统]"], 2)
        self.assertNotIn(0, counts.values())
        self.assertEqual(len(new), len(original))


def return_unicode(text):
    # return "text";  (EX_Return, EX_UnicodeStringConst)
    return b"\x04\x34" + text.encode("utf-16-le") + b"\0\0"


class CompressedDefaultTests(unittest.TestCase):
    NOTICE = "游戏截屏已保存到【我的文档\\逆战\\截屏】里面"

    def test_a_string_default_of_a_compressed_package_keeps_its_byte_size(self):
        default = struct.pack("<i", -(len(self.NOTICE) + 1)) + self.NOTICE.encode("utf-16-le") + b"\0\0"
        english = ss.defaults_for("CookedPC/Engine.u")[self.NOTICE]
        # the English also stands earlier in the body, so the test chunk has no trouble holding it again
        body = english.encode() + b"\x0b" * 70 + default + bytes(range(256))
        new, counts = ss.patch(synthetic_package(body), {}, defaults={self.NOTICE: english})
        self.assertEqual(counts, {self.NOTICE: 1})
        plain = ss.decompress(new)
        self.assertEqual(len(plain), len(body))
        size = len(default) - 4
        self.assertIn(struct.pack("<i", size) + english.ljust(size - 1).encode() + b"\0", plain)


class PlainCodeConstantTests(unittest.TestCase):
    REL = "CookedPC/UTGame.u"

    def test_code_constants_keep_their_byte_size(self):
        body = (b"\x07\x10\x00" + return_unicode("活动") + b"\x06\x22\x00" + return_unicode("冒险")
                + b"\x04\x00" + unicode_fstring("[系统]") + b"\x01" * 40)
        raw = plain_package(body)
        new, counts = ss.patch(raw, {"[系统]": "[System]"}, {"冒险": "Adv.", "活动": "Event"})
        self.assertEqual(counts, {"[系统]": 1, "冒险": 1, "活动": 1})
        self.assertEqual(len(new), len(raw))
        self.assertIn(b"\x07\x10\x00\x04\x1fEvent\x00\x06\x22\x00\x04\x1fAdv.\x00\x0b\x04\x00", new)
        self.assertIn(struct.pack("<i", 10) + b"[System] \0", new)
        self.assertEqual(new[:48], raw[:48])
        self.assertEqual(new[-43:], raw[-43:])

    def test_code_constants_match_only_bytecode_runs(self):
        # The same text as a serialized string default is not a code constant, and the other way round.
        raw = plain_package(b"\x00" * 8 + unicode_fstring("冒险") + return_unicode("[系统]"))
        self.assertEqual(ss.patch(raw, {}, {"冒险": "Adv."}), (raw, {"冒险": 0}))
        self.assertEqual(ss.patch(raw, {"[系统]": "[System]"}), (raw, {"[系统]": 0}))

    def test_code_constant_rules(self):
        raw = plain_package(return_unicode("冒险"))
        with self.assertRaises(ss.Unsupported):
            ss.patch(raw, {}, {"冒险": "Adventure"})     # longer than the 7-byte slot
        with self.assertRaises(ss.Unsupported):
            ss.patch(raw, {"冒险": "Adv."}, {"冒险": "Adv."})
        with self.assertRaises(ss.Unsupported):
            ss.patch(synthetic_package(let_unicode(3, "说明_闯关")), {}, {"说明_闯关": "Info_PvE"})

    def test_difficulty_labels_fit(self):
        code = ss.code_for(self.REL, ROOT)
        self.assertEqual(set(code), {"冒险", "活动"})
        self.assertFalse(set(code) & set(ss.strings_for(self.REL, ROOT)))
        for source, english in code.items():
            old, new = ss.encode(source, english)
            self.assertEqual(len(old), len(new), source)

    @unittest.skipUnless((GAME / "CookedPC/UTGame.u").is_file(), "v155 game required")
    def test_v155_difficulty_constants(self):
        original = (GAME / self.REL).read_bytes()
        new, counts = ss.patch(original, ss.strings_for(self.REL, ROOT), ss.code_for(self.REL, ROOT))
        self.assertEqual(counts["冒险"], 1)
        self.assertEqual(counts["活动"], 2)
        self.assertEqual(len(new), len(original))
        self.assertIn(b"\x04\x1fAdv.\x00\x0b", new)
        self.assertEqual(new.count(b"\x04\x1fEvent\x00"), 2)

    def test_followed_constant_changes_only_in_front_of_its_mark(self):
        unit = b"\x34" + "秒".encode("utf-16-le") + b"\0\0"
        room = unit + b"\x16\x16\x1fTGRoomTips\x00"
        other = unit + b"\x16\x0f" + b"\x0b" * 60
        code = b"\x0b" * 8 + other + room + b"\x0b" * 8
        new, counts = ss.patch(synthetic_package(code), {}, followed={"秒": {"english": "s", "by": "TGRoomTips"}})
        self.assertEqual(counts, {"秒": 1})
        plain = ss.decompress(new)
        self.assertEqual(len(plain), len(code))
        self.assertIn(other, plain)
        self.assertIn(b"\x1fs  \x00\x16\x16\x1fTGRoomTips", plain)

    def test_listed_respawn_unit_fits(self):
        rows = ss.followed_for(REL, ROOT)
        self.assertEqual(rows, {"秒": {"english": "s", "by": "TGRoomTips"}})
        ss.encode("秒", rows["秒"]["english"], statement_follows=False)


if __name__ == "__main__":
    unittest.main()


# The Depot item cards' kit badge in v155 TGameGfxUI.u, as compiled:
#     SetString("BagInfo_" $ string(i), "[背包" $ string(Bag.Index) $ "]");  then a jump to the next case.
BADGE_NUMBER = b"\x38\x53\x35\x14\xee\xff\xff\xaa\xe2\xff\xff\x00\x00\x00\x45\x0b\x01\x00\x16"
BADGE = (b"\x19\x48\x44\x0b\x01\x00\x4f\x00\x00\x00\x00\x00\x00\x1b\x82\x78\x00\x00\x00\x00\x00\x00"
         b"\x70\x1fBagInfo_\x00\x38\x53\x00\x46\x0b\x01\x00\x16"
         b"\x70\x70\x34" + "[背包".encode("utf-16-le") + b"\x00\x00" + BADGE_NUMBER + b"\x1f]\x00\x16\x16\x06\xf2\x02")
KIT = {"[背包": {"english": " [Kit ", "close": "]", "close_english": "] "}}


class WrappedJoinTests(unittest.TestCase):
    def test_badge_join_keeps_its_length_and_the_number_expression(self):
        code = b"\x0b" * 40 + BADGE + b"\x0b\x53" + bytes(range(256))
        new, counts = ss.patch(synthetic_package(code), {}, None, KIT)
        self.assertEqual(counts, {"[背包": 1})
        plain = ss.decompress(new)
        self.assertEqual(len(plain), len(code))
        want = (b"\x70\x70\x1f [Kit \x00" + BADGE_NUMBER + b"\x1f] \x00\x16\x16\x06\xf2\x02")
        self.assertIn(want, plain)
        start = code.index(b"\x70\x70\x34")
        self.assertEqual(plain[:start], code[:start])                          # the call header and key untouched
        self.assertEqual(plain[start + len(want):], code[start + len(want):])  # the jump and what follows untouched

    def test_works_beside_plain_constants(self):
        code = b"\x0b" * 8 + let_unicode(3, "说明_闯关") + BADGE + b"\x0b\x53"
        new, counts = ss.patch(synthetic_package(code), {"说明_闯关": "Info_PvE"}, None, KIT)
        self.assertEqual(counts, {"说明_闯关": 1, "[背包": 1})
        self.assertIn(b"\x1fInfo_PvE", ss.decompress(new))

    def test_wrong_total_length_is_refused(self):
        raw = synthetic_package(b"\x0b" * 8 + BADGE)
        for row in ({"english": "[Kit ", "close": "]", "close_english": "]"},
                    {"english": " [Kit  ", "close": "]", "close_english": "] "}):
            with self.subTest(row=row), self.assertRaises(ss.Unsupported):
                ss.patch(raw, {}, None, {"[背包": row})

    def test_missing_or_distant_close_is_refused(self):
        far = BADGE.replace(BADGE_NUMBER, BADGE_NUMBER[:-1] + b"\x0b" * 70 + b"\x16")
        for code in (BADGE.replace(b"\x1f]\x00", b"\x1f)\x00"), far):
            with self.subTest(), self.assertRaises(ss.Unsupported):
                ss.patch(synthetic_package(b"\x0b" * 8 + code), {}, None, KIT)

    def test_join_ending_a_statement_is_refused(self):
        code = b"\x0b" * 8 + BADGE.replace(b"\x1f]\x00\x16\x16", b"\x1f]\x00\x0f\x16")
        with self.assertRaises(ss.Unsupported):
            ss.patch(synthetic_package(code), {}, None, KIT)

    def test_only_compressed_packages_take_wrapped_constants(self):
        with self.assertRaises(ss.Unsupported):
            ss.patch(plain_package(b"\x00" * 64), {}, None, KIT)

    def test_listed_badge_fits(self):
        rows = ss.wrapped_for(REL, ROOT)
        self.assertEqual(rows, KIT)
        for source, row in rows.items():
            ss.encode_wrapped(source, row["english"], row["close"], row["close_english"], BADGE_NUMBER)
