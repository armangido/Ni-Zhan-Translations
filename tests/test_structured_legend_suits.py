"""Legend-suit edits preserve nested item lists, levels and attributes."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_legend_suits as suits

class LegendSuitTests(unittest.TestCase):
    def test_nested_description_only(self):
        row='LegendWeaponSuitConfig=(SuitID=1,SuitName="套装",SuitWeaponIDList=(2,3),SuitAttrs=((RequiredNum=2,RequiredStar=1,Attrs=((AttrDesc="火伤害20",AttrGroup=4)))))\r\n'
        self.assertEqual(suits.replace(row,{'火伤害20':'Fire damage 20'}),(row.replace('火伤害20','Fire damage 20'),1))
        self.assertEqual(suits.replace(row,{'火伤害20':'Fire damage 30'}),(row,0))
        self.assertEqual(suits.replace_names(row,{'套装':'Set'}),(row.replace('SuitName="套装"','SuitName="Set"'),1))
        self.assertEqual(suits.replace_names(row,{'套装':'Invalid %s'}),(row,0))
        for bad in (row.replace('SuitID=1','SuitID=1,Extra=2'),row.replace('RequiredStar=1','RequiredStar=bad'),row.replace('AttrGroup=4','AttrGroup=bad')):
            self.assertEqual(suits.replace(bad,{'火伤害20':'Fire damage 20'}),(bad,0))

if __name__=='__main__': unittest.main()
