import hashlib
import json
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import create_room_gfx as gfx
import ui_install
from formats import create_room as room, ini

HAN = ini.HAN


class MapListTests(unittest.TestCase):
    def test_map_labels_come_from_the_table(self):
        table = json.loads(gfx.MODE_TABLE.read_text("utf-8"))
        self.assertEqual(set(gfx.MAP_LABELS) >= set(table["maps"]), True)
        for source, english in table["maps"].items():
            self.assertEqual(gfx.MAP_LABELS[source], table["short_labels"]["maps"].get(source, english))
        self.assertFalse(HAN.search((ROOT / "tools/create_room_gfx.py").read_text("utf-8")))

    def test_every_tgmapmapping_name_has_a_label(self):
        # Five MapName values from DefaultEngine.ini TGMapMappings shown in the owner's screenshots.
        for name in ("星海虫影", "钢铁森林", "天际城", "装配中心", "祭坛"):
            self.assertIn(name, gfx.MAP_LABELS)
            self.assertFalse(HAN.search(gfx.MAP_LABELS[name]))

    def test_prefix_is_one_lookup_table_and_fits_an_action(self):
        prefix = gfx.setter_prefix(gfx.MAP_ARRAY, gfx.MAP_LABELS)
        self.assertLess(len(prefix) + gfx.BODY_LENGTH, 0xFFFF)
        self.assertIn(gfx.INIT_OBJECT, prefix)
        for source, label in list(gfx.MAP_LABELS.items())[:20]:
            self.assertIn(source.encode() + b"\0\0" + label.encode() + b"\0", prefix)

    def test_top_level_functions_refuse_top_level_branches(self):
        func = b"\x9b" + struct.pack("<H", 6) + b"f\0\0\0" + struct.pack("<H", 1) + b"\x17"
        self.assertEqual(gfx.top_level_functions(func), [0])
        with self.assertRaises(ValueError):
            gfx.top_level_functions(func + b"\x99\x02\x00\x00\x00")


class DefaultRoomNameTests(unittest.TestCase):
    def test_default_room_names_translate_by_source_hash(self):
        source = "集结防守！生存的大考验！"
        raw = f"[{room.HELP_SECTION}]\r\n8193DefaultName = {source}\r\n4098DefaultName = \r\n"
        result, edits = room.replace(room.HELP_FILE, raw)
        self.assertEqual(edits, 1)
        self.assertIn("8193DefaultName = Rally and Defend! Survive!\r\n", result)
        table = room.help_translations()
        self.assertEqual(table["8193DefaultName"]["source_sha256"], hashlib.sha256(source.encode()).hexdigest())
        changed = raw.replace(source, "集结防守！")
        self.assertEqual(room.replace(room.HELP_FILE, changed), (changed, 0))

    def test_spectator_counts_drop_the_suffix(self):
        line = 'TGObserverCountMappings = (PlayerCounts=("2人","8人","14人"),CountValues=(2,8,14))\r\n'
        result, edits = room.replace(room.ENGINE, "[UTGame.TGOnlineLogic]\r\n" + line)
        self.assertEqual(edits, 3)
        self.assertIn('PlayerCounts=("2","8","14")', result)


