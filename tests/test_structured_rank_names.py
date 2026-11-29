import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_rank_names as r
class RankNamesTest(unittest.TestCase):
    def test_preserves_skill_experience_and_rewards(self):
        line='RankDatas = (Level = 1, RankName = "新兵", ExpValue = 0, Node = "", Skill = "身强体壮", CommodityIDList = (5, 6), ItemIDList = ())\r\n'
        out,n=r.replace(line+';'+line,{'新兵':'Recruit'})
        self.assertEqual((out,n),(line.replace('新兵','Recruit')+';'+line,1))
        with self.assertRaises(ValueError):r.replace(line,{'新兵':'Rank %s'})
