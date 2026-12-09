"""The explicit review option cannot promote unrelated glossary phrases."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import v155_numeric_comment_review as review


class CuratedOnlyTests(unittest.TestCase):
    def test_only_explicit_terms_are_reused(self):
        rows=[{"source":"4;伤害","priority":"gameplay_config","occurrences":1},
              {"source":"5;范围","priority":"gameplay_config","occurrences":1}]
        terms={"伤害":"Damage"}
        known={"范围":"Range"}
        accepted,_,_=review.build(rows,terms,known,reuse_existing=False)
        self.assertEqual(accepted,{"4;伤害":"4;Damage"})
        accepted,_,_=review.build(rows,terms,known)
        self.assertEqual(accepted,{"4;伤害":"4;Damage","5;范围":"5;Range"})


if __name__=="__main__":
    unittest.main()
