"""Regression coverage for 2026-11-27 source-exact v155 review batch 4."""
import unittest
from collections import Counter
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))

import nzqq_tr as tr
from formats import ini,catalog
import v155_numeric_comment_review as number
import v155_review_manual_catalog as ui
import v155_source_review_coverage as coverage
from v155_snapshot_helper import batch5_glossary


class Batch4ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root=tr.ROOT
        cls.queue=tr.load(root/"drafts/v155-offline-mt-candidates.json")
        cls.original_sources={x["source"]:x for x in cls.queue["entries"]}
        cls.glossary=batch5_glossary()
        cls.number_lexicon=tr.load(root/"overrides/v155_numeric_comment_terminology.json")
        cls.number_gloss=tr.load(root/"glossary/v155-numeric-reviewed.json")
        cls.number_prov=tr.load(root/"reports/v155-numeric-reviewed-provenance.json")
        cls.ui_manual=tr.load(root/"overrides/v155_ui_manual_batch4.json")
        cls.ui_gloss=tr.load(root/"glossary/v155-ui-reviewed-batch4.json")
        cls.ui_prov=tr.load(root/"reports/v155-ui-reviewed-batch4-provenance.json")

    def test_numeric_comment_prefix_retained_losslessly(self):
        self.assertIsNone(number.make("100;未知条目",self.number_lexicon,{}))
        self.assertIsNone(number.make("100:伤害",self.number_lexicon,{}))
        self.assertIsNone(number.make("100;伤害;更多",self.number_lexicon,{}))
        self.assertIsNone(number.make("100;伤害",{},{}))
        examples=[
            ("0.1;伤害","0.1;Damage"),
            ("-5.2500;\t // 伤害值","-5.2500;\t // Damage value"),
            ("100.000000;//技能CD","100.000000;//Skill cooldown"),
        ]
        for source,expected in examples:
            result=number.make(source,self.number_lexicon,{})
            self.assertIsNotNone(result)
            self.assertEqual(result[0],expected)
            self.assertTrue(ini.valid(source,result[0]))
            self.assertIsNone(catalog.assess(source,result[0]))

    def test_all_numeric_source_prefixes_numbers_and_reviews(self):
        self.assertEqual(len(self.number_gloss),922)
        self.assertEqual(set(self.number_gloss),{r["source"] for r in self.number_prov})
        counts=Counter()
        for row in self.number_prov:
            src=row["source"]
            self.assertIn(src,self.original_sources)
            self.assertEqual(self.number_gloss[src],row["english"])
            self.assertEqual(row["source_occurrences_in_v155"],
                             self.original_sources[src]["occurrences"])
            match=number.PREFIX.fullmatch(src)
            self.assertIsNotNone(match)
            number_value,delimiter,term=match.groups()
            self.assertTrue(row["english"].startswith(number_value+delimiter))
            self.assertEqual(row["exact_comment_source"],term.strip())
            self.assertEqual(
                ini.NUMBER.findall(src),ini.NUMBER.findall(row["english"]))
            self.assertTrue(ini.valid(src,row["english"]))
            self.assertIsNone(catalog.assess(src,row["english"]))
            counts[row["method"]]+=1
        self.assertEqual(counts["curated_parameter_comment"],874)
        self.assertEqual(counts["existing_exact_parameter_comment"],48)
        self.assertEqual(sum(x["source_occurrences_in_v155"] for x in self.number_prov),2317)

    def test_all_ui_pairs_are_source_exact_and_token_safe(self):
        self.assertEqual(len(self.ui_gloss),237)
        self.assertEqual(set(self.ui_gloss),{x["source"] for x in self.ui_prov})
        for record in self.ui_prov:
            src=record["source"]
            self.assertIn(src,self.original_sources)
            self.assertIn(src,self.ui_manual)
            self.assertEqual(self.ui_gloss[src],record["english"])
            self.assertEqual(self.ui_manual[src],record["english"])
            self.assertEqual(record["source_occurrences_in_v155"],
                             self.original_sources[src]["occurrences"])
            self.assertEqual(record["method"],"manual_exact_phrase")
            self.assertTrue(ini.valid(src,record["english"]))
            self.assertIsNone(catalog.assess(src,record["english"]))
            self.assertEqual(
                sorted(ui.EXTRA_DYNAMIC.findall(src)),
                sorted(ui.EXTRA_DYNAMIC.findall(record["english"])))
        self.assertEqual(sum(x["source_occurrences_in_v155"] for x in self.ui_prov),3575)
        self.assertFalse(set(self.ui_gloss)&set(self.number_gloss))

    def test_review_rejects_dynamic_placeholders_markup_and_values(self):
        queue={"entries":[
            {"source":"每周登录value1天","priority":"ui_config","occurrences":1},
            {"source":"增加10%伤害","priority":"ui_config","occurrences":1},
            {"source":"技能加速{Speed}点","priority":"ui_config","occurrences":1},
            {"source":"攻击加成","priority":"ui_config","occurrences":1},
        ]}
        candidates={
            "每周登录value1天":"Log in over value2 days weekly",
            "增加10%伤害":"Increase damage by 20%",
            "技能加速{Speed}点":"Skill speed increases",
            "攻击加成":"Attack Bonus",
        }
        accepted,provenance,skipped,errors=ui.review(queue,candidates,{})
        self.assertEqual(accepted,{"攻击加成":"Attack Bonus"})
        self.assertEqual(len(errors),3)
        self.assertEqual(len(provenance),1)

    def test_republished_acceptance_audit_is_exact_and_qa_only(self):
        report=tr.load(tr.ROOT/"reports/v155-review-batch5-coverage.json")
        fresh=coverage.summarize(self.queue,self.glossary)
        for key,val in fresh.items():
            self.assertEqual(report[key],val)
        self.assertEqual(fresh["active_glossary_total_keys"],40542)
        self.assertEqual(fresh["unique_sources_by_acceptance"]["accepted"],2745)
        self.assertEqual(fresh["unique_sources_by_acceptance"]["strict_format_review"],280)
        self.assertEqual(fresh["unique_sources_by_acceptance"]["not_accepted"],16732)
        self.assertEqual(fresh["manual_review_remaining"],17012)
        self.assertTrue(fresh["machine_drafts_never_counted_as_accepted"])
        self.assertEqual(fresh["client_files_modified"],0)
        self.assertEqual(report["source_queue_sha256"],
                         tr.filehash(tr.ROOT/"drafts/v155-offline-mt-candidates.json"))

    def test_source_provenance_and_summary_fingerprints(self):
        entries=[
            ("reports/v155-ui-reviewed-batch4-summary.json",
             "overrides/v155_ui_manual_batch4.json",
             "glossary/v155-ui-reviewed-batch4.json",237),
            ("reports/v155-numeric-reviewed-summary.json",
             "overrides/v155_numeric_comment_terminology.json",
             "glossary/v155-numeric-reviewed.json",922),
        ]
        for report,manual,glossary,n in entries:
            meta=tr.load(tr.ROOT/report)
            self.assertEqual(meta.get("accepted_new_sources",meta.get("new_exact_source_mappings")),n)
            self.assertEqual(meta["game_files_modified"] if "game_files_modified" in meta else
                             meta["game_files_changed"],0)
            self.assertEqual(
                meta["original_draft_sha256"] if "original_draft_sha256" in meta else
                meta["input_source_sha256"],
                tr.filehash(tr.ROOT/"drafts/v155-offline-mt-candidates.json"))
            self.assertEqual(
                meta.get("manual_pairs_sha256",meta.get("terminology_sha256")),
                tr.filehash(tr.ROOT/manual))
            self.assertEqual(len(tr.load(tr.ROOT/glossary)),n)


if __name__=="__main__":
    unittest.main()
