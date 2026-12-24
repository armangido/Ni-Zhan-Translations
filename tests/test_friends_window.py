"""My Friends window, its settings popup and the Push to Talk box: short English that fits."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import label_width  # noqa: E402
import ui_install  # noqa: E402

MOVIES = ("GeneralPlayerList", "FriendPanel_New")

# Room (movie pixels) and font size, measured from the v155 client's GeneralPlayerList fields and,
# for the checkboxes, from the owner's screenshot of 2026-12-24 (distance to the next box or the popup edge).
BOXES = {
    "信息接收": (86.8, 18),
    "身份验证": (104.0, 18),
    "好友系统设置": (159.4, 22),
    "能通过QQ号码找到我": (195, 16),
    "禁止陌生人邀请": (175, 16),
    "不允许任何人加我为好友": (195, 16),
    "允许任何人加我为好友": (175, 16),
    "加我为好友需要进行身份验证": (228, 16),
    "添加好友": (76.2, 18),      # narrowest of the Add Friend spots
    "添加分组": (104, 18),
    "密语": (50.0, 20),
    "跟随": (50.1, 20),
    "(右键点击进行操作)": (154.8, 16),
}


class FriendsWindowTests(unittest.TestCase):
    def setUp(self):
        self.movies = ui_install.movie_overrides()

    def test_labels_fit_their_boxes(self):
        for movie in MOVIES:
            for source, (box, size) in BOXES.items():
                english = self.movies[movie][source]
                with self.subTest(movie=movie, source=source):
                    self.assertTrue(english.isascii())
                    self.assertLessEqual(label_width.width_units(english) * size / 100, box, english)

    def test_find_popup_and_top_left_icon(self):
        for movie in ("AddFriend", "FriendPanel_New"):
            t = ui_install.make_translate().for_movie(movie)
            self.assertEqual((t("按昵称查找"), t("按帐号查找")), ("By Nickname", "By Account"))
        # "Event" was cut to "Even" in the 46 px field above the lobby's icon
        self.assertEqual(ui_install.make_translate().for_movie("Background")("活动"), "Evts")
        self.assertLessEqual(label_width.width_units("Evts") * 16 / 100, 42)

    def test_script_labels_are_replaced(self):
        for movie in MOVIES:
            t = ui_install.make_translate().for_movie(movie)
            self.assertEqual(t("添加好友"), "+ Friend")
            self.assertEqual(t("添加分组"), "+ Group")
            self.assertEqual(t("能通过QQ号码找到我"), "Findable by QQ number")

    def test_status_header_is_nudged_clear_of_tag(self):
        # The centred column header is " 状态"; the extra space moves it away from "Tag".
        t = ui_install.make_translate().for_movie("GeneralPlayerList")
        self.assertEqual(t(" 状态"), "  State")
        self.assertEqual(t("印记"), "Tag")

    def test_push_to_talk_fits_beside_its_key_box(self):
        t = ui_install.make_translate().for_movie("SystemSettings")
        self.assertEqual(t("按键说话"), "PTT")


if __name__ == "__main__":
    unittest.main()
