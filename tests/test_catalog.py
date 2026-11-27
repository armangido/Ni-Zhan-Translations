import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from formats import catalog

class CatalogTests(unittest.TestCase):
    def doc(self,*entries):
        return {"version":"v999","entries":list(entries)}
    def test_exact_glossary_and_missing(self):
        rows=catalog.translate(self.doc({"id":"a","source":"取消"},{"id":"b","source":"新文本"},{"id":"c","source":"Already English"}),"v999",{"取消":"Cancel"},{})
        self.assertEqual(rows["counts"],{"covered":1,"missing":1,"not_chinese":1})
        self.assertEqual(rows["entries"][0]["english"],"Cancel")
        self.assertNotIn("english",rows["entries"][1])
    def test_json_quotes_markup_and_controls(self):
        self.assertIsNone(catalog.assess('<font color="#ffffff">你好</font>','<font color="#ffffff">Hello</font>'))
        self.assertIsNone(catalog.assess('"你好"','"Hello"'))
        self.assertIsNone(catalog.assess("你好\n%s","Hello\n%s"))
        self.assertEqual(catalog.assess("你好\n%s","Hello %s"),"control_characters")
        self.assertEqual(catalog.assess("你好 %s","Hello %d"),"format_tokens")
    def test_context_precedence(self):
        row={"id":"a","source":"取消","file":"Localization/CHT/A.cht","section":"UI","key":"Title","occurrence":1}
        key=(row["file"],row["section"],row["key"],row["source"])
        old={key:[{"english":"Back"}]}
        self.assertEqual(catalog.translate(self.doc(row),"v999",{"取消":"Cancel"},{},old)["entries"][0]["state"],"review_historical_context")
        result=catalog.translate(self.doc(row),"v999",{"取消":"Cancel"},{(*key[:3],1,key[3]):"Back"},old)
        self.assertEqual(result["entries"][0]["english"],"Back")
    def test_duplicate_and_version_errors(self):
        row={"id":"a","source":"取消"}
        with self.assertRaises(ValueError): catalog.translate(self.doc(row,row),"v999",{}, {})
        with self.assertRaises(ValueError): catalog.translate(self.doc(row),"v998",{}, {})
        with self.assertRaises(ValueError): catalog.translate(self.doc({"id":"a","source":"取消","file":"a"}),"v999",{}, {})
if __name__=="__main__": unittest.main()
