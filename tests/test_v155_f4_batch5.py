"""Metadata-only verification of the 2026-11-27 batch-5 private F4 stage.

The private game assets never belong in Git or the test fixtures.
"""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import nzqq_tr as tr


class V155Batch5PrivateStagingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report=tr.load(tr.ROOT/"reports/v155-f4-batch5-staging.json")
        cls.acceptance=tr.load(tr.ROOT/"reports/v155-review-batch5-coverage.json")

    def test_new_source_queue_and_simple_ini_staging(self):
        r=self.report
        self.assertEqual(r["schema"],1)
        self.assertEqual(r["review_queue"]["unique_pending"],19757)
        self.assertEqual(r["review_queue_after_accepted_mappings"]["unique_pending"],17012)
        self.assertEqual(r["resolved_original_queue_keys"],2745)
        self.assertEqual(r["simple_ini"]["TGame"]["status"]["covered"],34626)
        self.assertEqual(r["simple_ini"]["TGame"]["status"]["missing"],15243)
        self.assertEqual(r["simple_ini"]["TGame"]["status"]["review"],316)
        self.assertEqual(r["simple_ini"]["Engine"]["status"]["covered"],122)
        self.assertEqual(r["structured_candidate_inventory"]["counts"]["state_missing"],15810)
        self.assertEqual(r["private_staging"]["TGame"],
                         {"files":188,"replacement_occurrences":34626})
        self.assertEqual(r["private_staging"]["Engine"],
                         {"files":4,"replacement_occurrences":122})
        self.assertEqual(self.acceptance["unique_sources_by_acceptance"]["accepted"],2745)
        self.assertEqual(self.acceptance["manual_review_remaining"],17012)

    def test_new_private_f4_roundtrip_and_no_live_client_install(self):
        r=self.report
        t=r["private_repacked"]["TGame"]
        e=r["private_repacked"]["Engine"]
        for record,count,files,replacements in (
            (t,382,188,34626),(e,23,4,122)):
            self.assertEqual(record["byte_exact_original_roundtrips"],count)
            self.assertEqual(record["files"],files)
            self.assertEqual(record["reviewed_replacements"],replacements)
            self.assertGreater(record["private_f4_bytes"],0)
            self.assertEqual(record["status"],"PRIVATE_STAGING_ONLY_NOT_INSTALLED")
        self.assertEqual(r["f4"]["TGame"]["exported"],382)
        self.assertEqual(r["f4"]["Engine"]["exported"],23)
        self.assertEqual(r["f4"]["TGame"]["integrity_failures"],8)
        self.assertEqual(r["input_manifest_sha256"],
                         tr.filehash(tr.ROOT/"versions/v155/manifest.json"))
        self.assertEqual(r["codec_sha256"],tr.filehash(tr.ROOT/"tools/nzqq_f4_codec.py"))
        self.assertNotIn("rows",r)
        self.assertNotIn("entries",r)


if __name__=="__main__":
    unittest.main()
