"""Safety contract for fragment hint editing."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_fragment_hints as hints

class FragmentHintTests(unittest.TestCase):
    def test_only_hint_in_complete_records_changes(self):
        row='BestFragmentDatas=(FragmentType="类型",FragmentPropId=1,FragmentCommodityId=2,FragmentNeedNum=20,bCanBuy=False,AwardPropName="奖励",AwardPropId=3,FragmentExchangeChance=1,AwardPropDuration=-1,AwardPropNum=1,IsBroadcast=0,FragmentTips="碎片不足")\n'
        self.assertEqual(hints.replace(row,{'碎片不足':'Not enough fragments'}),(row.replace('碎片不足','Not enough fragments'),1))
        for bad in (row.replace('FragmentPropId=1','FragmentPropId=1,Extra=2'),row.replace('bCanBuy=False','bCanBuy=maybe'),row.replace('AwardPropName="奖励"','AwardPropName="奖励')):
            self.assertEqual(hints.replace(bad,{'碎片不足':'Not enough fragments'}),(bad,0))
        self.assertEqual(hints.replace(row,{'碎片不足':'Not enough %s'}),(row,0))

if __name__=='__main__': unittest.main()
