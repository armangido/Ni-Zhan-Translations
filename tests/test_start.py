import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import player_install  # noqa: E402
import self_update  # noqa: E402
import start  # noqa: E402

A, B = "a" * 40, "b" * 40


class StartTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "game" / "_english" / "translation"
        (self.root.parent / "backups").mkdir(parents=True)
        self.root.mkdir()
        (self.root / ".update-commit").write_text(A)
        self.state("installed", "same")
        for p in (mock.patch.object(start, "ROOT", self.root), mock.patch.object(start, "GAME", self.root.parents[1]),
                  mock.patch.object(player_install, "content_digest", lambda v: "same")):
            p.start()
            self.addCleanup(p.stop)

    def state(self, state, digest):
        (self.root.parent / "backups" / player_install.STATE_NAME).write_text(
            json.dumps({"state": state, "content_sha256": digest, "version": "v155"}))

    def check(self, newest, files=None):
        reply = self_update.UpdateError("no") if files is None else json.dumps(
            {"files": [{"filename": f} for f in files]}).encode()
        kind = {"side_effect": reply} if files is None else {"return_value": reply}
        with mock.patch.object(self_update, "newest_commit", lambda timeout: newest), \
                mock.patch.object(self_update, "fetch", **kind):
            return start.needs_window()

    def test_silent_when_nothing_is_new(self):
        self.assertFalse(self.check(A))
        self.assertFalse(self.check(None))  # no internet

    def test_window_only_for_changes_to_the_game(self):
        self.assertTrue(self.check(B, ["README.md", "overrides/ui-short.json"]))
        self.assertFalse(self.check(B, ["PROGRESS-v155.md", "tests/test_x.py"]))
        self.assertTrue(self.check(B))  # GitHub does not say what changed
        self.assertTrue(self.check(B, ["tests/%d" % i for i in range(300)]))

    def test_window_when_the_last_install_did_not_finish(self):
        self.state("installed", "older")
        self.assertTrue(self.check(A))
        self.state("uninstalled", "same")
        self.assertTrue(self.check(A))

    def test_slow_internet_does_not_hold_the_game(self):
        with mock.patch.object(start, "WAIT", 0.2), \
                mock.patch.object(self_update, "newest_commit", lambda timeout: time.sleep(2)):
            t = time.time()
            self.assertFalse(start.needs_window())
            self.assertLess(time.time() - t, 1)

    def test_any_error_still_starts_the_launcher(self):
        with mock.patch.object(start, "first_copy", lambda: True), mock.patch.object(start, "launch") as launch, \
                mock.patch.object(start, "game_is_running", side_effect=OSError):
            start.main()
        launch.assert_called_once_with(False)


if __name__ == "__main__":
    unittest.main()
