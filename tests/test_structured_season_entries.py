"""Safety contracts for season entry description editing."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_season_entries as entry

class SeasonEntryTests(unittest.TestCase):
    def test_only_description_and_exact_placeholder_order(self):
        row='EntryListConfig = (EntryId = 20, EntryDesc = "伤害$num1$，持续$num2$秒", EntryName = "[橙]名称", EntryNumType1 = 2, EntryNumType2 = 2)\r\n'
        source='伤害$num1$，持续$num2$秒';target='Damage $num1$ for $num2$ seconds'
        self.assertEqual(entry.replace(row,{source:target}),(row.replace(source,target),1))
        self.assertEqual(entry.replace(row,{source:'Damage $num2$ for $num1$ seconds'}),(row,0))
        translated=row.replace(source,target)
        self.assertEqual(entry.replace(translated,{target:'Bonus $num1$ for $num2$ seconds'}),(translated.replace(target,'Bonus $num1$ for $num2$ seconds'),1))
        self.assertEqual(entry.replace(translated,{'Other $num1$ for $num2$ seconds':'Bonus $num1$ for $num2$ seconds'}),(translated,0))
        for bad in (row.replace('EntryId = 20','EntryId = 20, Unknown = 1'),row.replace('EntryNumType1 = 2','EntryNumType1 = bad'),row.replace('EntryName = "[橙]名称"','EntryName = "[橙]名称')):
            self.assertEqual(entry.replace(bad,{source:target}),(bad,0))

if __name__=='__main__': unittest.main()
