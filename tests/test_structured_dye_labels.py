"""Dye labels are edited only in complete records."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_dye_labels as dye

class DyeLabelsTests(unittest.TestCase):
    def test_label_fields_only(self):
        row='Dye_ItemConfigs=(Dye_RoleId=1,Dye_UniqueId=2,Dye_SuitId=3,Dye_SuitName="套装",Dye_SlotIndex=4,Dye_PartName="部件",Dye_Quality=5,Dye_SuitIndex=6,Dye_RefreshWeight=7)\n'
        expected=row.replace('Dye_SuitName="套装"','Dye_SuitName="Set"').replace('Dye_PartName="部件"','Dye_PartName="Part"')
        self.assertEqual(dye.replace(row,{'套装':'Set'},{'部件':'Part'}),(expected,2))
        self.assertEqual(dye.replace(row,{'套装':'Invalid %s'},{}),(row,0))
        for bad in (row.replace('Dye_RoleId=1','Dye_RoleId=1,Extra=2'),row.replace('Dye_Quality=5','Dye_Quality=bad')):
            self.assertEqual(dye.replace(bad,{'套装':'Set'},{'部件':'Part'}),(bad,0))

if __name__=='__main__': unittest.main()
