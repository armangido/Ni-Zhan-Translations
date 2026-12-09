import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from formats import structured_description_labels as d
class HelpLabelsTest(unittest.TestCase):
    def test_preserves_content_keys_and_dimensions(self):
        line='.DescriptionMappings = (DecriptionType = Type_One,LabelName = "规则",nRowCount = 1,nColumnCount = 1,nIconWidth = 256,nIconHeight = 50,ShowArray = ((Content = "Rule_0")))\r\n'
        self.assertEqual(d.replace(line+';'+line,{'规则':'Rules'}),(line.replace('规则','Rules')+';'+line,1))
        with self.assertRaises(ValueError):d.replace(line,{'规则':'Rules %s'})
