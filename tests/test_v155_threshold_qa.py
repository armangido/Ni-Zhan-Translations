import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import nzqq_tr as tr
from formats import catalog, ini


class ThresholdReviewTests(unittest.TestCase):
    def test_ranked_threshold_and_exact_numeric_approval(self):
        source = '新排位赛中在杀敌数在达到2000人以上时，K/D比率高于1.5'
        glossary, _ = tr.dictionary()
        approvals = tr.current_numeric_reviews(
            glossary, tr.load(tr.ROOT / 'overrides/content-reviewed-numbers.json'),
            tr.format_corrections())
        english = glossary[source]
        self.assertIn('at least 2000 kills', english)
        self.assertIn('above 1.5', english)
        self.assertEqual(ini.NUMBER.findall(source), ini.NUMBER.findall(english))
        self.assertIsNone(catalog.assess(source, english))
        self.assertTrue(ini.valid(source, english))
        self.assertNotIn(source, approvals)

    def test_boss_count_is_inclusive(self):
        glossary, _ = tr.dictionary()
        source = '猎场模式单局使用天帝套斩杀boss3次以上。'
        self.assertIn('three or more times', glossary[source])
        self.assertTrue(ini.valid(source, glossary[source]))
        self.assertIsNone(catalog.assess(source, glossary[source]))

    def test_other_inclusive_thresholds(self):
        glossary, _ = tr.dictionary()
        approvals = tr.current_numeric_reviews(
            glossary, tr.load(tr.ROOT / 'overrides/content-reviewed-numbers.json'),
            tr.format_corrections())
        mech = '在机甲战中操作机甲时保持血量在15000点以上并获得最终胜利，累积达成10次'
        prepaid = '特授予内测预充值期间成功充值5000NZ点以上的玩家'
        self.assertIn('keeping HP at or above 15,000', glossary[mech])
        self.assertEqual(approvals[mech], glossary[mech])
        self.assertIn('at least 5,000 NZ Points', glossary[prepaid])


if __name__ == '__main__':
    unittest.main()
