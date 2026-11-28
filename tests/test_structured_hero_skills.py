import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from formats import structured_hero_skills as h

class HeroSkillTests(unittest.TestCase):
    def test_both_shapes_preserve_fields(self):
        rows=['TGATDGrowSystemHeroDataArray=(HeroId=1,Name="名字",MaxLevel=2,Space="2x2",Time=0,OccupationType="输出",SkillDescription="伤害%d")',
              'TGATDDeviceGunDataArray=(HeroId=1,Name="名字",MaxLevel=0,Space="",Time=0,IsDeployable=1,SkillDescription="伤害%d")']
        for row in rows:
            text=row+'\n;'+row+'\n'+row.replace('HeroId=1','HeroId=1,Extra=1')+'\n'
            actual,n=h.replace(text,{'伤害%d':'Damage %d','名字':'Name'})
            self.assertEqual(n,1);self.assertEqual(actual,text.replace('伤害%d','Damage %d',1))
            self.assertEqual(h.replace(row,{'伤害%d':'Damage'})[1],0)

if __name__=='__main__':unittest.main()
