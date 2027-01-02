import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import nzqq_tr as tr  # noqa: E402
import ui_install  # noqa: E402
from formats import structured_skills  # noqa: E402


class TrapResearchTests(unittest.TestCase):
    def test_research_list_uses_its_short_names(self):
        line = ('TGATDGrowSystemDataArray=(ToolId=17, ToolName="电磁风暴", ToolDescription="x", GainPath="", '
                'TechnologyPoint=800, UpdateMaxTime=1, QuickFinishCost=1, PiecesId=0, ExToolArray=(6,7))\n')
        names = tr.research_trap_names({"电磁风暴": "Electromagnetic Storm"})
        out, count = structured_skills.replace_trap(line, {}, name_approved=names)
        self.assertEqual(count, 1)
        self.assertIn('ToolName="Electro Storm"', out)

    def test_prep_screen_labels(self):
        translate = ui_install.make_translate({}).for_movie("AvatarRoom")
        for source, english in (("科技点数", "Tech Pts"), ("科技点", "Points"), ("小时", "hr"), ("分钟", "min"),
                                ("秒", "sec"), ("确认升级需花费", "Upgrade cost:"), ("所需在线时间", "Online time")):
            self.assertEqual(translate(source), english)
        head = '<p align="center"><font size="22"><b>研发4级分支</b></font></p>'
        self.assertEqual(translate(head), head.replace("研发4级分支", "Lv. 4 Branch"))

    def test_upgrade_popup_labels(self):
        translate = ui_install.make_translate({}).for_movie("AvatarRoom")
        self.assertEqual(translate("NZ点即刻完成"), "NZ to finish")
        # asks for the bold font without <b>: English would show as empty boxes without the tag
        cost = '<p align="left"><font face="$simhei_bold" size="20">需要科技点数</font></p>'
        self.assertEqual(translate(cost), cost.replace("需要科技点数", "<b>Tech Pts cost</b>"))
        bold = '<p align="left"><font face="$simhei_bold"><b>需要科技点数</b></font></p>'
        self.assertEqual(translate(bold), bold.replace("需要科技点数", "Tech Pts cost"))
        self.assertEqual(translate("需要科技点数"), "Tech Pts cost")


if __name__ == "__main__":
    unittest.main()
