import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from formats import structured_cards

class StructuredCardsTests(unittest.TestCase):
    def test_only_three_display_fields_are_replaced(self):
        row = ('CommonCardInfoArray=(CardIndex=1,CardName="卡",CardWorthStar=1,CardIconId=2,'
               'BattleRoundLimit=1,CardPerDamage=2,CardAmmo=6,CardGetPercent=0,'
               'CardDescription1="卡",CardDescription2="奖励2",HoldAmount=0,CollectProgress=-1,'
               'CardType=2,AddArmo=0,IgnoreArmo=0,AddHealth=0,bImmuneDamage=false,'
               'bImmuneDamageSometimes=false,bIgnoreImmuneDamage=false,AddDamage=0,AppliedObject=0)')
        text = row+'\r\n;'+row+'\r\n'+row.replace('CardType=2','CardType=2,Extra=1')+'\r\n'
        approved = {'name':{'卡':'Card'}, 'description1':{'卡':'Type'}, 'description2':{'奖励2':'Reward 2'}}
        result, count = structured_cards.replace(text, approved)
        self.assertEqual(count, 3)
        expected = row.replace('CardName="卡"','CardName="Card"').replace('CardDescription1="卡"','CardDescription1="Type"').replace('奖励2','Reward 2')
        self.assertEqual(result, expected+'\r\n;'+row+'\r\n'+row.replace('CardType=2','CardType=2,Extra=1')+'\r\n')
        self.assertEqual(structured_cards.replace(row, {'description2':{'奖励2':'Reward 3'}}), (row, 0))

if __name__ == '__main__': unittest.main()
