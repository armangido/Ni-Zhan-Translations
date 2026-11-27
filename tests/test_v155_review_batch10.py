"""Source and formatting checks for reviewed interface translations."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import nzqq_tr as tr
import v155_review_manual_catalog as manual
from formats import ini


class Batch10Tests(unittest.TestCase):
    def test_reviewed_pairs_match_original_queue(self):
        queue=tr.load(tr.ROOT/"drafts/v155-offline-mt-candidates.json")
        pairs=tr.load(tr.ROOT/"overrides/v155_ui_manual_batch10.json")
        glossary=tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch10.json")
        accepted,provenance,skipped,errors=manual.review(queue,pairs,{})
        self.assertEqual(accepted,glossary)
        self.assertEqual(provenance,tr.load(tr.ROOT/"reports/v155-ui-reviewed-batch10-provenance.json"))
        self.assertFalse(skipped)
        self.assertFalse(errors)
        self.assertEqual(len(accepted),43)
        self.assertEqual(sum(row["source_occurrences_in_v155"] for row in provenance),45)

    def test_protection_message_keeps_markup_and_escaped_lines(self):
        source="游戏保护模式<font color='#FF0000'>生效中！</font> \\n此敏感操作已被限制，请您耐心等待模式结束后操作。\\n（限制剩余时间请查看大厅提示）"
        target=tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch10.json")[source]
        self.assertTrue(ini.valid(source,target))
        self.assertEqual(ini.TOKEN.findall(source),ini.TOKEN.findall(target))


if __name__ == "__main__":
    unittest.main()
