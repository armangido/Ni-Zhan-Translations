import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from formats import structured_favor_rewards as f

class FavorRewardsTests(unittest.TestCase):
    def test_only_description_changes_in_exact_nested_shape(self):
        row=('RoleLevelInfoConfig=(FavorRoleId=1,LevelRewardInfo=(FavorLevelId=2,FavorStageId=3,'
             'FavorStageName="名称",FavorStageLevel=1,FavorExp=5,ItemId=6,ItemName="名称",'
             'ItemDescribe="奖励2",ItemType=1,ItemPeriod=-1,ItemCount=1,BreakthroughCostItem=(),BreakthroughCostItemCount=()))')
        text=row+'\r\n;'+row+'\r\n'+row.replace('ItemId=6','ItemId=6,Extra=1')+'\r\n'
        actual,n=f.replace(text,{'奖励2':'Reward 2','名称':'Name'})
        self.assertEqual(n,1);self.assertEqual(actual,text.replace('奖励2','Reward 2',1))
        self.assertEqual(f.replace(row,{'奖励2':'Reward 3'}),(row,0))

if __name__=='__main__':unittest.main()
