import importlib.util
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import gfx_writer
import ui_install
import ui_texture_captions as captions

ROOT = Path(__file__).resolve().parents[1]
REL = "CookedPC/UI/TGUI_Movies_NewUI_Armor.upk"
PILLOW = importlib.util.find_spec("PIL") is not None


class EmotesWindowTests(unittest.TestCase):
    def test_help_line_uses_the_short_wording_in_this_movie_only(self):
        translate = ui_install.make_translate({})
        movie = translate.for_movie("Expression")
        self.assertEqual((movie("玩法说明"), movie("局内长按"), movie("鼠标中键")), ("Guide", "Hold", "Middle"))
        self.assertNotEqual(translate("局内长按"), "Hold")

    def test_every_wheel_hint_is_replaced_and_centred(self):
        hints = ui_install.static_text_overrides()["Expression"]
        self.assertEqual(len(hints), 6)
        self.assertEqual({h["align"] for h in hints.values()}, {"center"})

    def test_pictures_are_listed(self):
        # the same package also holds two 新 badges (test_ui_texture_captions)
        self.assertEqual(sorted(captions.table(ROOT)[REL]),
                         sorted(["EpicList_I258", "LegendWeaponHandbook_I35",
                                 *("Expression_I" + n for n in "2F 65 83 9D 9F A1 A3".split())]))

    @unittest.skipUnless(PILLOW, "Pillow is required to draw captions")
    def test_ribbon_keeps_its_shape_and_loses_the_old_lettering(self):
        ribbon = bytearray(64 * 64 * 4)
        for y in range(64):
            for x in range(y, 64):
                white = 50 <= x < 58 and 6 <= y < 12    # clear of where the new label goes
                ribbon[(y * 64 + x) * 4:(y * 64 + x) * 4 + 4] = bytes(
                    (250, 250, 250, 255) if white else (225, 170, 10, 255))
        spec = captions.table(ROOT)[REL]["Expression_I83"]
        out = captions.repaint(bytes(ribbon), 64, 64, spec)
        self.assertEqual(out[3::4], bytes(ribbon[3::4]))
        self.assertEqual(tuple(out[(8 * 64 + 54) * 4:(8 * 64 + 54) * 4 + 3]), (225, 170, 10))


if __name__ == "__main__":
    unittest.main()
