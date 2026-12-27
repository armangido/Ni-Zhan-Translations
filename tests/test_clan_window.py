"""Clan window (TeamSystemNew / TeamRoom movies): short English that fits its boxes."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import label_width  # noqa: E402
import script_strings  # noqa: E402
import ui_install  # noqa: E402

MOVIES = ("TeamSystemNew", "TeamRoom")

# Usable width (movie pixels) and font size, measured from the v155 client's TGUI_Movies_NewUI.
BOXES = {
    # clan search page
    "积分排行榜每小时更新一次": (235, 18), "加入战队好处": (173, 22), "主战区：": (87, 20), "主模式：": (94, 20),
    "排名": (60, 20), "战队名称": (89, 20), "现任队长": (87, 20), "战队等级": (87, 20), "战队招募": (99, 20),
    "等级要求": (103, 20), "申请加入": (96, 20),
    # inside a clan
    "战队排名": (87, 20), "进入积分": (87, 20), "今日积分": (87, 20), "战队积分": (87, 20), "战队资金": (87, 20),
    "战队公告（最多50汉字）": (253, 20), "战队捐献": (99, 18), "职务": (110, 20),
    # management tabs, sub-tabs and bottom buttons
    "战队管理": (125, 20), "分组管理": (125, 20), "投诉管理": (125, 20), "仓库管理": (125, 20), "战队排行": (125, 20),
    "战队事件": (125, 20), "查看仓库": (100, 20), "战队名片": (125, 20), "资金一览": (125, 20),
    "在线人数/总人数:": (180, 22), "任命职位": (75, 18), "批量删除": (120, 20), "批量任命": (120, 20),
    "批量分组": (120, 20), "战队语音": (120, 20),
}


class ClanWindowTests(unittest.TestCase):
    def setUp(self):
        self.movies = ui_install.movie_overrides()

    def test_both_movie_names_carry_the_same_words(self):
        self.assertEqual(self.movies["TeamSystemNew"], self.movies["TeamRoom"])

    def test_labels_fit_their_boxes(self):
        for name in MOVIES:
            for source, (box, size) in BOXES.items():
                english = self.movies[name][source]
                with self.subTest(movie=name, source=source):
                    self.assertTrue(english.isascii())
                    self.assertLessEqual(label_width.width_units(english) * size / 100, box, english)

    def test_clan_roles_match_between_script_and_window(self):
        roles = script_strings.strings_for("CookedPC/UTGame.u")
        for source in ("队长", "荣誉队长", "副队长", "教官", "正式成员", "实习成员"):
            with self.subTest(source=source):
                script_strings.encode_fstring(source, roles[source])  # fits the string's slot
                for name in MOVIES:
                    self.assertEqual(self.movies[name][source], roles[source])

    def test_header_html_keeps_its_tags(self):
        translate = ui_install.make_translate().for_movie("TeamRoom")
        html = '<p align="center"><font size="20"><b>现任队长</b></font></p>'
        self.assertEqual(translate(html), html.replace("现任队长", "Leader"))


if __name__ == "__main__":
    unittest.main()
