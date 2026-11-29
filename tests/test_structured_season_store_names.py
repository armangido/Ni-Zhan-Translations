"""Season-store names change only in the complete known schema."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_season_store as store

class SeasonStoreNameTests(unittest.TestCase):
    def test_name_only_and_fail_closed(self):
        row='LiZhanStoreConfig=(StoreIndex=1,StoreId=2,SeasonId=3,StoreName="名称",ImgIconID=4,Description="描述",RecycleBaseExp=-1,SkillType=0,StoreType=1,CanQuickFlag=1,DefaultSkillId=(3,5),CoreEntranceType=Core_Test)\n'
        self.assertEqual(store.replace_names(row,{'名称':'Name'}),(row.replace('StoreName="名称"','StoreName="Name"'),1))
        self.assertEqual(store.replace_names(row,{'名称':'Invalid %s'}),(row,0))
        for bad in (row.replace('StoreId=2','StoreId=2,Extra=1'),row.replace('DefaultSkillId=(3,5)','DefaultSkillId=(bad)')):
            self.assertEqual(store.replace_names(bad,{'名称':'Name'}),(bad,0))

if __name__=='__main__': unittest.main()
