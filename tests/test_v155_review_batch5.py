"""Regression checks for the second curated v155 parameter-comment pass."""
import unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))

import nzqq_tr as tr
from formats import ini,catalog
import v155_numeric_comment_review as comment
import v155_source_review_coverage as coverage
from v155_snapshot_helper import batch5_glossary


class NumericBatch5Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=tr.load(tr.ROOT/"drafts/v155-offline-mt-candidates.json")
        cls.by_source={r["source"]:r for r in cls.original["entries"]}
        cls.terms=tr.load(tr.ROOT/"overrides/v155_numeric_comment_terminology_batch5.json")
        cls.new=tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch5.json")
        cls.provenance=tr.load(tr.ROOT/"reports/v155-numeric-reviewed-batch5-provenance.json")
        cls.glossary=batch5_glossary()

    def test_all_645_source_pairs_are_exact_and_token_safe(self):
        self.assertEqual(len(self.new),645)
        self.assertEqual(len(self.provenance),645)
        self.assertEqual(set(self.new),{r["source"] for r in self.provenance})
        self.assertEqual(sum(r["source_occurrences_in_v155"] for r in self.provenance),1867)
        for row in self.provenance:
            source,target=row["source"],row["english"]
            self.assertEqual(self.new[source],target)
            self.assertEqual(self.glossary[source],target)
            self.assertEqual(row["method"],"curated_parameter_comment")
            self.assertIn(source,self.by_source)
            self.assertEqual(self.by_source[source]["occurrences"],
                             row["source_occurrences_in_v155"])
            match=comment.PREFIX.fullmatch(source)
            self.assertIsNotNone(match)
            number,sep,term=match.groups()
            self.assertTrue(target.startswith(number+sep))
            self.assertEqual(row["exact_comment_source"],term.strip())
            self.assertIn(term.strip(),self.terms)
            self.assertEqual(ini.NUMBER.findall(source),ini.NUMBER.findall(target))
            self.assertTrue(ini.valid(source,target))
            self.assertIsNone(catalog.assess(source,target))

    def test_no_duplicate_accepted_sources_across_batches(self):
        b4num=tr.load(tr.ROOT/"glossary/v155-numeric-reviewed.json")
        b4ui=tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch4.json")
        self.assertFalse(set(self.new)&set(b4num))
        self.assertFalse(set(self.new)&set(b4ui))
        self.assertEqual(len(self.glossary),40542)
        meta=tr.load(tr.ROOT/"reports/v155-numeric-reviewed-batch5-summary.json")
        self.assertEqual(meta["new_exact_source_mappings"],645)
        self.assertEqual(meta["total_source_occurrences"],1867)
        self.assertEqual(meta["game_files_changed"],0)
        self.assertEqual(meta["original_draft_sha256"],
                         tr.filehash(tr.ROOT/"drafts/v155-offline-mt-candidates.json"))
        self.assertEqual(meta["terminology_sha256"],
                         tr.filehash(tr.ROOT/"overrides/v155_numeric_comment_terminology_batch5.json"))

    def test_acceptance_report_is_current_while_previous_snapshot_retained(self):
        old=tr.load(tr.ROOT/"reports/v155-review-batch4-coverage.json")
        new=tr.load(tr.ROOT/"reports/v155-review-batch5-coverage.json")
        self.assertEqual(old["unique_sources_by_acceptance"]["accepted"],2100)
        self.assertEqual(old["manual_review_remaining"],17657)
        self.assertEqual(new["unique_sources_by_acceptance"]["accepted"],2745)
        self.assertEqual(new["manual_review_remaining"],17012)
        self.assertEqual(new["unique_sources_by_acceptance"]["strict_format_review"],280)
        self.assertEqual(new["occurrences_by_acceptance"]["accepted"] -
                         old["occurrences_by_acceptance"]["accepted"],1867)
        latest=coverage.summarize(self.original,self.glossary)
        for k,v in latest.items():
            self.assertEqual(new[k],v)
        self.assertTrue(new["machine_drafts_never_counted_as_accepted"])
        self.assertEqual(new["client_files_modified"],0)


if __name__=="__main__":
    unittest.main()
