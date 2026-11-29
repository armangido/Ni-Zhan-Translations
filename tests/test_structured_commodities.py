import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from formats import structured_commodities as c

class StructuredCommoditiesTests(unittest.TestCase):
    def test_replaces_only_description_and_rejects_unknown_shape(self):
        fields=[]
        for name in c.FIELDS:
            if name=='sItemDescription': value='"奖励2"'
            elif name in c.STRINGS: value='"名称"'
            elif name in c.ARRAYS: value='()'
            elif name in c.BOOLS: value='false'
            else: value='0'
            fields.append(name+'='+value)
        row='RawCommodityDatas=('+','.join(fields)+')'
        text=row+'\r\n;'+row+'\r\n'+row.replace('MoneyType=0','MoneyType=0,Extra=1')+'\r\n'
        actual,count=c.replace(text,{'奖励2':'Reward 2','名称':'Name'})
        self.assertEqual(count,1)
        self.assertEqual(actual,text.replace('奖励2','Reward 2',1))
        self.assertEqual(c.replace(row,{'奖励2':'Reward 3'}),(row,0))
        named, named_count=c.replace_names(text,{'名称':'Name'})
        self.assertEqual(named_count,1)
        self.assertEqual(named,text.replace('sItemName="名称"','sItemName="Name"',1))
        paths,path_count=c.replace_paths(text,{'名称':'Path'})
        self.assertEqual(path_count,1)
        self.assertEqual(paths,text.replace('sItemGetPath="名称"','sItemGetPath="Path"',1))
        self.assertEqual(c.replace_paths(row,{'名称':'Bad %s'}),(row,0))

if __name__ == '__main__': unittest.main()
