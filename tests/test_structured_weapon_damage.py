"""Damage text translation preserves the weapon type and numeric values."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_weapon_damage as damage

class WeaponDamageTests(unittest.TestCase):
    def test_description_only(self):
        row='WeaponDmgInfo=(WeaponTypes="武器",WeaponLevel=1,FirstMaterialItemID=2,FirstMaterialNum=3,SecondMaterialItemID=4,SecondMaterialNum=5,DmgScale=0.1,DmgDscrib="普攻伤害提升20%")\n'
        self.assertEqual(damage.replace(row,{'普攻伤害提升20%':'Normal damage +20%'}),(row.replace('普攻伤害提升20%','Normal damage +20%'),1))
        self.assertEqual(damage.replace(row,{'普攻伤害提升20%':'Normal damage +30%'}),(row,0))
        for bad in (row.replace('WeaponLevel=1','WeaponLevel=1,Extra=2'),row.replace('DmgScale=0.1','DmgScale=bad')):
            self.assertEqual(damage.replace(bad,{'普攻伤害提升20%':'Normal damage +20%'}),(bad,0))

if __name__=='__main__': unittest.main()
