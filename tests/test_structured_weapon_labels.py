import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_weapon_labels as w
class WeaponLabelsTest(unittest.TestCase):
    def test_only_labels_in_two_exact_shapes(self):
        lines=['WeaponInheritList = (nItemID = 1, nBeInheritItemId = 2, nResultWeaponItemId = 3, nResultWeaponDesc = "效果", nProficient = 0)\n','EndlessWeaponInfoList=(EndlessWeaponID=1, EWIName="名称", EWILevel=1, EWIDamageType=2,EWIDamageValue=140,EWIFixedDamageValue=9607780)\r\n']
        for i,(line,source,target) in enumerate(zip(lines,['效果','名称'],['Effect','Name'])):
            self.assertEqual(w.replace(line+';'+line,{source:target},i),(line.replace(source,target)+';'+line,1))
            with self.assertRaises(ValueError):w.replace(line,{source:'Name %s'},i)
