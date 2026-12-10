"""Regression checks for the final v155 source-review inventory."""
import hashlib
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import nzqq_tr as tr
from formats import catalog, ini
from v155_review_manual_catalog import EXTRA_DYNAMIC


class CompletionReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.queue = tr.load(tr.ROOT / "drafts/v155-offline-mt-candidates.json")
        cls.sources = {row["source"] for row in cls.queue["entries"]}
        cls.glossary, _ = tr.dictionary()
        cls.unwritten = tr.load(
            tr.ROOT / "reports/v155-accepted-no-writer-complex-20261209.json"
        )["entries"]

    def test_complex_review_preserves_tokens_and_is_not_activated(self):
        seen = set()
        for row in self.unwritten:
            source, english = row["source"], row["english"]
            self.assertIn(source, self.sources)
            self.assertNotIn(source, seen)
            seen.add(source)
            self.assertNotIn(source, self.glossary)
            self.assertEqual(row["status"], "accepted, no validated writer")
            self.assertFalse(ini.valid(source, english))
            self.assertIsNone(catalog.assess(source, english), source)
            self.assertEqual(ini.TOKEN.findall(source), ini.TOKEN.findall(english))
            self.assertEqual(ini.NUMBER.findall(source), ini.NUMBER.findall(english))
            self.assertEqual(source.count('"'), english.count('"'))
            self.assertEqual(sorted(EXTRA_DYNAMIC.findall(source)),
                             sorted(EXTRA_DYNAMIC.findall(english)))

    def test_resolved_strict_pairs_are_exact_and_record_prior_wording(self):
        rows = tr.load(tr.ROOT / "reports/v155-strict-format-resolved-20261209.json")["accepted"]
        self.assertEqual(len(rows), len({row["source"] for row in rows}))
        for row in rows:
            source, english, previous = row["source"], row["english"], row["prior_english"]
            self.assertIn(source, self.sources)
            self.assertEqual(self.glossary[source], english)
            self.assertTrue(ini.valid(source, english), source)
            self.assertIsNone(catalog.assess(source, english), source)
            self.assertEqual(ini.TOKEN.findall(source), ini.TOKEN.findall(english))
            self.assertEqual(ini.NUMBER.findall(source), ini.NUMBER.findall(english))
            self.assertTrue(not ini.valid(source, previous) or
                            catalog.assess(source, previous) is not None)

    def test_hold_report_covers_remaining_sources_by_exact_value_or_hash(self):
        unwritten = {row["source"] for row in self.unwritten}
        expected = set()
        for source in self.sources:
            english = self.glossary.get(source)
            if source not in unwritten and (
                english is None or not ini.valid(source, english)
                or catalog.assess(source, english) is not None
            ):
                expected.add(hashlib.sha256(source.encode("utf-8")).hexdigest())
        represented = []
        text = (tr.ROOT / "reports/v155-remaining-holds-20261209.md").read_text()
        for line in text.splitlines():
            if not line.startswith("- "):
                continue
            value = line[2:].rsplit(" — `", 1)[0]
            if value.startswith("SHA-256 "):
                digest = value.split()[1]
            else:
                source = value[1:-1] if value.startswith("`") else json.loads(value)
                digest = hashlib.sha256(source.encode("utf-8")).hexdigest()
            represented.append(digest)
        self.assertEqual(len(represented), len(set(represented)))
        self.assertEqual(set(represented), expected)


if __name__ == "__main__":
    unittest.main()
