import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_storage as s
class StorageTest(unittest.TestCase):
    def test_exact_record_changes_only_display_fields(self):
        line='TalentGrowUpStorageList=(StorageId=1,StorageIconId=2,StorageGunId=3,StorageName="名称",StorageDes="增加5%")\r\n'
        out,n=s.replace(line+';'+line,{'名称':'Name'},{'增加5%':'Increase 5%'})
        self.assertEqual((out,n),(line.replace('名称','Name').replace('增加5%','Increase 5%')+';'+line,2))
        with self.assertRaises(ValueError):s.replace(line,{}, {'增加5%':'Increase 6%'})
