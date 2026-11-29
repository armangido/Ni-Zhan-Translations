import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_skill_names as s
class SkillNamesTest(unittest.TestCase):
    def test_strict_shapes_and_only_display_name(self):
        examples=['MassacreSkillList = (SkillGroupId=1,SkillLevel=1,SkillId=101590,SkillName="坚盾")\r\n','.TGDefNaturalSkillList = (SkillId=100650,SkillLevel=1,SkillName="大弹夹",SkillType=1,PositionIn=1,TalentLevel=1,Belong=1,bVisible=1)\n']
        for i,(line,source,target) in enumerate(zip(examples,['坚盾','大弹夹'],['Strong Shield','Extended Magazine'])):
            out,n=s.replace(line+';'+line,{source:target},i)
            self.assertEqual((out,n),(line.replace(source,target)+';'+line,1))
            with self.assertRaises(ValueError):s.replace(line,{source:'Bad %s'},i)
