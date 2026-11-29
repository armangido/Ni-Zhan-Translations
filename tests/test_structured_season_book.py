"""Nested season book changes must preserve all IDs and list structure."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_season_book as book

class SeasonBookTests(unittest.TestCase):
    def test_nested_description_only(self):
        item='(SeasonBookItemId=1,SeasonBookIconId=2,SeasonBookItemType=3,SeasonBookItemName="名称",MapItemDesc="伤害$num1$")'
        row='SeasonBookConfig=(SeasonId=17,MapArray=((MapId=4,MapName="地图",WeaponList=('+item+'),SkillList=(),MaterialList=(),EntryList=())))\r\n'
        self.assertEqual(book.replace(row,{'伤害$num1$':'Damage $num1$'}),(row.replace('伤害$num1$','Damage $num1$'),1))
        for bad in (row.replace('MapId=4','MapId=4,Extra=1'),row.replace('SeasonBookItemId=1','SeasonBookItemId=x'),row.replace('EntryList=()','EntryList=(')):
            self.assertEqual(book.replace(bad,{'伤害$num1$':'Damage $num1$'}),(bad,0))
        self.assertEqual(book.replace(row,{'伤害$num1$':'Damage $num2$'}),(row,0))
        self.assertEqual(book.replace_names(row,{'名称':'Name'}),(row.replace('SeasonBookItemName="名称"','SeasonBookItemName="Name"'),1))
        self.assertEqual(book.replace_names(row,{'名称':'Invalid %s'}),(row,0))

if __name__=='__main__': unittest.main()
