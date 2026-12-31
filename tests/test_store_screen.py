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
from formats import catalog, ini, structured_shop_categories as shop

HAN = re.compile(r"[\u3400-\u9fff]")
CATEGORIES = json.loads((ROOT / "overrides/v155_shop_categories_batch199.json").read_text("utf-8"))
# Store category records written the way v155 ships them in DefaultCommonDataLibrary.ini.
SHOP_LINES = (
    'ShopClassifyArray = ( Type=0, Name="首页")\r\n'
    'ShopClassifyArray = ( Type=1, Name="推荐", SecondClassifyArray = ((Type=0, Name="新品")))\r\n'
    'ShopClassifyArray = ( Type=2, Name="武器", SecondClassifyArray = ((Type=-1, Name="全部"), '
    '(Type=1, Name="主武器", ThirdClassifyArray = ((Type=0,Name="步枪"), (Type=1,Name="狙击枪"), '
    '(Type=2,Name="机枪"), (Type=3,Name="冲锋枪"), (Type=4,Name="霰弹枪"))), (Type=2, Name="副武器"), '
    '(Type=3, Name="近身武器"), (Type=4, Name="投掷武器"), (Type=5, Name="戒指"), (Type=6, Name="武器零件")))\r\n'
    'ShopClassifyArray = ( Type=3, Name="角色", SecondClassifyArray = ((Type=-1, Name="全部"), '
    '(Type=1, Name="通用"), (Type=2, Name="头部"), (Type=3, Name="面部"), (Type=4, Name="腰部")))\r\n'
    'ShopClassifyArray = ( Type=4, Name="道具", SecondClassifyArray = ((Type=-1, Name="全部"), '
    '(Type=1, Name="喷漆道具"), (Type=2, Name="竞技类"), (Type=3, Name="闯关类"), (Type=4, Name="弹匣类"), '
    '(Type=5, Name="其他"), (Type=6, Name="技能"), (Type=7, Name="陷阱")))\r\n'
    'ShopClassifyArray = ( Type=5, Name="网吧")\r\n'
    'ShopClassifyArray = ( Type=6, Name="战队", SecondClassifyArray = ((Type=0, Name="挂件")))\r\n'
    'ShopClassifyArray = ( Type=7, Name="非卖品")\r\n'
    'ShopClassifyArray = ( Type=8, Name="月券")\r\n'
    'ShopClassifyArray = ( Type=9, Name="战令")\r\n'
)
# The Compare button on a store card shows "Cmp" whole but cuts "Comp", so the card buttons
# get the same budget as the Depot card buttons.
BUTTON_BUDGET = label_width.width_units("Ext.")
CARD_BUTTONS = ("比较", "取消", "购买", "赠送", "索取", "评测", "试枪", "试用", "展示")
BADGES = ("会员", "礼包", "特价", "热卖", "极品", "限时")
FILTERS = ("显示全部", "只显示GP商品", "只显示NZ点商品", "只显示月券商品")


class StoreTabTests(unittest.TestCase):
    def test_every_store_tab_is_translated_and_the_records_keep_their_shape(self):
        changed, count = shop.replace(SHOP_LINES, CATEGORIES)
        self.assertFalse(HAN.search(changed), changed)
        self.assertEqual(count, len(re.findall(r'Name="', SHOP_LINES)))
        for source, target in zip(SHOP_LINES.splitlines(), changed.splitlines()):
            self.assertEqual(re.sub(r'"[^"]*"', '""', source), re.sub(r'"[^"]*"', '""', target))
        self.assertIn('Name="Arms"', changed)
        self.assertIn('Name="Snipers"', changed)

    def test_store_tab_labels_are_short_and_valid(self):
        for source, target in CATEGORIES.items():
            self.assertTrue(ini.valid(source, target), (source, target))
            self.assertIsNone(catalog.assess(source, target), (source, target))
            self.assertFalse(HAN.search(target), target)
            # Tabs sit in a fixed row of cells; keep every label near the width of its Chinese.
            self.assertLessEqual(label_width.width_units(target), 2 * label_width.width_units(source) + 160,
                                 (source, target))

    def test_store_movie_uses_the_same_tab_names_as_the_config(self):
        store = ui_install.make_translate().for_movie("ShopRoom")
        for source in ("首页", "推荐", "新品", "武器", "全部", "主武器", "步枪", "狙击枪", "机枪",
                       "冲锋枪", "霰弹枪", "网吧", "角色", "道具", "战队", "非卖品"):
            self.assertEqual(store(source), CATEGORIES[source], source)


class StoreButtonTests(unittest.TestCase):
    def setUp(self):
        self.translate = ui_install.make_translate()
        self.store = self.translate.for_movie("ShopRoom")
        self.new_store = self.translate.for_movie("ShopRoomNew")

    def test_card_buttons_fit_and_stay_english(self):
        for movie, store in (("ShopRoom", self.store), ("ShopRoomNew", self.new_store)):
            for source in CARD_BUTTONS:
                target = store(source)
                if movie == "ShopRoomNew" and source not in ("比较", "购买", "试枪", "试用"):
                    continue
                self.assertIsNotNone(target, (movie, source))
                self.assertFalse(HAN.search(target), (movie, source, target))
                self.assertLessEqual(label_width.width_units(target), BUTTON_BUDGET, (movie, source, target))
                self.assertEqual(store.label(source), target)
        self.assertEqual(self.store("比较"), "Cmp")
        self.assertEqual(self.new_store("比较"), "Cmp")
        # The help button keeps the Depot word.
        self.assertEqual(self.store("说明"), "Info")

    def test_badges_and_filters_are_short(self):
        for source in BADGES:
            target = self.store(source)
            self.assertFalse(HAN.search(target), target)
            self.assertLessEqual(label_width.width_units(target), 2 * label_width.width_units(source), (source, target))
        for source in FILTERS:
            target = self.store(source)
            self.assertFalse(HAN.search(target), target)
            self.assertLessEqual(label_width.width_units(target), 650, (source, target))

    def test_short_words_stay_inside_the_store(self):
        self.assertNotEqual(self.translate("比较"), "Cmp")


class StoreCartPopupTests(unittest.TestCase):
    def test_cart_popup_buttons_fit(self):
        # "Purchase all items in the cart?" shows these two buttons; "Shopping cart" ran past its button.
        glossary = tr.dictionary()[0]
        self.assertEqual(glossary["购物车"], "Cart")
        self.assertLessEqual(label_width.width_units(glossary["退出商城"]), label_width.width_units("Exit the store"))


class StoreConsumptionTests(unittest.TestCase):
    def test_consumption_window_words_are_short(self):
        # The three tabs and the How to Obtain cell were cut ("GP Transac", "Purchase ItemC").
        glossary = tr.dictionary()[0]
        self.assertEqual([glossary[k] for k in ("GP清单", "月券清单", "NZ点清单")], ["GP", "Vouchers", "NZ Pts"])
        self.assertEqual(glossary["购买商品"], "Purchase")


class StorePriceTests(unittest.TestCase):
    def test_price_units_are_short(self):
        bindings = tr.dictionary()[1]
        file, section = "Localization/CHT/utgame.cht", "TGOnlineShopData"
        self.assertEqual(bindings[(file, section, "UnitName_Num", 1, "个")], "pc")
        self.assertEqual(bindings[(file, section, "UnitName_Day", 1, "天")], "d")
        self.assertEqual(bindings[(file, section, "UnitName_Hour", 1, "小时")], "h")


if __name__ == "__main__":
    unittest.main()
