"""Element labels change only in validated map records."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_abyss_elements as elements

class AbyssElementTests(unittest.TestCase):
    def test_only_label_fields_change(self):
        v={name:'0' for name in elements.FIELDS};v.update({name:'""' for name in elements.STRINGS});v.update(ElementalName='"火盾"',ElementalEffect='"灼烧"')
        row='RougeMapElementa=('+','.join(name+'='+v[name] for name in elements.FIELDS)+')\n'
        expected=row.replace('ElementalName="火盾"','ElementalName="Fire Shield"').replace('ElementalEffect="灼烧"','ElementalEffect="Burn"')
        self.assertEqual(elements.replace(row,{'火盾':'Fire Shield'},{'灼烧':'Burn'}),(expected,2))
        self.assertEqual(elements.replace(row,{'火盾':'Invalid %s'},{}),(row,0))
        for bad in (row.replace('NowMapID=0','NowMapID=0,Extra=1'),row.replace('ElementalID=0','ElementalID=bad')):
            self.assertEqual(elements.replace(bad,{'火盾':'Fire Shield'},{'灼烧':'Burn'}),(bad,0))

if __name__=='__main__': unittest.main()
