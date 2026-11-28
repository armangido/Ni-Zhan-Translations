import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from formats import structured_rewards

class StructuredRewardsTests(unittest.TestCase):
    def test_only_exact_record_and_reviewed_text_change(self):
        source = ('GiftContentArray=(LevelLimit=5,GiftContent="奖励5")\r\n'
                  ';GiftContentArray=(LevelLimit=5,GiftContent="奖励5")\r\n'
                  'GiftContentArray=(LevelLimit=5,GiftContent="奖励5",Extra=1)\r\n'
                  'Other=(LevelLimit=5,GiftContent="奖励5")\r\n')
        result, count = structured_rewards.replace(source, {'奖励5': 'Reward 5'})
        self.assertEqual(count, 1)
        self.assertEqual(result, source.replace('奖励5', 'Reward 5', 1))

    def test_rejects_unsafe_or_wrong_number(self):
        source = 'GiftContentArray=(LevelLimit=5,GiftContent="奖励5")\n'
        for target in ('Reward 6', 'Reward "5"'):
            self.assertEqual(structured_rewards.replace(source, {'奖励5': target}), (source, 0))

if __name__ == '__main__':
    unittest.main()
