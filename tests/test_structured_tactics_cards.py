"""Tactical-card editing preserves attributes, numbers and record shape."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_tactics_cards as cards

class TacticsCardTests(unittest.TestCase):
    def test_only_reviewed_description_changes(self):
        values={name:'0' for name in cards.FIELDS};values.update(TacticsCardName='"名称"',TacticsCardDescribe='"伤害提高5%"',TacticsAttributeNum1='(1,2)')
        row='TacticsCardArray=('+','.join(name+'='+values[name] for name in cards.FIELDS)+')\r\n'
        self.assertEqual(cards.replace(row,{'伤害提高5%':'Damage increases by 5%'}),(row.replace('伤害提高5%','Damage increases by 5%'),1))
        self.assertEqual(cards.replace(row,{'伤害提高5%':'Damage increases by 6%'}),(row,0))
        self.assertEqual(cards.replace_names(row,{'名称':'Name'}),(row.replace('TacticsCardName="名称"','TacticsCardName="Name"'),1))
        self.assertEqual(cards.replace_names(row,{'名称':'Invalid %s'}),(row,0))
        for bad in (row.replace('TacticsCardID=0','TacticsCardID=0,Extra=1'),row.replace('TacticsAttributeNum1=(1,2)','TacticsAttributeNum1=(bad)')):
            self.assertEqual(cards.replace(bad,{'伤害提高5%':'Damage increases by 5%'}),(bad,0))

if __name__=='__main__': unittest.main()
