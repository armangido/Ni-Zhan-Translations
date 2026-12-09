"""Epic-collection changes preserve IDs, links and nested list structure."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_epic_collection as epic

class EpicCollectionTests(unittest.TestCase):
    def test_nested_description_only(self):
        row='MarkEpicSuitInfoArray=(EpicSuitId=1,EpicName="名称",EpicDescription="简介",ItemComeFromInfo=(ComeFromType=3,WebAddress="路径",JumpToTab=0),EpicItemInfoArray=((EpicItemId=2,EpicItemAddDescriptio="伤害5%")))\n'
        self.assertEqual(epic.replace(row,{'伤害5%':'Damage 5%'}),(row.replace('伤害5%','Damage 5%'),1))
        self.assertEqual(epic.replace(row,{'伤害5%':'Damage 6%'}),(row,0))
        expected=row.replace('EpicName="名称"','EpicName="Name"').replace('EpicDescription="简介"','EpicDescription="Summary"')
        self.assertEqual(epic.replace_headers(row,{'名称':'Name'},{'简介':'Summary'}),(expected,2))
        self.assertEqual(epic.replace_headers(row,{'名称':'Invalid %s'},{}),(row,0))
        for bad in (row.replace('EpicSuitId=1','EpicSuitId=1,Extra=2'),row.replace('EpicItemId=2','EpicItemId=bad'),row.replace('JumpToTab=0','JumpToTab=bad')):
            self.assertEqual(epic.replace(bad,{'伤害5%':'Damage 5%'}),(bad,0))

if __name__=='__main__': unittest.main()
