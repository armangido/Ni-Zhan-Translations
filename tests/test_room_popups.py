import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import script_strings
import ui_install

CHECKBOX = "闯关模式下默认使用PVE角色"


class RoomPopupTests(unittest.TestCase):
    def test_room_buttons_use_one_word(self):
        movie = ui_install.make_translate().for_movie("MultiPlayerRoom")
        for source, english in (("踢出玩家", "Kick"), ("邀请玩家", "Invite"), ("观看模式", "Spectate")):
            self.assertEqual(movie(source), english)

    def test_pve_checkbox_line_is_shorter(self):
        movie = ui_install.make_translate().for_movie("Avatar")
        self.assertEqual(movie(CHECKBOX), "PvE defaults to PvE character")

    def test_character_popup_fits_the_script_slot(self):
        table = json.loads((ROOT / "overrides/script-strings.json").read_text("utf-8"))
        english = table["files"]["CookedPC/TGameGfxUI.u"]["角色不可拆卸"]
        old, new = script_strings.encode("角色不可拆卸", english, statement_follows=False)
        self.assertEqual(len(old), len(new))
        self.assertNotIn(script_strings.EX_NOTHING, new)


if __name__ == "__main__":
    unittest.main()
