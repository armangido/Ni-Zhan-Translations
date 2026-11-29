"""Safety contracts for reviewed weapon-skin display fields."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_weapon_skins as skins

class WeaponSkinTests(unittest.TestCase):
    def test_only_display_fields_change(self):
        row='WeaponSkinItemDatas=(ItemName="内名",ResID1=1,ResID2=2,nSkinItemId=3,nWeaponItemId=4,nItemIconID=5,nCommodityID=0,WeaponSpecialIcon="",GainPathDescr="路径",ItemChineseName="名称",Description="说明",nUniversalSkinID=6,FrameStyle="样式",BackrgroundImgId=7,PropSkinType=8,PropertiesDesc=("甲","乙","丙"))\r\n'
        expected=row.replace('ItemChineseName="名称"','ItemChineseName="Name"').replace('Description="说明"','Description="Description"')
        self.assertEqual(skins.replace(row,{'名称':'Name'},{'说明':'Description'}),(expected,2))
        for bad in (row.replace('ResID1=1','ResID1=1,Unknown=2'),row.replace('nSkinItemId=3','nSkinItemId=no'),row.replace('PropertiesDesc=("甲","乙","丙")','PropertiesDesc=(broken)'),row.replace('Description="说明"','Description="说明')):
            self.assertEqual(skins.replace(bad,{'名称':'Name'},{'说明':'Description'}),(bad,0))
        self.assertEqual(skins.replace(row,{'名称':'Bad "quote"'},{'说明':'Bad %s'}),(row,0))

if __name__=='__main__': unittest.main()
