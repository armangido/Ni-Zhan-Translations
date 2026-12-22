import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import label_width
import nzqq_tr as tr
import ui_install
from formats import create_room as room, ini

HAN = re.compile(r"[\u3400-\u9fff]")
COMMON = "Config/DefaultCommonDataLibrary.ini"
# Lines as v155 ships them in DefaultCommonDataLibrary.ini (spacing kept as the game writes it).
DEPOT_MENUS = (
    "[UTGame.TGOnlineLocalPlayerData]\r\n"
    'TGAvatarTag1Array = (Tag1Value = 0, Tag2Value = 0,TagValueArray = (1, 2, 3, 15, 11, 5, 18), '
    'TagNameArray = ("武器", "角色", "道具", "百宝箱","收藏","礼物","皮肤"))\r\n'
    'TGAvatarTag2Array = (Tag1Value = 1, Tag2Value = 0,TagValueArray = (-1, 0, 1, 2, 3, 4, 5, 6), '
    'TagNameArray = ("全部", "主武器", "副武器", "近身武器", "投掷武器","武器零件", "升级武器", "挂件"))\r\n'
    'TGAvatarTag2Array = (Tag1Value = 2, Tag2Value = 0,TagValueArray = (-1, 0, 1, 13), '
    'TagNameArray = ("全部", "角色", "专属", "饰品"))\r\n'
    'TGAvatarTag2Array = (Tag1Value = 3, Tag2Value = 0,TagValueArray = (-1, 21, 22, 23, 24, 25, 9, 27), '
    'TagNameArray = ("全部", "个性化", "宠物", "伴生灵", "载具","守护者", "宝箱", "功能"))\r\n'
    '; TGAvatarTag2Array = (Tag1Value = 5, Tag2Value = 0,TagValueArray = (0, 1), TagNameArray = ("收到的礼物","发送的礼物"))\r\n'
    'TGAvatarTag3Array = (Tag1Value = 3,Tag2Value = 27,TagValueArray = (-1 ,41, 42, 38, 37, 43, 44, 45, 46, 49, 50, 60), '
    'TagNameArray = ("功能","加成道具", "变异", "塔防", "猎场", "升级道具", "芯片","契约", "史诗镶嵌", "活动道具", "碎片", "其它"))\r\n'
    'TGAvatarPVPMenuArray = (Tag2Value = 2,Tag3Value = -1,TagValueArray = (0, 20, 21),TagNameArray = ("全部", "匕首", "蝴蝶刀"))\r\n'
    'TGAvatarMenuArray = (nBindType = 0, MenuValueArray = (1,2,3,15,11,5,18),'
    'MenuNameArray =("武器","角色","道具","百宝箱","收藏","礼物","皮肤"))\r\n'
    'TGAvatarSubMenuArray = (nBindType= 3, MenuValueArray = (-1,1,4,5,6,7,8,9,12),'
    'MenuNameArray =("全部","喷漆道具","竞技类","闯关类","弹匣类","其他","活动道具","宝箱","芯片"))\r\n'
    'TGAvatarSubMenuArray = (nBindType= 11, MenuValueArray = (),MenuNameArray =(""))\r\n'
    'TGAvatarSubMenuArray = (nBindType= 5, MenuValueArray = (0,1),MenuNameArray =("收到的礼物","发送的礼物"))\r\n'
    'TGAvatarSubMenuArray = (nBindType= 15, MenuValueArray = (0,1),MenuNameArray =("说明","闯关"))\r\n'
    'WeaponThreeMenu = (MenuValueArray = (-1,0,1,2,3,4),MenuNameArray =("主武器","步枪","狙击枪","机枪","冲锋枪","霰弹枪"))\r\n'
)
# In game the card buttons show "Ext." whole but cut "Remove" after "Rem" and "Equip" after "Equi",
# so a short label may be no wider than "Ext.".
BUTTON_BUDGET = label_width.width_units("Ext.")
BUTTONS = ("卸下", "解除", "续费", "删除", "比较", "展示", "幻化", "装备", "待装备", "使用", "换肤", "售出", "取消比较")


class DepotTabTests(unittest.TestCase):
    def test_every_depot_tab_is_translated_and_the_rest_of_the_line_is_kept(self):
        changed, count = room.replace(COMMON, DEPOT_MENUS)
        live = [line for line in changed.splitlines() if not line.startswith(";")]
        self.assertFalse([line for line in live if HAN.search(line)])
        self.assertIn('TagNameArray = ("Arms", "Chars", "Items", "Chest","Favs","Gifts","Skins")', changed)
        self.assertIn('MenuNameArray =("Received","Sent")', changed)
        self.assertIn('MenuNameArray =("")', changed)
        # Commented lines stay as the game wrote them.
        self.assertIn('; TGAvatarTag2Array = (Tag1Value = 5, Tag2Value = 0,TagValueArray = (0, 1), '
                      'TagNameArray = ("收到的礼物","发送的礼物"))', changed)
        self.assertEqual(count, sum(len(re.findall(r'"[^"]*[\u3400-\u9fff][^"]*"', line))
                                    for line in DEPOT_MENUS.splitlines() if not line.startswith(";")))
        for source, target in zip(DEPOT_MENUS.splitlines(), changed.splitlines()):
            self.assertEqual(re.sub(r'"[^"]*"', '""', source), re.sub(r'"[^"]*"', '""', target))

    def test_depot_tab_labels_are_short_and_valid(self):
        rows = json.loads((ROOT / "overrides/depot-captions.json").read_text("utf-8"))
        for row in rows:
            self.assertEqual((row["file"], row["section"]), (COMMON, "UTGame.TGOnlineLocalPlayerData"))
            for source, target in row["labels"].items():
                self.assertTrue(ini.valid(source, target), (source, target))
                # Tabs and sub-tabs sit in a row; keep every label near the width of its Chinese.
                self.assertLessEqual(label_width.width_units(target), 2 * label_width.width_units(source) + 160,
                                     (row["key"], source, target))
        top = {r["key"]: r["labels"] for r in rows}
        self.assertEqual(top["TGAvatarTag1Array"], top["TGAvatarMenuArray"])