class MovieShortLabelTests(unittest.TestCase):
    def test_movie_labels_apply_only_in_their_movie(self):
        movies = ui_install.movie_overrides()
        translate = ui_install.make_translate({"军衔": "Rank"})
        self.assertEqual(translate("军衔"), "Rank")
        self.assertEqual(translate.for_movie("GeneralPlayerList")("军衔"), movies["GeneralPlayerList"]["军衔"])
        self.assertEqual(translate.for_movie("PersonalMatch")("军衔"), "Rank")
        self.assertEqual(translate.for_movie("GeneralPlayerList").label("军衔"), movies["GeneralPlayerList"]["军衔"])

    def test_movie_labels_are_short_english(self):
        for movie, table in ui_install.movie_overrides().items():
            for source, english in table.items():
                with self.subTest(movie=movie, source=source):
                    if english == " ":  # drops a word English does not need
                        self.assertEqual(len(source), 1)
                        continue
                    # The all-chat tab's design-time label (a province and "-99") is too wide for the tab.
                    if movie == "Chat" and source == "黑龙江-99":
                        self.assertEqual(english, "All")
                        continue
                    friends = movie in ("GeneralPlayerList", "FriendPanel_New")
                    if friends and source == "状态":  # leading space nudges a centred header clear of "Tag"
                        english = english.lstrip()
                    # Movie text is Flash text, not ini: "\r" stacks a label in a narrow vertical tab.
                    self.assertTrue(ini.valid(source, english.replace("\r", " ")))
                    if friends and source == "禁止陌生人邀请":  # box measured in test_friends_window
                        continue
                    # Profile window: boxes of 180 px (path column heads), a half-width season button, and the
                    # side tab given a taller box by ui-field-box (owner screenshots 2026-12-30).
                    wide = {"僵尸射击": 11, "深渊秘境": 11, "隐狼的宝藏": 15, "法老的宝藏": 14}
                    if movie == "roleInformation" and source in wide:
                        self.assertLessEqual(len(english), wide[source])
                        continue
                    self.assertLessEqual(len(english), len(source) * 2 + 1)

    def test_rank_counter_reads_as_a_number(self):
        # 第 3 名 is built as "第" + rank + "名" (NewPVPMatch code) or as two boxes around the number (ScoreBoard).
        for movie in ("ScoreBoard", "NewPVPMatch", "PVPAccounts"):
            with self.subTest(movie=movie):
                translate = ui_install.make_translate({}).for_movie(movie)
                self.assertEqual(translate("第") + "3" + translate("名"), "#3 ")
                html = '<p align="left"><font face="$simhei_bold" size="26"><b>名</b></font></p>'
                self.assertEqual(translate(html), html.replace("名", " "))
        self.assertIsNone(ui_install.make_translate({}).for_movie("HelpMenu")("名"))

    def test_settings_levels_match_the_existing_high(self):
        translate = ui_install.make_translate({"高": "High"}).for_movie("SystemSettings")
        self.assertEqual([translate(w) for w in "低中高"], ["Low", "Med", "High"])
        self.assertEqual(translate.label("关"), "Off")
        self.assertEqual(translate.label("开"), "On")


class NewRoomOptionTests(unittest.TestCase):
    def test_sub_type_list_gets_the_mode_lookup(self):
        # Special and duel rooms list sub-modes by their Chinese MatchTypeName (owner screenshot
        # 2026-12-18), so the sub-type setter carries the same lookup as the mode list.
        setters = {setter: (array, labels, size) for setter, array, labels, _, size in gfx.SETTERS}
        self.assertEqual(setters[gfx.SUB_SETTER], ("SubTypeArray", gfx.LABELS, 36))
        self.assertTrue(gfx.SUB_SETTER.startswith(b"\x9b"))
        self.assertEqual(len(gfx.SUB_BODY_SHA256S), 2)
        original = bytes(36)
        header = gfx.SUB_SETTER + struct.pack("<H", len(original))
        prefix = gfx.setter_prefix(gfx.SUB_ARRAY, gfx.LABELS)
        result = gfx.extend_setter(header + original, prefix, gfx.SUB_SETTER,
                                   {hashlib.sha256(original).hexdigest()}, len(original))
        self.assertEqual(result, gfx.SUB_SETTER + struct.pack("<H", len(original) + len(prefix))
                         + prefix + original)
        code = header + original + b"\x00"
        self.assertEqual(gfx.top_level_functions(code), [0])

    def test_pvp_sub_modes_translate_by_source_hash(self):
        raw = "[TGRoomTips]\r\n13PVPSubModeName = 普通\r\n8193PVPSubModeName = 刀战\r\n" \
              "[TGMatchTypeIntructions]\r\n13PVPSubModeName = 普通\r\n"
        result, edits = room.replace(room.HELP_FILE, raw)
        table = room.help_translations()
        self.assertEqual(edits, 2)
        self.assertEqual(result, raw.replace("普通", table["13PVPSubModeName"]["english"], 1)
                         .replace("刀战", table["8193PVPSubModeName"]["english"]))
        for key, row in table.items():
            if key.endswith("PVPSubModeName"):
                self.assertNotIn("-", row["english"], key)
                self.assertLessEqual(len(row["english"]), 11, key)

    def test_rule_names_come_from_the_caption_file(self):
        line = 'TGRuleMappings=(RuleNames=("回合数","竞赛时间", "杀敌数达到", "杀敌数达到"),RuleIds=(2,1,3,4))\r\n'
        result, edits = room.replace(room.ENGINE, "[UTGame.TGOnlineLogic]\r\n" + line)
        labels = json.loads((ROOT / "overrides" / "create-room-captions.json").read_text("utf-8"))[0]["labels"]
        self.assertEqual(edits, 4)
        self.assertIn('RuleNames=("{}","{}", "{}", "{}")'.format(
            labels["回合数"], labels["竞赛时间"], labels["杀敌数达到"], labels["杀敌数达到"]), result)

    def test_rule_units_and_targets_are_bound(self):
        rows = json.loads((ROOT / "overrides" / "bindings.json").read_text("utf-8"))
        bound = {row["key"]: row["english"] for row in rows if row["section"] == "TGRoomTips"}
        for key in ("RoundRuleSuffixName", "TimeRuleSuffixName", "KillRuleSuffixName",
                    "ScoreRuleSuffixName", "FootRuleSuffixName", "ReliveRuleSuffixName",
                    "KillScoreName", "FootRuleName"):
            self.assertIn(key, bound)
            self.assertIsNone(HAN.search(bound[key]))


