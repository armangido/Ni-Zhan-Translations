import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from formats import structured_pet_skills as p

class PetSkillTests(unittest.TestCase):
    def test_both_schemas_translate_only_reviewed_description(self):
        for key,fields in (('PetAwakeInlaidSkillConfig',p.INLAID),('PetAwakeSkillConfig',p.AWAKE)):
            parts=[]
            for name,kind in fields:
                if name=='PetSkillDesc': value='"伤害$num1$"'
                elif kind==p.Q: value='"内部"'
                elif kind==p.A: value='(1,2)'
                else: value='0'
                parts.append(name+'='+value)
            row=key+'=('+','.join(parts)+')';text=row+'\r\n;'+row+'\r\n'+row.replace('PetIndex=0','PetIndex=0,Extra=9')+'\r\n'
            actual,n=p.replace(text,{'伤害$num1$':'Damage $num1$','内部':'Internal'})
            self.assertEqual(n,1)
            self.assertEqual(actual,text.replace('伤害$num1$','Damage $num1$',1))
            self.assertEqual(p.replace(row,{'伤害$num1$':'Damage'})[1],0)

if __name__=='__main__':unittest.main()
