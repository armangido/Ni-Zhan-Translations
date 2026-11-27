"""Batch 8 ranked-match message review."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import nzqq_tr as tr
from formats import catalog, ini
import v155_review_manual_catalog as manual
import v155_source_review_coverage as coverage
from v155_snapshot_helper import batch7_glossary


class Batch8ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = tr.load(tr.ROOT / "drafts/v155-offline-mt-candidates.json")
        cls.manual = tr.load(tr.ROOT / "overrides/v155_ui_manual_batch8.json")
        cls.added = tr.load(tr.ROOT / "glossary/v155-ui-reviewed-batch8.json")
        cls.provenance = tr.load(tr.ROOT / "reports/v155-ui-reviewed-batch8-provenance.json")
        cls.baseline = batch7_glossary()

    def test_reviewed_pairs_and_coverage_snapshot(self):
        accepted, provenance, skipped, errors = manual.review(
            self.source, self.manual, self.baseline)
        self.assertEqual(accepted, self.added)
        self.assertEqual(provenance, self.provenance)
        self.assertFalse(skipped)
        self.assertFalse(errors)
        self.assertEqual(len(accepted), 105)
        for source, target in accepted.items():
            self.assertTrue(ini.valid(source, target))
            self.assertIsNone(catalog.assess(source, target))
        snapshot = dict(self.baseline)
        snapshot.update(self.added)
        report = tr.load(tr.ROOT / "reports/v155-review-batch8-coverage.json")
        for key, value in coverage.summarize(self.source, snapshot).items():
            self.assertEqual(report[key], value)
        self.assertEqual(report["manual_review_remaining"], 16481)

    def test_ranked_prompt_stages_with_markup_and_runtime_values_intact(self):
        source = "超越<font color='#C72C05'>$RankRate$%</font>玩家"
        original = '[UI]\r\nRank="' + source + '"\r\n'
        staged, count = ini.replace(original, lambda row: self.added.get(row.source))
        self.assertEqual(count, 1)
        self.assertEqual(staged,
                         '[UI]\r\nRank="Ahead of <font color=\'#C72C05\'>$RankRate$%</font> of players"\r\n')
        self.assertEqual(ini.TOKEN.findall(original), ini.TOKEN.findall(staged))


if __name__ == "__main__":
    unittest.main()
