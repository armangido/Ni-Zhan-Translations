import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from formats import catalog, ini
import nzqq_tr as tr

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
    def test_literal_percent_and_named_placeholders(self):
        self.assertIsNone(catalog.assess("掉率50％","Drop rate 50%"))
        self.assertEqual(catalog.assess("掉率50%","Drop rate 50"),"format_tokens")
        self.assertEqual(ini.TOKEN.findall("%nCount%NZ"),["%nCount%"])
        self.assertEqual(catalog.assess("需要%nCount%点","Requires %nPoints% points"),"format_tokens")
        self.assertEqual(ini.TOKEN.findall("%s%后无敌%d秒"),["%s","%","%d"])
        self.assertEqual(catalog.assess("敌人血量低于%s%后，无敌%d秒","Invulnerable for %d seconds below %s% HP"),"format_tokens")
        self.assertIsNone(catalog.assess("0.1%~0.35%奖励","Reward rate 0.1%-0.35%"))
    def test_numeric_width_and_grouping(self):
        self.assertIsNone(catalog.assess("１００００次","10,000 times"))
        self.assertEqual(catalog.assess("１００００次","1,000 times"),"numbers")
        self.assertEqual(catalog.assess("2级增加1次","Adds 1 use at level 2"),"numbers")
    def test_reviewed_exact_pair(self):
        src="第七天"; en="Day 7"
        doc=self.doc({"id":"a","source":src,"validation":"untrusted input"})
        result=catalog.translate(doc,"v999",{src:en},{},numeric_reviews={src:en})
        self.assertEqual(result["entries"][0]["validation"],"reviewed_numeric_equivalence")
        self.assertEqual(result["entries"][0]["english"],en)
        result=catalog.translate(doc,"v999",{src:"Day 8"},{},numeric_reviews={src:en})
        self.assertEqual(result["entries"][0]["state"],"review")
        self.assertNotIn("validation",result["entries"][0])
        self.assertEqual(catalog.translate(self.doc({"id":"b","source":"奖励%s"}),"v999",{"奖励%s":"Reward 1"},{},numeric_reviews={"奖励%s":"Reward 1"})["entries"][0]["state"],"review")
    def test_structured_itemtext_only(self):
        src='[{"ItemText":"取消","Status":0,"Index":1}]'
        en='[{"ItemText":"Cancel","Status":0,"Index":1}]'
        self.assertIsNone(catalog.assess(src,en))
        self.assertEqual(catalog.assess(src,en.replace('"Status":0','"Status":1')),"structured_json")
        self.assertEqual(catalog.assess(src,en.replace('"Index":1','"Index":true')),"structured_json")
        self.assertEqual(catalog.assess(src,en.replace('"Status":0','"Status": 0')),"structured_json")
    def historical_dictionary(self):
        glossary,bindings=tr.dictionary()
        for row in tr.format_corrections():
            self.assertEqual(glossary[row["source"]],row["english"])
            self.assertTrue(ini.valid(row["source"],row["english"]))
            self.assertIsNone(catalog.assess(row["source"],row["english"]))
            glossary[row["source"]]=row["previous_english"]
        return glossary,bindings

    def test_published_numeric_review_ledger(self):
        d,_=self.historical_dictionary()
        rows=tr.load(tr.ROOT/"overrides/content-reviewed-numbers.json")
        self.assertEqual(len({r["source"] for r in rows}),len(rows))
        for row in rows:
            self.assertEqual(d[row["source"]],row["english"])
            self.assertEqual(catalog.assess(row["source"],row["english"]),"numbers")
    def test_format_corrections_are_exact_and_preserve_prior_text(self):
        glossary,_=tr.dictionary()
        rows=tr.load(tr.ROOT/"reports/v155-format-reviewed-batch36-provenance.json")
        corrected=tr.load(tr.ROOT/"glossary/v155-format-reviewed-batch36.json")
        self.assertEqual(len(rows),89)
        self.assertEqual({r["source"] for r in rows},set(corrected))
        self.assertEqual(sum(r["source_occurrences_in_v155"] for r in rows),118)
        for row in rows:
            source=row["source"]
            self.assertEqual(glossary[source],row["english"])
            self.assertEqual(corrected[source],row["english"])
            self.assertTrue(ini.valid(source,row["english"]))
            self.assertIsNone(catalog.assess(source,row["english"]))
            self.assertTrue(not ini.valid(source,row["previous_english"]) or
                            catalog.assess(source,row["previous_english"]) is not None)

    def test_later_format_corrections_preserve_source_and_prior_wording(self):
        glossary,_=tr.dictionary()
        rows=tr.load(tr.ROOT/"reports/v155-format-reviewed-batch37-provenance.json")
        corrected=tr.load(tr.ROOT/"glossary/v155-format-reviewed-batch37.json")
        self.assertEqual(len(rows),48)
        self.assertEqual({r["source"] for r in rows},set(corrected))
        self.assertEqual(sum(r["source_occurrences_in_v155"] for r in rows),50)
        for row in rows:
            source=row["source"]
            self.assertEqual(glossary[source],row["english"])
            self.assertEqual(corrected[source],row["english"])
            self.assertTrue(ini.valid(source,row["english"]))
            self.assertIsNone(catalog.assess(source,row["english"]))
            self.assertTrue(not ini.valid(source,row["previous_english"]) or
                            catalog.assess(source,row["previous_english"]) is not None)

    def test_all_format_corrections_have_unique_sources_and_were_held(self):
        rows=tr.format_corrections()
        self.assertEqual(len(rows),len({row["source"] for row in rows}))
        for row in rows:
            source=row["source"]
            self.assertTrue(not ini.valid(source,row["previous_english"]) or
                            catalog.assess(source,row["previous_english"]) is not None)
            self.assertTrue(ini.valid(source,row["english"]))
            self.assertIsNone(catalog.assess(source,row["english"]))

    def test_corrected_numeric_reviews_keep_catalog_working(self):
        glossary,_=tr.dictionary()
        rows=tr.load(tr.ROOT/"overrides/content-reviewed-numbers.json")
        corrections=tr.format_corrections()
        numeric=tr.current_numeric_reviews(glossary,rows,corrections)
        for row in corrections:
            if any(old["source"]==row["source"] for old in rows):
                self.assertNotIn(row["source"],numeric)
        bad=dict(glossary); bad["2013年8月以前"]="bad"
        with self.assertRaisesRegex(ValueError,"stale numeric review"):
            tr.current_numeric_reviews(bad,rows,corrections)

    def test_context_hold_ledger_and_output(self):
        glossary,_=self.historical_dictionary()
        reviews={r["source"]:r["english"] for r in tr.load(tr.ROOT/"overrides/content-reviewed-numbers.json")}
        holds=tr.load(tr.ROOT/"reports/catalog-context-holds.json")
        expected={r["source"] for r in holds}
        self.assertEqual(len(expected),len(holds))
        remaining={src for src,dst in glossary.items() if (reason:=catalog.assess(src,dst)) and not (reason=="numbers" and reviews.get(src)==dst)}
        self.assertEqual(expected,remaining)
        for row in holds:
            self.assertEqual(glossary[row["source"]],row["english"])
            self.assertEqual(catalog.assess(row["source"],row["english"]),row["validation_reason"])
            self.assertTrue(row["required_evidence"])
        entries=[{"id":str(i),"source":r["source"],"english":r["english"],"validation":"untrusted"} for i,r in enumerate(holds)]
        result=catalog.translate(self.doc(*entries),"v999",glossary,{},numeric_reviews=reviews)
        self.assertEqual(result["counts"],{"review":len(holds)})
        for row in result["entries"]:
            self.assertNotIn("english",row)
            self.assertNotIn("validation",row)
    def test_full_historical_exchange(self):
        # Synthetic exchange built exclusively from existing mapping keys,
        # not an extraction from a game asset.
        glossary,_=self.historical_dictionary()
        reviews={r["source"]:r["english"] for r in tr.load(tr.ROOT/"overrides/content-reviewed-numbers.json")}
        holds=tr.load(tr.ROOT/"reports/catalog-context-holds.json")
        held={r["source"] for r in holds}
        for row in holds:
            for evidence in row["historical_evidence"]:
                self.assertEqual(tr.filehash(tr.ROOT/evidence["file"]),evidence["sha256"])
        entries=[{"id":str(i),"source":src} for i,src in enumerate(sorted(glossary))]
        result=catalog.translate(self.doc(*entries),"v999",glossary,{},numeric_reviews=reviews)
        self.assertEqual(len(result["entries"]),len(glossary))
        self.assertEqual(result["counts"],{"covered":len(glossary)-len(held),"review":len(held)})
        for expected,actual in zip(entries,result["entries"]):
            self.assertEqual(expected["id"],actual["id"])
            self.assertEqual(expected["source"],actual["source"])
            src=actual["source"]
            if src in held:
                self.assertNotIn("english",actual)
            else:
                self.assertEqual(actual["english"],glossary[src])
                if src in reviews:
                    self.assertEqual(actual["validation"],"reviewed_numeric_equivalence")
if __name__=="__main__": unittest.main()
