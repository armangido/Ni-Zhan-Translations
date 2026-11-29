import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_first_win_items as f
class FirstWinTest(unittest.TestCase):
    def test_only_matching_id_and_name(self):
        line='FirstWinBoxAwardItemArray=(ModeId = 1,ModeName = "模式",MapId = 2,MapName = "地图",ItemId = 3,ItemName = "名称",IsLimit = 0,IsDebris = 1,IsForever = 1,IsSelected = 1,IsSkinItem = 0,SkinExclusiveItemId = 0,SkinTips = "")\r\n'
        m={'3':{'source':'名称','target':'Name'}}
        self.assertEqual(f.replace(line+';'+line,m),(line.replace('ItemName = "名称"','ItemName = "Name"')+';'+line,1))
        self.assertEqual(f.replace(line,{'4':m['3']}),(line,0))
        with self.assertRaises(ValueError):f.replace(line,{'3':{'source':'名称','target':'Name %s'}})
