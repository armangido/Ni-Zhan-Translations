import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import nzqq_tr, tracking


class BaselineTest(unittest.TestCase):
    def test_baseline_detects_package_change(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "TGame"
            (root / "CookedPC").mkdir(parents=True)
            a = root / "CookedPC" / "A.u"; a.write_bytes(b"one")
            b = root / "CookedPC" / "B.upk"; b.write_bytes(b"two")
            manifest = {"version": "v155", "files": {}}
            base = {}
            r = tracking.status(root, manifest, None, nzqq_tr, baseline=base, save_baseline=True)
            self.assertEqual(set(base), {"CookedPC/A.u", "CookedPC/B.upk"})
            self.assertEqual(r["counts"], {"unchanged": 2})
            a.write_bytes(b"patched")
            b.unlink()
            (root / "CookedPC" / "C.u").write_bytes(b"x")
            r = tracking.status(root, manifest, None, nzqq_tr, baseline=base)
            self.assertEqual(r["files"]["CookedPC/A.u"], "changed-by-game")
            self.assertEqual(r["files"]["CookedPC/B.upk"], "missing")
            self.assertEqual(r["files"]["CookedPC/C.u"], "new")

    def test_cache_reused(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "TGame"
            (root / "CookedPC").mkdir(parents=True)
            (root / "CookedPC" / "A.u").write_bytes(b"one")
            cache = {}
            tracking.status(root, {"version": "v155", "files": {}}, None, nzqq_tr, cache=cache)
            self.assertEqual(len(cache), 1)


if __name__ == "__main__":
    unittest.main()
