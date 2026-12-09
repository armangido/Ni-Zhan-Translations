"""Batch 6 source review and lossless UI message staging."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import nzqq_tr as tr
from formats import catalog, ini
import v155_review_manual_catalog as manual
import v155_source_review_coverage as coverage
from v155_snapshot_helper import batch5_glossary


class Batch6ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = tr.load(tr.ROOT / "drafts/v155-offline-mt-candidates.json")
        cls.manual = tr.load(tr.ROOT / "overrides/v155_ui_manual_batch6.json")
        cls.added = tr.load(tr.ROOT / "glossary/v155-ui-reviewed-batch6.json")
        cls.provenance = tr.load(tr.ROOT / "reports/v155-ui-reviewed-batch6-provenance.json")
        cls.baseline = batch5_glossary()

    def test_every_new_pair_is_source_exact_and_preserves_substitutions(self):
        accepted, provenance, skipped, errors = manual.review(
            self.source, self.manual, self.baseline)
        self.assertEqual(accepted, self.added)
        self.assertEqual(provenance, self.provenance)
        self.assertFalse(skipped)
        self.assertFalse(errors)
        self.assertEqual(len(accepted), 237)
        for source, target in accepted.items():
            self.assertTrue(ini.valid(source, target))
            self.assertIsNone(catalog.assess(source, target))
            self.assertEqual(sorted(manual.EXTRA_DYNAMIC.findall(source)),
                             sorted(manual.EXTRA_DYNAMIC.findall(target)))

    def test_reviewed_ui_message_is_staged_without_losing_its_token(self):
        source = "您的道具【PropName】已消耗完"
        original = '[UI]\r\nPropConsumeEmpty="' + source + '"\r\n'
        staged, count = ini.replace(original, lambda row: self.added.get(row.source))
        self.assertEqual(count, 1)
        self.assertEqual(staged,
                         '[UI]\r\nPropConsumeEmpty="Your item 【PropName】 has been used up."\r\n')

    def test_batch6_coverage_snapshot_can_be_reproduced(self):
        self.assertFalse(self.baseline.keys() & self.added.keys())
        snapshot = dict(self.baseline)
        snapshot.update(self.added)
        calculated = coverage.summarize(self.source, snapshot)
        report = tr.load(tr.ROOT / "reports/v155-review-batch6-coverage.json")
        for key, value in calculated.items():
            self.assertEqual(report[key], value)
        self.assertEqual(report["source_queue_sha256"],
                         tr.filehash(tr.ROOT / "drafts/v155-offline-mt-candidates.json"))
        self.assertEqual(report["manual_review_remaining"], 16775)


if __name__ == "__main__":
    unittest.main()
