"""Affection level editing preserves nested reward IDs and requirements."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_favor_levels as favor

class FavorLevelTests(unittest.TestCase):
    def test_nested_name_fields_only(self):
        row='RoleLevelInfoConfig=(FavorRoleId=1,LevelRewardInfo=(FavorLevelId=2,FavorStageId=3,FavorStageName="初识",FavorStageLevel=4,FavorExp=5,ItemId=6,ItemName="奖励",ItemDescribe="说明",ItemType=2,ItemPeriod=-1,ItemCount=1,BreakthroughCostItem=(7,8),BreakthroughCostItemCount=(2,3)))\n'
        expected=row.replace('FavorStageName="初识"','FavorStageName="First Meeting"').replace('ItemName="奖励"','ItemName="Reward"')
        self.assertEqual(favor.replace(row,{'初识':'First Meeting'},{'奖励':'Reward'}),(expected,2))
        self.assertEqual(favor.replace(row,{'初识':'Invalid %s'},{}),(row,0))
        self.assertEqual(favor.replace_descriptions(row,{'说明':'Description'}),(row.replace('ItemDescribe="说明"','ItemDescribe="Description"'),1))
        self.assertEqual(favor.replace_descriptions(row,{'说明':'Invalid %s'}),(row,0))
        for bad in (row.replace('FavorRoleId=1','FavorRoleId=1,Extra=2'),row.replace('ItemId=6','ItemId=bad'),row.replace('BreakthroughCostItem=(7,8)','BreakthroughCostItem=(bad)')):
            self.assertEqual(favor.replace(bad,{'初识':'First Meeting'},{'奖励':'Reward'}),(bad,0))

if __name__=='__main__': unittest.main()
