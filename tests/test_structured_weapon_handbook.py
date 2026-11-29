import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_weapon_handbook as h
class HandbookTest(unittest.TestCase):
    def test_nested_display_fields_preserve_identifiers(self):
        line='WeaponHandbookConfig=(HandbookID=2, HandbookName="名称", HandbookInfo="信息", WeaponNum=1,WeaponList=(12),AttrList=((HandbookID=2,HandbookMiniID=1, WeaponNum=1, StarLevel=0, AttrbuiteList=((AttrDesc="效果",AttrValue=5,GameModeType="模式",AttrValueType=0)))))\r\n'
        maps={'HandbookName':{'名称':'Name'},'HandbookInfo':{'信息':'Info'},'AttrDesc':{'效果':'Effect'}}
        out,n=h.replace(line+';'+line,maps)
        self.assertEqual((out,n),(line.replace('名称','Name').replace('信息','Info').replace('效果','Effect')+';'+line,3))
        with self.assertRaises(ValueError):h.replace(line,{'AttrDesc':{'效果':'Effect %s'}})
