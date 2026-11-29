"""Nested shop set changes must preserve IDs, tags, and list structure."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_shop_suits as suits

class ShopSuitTests(unittest.TestCase):
    def test_nested_description_only(self):
        row='ShopSuitArray=(nSuitType=1,sSuitName="套装",bDisableCompose=True,CommodityList=((nCommodityID=2,AddCommodityArray=((AddCommodityID=3,AddDescription="伤害<font>+5%</font>")))))\n'
        source='伤害<font>+5%</font>';target='Damage<font>+5%</font>'
        self.assertEqual(suits.replace(row,{source:target}),(row.replace(source,target),1))
        for bad in (row.replace('nCommodityID=2','nCommodityID=2,Extra=1'),row.replace('AddCommodityID=3','AddCommodityID=bad'),row.replace('bDisableCompose=True','bDisableCompose=maybe')):
            self.assertEqual(suits.replace(bad,{source:target}),(bad,0))
        self.assertEqual(suits.replace(row,{source:'Damage<font>+6%</font>'}),(row,0))
        self.assertEqual(suits.replace(row,{source:'Damage +5%'}),(row,0))
        self.assertEqual(suits.replace_names(row,{'套装':'Set'}),(row.replace('sSuitName="套装"','sSuitName="Set"'),1))
        self.assertEqual(suits.replace_names(row,{'套装':'Invalid %s'}),(row,0))

if __name__=='__main__': unittest.main()
