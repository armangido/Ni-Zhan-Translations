import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from formats import structured_rouge

class StructuredRougeTests(unittest.TestCase):
    def test_replaces_only_reviewed_shield_fields(self):
        row = ('RougeMapElementa=(NowMapID=21,RMEL_BossID=0,RMEL_BossName="",'
               'ElementalID=4,ElementalName="冰",ElementalEffect="寒",'
               'ElementalDefenseNum=220,ElementalDamageNum=4,EMShieldText1="说明1",'
               'EMShieldText2="说明2",EMShieldText3="说明3",EMShieldText4="说明4")')
        text = row+'\r\n;'+row+'\r\n'+row.replace('ElementalDamageNum=4', 'ElementalDamageNum=4,Extra=1')+'\r\n'
        actual, count = structured_rouge.replace(text, {'说明1':'Help 1','说明3':'Help 3','说明4':'Help 9'})
        self.assertEqual(count, 2)
        self.assertEqual(actual, text.replace('说明1','Help 1',1).replace('说明3','Help 3',1))

if __name__ == '__main__':
    unittest.main()
