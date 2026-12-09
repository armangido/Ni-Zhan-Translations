import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from formats import structured_season_store

class StructuredSeasonStoreTests(unittest.TestCase):
    def test_only_reviewed_description_changes(self):
        row = ('LiZhanStoreConfig=(StoreIndex=1,StoreId=2,SeasonId=3,StoreName="名称",'
               'ImgIconID=4,Description="奖励2",RecycleBaseExp=-1,SkillType=0,StoreType=1,'
               'CanQuickFlag=1,DefaultSkillId=(3,5),CoreEntranceType=Core_Foo)')
        text = row+'\r\n;'+row+'\r\n'+row.replace('StoreType=1','StoreType=1,Extra=1')+'\r\n'
        result, count = structured_season_store.replace(text, {'奖励2':'Reward 2','名称':'Name'})
        self.assertEqual(count, 1)
        self.assertEqual(result, text.replace('奖励2','Reward 2',1))
        self.assertEqual(structured_season_store.replace(row, {'奖励2':'Reward 3'}), (row, 0))

if __name__ == '__main__': unittest.main()
