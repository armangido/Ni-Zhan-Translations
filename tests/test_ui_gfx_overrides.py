"""GFX-only translations preserve the lookup contract and source formatting."""
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import gfx_writer
import label_width
import nzqq_tr as tr
import ui_install as ui
from formats import ini


class GfxOverrideTests(unittest.TestCase):
    def translator(self):
        with patch.object(ui, "short_overrides", return_value={"按钮": "Short"}), \
             patch.object(ui, "labelid_overrides", return_value={"按钮": "Label", "标题": "Caption"}), \
             patch.object(ui, "gfx_overrides", return_value={"按钮": "GFX", "标题": "Title", "说明": "Help"}):
            return ui.make_translate({"按钮": "Glossary", "标题": "Glossary Title", "说明": "Glossary Help", "后备": "Fallback"})

    def test_lookup_order_and_label_scope(self):
        translate = self.translator()
        self.assertEqual(translate.label("按钮"), "Label")
        self.assertEqual(translate("按钮"), "Short")
        self.assertEqual(translate.label("标题"), "Caption")
        self.assertEqual(translate("标题"), "Title")
        self.assertEqual(translate("说明"), "Help")
        self.assertEqual(translate.label("说明"), "Help")
        self.assertEqual(translate("后备"), "Fallback")
        self.assertIsNone(translate("unknown"))

    def test_whitespace_and_html_text_nodes(self):
        translate = self.translator()
        self.assertEqual(translate(" \t说明\r\n"), " \tHelp\r\n")
        source = '<FONT FACE="中文字体" COLOR="#FF0000"> 标题 </FONT><br/><b>说明</b>'
        expected = '<FONT FACE="中文字体" COLOR="#FF0000"> Title </FONT><br/><b>Help</b>'
        self.assertEqual(translate(source), expected)
        self.assertEqual(translate('<a href="中文路径">unknown</a>'), None)

    def test_every_shipped_override_preserves_format(self):
        for filename in ("ui-gfx.json", "ui-labelid.json"):
            pairs = tr.load(tr.ROOT / "overrides" / filename)
            for source, english in pairs.items():
                with self.subTest(table=filename, source=source):
                    self.assertEqual(source, source.strip())
                    self.assertIsInstance(english, str)
                    self.assertTrue(english.strip())
                    self.assertNotEqual(source, english)
                    self.assertNotIn("\0", english)
                    self.assertEqual(ini.TOKEN.findall(source), ini.TOKEN.findall(english))
                    self.assertEqual(ini.NUMBER.findall(source), ini.NUMBER.findall(english))
                    self.assertEqual(re.findall(r"<[^>]*>", source), re.findall(r"<[^>]*>", english))
                    self.assertEqual(re.findall(r"&(?:#\d+|#x[0-9a-fA-F]+|[A-Za-z]+);", source),
                                     re.findall(r"&(?:#\d+|#x[0-9a-fA-F]+|[A-Za-z]+);", english))
                    self.assertEqual(re.findall(r"[\r\n]", source), re.findall(r"[\r\n]", english))
                    self.assertFalse(gfx_writer.gfx_has_han(re.sub(r"<[^>]*>", "", english)))

    def test_gfx_does_not_mutate_f4_dictionary(self):
        glossary, bindings = tr.dictionary()
        before = dict(glossary)
        with patch.object(ui, "gfx_overrides", return_value={"界面独有": "GFX-only", "取消": "UI cancel"}):
            translate = ui.make_translate(glossary)
            self.assertEqual(translate("界面独有"), "GFX-only")
        self.assertEqual(glossary, before)
        fresh, fresh_bindings = tr.dictionary()
        self.assertEqual(fresh, before)
        self.assertEqual(fresh_bindings, bindings)
        self.assertNotIn("界面独有", fresh)

    def test_mark_help_pieces_join_into_english(self):
        # The Mark growth help is three code strings shown back to back; the word 图鉴总览 is split across two.
        translate = ui.make_translate()
        first = translate("收集道具和史诗套可领取印记经验，不同品质及不同类型的道具有不同的印记经验值，前往【图鉴总")
        second = translate("览】界面可查看详情,历史道具的激活以系统上线时仓库内道具为准。")
        self.assertIn("[Codex] screen", first + second)
        streak = translate("领取印记每日奖励时可获得印记经验,连续登陆天数越多,可领取的印记经验越多,(连续登录1-7天每日1经验，连续登录")
        self.assertTrue(streak.endswith("daily; "))
        for text in (first, second, streak):
            self.assertFalse(gfx_writer.gfx_has_han(text))
        # Each help line is a one-line box about 44 em wide (the streak lines about 50 em).
        later = translate("8-15天每日2经验，连续登录16天以上每日3经验）,每日奖励需要当日领取,过期不保留,每日0点刷新")
        for text, room in ((first, 44), (second, 44), (streak, 50), (later, 50)):
            self.assertLessEqual(label_width.width_units(text), room * 100)

    def test_fragmented_html_uses_complete_sentence(self):
        pairs = ui.gfx_overrides()
        source = next(s for s in pairs if "诱饵装置，可以" in s and "<" in s)
        english = ui.make_translate()(source)
        self.assertEqual(english, pairs[source])
        self.assertEqual(re.findall(r"<[^>]*>", source), re.findall(r"<[^>]*>", english))
        self.assertIn("decoy", english)
        self.assertFalse(gfx_writer.gfx_has_han(re.sub(r"<[^>]*>", "", english)))

    def test_linkage_identifiers_are_excluded_from_global_translation(self):
        translate = ui.make_translate()
        symbols = ("乌列尔", "加百列", "归墟柱子", "昆仑柱子", "雷泽柱子", "青丘柱子",
                   "暗部", "技能详情", "能量周上限", "查看信息", "查看奖池", "祈愿", "评分")
        for symbol in symbols:
            self.assertNotIn(symbol, ui.gfx_overrides())
            self.assertIsNone(translate(symbol), symbol)
        self.assertEqual(translate.label("查看信息"), "View Info")
        self.assertIsNotNone(translate.label("祈愿"))

    def test_ui_only_boolean_captions_do_not_translate_story_glyphs(self):
        translate = ui.make_translate()
        self.assertEqual(translate.label("开"), "On")
        self.assertEqual(translate.label("关"), "Off")
        for fragment in ("开", "关", "是", "中", "低"):
            self.assertIsNone(translate(fragment), fragment)
            self.assertIsNone(translate('<FONT COLOR="#FFFFFF">' + fragment + '</FONT>'), fragment)


if __name__ == "__main__":
    unittest.main()
