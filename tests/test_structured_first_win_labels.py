import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_first_win_labels as f
class FirstWinLabelsTest(unittest.TestCase):
    def test_only_two_labels_and_strict_record(self):
        line='FirstWinBoxAwardItemArray=(ModeId = 1,ModeName = "模式",MapId = 2,MapName = "地图",ItemId = 3,ItemName = "名称",IsLimit = 0,IsDebris = 1,IsForever = 1,IsSelected = 1,IsSkinItem = 0,SkinExclusiveItemId = 0,SkinTips = "")\r\n'
        out,n=f.replace(line+';'+line,{'模式':'Mode'},{'地图':'Map'})
        self.assertEqual((out,n),(line.replace('模式','Mode').replace('地图','Map')+';'+line,2))
        with self.assertRaises(ValueError):f.replace(line,{'模式':'Mode %s'}, {})
