import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_key_bindings as k

class KeyBindingsTest(unittest.TestCase):
    def test_description_only_and_strict_record(self):
        valid='KeyBindingStore=(Name="W",Command="GBA_MoveForward",Description="前进",Index=0,Editable=true)\r\n'
        commented=';'+valid
        unexpected=valid.replace('Editable=true','Editable=unknown')
        out,n=k.replace(valid+commented+unexpected,{'前进':'Move forward'})
        self.assertEqual(n,1)
        self.assertEqual(out,valid.replace('前进','Move forward')+commented+unexpected)
        with self.assertRaises(ValueError): k.replace(valid,{'前进':'Forward %s'})
