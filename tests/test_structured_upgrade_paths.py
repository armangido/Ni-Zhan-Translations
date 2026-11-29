import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_upgrade_paths as u
class UpgradePathsTest(unittest.TestCase):
    def test_only_valid_record_message(self):
        line='UpgradeItemTable=(ExchangeItemAmount = 1,ExchangeItemId = 1,ExchangeItemName = "名称",CostItemAmount = 2,CostItemId = 2,CostItemName = "名称",AchieveItemAmount = 1,AchieveItemId = 3,AchieveItemAvailTime = -1,AchieveItemName = "其他",CostItemShopItemId = -1,CostItemAchievedPathString = "未持有",UpgradeType = 0)\n'
        out,n=u.replace(line+';'+line,{'未持有':'Not owned'})
        self.assertEqual((out,n),(line.replace('未持有','Not owned')+';'+line,1))
        with self.assertRaises(ValueError):u.replace(line,{'未持有':'Not owned %s'})
