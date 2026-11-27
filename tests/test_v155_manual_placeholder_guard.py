"""Review gate must preserve bare substitution names found in UI text."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import v155_review_manual_catalog as manual


class ManualPlaceholderGuardTests(unittest.TestCase):
    def test_bare_item_name_cannot_be_dropped_or_changed(self):
        source = "您的道具【PropName】已消耗完"
        queue = {"entries": [{"source": source, "priority": "localization", "occurrences": 1}]}
        for target in ("Your item has been used up.", "Your item 【ItemName】 has been used up."):
            with self.subTest(target=target):
                accepted, _, _, errors = manual.review(queue, {source: target}, {})
                self.assertFalse(accepted)
                self.assertEqual(errors, [(source, "runtime_dynamic_identifiers")])

        target = "Your item 【PropName】 has been used up."
        accepted, _, _, errors = manual.review(queue, {source: target}, {})
        self.assertEqual(accepted, {source: target})
        self.assertFalse(errors)


if __name__ == "__main__":
    unittest.main()
