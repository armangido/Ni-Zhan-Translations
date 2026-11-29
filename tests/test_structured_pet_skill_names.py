"""Pet awakening skill names are edited only in validated records."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_pet_skills as pet

class PetSkillNameTests(unittest.TestCase):
    def test_name_only_and_fail_closed(self):
        values={name:'0' for name,_ in pet.INLAID};values.update(PetLocation='"位置"',PetSkillName='"名称"',PetSkillDesc='"描述"',PetSkillDescType='(1,2)')
        row='PetAwakeInlaidSkillConfig=('+','.join(name+'='+values[name] for name,_ in pet.INLAID)+')\r\n'
        self.assertEqual(pet.replace_names(row,{'名称':'Name'}),(row.replace('PetSkillName="名称"','PetSkillName="Name"'),1))
        self.assertEqual(pet.replace_names(row,{'名称':'Invalid %s'}),(row,0))
        for bad in (row.replace('PetIndex=0','PetIndex=0,Extra=1'),row.replace('PetSkillDescType=(1,2)','PetSkillDescType=(bad)')):
            self.assertEqual(pet.replace_names(bad,{'名称':'Name'}),(bad,0))

if __name__=='__main__': unittest.main()
