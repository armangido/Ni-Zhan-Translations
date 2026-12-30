import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import dogtags  # noqa: E402
import dogtag_editor  # noqa: E402
import player_install  # noqa: E402

try:
    dogtags.font(12)
    DRAW = True
except dogtags.captions.Unavailable:
    DRAW = False


def plate(shade, title=0, w=256, h=64):
    """A flat picture with a block of another shade where the title is."""
    rgba = bytearray(bytes((shade, shade, shade, 255)) * (w * h))
    for y in range(10, 24):
        for x in range(40, 120):
            rgba[(y * w + x) * 4:(y * w + x) * 4 + 3] = bytes((title, title, title))
    return {"w": w, "h": h, "fmt": "PF_DXT1", "blocks": b"", "rgba": bytes(rgba)}


class Choices(unittest.TestCase):
    def test_bad_input_is_dropped(self):
        got = dogtags.clean({"ph": None, "tags": {
            "10000": {"mode": "text", "text": "  Rookie ", "size": 15, "x": -3, "y": "7", "extra": 1},
            "../x": {"mode": "ph"}, "10001": {"mode": "delete"}, "10002": "ph"}})
        self.assertEqual(got, {"layout": 2, "left": None, "tags": {"10000": {"mode": "text", "text": "Rookie", "size": 15}}})

    def test_saved_where_the_installer_keeps_its_data(self):
        self.assertEqual(dogtags.settings_path(), player_install.data_root() / "dog-tags.json")

    def test_defaults(self):
        self.assertEqual(dogtags.default_choice(10000, True), {"mode": "ph"})
        self.assertEqual(dogtags.default_choice(11030, False), {"mode": "text"})
        self.assertEqual(dogtags.default_choice(99999, False), {"mode": "off"})     # no English name
        self.assertEqual(dogtags.default_choice(10237, True), {"mode": "text"})     # still Chinese in PH
        self.assertEqual(dogtags.default_choice(10019, True)["mode"], "text")       # Tagalog in PH
        self.assertEqual(dogtags.default_choice(10245, True), {"mode": "text"})     # another title in PH

    def test_nothing_saved_changes_nothing(self):
        self.assertEqual(dogtags.patch_package(b"package", None), b"package")
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(dogtags.load_settings(Path(d) / "dog-tags.json"))
            with mock.patch.object(dogtags, "settings_path", lambda: Path(d) / "dog-tags.json"):
                self.assertEqual(dogtags.fingerprint(), b"")
                self.assertIn("dogtag-editor.bat", dogtags.summary())

    def test_english_goes_beside_a_two_line_title(self):
        lines, _size, left, middle, _room = dogtags.layout(10354, {"mode": "text"}, 256, 64)
        self.assertEqual((lines, left, middle), (["Taurus", "2016"], 106, 22))

    def test_english_sits_right_of_the_title_above_the_name_row(self):
        for card in (11030, 10242, 99999):
            _lines, _size, left, middle, room = dogtags.layout(card, {"mode": "text", "text": "Brass"}, 256, 64)
            self.assertEqual((left, middle, left + room), (132, 20, 252))

    def test_one_setting_moves_the_words(self):
        self.assertEqual(dogtags.layout(11030, {"mode": "text"}, 256, 64, 150)[2], 150)
        self.assertEqual(dogtags.layout(11030, {"mode": "text", "x": 50}, 256, 64, 150)[2], 50)
        self.assertEqual(dogtags.layout(10354, {"mode": "text"}, 256, 64, 20)[2], 106)    # two-line title

    def test_places_saved_for_under_the_title_are_dropped(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "dog-tags.json"
            tags = {"11030": {"mode": "text", "x": 6}, "11031": {"mode": "text", "x": 8, "y": 50, "size": 14},
                    "11032": {"mode": "text", "x": 140, "y": 12}, "11033": {"mode": "off"}}
            path.write_text(json.dumps({"left": 6, "tags": tags}), "utf-8")
            got = dogtags.load_settings(path)
            self.assertIsNone(got["left"])
            self.assertEqual(got["tags"], {"11030": {"mode": "text"}, "11031": {"mode": "text", "size": 14},
                                           "11032": {"mode": "text", "x": 140, "y": 12}, "11033": {"mode": "off"}})
            dogtags.save_settings({"left": 150, "tags": {"11030": {"mode": "text", "x": 6}}}, path)
            got = dogtags.load_settings(path)      # saved since the move: kept as it is
        self.assertEqual((got["left"], got["tags"]["11030"]["x"]), (150, 6))

    def test_saving_makes_update_redo_the_ui_packages(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "dog-tags.json"
            with mock.patch.object(dogtags, "settings_path", lambda: path):
                before = (player_install.content_digest("v155"), player_install.piece_inputs("v155", "ui"),
                          player_install.piece_inputs("v155", "text"))
                dogtags.save_settings({"tags": {"10000": {"mode": "off"}}}, path)
                after = (player_install.content_digest("v155"), player_install.piece_inputs("v155", "ui"),
                         player_install.piece_inputs("v155", "text"))
        self.assertNotEqual(before[0], after[0])
        self.assertNotEqual(before[1], after[1])
        self.assertEqual(before[2], after[2])


class Pictures(unittest.TestCase):
    def test_same_art_ignores_the_title(self):
        self.assertTrue(dogtags.same_art(plate(90, title=250), plate(90, title=10)))
        self.assertFalse(dogtags.same_art(plate(90), plate(200)))
        self.assertFalse(dogtags.same_art(plate(90, w=512, h=128), plate(90, w=512, h=128)))

    def test_ph_and_off(self):
        game, ph = plate(90, title=250), plate(90, title=10)
        self.assertEqual(dogtags.render(10000, {"mode": "ph"}, game, ph), ph["rgba"])
        self.assertIsNone(dogtags.render(10000, {"mode": "off"}, game, ph))
        self.assertIsNone(dogtags.render(10000, {"mode": "ph"}, game, None))

    def test_long_words_stay_inside_the_room(self):
        lines, size, left, middle, room = dogtags.layout(10000, {"mode": "text", "text": "One | Two"}, 512, 128)
        self.assertEqual((lines, size, left, middle), (["One", "Two"], 22, 264, 40))

    @unittest.skipUnless(DRAW, "needs Pillow and Times New Roman Bold")
    def test_small_words_go_beside_the_title_and_leave_it_alone(self):
        game = plate(90, title=250)
        for text in ("A very long title that must shrink", "Two | lines"):
            out = dogtags.render(10000, {"mode": "text", "text": text}, game, None)
            box = dogtags.changed_box(game["rgba"], out, 256, 64)
            self.assertTrue(box[0] >= 129 and box[1] >= 4 and box[2] <= 255 and box[3] <= 36, (text, box))


class EditorPage(unittest.TestCase):
    def test_save_keeps_only_what_differs(self):
        editor = dogtag_editor.Editor.__new__(dogtag_editor.Editor)
        editor.game = mock.Mock(exports={10000: [], 11030: []})
        editor.matched = lambda card: card == 10000
        with tempfile.TemporaryDirectory() as d:
            editor.settings_file = Path(d) / "dog-tags.json"
            editor.save({"tags": {"10000": {"mode": "ph"}, "11030": {"mode": "text", "text": "Brass"},
                                  "99999": {"mode": "off"}}})
            saved = json.loads(editor.settings_file.read_text("utf-8"))
        self.assertEqual(saved, {"layout": 2, "left": None, "tags": {"11030": {"mode": "text", "text": "Brass"}}})


if __name__ == "__main__":
    unittest.main()
