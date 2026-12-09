import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_battle_pass_tasks as b
class BattlePassTest(unittest.TestCase):
    def test_preserves_task_ids_and_placeholders(self):
        line='BattlePassTaskDescriptionMaps = (TaskID = 1,TaskType = 2,GoBtnType = 0,TaskDescription = "登录value1天")\r\n'
        out,n=b.replace(line+';'+line,{'登录value1天':'Log in for value1 days'})
        self.assertEqual((out,n),(line.replace('登录value1天','Log in for value1 days')+';'+line,1))
        with self.assertRaises(ValueError):b.replace(line,{'登录value1天':'Log in for days'})
