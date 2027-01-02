"""Room screen, friend card, Photo Mode pop-up and 新 badges (owner screenshots 2027-01-01)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import script_strings  # noqa: E402
import ui_install  # noqa: E402
import ui_texture_captions as captions  # noqa: E402

GAME_UI = "CookedPC/TGameGfxUI.u"
BUBBLE = "您现在是房主，可以开始新一局游戏"
NAME_FIELD = ('<p align="left"><font face="$simhei_bold" size="16" color="#ffffff" letterSpacing="0.000000" '
              'kerning="1"><b>新手频道</b></font></p>')


class RoomScreenTests(unittest.TestCase):
    def test_friend_card_and_photo_mode_are_english(self):
        table = script_strings.strings_for(GAME_UI, ROOT)
        self.assertEqual(table["对方已离线"], "Offline")
        self.assertEqual(table["战队：无"], "No clan")
        self.assertEqual(table["拍照模式"], "Photos")
        body = [k for k in table if k.startswith("欢迎来到大厅拍照功能")]
        self.assertEqual(len(body), 1)
        for source in ("对方已离线", "战队：无", "拍照模式", body[0]):
            old, new = script_strings.encode(source, table[source], statement_follows=False)
            self.assertEqual(len(old), len(new))

    def test_room_texts_fit(self):
        translate = ui_install.make_translate()
        room = translate.for_movie("MultiPlayerRoom")
        self.assertEqual(room(BUBBLE), "You're room owner. Start anytime!")
        self.assertEqual(translate.for_movie("Chat").label("黑龙江-99"), "All")
        box = ui_install.field_box_overrides()["MultiPlayerRoom"][NAME_FIELD]
        self.assertGreater(box["box"][0], -2)
        self.assertIsNotNone(room(NAME_FIELD))      # the box is only applied to a translated field

    def test_new_badges(self):
        table = captions.table(ROOT)
        badges = [(rel, name) for rel in captions.paths(ROOT) for name, spec in table[rel].items()
                  if not name.startswith("_") and spec.get("source") == "新"]
        self.assertEqual(len(badges), 15)


class RoomListTests(unittest.TestCase):
    """The Custom Room list header button and its map column (owner screenshot 2027-01-01)."""

    def test_close_button_and_columns_fit(self):
        translate = ui_install.make_translate().for_movie("RoomList")
        self.assertEqual(translate.label("关闭房间"), "Close")
        fonts = ui_install.field_font_overrides()["RoomList"]
        for placeholder, size in fonts.items():
            self.assertLess(size, 18)
            self.assertIsNotNone(translate(placeholder))    # a font only applies to a translated field


class BigButtonTests(unittest.TestCase):
    """The room's big button and the default room names (owner screenshot 2027-01-02)."""

    def test_big_button_words_are_no_longer_than_start_battle(self):
        room = ui_install.make_translate().for_movie("MultiPlayerRoom")
        for source in ("开始战斗", "开始观看", "准备战斗", "准备观看", "取消准备", "取消观看", "加入战斗"):
            self.assertLessEqual(len(room(source)), len("Start Battle"), source)

    def test_default_room_names_fit_the_header(self):
        glossary = ui_install.tr.dictionary()[0]
        for source in ("战出逆态度", "逆流而战！不做命运配角！", "兄弟们！一起来战斗吧！", "生命不息，战斗不止！"):
            self.assertLessEqual(len(glossary[source]), 12, source)


if __name__ == "__main__":
    unittest.main()
