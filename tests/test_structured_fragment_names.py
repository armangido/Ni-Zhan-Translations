import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_fragment_names as f
class FragmentNamesTest(unittest.TestCase):
    def test_id_and_source_preserve_fragment_type(self):
        line='BestFragmentDatas=(FragmentType = "名称", FragmentPropId = 1, FragmentCommodityId = 2, FragmentNeedNum = 20, bCanBuy = False,AwardPropName = "名称",AwardPropId = 3,FragmentExchangeChance = 1,AwardPropDuration = -1,AwardPropNum = 1,IsBroadcast = 0,FragmentTips = "Hint")\r\n'
        row={'3':{'source':'名称','target':'Name'}}
        self.assertEqual(f.replace(line+';'+line,row),(line.replace('AwardPropName = "名称"','AwardPropName = "Name"')+';'+line,1))
        self.assertEqual(f.replace(line,{'4':row['3']}),(line,0))
        with self.assertRaises(ValueError):f.replace(line,{'3':{'source':'名称','target':'Name %s'}})
