import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from formats import structured_skills as item, structured_item_labels

class StructuredItemLabelsTests(unittest.TestCase):
    def test_only_reviewed_labels_change(self):
        values={name:'0' for name in item.ITEM_BASE}
        values.update({name:'false' for name in item.ITEM_BOOLS})
        values.update({name:'""' for name in item.ITEM_STRINGS})
        values.update(ItemName='"mode"',RecModeDescr='"模式"',AdditionDescr='"奖励2"',RelevantItemIDArray='()')
        row='ItemDatas=('+','.join(name+'='+values[name] for name in item.ITEM_BASE)+')'
        text=row+'\r\n;'+row+'\r\n'+row.replace('nItemID=0','nItemID=0,Extra=1')+'\r\n'
        mapping={'RecModeDescr':{'模式':'Mode'},'AdditionDescr':{'奖励2':'Reward 2'}}
        actual,count=structured_item_labels.replace(text,mapping)
        expected=row.replace('RecModeDescr="模式"','RecModeDescr="Mode"').replace('AdditionDescr="奖励2"','AdditionDescr="Reward 2"')
        self.assertEqual(count,2)
        self.assertEqual(actual,expected+'\r\n;'+row+'\r\n'+row.replace('nItemID=0','nItemID=0,Extra=1')+'\r\n')
        self.assertEqual(structured_item_labels.replace(row,{'AdditionDescr':{'奖励2':'Reward 3'}}),(row,0))

if __name__=='__main__': unittest.main()
