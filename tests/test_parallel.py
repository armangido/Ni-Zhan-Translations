"""Work spread over several cores comes back complete and in order."""
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import parallel  # noqa: E402
import test_parallel as me  # noqa: E402  (workers import the job by module name)

_OFFSET = None


def setup(offset):
    global _OFFSET
    _OFFSET = offset


def job(n):
    return n + _OFFSET


class Ordered(unittest.TestCase):
    def test_one_core_and_several_give_the_same_list(self):
        for jobs in ("1", "4"):
            with self.subTest(jobs), mock.patch.dict(os.environ, {"NZQQ_JOBS": jobs}):
                self.assertEqual(list(parallel.ordered(me.job, list(range(40)), me.setup, (100,))),
                                 list(range(100, 140)))


if __name__ == "__main__":
    unittest.main()
