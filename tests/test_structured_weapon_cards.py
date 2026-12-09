import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_weapon_cards as w
class WeaponCardsTest(unittest.TestCase):
    def test_ids_values_and_markup_preserved(self):
        line='WeaponCardArray=(WeaponCardID=1,WeaponCardName="名称",WeaponCardValidStage=1,WeaponCardQuality=2,WeaponCardChain1=0,WeaponCardChain2=0,WeaponCardChain3=0,WeaponCardBuyPrice=20,WeaponCardSellPrice=20,WeaponCardDescribe="伤害5%",WeaponCardDescribe2="效果",WeaponCardisMax=0,WeaponCardLevelUpCost=10)\r\n'
        out,n=w.replace(line+';'+line,{'名称':'Name'},{'伤害5%':'Damage 5%'})
        self.assertEqual((out,n),(line.replace('名称','Name').replace('伤害5%','Damage 5%')+';'+line,2))
        with self.assertRaises(ValueError):w.replace(line,{}, {'伤害5%':'Damage 6%'})
        marked=line.replace('伤害5%','效果#FFFF00名称#End')
        with self.assertRaises(ValueError):w.replace(marked,{}, {'效果#FFFF00名称#End':'Effect#FFFF00Name'})
