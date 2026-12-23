"""First-login nickname window (CreateRole / CreatRole movies): short English that fits its boxes."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import label_width  # noqa: E402
import nzqq_tr as tr  # noqa: E402
import ui_install  # noqa: E402

MOVIES = ("CreateRole", "CreatRole")

# Box width (movie pixels) and font size of each field a label lands in, measured from the v155 client's
# TGUI_Movies_NewUI (CreateRole, CreatRole); a second pair is the old UI's TGUI_Movies CreateRole where it is narrower.
BOXES = {
    "确认昵称": (69.0, 14),                      # button beside the name box (AS constant)
    "8个汉字或16个英文字母 不可使用特殊符号": ((316.8, 16), (290.1, 14)),
    "可以使用_-*[]": (110.0, 14),
    "您输入的昵称不合法，请重新输入！": (303.9, 16),
    "新手名称已存在": (296.5, 28),
    "您可以从以下角色中的正反阵营内各选择一个作为您的默认角色": (405.9, 14),
    "赠送游戏币：": (150.9, 22),
    "选择角色": (184.1, 22),
    "提示：完成新手任务会获得丰厚的奖励哦！": (272.0, 14),
}

# Nickname checks the game writes into the one-line status box above the name (304 px, 16 px font).
STATUS = {
    "NickNameLengthLong": "您输入的昵称长度过长，请重新输入",
    "NickNameLengthShort": "您输入的昵称长度小于4，请重新输入",
    "SpaceInNickName": "昵称有空格，请重新输入",
    "NickNameExist": "您输入的昵称已经有人使用，请重新输入",
    "IllegalNickName": "角色昵称内容不可用，请换一个试试",
}


def fits(text, box, size):
    return label_width.width_units(text) * size / 100 <= box * 0.85


class NicknameWindowTests(unittest.TestCase):
    def setUp(self):
        self.movies = ui_install.movie_overrides()

    def test_both_movie_names_carry_the_same_words(self):
        self.assertEqual(self.movies["CreateRole"], self.movies["CreatRole"])
        self.assertEqual(set(self.movies["CreateRole"]), set(BOXES))

    def test_every_label_fits_its_box(self):
        for source, boxes in BOXES.items():
            english = self.movies["CreateRole"][source]
            for box, size in (boxes if isinstance(boxes[0], tuple) else (boxes,)):
                with self.subTest(source=source, box=box):
                    self.assertTrue(english.isascii())
                    self.assertTrue(fits(english, box, size), (english, box, size))

    def test_html_fields_and_button_constant_use_the_short_words(self):
        for name in MOVIES:
            t = ui_install.make_translate().for_movie(name)
            html = ('<p align="left"><font face="$simhei_bold" size="16" color="#9ad0ff" letterSpacing="0.000000" '
                    'kerning="1"><b>8个汉字或16个英文字母 不可使用特殊符号</b></font></p>')
            self.assertEqual(t(html), html.replace("8个汉字或16个英文字母 不可使用特殊符号", "8 Chinese or 16 letters, no symbols"))
            self.assertEqual(t("确认昵称"), "Check")
            self.assertEqual(t("确定"), "OK")
            self.assertEqual(t("取消"), "Cancel")

    def test_title_and_available_line_keep_the_catalog_wording(self):
        # Not in the movie table: the usual English already fits these two boxes.
        t = ui_install.make_translate().for_movie("CreatRole")
        for source, (box, size) in (("输入昵称", (296.5, 28)), ("昵称可用", (304.0, 16))):
            english = t(source)
            with self.subTest(source=source):
                self.assertNotIn(source, self.movies["CreatRole"])
                self.assertTrue(english and english.isascii())
                self.assertTrue(fits(english, box, size), english)

    def test_other_movies_keep_the_catalog_wording(self):
        t = ui_install.make_translate().for_movie("Input")
        self.assertEqual(t("确认昵称"), tr.dictionary()[0]["确认昵称"])

    def test_status_messages_are_bound_short(self):
        glossary, bindings = tr.dictionary()
        for key, source in STATUS.items():
            english = bindings.get(("Localization/CHT/UTGameUI.cht", "TGMessageBox", key, 1, source))
            with self.subTest(key=key):
                self.assertIsNotNone(english)
                self.assertTrue(fits(english, 304.0, 16), english)
                self.assertFalse(fits(glossary[source], 304.0, 16))   # the catalog sentence would be cut off


if __name__ == "__main__":
    unittest.main()
