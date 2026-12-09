"""Synthetic contracts for isolated item-library text staging."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_skills

class StructuredItemTests(unittest.TestCase):
    def test_short_item_only_changes_approved_text_fields(self):
        line='ItemDatas=(ItemName="internal",nItemID=1,ResID1=2,ResID2=3,bDefaultItem=true,bDroppable=false,bCanDonate=false,Location=-1,ItemChineseName="名字",Description="说明",bHasUniqueness=false,bHidden=true)\r\n'
        rewrite=getattr(structured_skills,'replace_item',lambda text,names,descriptions:(text,0))
        expected=line.replace('ItemChineseName="名字"','ItemChineseName="Name"').replace('Description="说明"','Description="Description"')
        self.assertEqual(rewrite(line,{'名字':'Name'},{'说明':'Description'}),(expected,2))
        for bad in (line.replace('nItemID=1','nItemID=1,Extra=2'),line.replace('bDroppable=false','bDroppable=maybe'),line.replace('Description="说明"','Description="说明')):
            self.assertEqual(rewrite(bad,{'名字':'Name'},{'说明':'Description'}),(bad,0))
        self.assertEqual(rewrite(line,{'名字':'Bad "quote"'},{'说明':'Bad %s'}),(line,0))

    def test_empty_throw_range_is_preserved_in_full_record(self):
        from formats import structured_skills as item
        values={name:'0' for name in item.ITEM_BASE}
        values.update({name:'false' for name in item.ITEM_BOOLS})
        values.update({name:'""' for name in item.ITEM_STRINGS})
        values.update(ItemName='"internal"',ItemChineseName='"名字"',Description='"说明"',RelevantItemIDArray='(0,1)',ThrowRage='')
        line='.ItemDatas=('+','.join(name+'='+values[name] for name in item.ITEM_BASE)+')\n'
        expected=line.replace('ItemChineseName="名字"','ItemChineseName="Name"').replace('Description="说明"','Description="Description"')
        self.assertEqual(item.replace_item(line,{'名字':'Name'},{'说明':'Description'}),(expected,2))
        bad=line.replace('nItemID=0','nItemID=')
        self.assertEqual(item.replace_item(bad,{'名字':'Name'},{'说明':'Description'}),(bad,0))

if __name__=='__main__':
    unittest.main()
