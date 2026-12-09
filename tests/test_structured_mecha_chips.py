"""Safety contract for armor-chip display description editing."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_mecha_chips as chips

class MechaChipTests(unittest.TestCase):
    def test_only_description_in_complete_records_changes(self):
        row='MecaWarFramClientChipsInfoList=(MecaChipsID=1,MecaChipsName="名称",MecaChipsType="类型",MecaChipsSecondType="次类",MecaChipsIconId=2,MecaChipsBGColor="颜色",MecaICONSuperURL="路径",MecaICONTipsURL="路径",ChipDisInfosStr="描述",ChipWordDisStr="说明",DefaultNoSuitValue=0.2)\r\n'
        self.assertEqual(chips.replace(row,{'描述':'Description'}),(row.replace('ChipDisInfosStr="描述"','ChipDisInfosStr="Description"'),1))
        for bad in (row.replace('MecaChipsID=1','MecaChipsID=1,Extra=2'),row.replace('DefaultNoSuitValue=0.2','DefaultNoSuitValue=bad'),row.replace('ChipWordDisStr="说明"','ChipWordDisStr="说明')):
            self.assertEqual(chips.replace(bad,{'描述':'Description'}),(bad,0))
        self.assertEqual(chips.replace(row,{'描述':'Invalid %s'}),(row,0))
        self.assertEqual(chips.replace_stats(row,{'说明':'Stats'}),(row.replace('ChipWordDisStr="说明"','ChipWordDisStr="Stats"'),1))
        self.assertEqual(chips.replace_stats(row,{'说明':'Invalid %s'}),(row,0))
        self.assertEqual(chips.replace_names(row,{'名称':'Name'}),(row.replace('MecaChipsName="名称"','MecaChipsName="Name"'),1))
        self.assertEqual(chips.replace_names(row,{'名称':'Invalid %s'}),(row,0))

if __name__=='__main__': unittest.main()
