import io
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import install_progress as ip  # noqa: E402


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class TTY(io.StringIO):
    def isatty(self):
        return True


class BarTests(unittest.TestCase):
    def test_plain_lines_every_ten_percent(self):
        out = io.StringIO()
        with ip.Bar("Loading screens", 50, stream=out) as bar:
            for n in range(51):
                bar.update(n, "map %d" % n)
        lines = out.getvalue().splitlines()
        self.assertEqual(len(lines), 10)
        self.assertEqual(lines[0], "  Loading screens: 10% (5/50) - map 5")
        self.assertEqual(lines[-1], "  Loading screens: 100% (50/50) - map 50")
        self.assertNotIn("\r", out.getvalue())

    def test_plain_lines_show_real_percent_for_few_steps(self):
        out = io.StringIO()
        bar = ip.Bar("Building", 6, stream=out, live=False)
        bar.update(1, "TGame: adding English")
        self.assertEqual(out.getvalue(), "  Building: 16% (1/6) - TGame: adding English\n")

    def test_live_bar_redraws_one_line_and_ends_it(self):
        out, clock = TTY(), FakeClock()
        with mock.patch.dict(os.environ, {"NZQQ_NO_PROGRESS": "", "TERM": "xterm"}):
            bar = ip.Bar("UI packages", 4, stream=out, clock=clock)
        self.assertTrue(bar.live)
        for n in range(5):
            clock.t += 1
            bar.update(n, "pkg%d.upk" % n)
        bar.done()
        text = out.getvalue()
        self.assertTrue(text.startswith("\r"))
        self.assertTrue(text.endswith("\n"))
        self.assertEqual(text.count("\n"), 1)
        self.assertIn("[###############---------------]  50%  2/4", text)
        self.assertIn("100%  4/4", text.rsplit("\r", 1)[1])

    def test_live_bar_pads_over_a_longer_previous_line(self):
        out = TTY()
        bar = ip.Bar("X", 2, stream=out, live=True)
        bar.update(0, "a very long note")
        bar.update(1, "")
        first, second = out.getvalue().split("\r")[1:]
        self.assertGreaterEqual(len(second), len(first))

    def test_eta_after_some_progress(self):
        clock = FakeClock()
        bar = ip.Bar("X", 100, stream=io.StringIO(), live=False, clock=clock)
        clock.t = 60
        bar.update(50)
        self.assertEqual(bar.eta(), "about 1 min left")
        bar.update(2)
        self.assertEqual(bar.eta(), "")  # too early to guess

    def test_no_progress_env_and_non_tty(self):
        with mock.patch.dict(os.environ, {"NZQQ_NO_PROGRESS": "1"}):
            self.assertFalse(ip.live_ok(TTY()))
        with mock.patch.dict(os.environ, {"NZQQ_NO_PROGRESS": "", "TERM": "xterm"}):
            self.assertFalse(ip.live_ok(io.StringIO()))
            self.assertTrue(ip.live_ok(TTY()))

    def test_callback_form_sets_total(self):
        out = io.StringIO()
        bar = ip.Bar("UI packages", 0, stream=out, live=False)
        bar(3, 3, "saving")
        self.assertEqual(out.getvalue(), "  UI packages: 100% (3/3) - saving\n")

    def test_unused_bar_prints_nothing(self):
        out = TTY()
        with ip.Bar("X", 0, stream=out, live=True):
            pass
        self.assertEqual(out.getvalue(), "")

    def test_broken_stream_never_raises(self):
        class Broken(io.StringIO):
            def write(self, s):
                raise OSError("console closed")
        bar = ip.Bar("X", 2, stream=Broken(), live=True)
        bar.update(1)
        bar.done()


class LoadingProgressTests(unittest.TestCase):
    def test_loading_install_reports_progress(self):
        import tempfile
        import json
        import hashlib
        import loading_install as li
        td = Path(tempfile.mkdtemp())
        game = td / "TGame"
        maps = game / "CookedPC/UI/Maps"
        maps.mkdir(parents=True)
        files = {}
        for k in "ABC":
            raw = (b"original-%s" % k.encode()) * 20
            (maps / ("HUD_Map_%s.upk" % k)).write_bytes(raw)
            files["CookedPC/UI/Maps/HUD_Map_%s.upk" % k] = {"map": k, "size": len(raw),
                                                             "sha256": hashlib.sha256(raw).hexdigest()}
        mp = td / "loading-manifest.json"
        mp.write_text(json.dumps({"schema": 1, "version": "v999", "files": files}))
        calls, logs = [], []
        n, _msgs, _summ = li.install(game, "v999", td / "backups", builder=lambda rel, raw: (raw.upper(), ["x"]),
                                     check_fonts=False, log=logs.append, manifest_file=mp,
                                     progress=lambda done, total, note: calls.append((done, total, note)))
        self.assertEqual(n, 3)
        self.assertEqual(calls, [(0, 3, "A"), (1, 3, "B"), (2, 3, "C"), (3, 3, "saving")])
        self.assertEqual(logs, [])


if __name__ == "__main__":
    unittest.main()
