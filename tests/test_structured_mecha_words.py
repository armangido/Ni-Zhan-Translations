"""Safety contract for armor-chip stat reference text."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_mecha_words as words

class MechaWordsTests(unittest.TestCase):
    def test_label_and_description_are_isolated(self):
        row='MecaWarFramClientChipsWordValueInfoList=(MecaChipWordID=1,MecaChipWordDiscibtion="生命",MecaChipWordType=2,MecaSkillChipWordDiscib="提高生命",MecaChipForWarFameMecaID=3,WarFameMecaSkillSlotID=-1)\n'
        self.assertEqual(words.replace(row,{'生命':'Health'}),(row.replace('MecaChipWordDiscibtion="生命"','MecaChipWordDiscibtion="Health"'),1))
        self.assertEqual(words.replace(row,{'提高生命':'Increase health'},'description'),(row.replace('MecaSkillChipWordDiscib="提高生命"','MecaSkillChipWordDiscib="Increase health"'),1))
        for bad in (row.replace('MecaChipWordID=1','MecaChipWordID=1,Extra=2'),row.replace('MecaChipWordType=2','MecaChipWordType=no')):
            self.assertEqual(words.replace(bad,{'生命':'Health'}),(bad,0))
        self.assertEqual(words.replace(row,{'生命':'Health %s'}),(row,0))

if __name__=='__main__': unittest.main()
