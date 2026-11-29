import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_abyss_boss_names as a
class AbyssBossNamesTest(unittest.TestCase):
    def test_only_name_in_valid_record(self):
        line='RougeMapElementa=(NowMapID=1,RMEL_BossID=2,RMEL_BossName="名称",ElementalID=3,ElementalName="元素",ElementalEffect="效果",ElementalDefenseNum=1,ElementalDamageNum=2,EMShieldText1="A",EMShieldText2="B",EMShieldText3="C",EMShieldText4="D")\n'
        self.assertEqual(a.replace(line+';'+line,{'名称':'Name'}),(line.replace('名称','Name')+';'+line,1))
        with self.assertRaises(ValueError):a.replace(line,{'名称':'Name %s'})