if __name__ == "__main__":
    unittest.main()


class ProfileWindowTests(unittest.TestCase):
    """Character profile window (roleInformation movie, owner's screenshot of 2026-12-18)."""

    def setUp(self):
        self.movie = ui_install.make_translate({"军衔总览": "Rank Overview", "经典射击": "Classic shooting"}).for_movie(
            "roleInformation")

    def test_cut_off_labels_get_this_movies_short_wording(self):
        table = ui_install.movie_overrides()["roleInformation"]
        for source in ("军衔总览", "设置名片", "显示战绩隐私信息", "显示天梯赛等级", "(取代军衔等级)", "天梯赛战绩",
                       "近战武器杀敌：", "误杀次数：", "断线率：", "杀敌/阵亡", "不计", "印记值"):
            with self.subTest(source=source):
                self.assertEqual(self.movie(source), table[source])
                self.assertLessEqual(len(table[source]), 16)
        self.assertEqual(ui_install.make_translate({"军衔总览": "Rank Overview"})("军衔总览"), "Rank Overview")

    def test_vertical_tabs_stack_one_short_chunk_per_line(self):
        # the side tab field is made tall enough for the six letters of Zombie (ui-field-box, ui-field-font)
        self.assertIn("经典射击", ui_install.field_box_overrides()["roleInformation"])
        for source, lines in (("经典射击", 4), ("僵尸射击", 6), ("通用", 2)):
            with self.subTest(source=source):
                label = self.movie(source)
                self.assertLessEqual(len(label.split("\r")), lines)
                self.assertTrue(all(len(part) <= 3 for part in label.split("\r")))

    def test_latin_typo_is_fixed_inside_html_only_in_this_movie(self):
        import gfx_writer
        html = "<p align='center'><font size='15'>ROLEINRORMATION</font></p>"
        ed = gfx_writer.Edits()
        new = gfx_writer._tr(self.movie, html.encode(), "DefineEditText", ed)
        self.assertEqual(new.decode(), html.replace("ROLEINRORMATION", "ROLE INFORMATION"))
        other = ui_install.make_translate({}).for_movie("PersonalMatch")
        self.assertIsNone(gfx_writer._tr(other, html.encode(), "DefineEditText", gfx_writer.Edits()))
        self.assertIsNone(gfx_writer._tr(self.movie, b"textField", "AS constant", gfx_writer.Edits()))

    def test_rebirth_tooltip_has_a_short_binding(self):
        rows = [r for r in json.loads((ROOT / "overrides/bindings.json").read_text("utf-8"))
                if r["key"] == "ReBornTipsMsg"]
        self.assertEqual([(r["file"], r["section"]) for r in rows],
                         [("Localization/CHT/TGameGfxUI.cht", "GfxMovie_LoginLobby")])
        self.assertLessEqual(len(rows[0]["english"]), 33)
        self.assertTrue(ini.valid(rows[0]["source"], rows[0]["english"]))
