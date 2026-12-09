import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_upgrade_items as u
class UpgradeItemsTest(unittest.TestCase):
    def test_id_source_and_all_other_fields(self):
        line='UpgradeItemTable=(ExchangeItemAmount = 1,ExchangeItemId = 1,ExchangeItemName = "名称",CostItemAmount = 2,CostItemId = 2,CostItemName = "名称",AchieveItemAmount = 1,AchieveItemId = 3,AchieveItemAvailTime = -1,AchieveItemName = "其他",CostItemShopItemId = -1,CostItemAchievedPathString = "路径",UpgradeType = 0)\n'
        out,n=u.replace(line+';'+line,{'1':{'source':'名称','target':'Name'}})
        self.assertEqual((out,n),(line.replace('ExchangeItemName = "名称"','ExchangeItemName = "Name"')+';'+line,1))
        with self.assertRaises(ValueError):u.replace(line,{'1':{'source':'名称','target':'Name %s'}})
