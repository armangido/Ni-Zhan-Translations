import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_upgrade_dialog as s
class UpgradeDialogTest(unittest.TestCase):
    def test_fields_only_and_strict_structure(self):
        line='UpgradeDialogMoreMatrialInfosList=(wfItermIndex=1, wfItemID=20, wfItemName="名称", wfItemTipsName="名称", wfItemTipsDesInfos="增加5%")\n'
        out,n=s.replace(line+';'+line,{'名称':'Name'},{'增加5%':'Increase 5%'})
        self.assertEqual((out,n),(line.replace('名称','Name').replace('增加5%','Increase 5%')+';'+line,3))
        with self.assertRaises(ValueError):s.replace(line,{}, {'增加5%':'Increase 6%'})