class DepotButtonTests(unittest.TestCase):
    def setUp(self):
        self.translate = ui_install.make_translate()
        self.depot = self.translate.for_movie("AvatarRoom")

    def test_item_buttons_fit_and_stay_english(self):
        for source in BUTTONS:
            target = self.depot(source)
            self.assertIsNotNone(target, source)
            self.assertFalse(HAN.search(target))
            self.assertLessEqual(label_width.width_units(target), BUTTON_BUDGET, (source, target))
            self.assertEqual(self.depot.label(source), target)

    def test_short_buttons_stay_inside_the_depot(self):
        self.assertEqual(self.depot("续费"), "Ext.")
        self.assertEqual(self.depot("卸下"), "Off")
        # The unequip button on weapon cards reads 解除, not 卸下.
        self.assertEqual(self.depot("解除"), "Off")
        self.assertEqual(self.depot("装备"), "On")
        self.assertEqual(self.depot("删除"), "Del")
        # Other screens keep the full words.
        self.assertEqual(self.translate.for_movie("ShopRoom")("续费"), "Renew")
        self.assertEqual(self.translate("删除"), "Delete")

    def test_item_card_equip_button_reads_on(self):
        # Item cards (grenades, melee) take their equip label from UTGameUI TGAvatarRoomTips, not the movie.
        text = "[TGAvatarRoomTips]\r\nEquipBtnLabel = 装备\r\nUseBtnLabel = 使用\r\n[Other]\r\nEquipBtnLabel = 装备\r\n"
        glossary, bindings = tr.dictionary()
        rows = {(r.section, r.key): tr.lookup("Localization/CHT/UTGameUI.cht", r, glossary, bindings)
                for r in ini.records(text)}
        self.assertEqual(rows[("TGAvatarRoomTips", "EquipBtnLabel")], "On")
        self.assertEqual(rows[("TGAvatarRoomTips", "UseBtnLabel")], "Use")
        self.assertEqual(rows[("Other", "EquipBtnLabel")], "Equip")
        self.assertLessEqual(label_width.width_units("On"), BUTTON_BUDGET)

    def test_filters_and_side_button_are_short(self):
        self.assertEqual(self.depot("隐藏已装备"), "Hide Equip")
        self.assertEqual(self.depot("期限:"), "Time:")
        self.assertEqual(self.translate.for_movie("AvatarEquipDetail")("隐藏全部详情"), "Hide")


class DepotTextTests(unittest.TestCase):
    def test_chest_table_rows_keep_three_columns_and_a_short_unlock(self):
        glossary = tr.dictionary()[0]
        rows = {k: v for k, v in glossary.items() if k.count("@@") == 2 and re.fullmatch(r".*@@\d级", k)}
        self.assertEqual(len(rows), 12)
        for source, target in rows.items():
            name, description, unlock = target.split("@@")
            self.assertEqual(unlock, "Lv " + source[-2])
            self.assertLessEqual(len(name), 15, target)
            self.assertLessEqual(len(description), 46, target)
            self.assertTrue(ini.valid(source, target), target)

    def test_gift_reminder_checkbox_is_short(self):
        glossary = tr.dictionary()[0]
        target = glossary["您收到了系统或好友赠送的礼品，请到个人仓库礼品盒查收@@下次不进行提示"]
        self.assertTrue(target.endswith("@@Don't show again"))


if __name__ == "__main__":
    unittest.main()


class DepotOverflowTests(unittest.TestCase):
    def test_card_runtime_buttons_fit(self):
        # Repair and sell on item cards come from TGameGfxUI.cht [TGUI_ItemList], not the movie.
        text = "[TGUI_ItemList]\r\nRepairBtnLabelText = \"修理\"\r\nDropBtnLabelText = \"售出\"\r\n"
        glossary, bindings = tr.dictionary()
        rows = {r.key: tr.lookup("Localization/CHT/TGameGfxUI.cht", r, glossary, bindings) for r in ini.records(text)}
        self.assertEqual(rows["RepairBtnLabelText"].strip('"'), "Fix")
        self.assertEqual(rows["DropBtnLabelText"].strip('"'), "Sell")
        for word in ("Fix", "Sell"):
            self.assertLessEqual(label_width.width_units(word), BUTTON_BUDGET)

    def test_compare_popup_words(self):
        translate = ui_install.make_translate()
        for movie in ("NewLibrary", "Library_Panel"):
            hint = translate.for_movie(movie)("请将鼠标移到需要比较的同类型武器上")
            self.assertLessEqual(len(hint), 30, movie)
            self.assertEqual(translate.for_movie(movie)("武器比较"), "Compare")
        self.assertEqual(translate.for_movie("NewLibrary")("取消比较"), "Close")
        self.assertEqual(translate.for_movie("AvatarRoom")("取消比较"), "End")
