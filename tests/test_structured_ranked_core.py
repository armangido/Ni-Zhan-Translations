import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from formats import structured_ranked_missions as mission, structured_core_stats as core

class RankedCoreTests(unittest.TestCase):
    def test_ranked_description_preserves_tokens_and_ids(self):
        row='NewPVPMissionListConfig=(NewPVPMissionGroupId=1,NewPVPMissionId=2,NewPVPMissionNeedNum=3,NewPVPMissionDesc="完成%d场",NewPVPMissionAwardNum=25,NewPVPActiveAwardNum=0)'
        self.assertEqual(mission.replace(row+'\r\n;'+row+'\r\n',{'完成%d场':'Complete %d matches'}),(row.replace('完成%d场','Complete %d matches')+'\r\n;'+row+'\r\n',1))
        self.assertEqual(mission.replace(row,{'完成%d场':'Complete matches'}),(row,0))
        self.assertEqual(mission.replace(row.replace('NewPVPMissionId=2','NewPVPMissionId=2,Extra=9'),{'完成%d场':'Complete %d matches'})[1],0)
    def test_nested_core_edits_only_descriptions(self):
        attr='(AttributeId=3,AttributeName="名称",AttributeType=2,AttributeDesc="伤害+$num$%",AttributeValue=200)'
        row='CoreConfigInfoList=(CoreItemId=1,ColorId=1,AttributeNum=3,CoreAttrList=('+','.join([attr]*3)+'))'
        actual,n=core.replace(row+'\n;'+row+'\n',{'伤害+$num$%':'Damage +$num$%'})
        self.assertEqual(n,3)
        self.assertEqual(actual,row.replace('伤害+$num$%','Damage +$num$%')+'\n;'+row+'\n')
        self.assertEqual(core.replace(row,{'伤害+$num$%':'Damage'})[1],0)
        self.assertEqual(core.replace(row.replace('AttributeNum=3','AttributeNum=2'),{'伤害+$num$%':'Damage +$num$%'})[1],0)

if __name__=='__main__': unittest.main()
