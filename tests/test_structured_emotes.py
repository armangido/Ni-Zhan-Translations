import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_emotes as e
class EmotesTest(unittest.TestCase):
    def test_nested_labels_and_ids(self):
        line='.GroupBtnConfig = (GroupId = 2,GroupName = "分组",ExpressionItemArray =((ExpressionIDForever = 1 ,ExpressionIDDue =2,ExpressionName = "名称" ,bObligate = false)))\r\n'
        out,n=e.replace(line+';'+line,{'分组':'Group'},{'名称':'Name'})
        self.assertEqual((out,n),(line.replace('分组','Group').replace('名称','Name')+';'+line,2))
        with self.assertRaises(ValueError):e.replace(line,{}, {'名称':'Name %s'})
