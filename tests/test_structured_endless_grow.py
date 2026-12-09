"""Endless upgrade text changes preserve values and live placeholders."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_endless_grow as grow

class EndlessGrowTests(unittest.TestCase):
    def test_only_text_and_exact_placeholders_change(self):
        row='EndlessGrowCfg=(EndlessGrowID=1,EndlessGrowName="名称",EndlessGrowDesc="提升<font>+$num1$%</font>",EndlessGrowOrder=2,EndlessGrowLevel=3,EndlessGrowValueList=(0,0.5),UpgradeConsumeID=4,UpgradeConsumeNum=5)\r\n'
        expected=row.replace('EndlessGrowName="名称"','EndlessGrowName="Name"').replace('提升<font>+$num1$%</font>','Increase<font>+$num1$%</font>')
        self.assertEqual(grow.replace(row,{'名称':'Name'},{'提升<font>+$num1$%</font>':'Increase<font>+$num1$%</font>'}),(expected,2))
        self.assertEqual(grow.replace(row,{}, {'提升<font>+$num1$%</font>':'Increase<font>+$num2$%</font>'}),(row,0))
        for bad in (row.replace('EndlessGrowID=1','EndlessGrowID=1,Extra=1'),row.replace('EndlessGrowValueList=(0,0.5)','EndlessGrowValueList=(bad)')):
            self.assertEqual(grow.replace(bad,{'名称':'Name'},{}),(bad,0))

if __name__=='__main__': unittest.main()
