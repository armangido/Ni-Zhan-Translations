"""Boss and chest label edits preserve all map and reward IDs."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_boss_chests as boss

class BossChestTests(unittest.TestCase):
    def test_nested_names_only(self):
        row='ADBossBoxMappings=(nMapId=1,AwardItemID=2,AwardTime=-1,BoxArray=((sBoxName="箱子",bExclusive=false,ItemIDArray=((ItemIDs=(3,4))),ItemAvailTimeArray=(-1),bShowInLoadingArray=(true))),BossArray=((sBossName="首领",nBossID=5,bExclusive=true)))\n'
        expected=row.replace('sBoxName="箱子"','sBoxName="Chest"').replace('sBossName="首领"','sBossName="Boss"')
        self.assertEqual(boss.replace(row,{'箱子':'Chest'},{'首领':'Boss'}),(expected,2))
        self.assertEqual(boss.replace(row,{'箱子':'Invalid %s'},{}),(row,0))
        for bad in (row.replace('nMapId=1','nMapId=1,Extra=2'),row.replace('nBossID=5','nBossID=bad'),row.replace('ItemIDs=(3,4)','ItemIDs=(bad)')):
            self.assertEqual(boss.replace(bad,{'箱子':'Chest'},{'首领':'Boss'}),(bad,0))

if __name__=='__main__': unittest.main()
