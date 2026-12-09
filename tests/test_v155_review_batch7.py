"""Batch 7 source review and formatting preservation."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import nzqq_tr as tr
from formats import catalog, ini
import v155_review_manual_catalog as manual
import v155_source_review_coverage as coverage
from v155_snapshot_helper import batch6_glossary


class Batch7ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = tr.load(tr.ROOT / "drafts/v155-offline-mt-candidates.json")
        cls.manual = tr.load(tr.ROOT / "overrides/v155_ui_manual_batch7.json")
        cls.added = tr.load(tr.ROOT / "glossary/v155-ui-reviewed-batch7.json")
        cls.provenance = tr.load(tr.ROOT / "reports/v155-ui-reviewed-batch7-provenance.json")
        cls.baseline = batch6_glossary()

    def test_all_pairs_are_reviewed_queue_sources_with_safe_tokens(self):
        accepted, provenance, skipped, errors = manual.review(
            self.source, self.manual, self.baseline)
        self.assertEqual(accepted, self.added)
        self.assertEqual(provenance, self.provenance)
        self.assertFalse(skipped)
        self.assertFalse(errors)
        self.assertEqual(len(accepted), 189)
        for source, target in accepted.items():
            self.assertTrue(ini.valid(source, target))
            self.assertIsNone(catalog.assess(source, target))

    def test_rich_text_and_escaped_newline_survive_staging(self):
        source = ("使用$BacktrackName$和$WeaponName$可以兑换一把天启主武器"
                  "\\n兑换之后$BacktrackName$和$WeaponName$会消失")
        original = '[UI]\r\nExchange="' + source + '"\r\n'
        staged, count = ini.replace(original, lambda row: self.added.get(row.source))
        self.assertEqual(count, 1)
        self.assertIn("weapon.\\nAfter the exchange", staged)
        self.assertEqual(ini.TOKEN.findall(original), ini.TOKEN.findall(staged))
        rich_source = "<font color='#eb9102'>可购买$LeftBuyNum$次</font>"
        rich_original = '[UI]\r\nLimit="' + rich_source + '"\r\n'
        rich_staged, rich_count = ini.replace(rich_original, lambda row: self.added.get(row.source))
        self.assertEqual(rich_count, 1)
        self.assertEqual(ini.TOKEN.findall(rich_original), ini.TOKEN.findall(rich_staged))

    def test_batch7_coverage_snapshot_can_be_reproduced(self):
        self.assertFalse(self.baseline.keys() & self.added.keys())
        snapshot = dict(self.baseline)
        snapshot.update(self.added)
        calculated = coverage.summarize(self.source, snapshot)
        report = tr.load(tr.ROOT / "reports/v155-review-batch7-coverage.json")
        for key, value in calculated.items():
            self.assertEqual(report[key], value)
        self.assertEqual(report["source_queue_sha256"],
                         tr.filehash(tr.ROOT / "drafts/v155-offline-mt-candidates.json"))
        self.assertEqual(report["manual_review_remaining"], 16586)


if __name__ == "__main__":
    unittest.main()
