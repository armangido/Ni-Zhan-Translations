import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_heaven_rewards as h
class HeavenRewardsTest(unittest.TestCase):
    def test_reward_metadata_and_percent_preserved(self):
        line='HeavenConfigArray = (ConfigID = 1, GroupID = 2, Weight = 50, RewardType = 3, RewardItemID = 4, RewardName = "移速+3%", RewardNum = 0, RewardTime = 24)\n'
        out,n=h.replace(line+';'+line,{'移速+3%':'Movement Speed +3%'})
        self.assertEqual((out,n),(line.replace('移速+3%','Movement Speed +3%')+';'+line,1))
        with self.assertRaises(ValueError):h.replace(line,{'移速+3%':'Movement Speed +4%'})
