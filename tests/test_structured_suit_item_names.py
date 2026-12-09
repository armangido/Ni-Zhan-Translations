import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_suit_item_names as s
class SuitNamesTest(unittest.TestCase):
    def test_id_and_source_must_match(self):
        line='.SF5EffectSuitItemListInfors=(SF5SuitEffectItemID=12,SF5SuitEffectItemName="名称",SF5SuitEffectItemType=Main,bIsNewSuit=true)\r\n'
        row={'12':{'source':'名称','target':'Name'}}
        self.assertEqual(s.replace(line+';'+line,row),(line.replace('名称','Name')+';'+line,1))
        self.assertEqual(s.replace(line,{'13':row['12']}),(line,0))
        self.assertEqual(s.replace(line,{'12':{'source':'其他','target':'Name'}}),(line,0))
        with self.assertRaises(ValueError):s.replace(line,{'12':{'source':'名称','target':'Name %s'}})
