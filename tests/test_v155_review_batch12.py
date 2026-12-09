"""Source-exact checks for the second curated parameter review."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import nzqq_tr as tr
from formats import ini,catalog
import v155_numeric_comment_review as review


class Batch12Tests(unittest.TestCase):
    def test_reviewed_comments_preserve_values_and_explicit_identifiers(self):
        source=tr.load(tr.ROOT/"drafts/v155-offline-mt-candidates.json")
        rows={r["source"]:r for r in source["entries"]}
        terms=tr.load(tr.ROOT/"overrides/v155_numeric_comment_terminology_batch12.json")
        mappings=tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch12.json")
        provenance=tr.load(tr.ROOT/"reports/v155-numeric-reviewed-batch12-provenance.json")
        self.assertEqual(len(mappings),240)
        self.assertEqual(sum(r["source_occurrences_in_v155"] for r in provenance),1104)
        for row in provenance:
            src=row["source"]; target=row["english"]
            self.assertIn(src,rows)
            self.assertEqual(mappings[src],target)
            self.assertEqual(review.make(src,terms,{}),
                             (target,row["exact_comment_source"],"curated_parameter_comment"))
            self.assertEqual(ini.NUMBER.findall(src),ini.NUMBER.findall(target))
            self.assertTrue(ini.valid(src,target))
            self.assertIsNone(catalog.assess(src,target))
            if "ClipChangeTime01" in src:
                self.assertIn("ClipChangeTime01",target)


if __name__=="__main__":
    unittest.main()
