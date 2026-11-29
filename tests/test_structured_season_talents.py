import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_season_talents as s
class SeasonTalentTest(unittest.TestCase):
    def test_preserves_id_and_numeric_effects(self):
        line='TalentListConfig = (TalentId = 1001, TalentDesc = "伤害增加5%", TalentName = "名称")\r\n'
        out,n=s.replace(line+';'+line,{'名称':'Name'},{'伤害增加5%':'Damage increases 5%'})
        self.assertEqual((out,n),(line.replace('名称','Name').replace('伤害增加5%','Damage increases 5%')+';'+line,2))
        with self.assertRaises(ValueError):s.replace(line,{}, {'伤害增加5%':'Damage increases 6%'})
