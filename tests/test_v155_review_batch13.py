"""Exact-source and runtime marker checks for the UI review."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import nzqq_tr as tr
import v155_review_manual_catalog as review
from formats import ini


class Batch13Tests(unittest.TestCase):
    def test_all_reviewed_pairs_match_original_queue_and_values(self):
        data=tr.load(tr.ROOT/"drafts/v155-offline-mt-candidates.json")
        pairs=tr.load(tr.ROOT/"overrides/v155_ui_manual_batch13.json")
        result,prov,skipped,errors=review.review(data,pairs,{})
        self.assertEqual(result,tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch13.json"))
        self.assertEqual(prov,tr.load(tr.ROOT/"reports/v155-ui-reviewed-batch13-provenance.json"))
        self.assertFalse(skipped)
        self.assertFalse(errors)
        self.assertEqual(len(result),81)
        self.assertEqual(sum(r["source_occurrences_in_v155"] for r in prov),411)
        for src,target in result.items():
            self.assertTrue(ini.valid(src,target))
            self.assertEqual(sorted(review.EXTRA_DYNAMIC.findall(src)),
                             sorted(review.EXTRA_DYNAMIC.findall(target)))


if __name__=="__main__":
    unittest.main()
