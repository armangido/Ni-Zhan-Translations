"""Legendary-weapon display edits preserve IDs and attributes."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_legend_weapons as legend

class LegendWeaponTests(unittest.TestCase):
    def test_only_name_and_source_change(self):
        row='LegendWeaponConfig=(WeaponID=1,WeaponName="武器",Quality=2,MaxStar=3,WeaponSource="活动",ExtAttrsDesc="属性",ExtAttrsMode="模式")\n'
        expected=row.replace('WeaponName="武器"','WeaponName="Weapon"').replace('WeaponSource="活动"','WeaponSource="Event"')
        self.assertEqual(legend.replace(row,{'武器':'Weapon'},{'活动':'Event'}),(expected,2))
        self.assertEqual(legend.replace(row,{'武器':'Invalid %s'},{}),(row,0))
        for bad in (row.replace('WeaponID=1','WeaponID=1,Extra=2'),row.replace('Quality=2','Quality=bad')):
            self.assertEqual(legend.replace(bad,{'武器':'Weapon'},{'活动':'Event'}),(bad,0))

if __name__=='__main__': unittest.main()
