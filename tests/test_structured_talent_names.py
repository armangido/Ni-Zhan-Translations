"""Talent name editing leaves description, IDs and levels unchanged."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_skills as skills

class TalentNameTests(unittest.TestCase):
    def test_name_only_and_fail_closed(self):
        row='.TGMassacreTalentList=(nTalentID=1,nGunType=2,nItemID=3,nTalentType=4,nTalentLevel=5,nSubTalentLevel=6,nTalentName="名称",nTalentDescription="描述")\n'
        self.assertEqual(skills.replace_talent_names(row,{'名称':'Name'}),(row.replace('nTalentName="名称"','nTalentName="Name"'),1))
        self.assertEqual(skills.replace_talent_names(row,{'名称':'Invalid %s'}),(row,0))
        for bad in (row.replace('nTalentID=1','nTalentID=1,Extra=2'),row.replace('nTalentLevel=5','nTalentLevel=bad')):
            self.assertEqual(skills.replace_talent_names(bad,{'名称':'Name'}),(bad,0))

if __name__=='__main__': unittest.main()
