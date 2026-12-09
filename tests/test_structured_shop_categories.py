import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_shop_categories as c
class ShopCategoriesTest(unittest.TestCase):
    def test_nested_types_preserved(self):
        line='ShopClassifyArray = ( Type=2, Name="武器", SecondClassifyArray = ((Type=1, Name="主武器", ThirdClassifyArray = ((Type=0,Name="步枪")))))\r\n'
        out,n=c.replace(line+';'+line,{'武器':'Weapons','主武器':'Primary','步枪':'Rifles'})
        self.assertEqual((out,n),(line.replace('武器','Weapons').replace('主Weapons','Primary').replace('步枪','Rifles')+';'+line,3))
        with self.assertRaises(ValueError):c.replace(line,{'武器':'Weapons %s'})
