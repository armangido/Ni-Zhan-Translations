import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import nzqq_tr as tr  # noqa: E402
from formats import ini, raw_lines  # noqa: E402


AD30 = ('[TGAD30HUD_StoryTextTips]\r\n'
        'StoryTipsTextArray_AD30[53]="继续前进。"\r\n'
        'StoryTipsTextArray_AD30[54]="作为观测者，早在上古时代我就被赋予了特殊力量，一种能进化生命的力量，'
        '这股力量本应该用于匡扶人类，可人类的丑陋使我沮丧。”\r\n')
STORY = '[TGStoryHUD_TaskInfo]\r\nTaskStatus_Doing = ( 进行中 ... )\r\nTaskStatus_Failed = ( 失败！)\r\n'


class RawIniLinesTests(unittest.TestCase):
    def setUp(self):
        self.data = tr.raw_ini_lines()

    def test_override_file_is_ascii_and_refused_by_simple_reader(self):
        files = self.data["files"]
        self.assertTrue(files)
        for rel, items in files.items():
            for it in items:
                self.assertTrue(raw_lines.valid(it["english"]), it)
                self.assertFalse(ini.HAN.search(it["english"]), it)
                line = "[%s]\r\n%s=%s\r\n" % (it["section"], it["key"], it["source"])
                # these lines are exactly the ones formats.ini cannot write
                self.assertEqual([r for r in ini.records(line)
                                  if r.key == it["key"] and ini.valid(r.source, it["english"].strip('"'))], [], it)

    def test_broken_quote_story_line_is_replaced(self):
        out, n = raw_lines.replace(AD30, raw_lines.entries("Localization/CHT/TGAD30Game.cht", self.data))
        self.assertEqual(n, 1)
        self.assertIn('StoryTipsTextArray_AD30[54]="As an Observer,', out)
        self.assertTrue(out.split("\r\n")[2].endswith('disillusioned me."'))
        self.assertIn('StoryTipsTextArray_AD30[53]="继续前进。"', out)  # other lines untouched
        self.assertEqual(out.count("\r\n"), AD30.count("\r\n"))

    def test_parenthesised_labels_keep_spacing(self):
        out, n = raw_lines.replace(STORY, raw_lines.entries("Localization/CHT/StoryGame.cht", self.data))
        self.assertEqual(n, 2)
        self.assertIn("TaskStatus_Doing = ( In Progress ... )\r\n", out)
        self.assertIn("TaskStatus_Failed = ( Failed! )\r\n", out)

    def test_changed_source_or_wrong_section_is_left_alone(self):
        items = raw_lines.entries("Localization/CHT/StoryGame.cht", self.data)
        self.assertEqual(raw_lines.replace(STORY.replace("失败", "失败了"), items)[1], 1)
        other = STORY.replace("TGStoryHUD_TaskInfo", "SomethingElse")
        self.assertEqual(raw_lines.replace(other, items), (other, 0))

    def test_staged_translation_applies_them(self):
        out, simple, structured = tr.staged_translation("Localization/CHT/StoryGame.cht", STORY, {}, {})
        self.assertIn("( Completed! )" if "已完成" in STORY else "( Failed! )", out)
        self.assertGreaterEqual(structured, 2)

    def test_non_ascii_english_is_refused(self):
        with self.assertRaises(ValueError):
            raw_lines.replace("[S]\r\nK=x\r\n", [{"section": "S", "key": "K", "source": "x", "english": "é"}])

    def test_screenshot_notice_from_the_localization_file_is_replaced(self):
        # Engine.cht overrides Engine.u's default, so the notice showed Chinese with the package translated.
        # Its doubled backslashes must survive the simple reader, so the English without them goes here.
        text = ("[GameViewportClient]\r\n"
                'ScreenShotTipString="游戏截屏已保存到【我的文档\\\\逆战\\\\截屏】里面"\r\n')
        out, n = raw_lines.replace(text, raw_lines.entries("Localization/CHT/Engine.cht", self.data))
        self.assertEqual(n, 1)
        self.assertEqual(out, '[GameViewportClient]\r\nScreenShotTipString="Screenshot saved to your Documents folder"\r\n')


if __name__ == "__main__":
    unittest.main()
