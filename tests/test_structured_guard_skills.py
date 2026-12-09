import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from formats import structured_guard_skills as g

class GuardSkillTests(unittest.TestCase):
    def test_only_descriptions_change(self):
        row=('ApocalypseGuardSkillList=(ApocalypseGuardId=1,ExclusiveSkillWeapon=2,ExclusiveSkillName="名称",'
             'ExclusiveSkillIconID=3,ExclusiveSkillCondition="名称",ExclusiveSkillDescription="独有%d",'
             'SkillName="名称",SkillIconID=4,SkillCondition="名称",SkillDescription="技能%d",SkillGetTips="名称")')
        text=row+'\r\n;'+row+'\r\n'+row.replace('SkillIconID=4','SkillIconID=4,Extra=1')+'\r\n'
        maps={'exclusive':{'独有%d':'Exclusive %d','名称':'Name'},'skill':{'技能%d':'Skill %d'}}
        actual,n=g.replace(text,maps)
        self.assertEqual(n,2);self.assertEqual(actual,text.replace('独有%d','Exclusive %d',1).replace('技能%d','Skill %d',1))
        self.assertEqual(g.replace(row,{'exclusive':{'独有%d':'Exclusive'}})[1],0)

if __name__=='__main__':unittest.main()
