"""Safety contract for collection hint editing."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_collection_hints as hints

class CollectionHintsTests(unittest.TestCase):
    def test_only_hints_in_complete_records_change(self):
        row='ItemCollectionInfoConfigArray=(ItemYears=2020,ItemId=4,ItemType=11,MapId=3,ItemComeFromInfo=(ComeFromType=3,JumpToTab=0,WebAddress="地址",TipsMessage="等待活动",ItemShopId=0),ItemRewardInfo=(RewardExp=5,RewardItemId=0))\r\n'
        self.assertEqual(hints.replace(row,{'等待活动':'Wait for events'}),(row.replace('等待活动','Wait for events'),1))
        for bad in (row.replace('ItemId=4','ItemId=4,Extra=3'),row.replace('RewardExp=5','RewardExp=bad'),row.replace('WebAddress="地址"','WebAddress="地址')):
            self.assertEqual(hints.replace(bad,{'等待活动':'Wait for events'}),(bad,0))
        self.assertEqual(hints.replace(row,{'等待活动':'Wait %s'}),(row,0))

if __name__=='__main__': unittest.main()
