"""Profile window: the PvE mode tabs and map name, which the game's script fills at run time."""
import hashlib
import json
import struct
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import create_room_gfx as cr  # noqa: E402
import profile_gfx as profile  # noqa: E402

TABS = ("塔防战", "欢乐防线", "无尽塔防", "生存战", "保卫战", "围剿战")


def function(name, body):
    """A top-level DefineFunction holding body."""
    header = name.encode() + b"\0" + struct.pack("<HH", 0, len(body))
    return b"\x9b" + struct.pack("<H", len(header)) + header + body


class ProfileWindowTests(unittest.TestCase):
    def test_tabs_and_maps_come_from_the_map_and_mode_table(self):
        new = "CookedPC/UI/TGUI_Movies_NewUI.upk"
        self.assertEqual([profile.tab_labels(new)[w] for w in TABS],
                         ["Tower Defense", "Fun Defense", "Endless TD", "Survival", "Base Defense", "Manhunt"])
        table = json.loads(cr.MODE_TABLE.read_text("utf-8"))
        for source in table["maps"]:
            self.assertLessEqual(len(profile.map_labels(new)[source]), profile.MAP_MAX, source)
        self.assertEqual(profile.tab_labels(profile.OLD_UI)["塔防战"], "Tower Def.")
        self.assertEqual(profile.map_labels(profile.OLD_UI), cr.map_labels())

    def test_setters_fit_a_function(self):
        for rel in profile.PATHS:
            self.assertLess(len(cr.setter_prefix("ModeNameArray", profile.tab_labels(rel))) + 432, 0x10000)
            self.assertLess(len(profile.map_suffix(profile.map_labels(rel))) + 577, 0x10000)

    def test_tabs_translate_before_and_the_map_name_after_the_original_body(self):
        body = b"\x17"  # pop
        code = b"".join(function(name, body) for name in profile.PVE) + b"\0"
        specs = {name: (0x9B, 1, {hashlib.sha256(body).hexdigest()}) for name in profile.PVE}
        rel = "CookedPC/UI/TGUI_Movies_NewUI.upk"
        before = cr.setter_prefix("ModeNameArray", profile.tab_labels(rel))
        after = profile.map_suffix(profile.map_labels(rel))
        with patch.object(profile, "PVE", specs):
            result = profile.patch_pve(code, rel)
        self.assertEqual(result, function("SetModeInfo", before + body) + function("UpdateMapBtnState", body + after)
                         + function("ProcessBPShow", body + after) + b"\0")
        with self.assertRaisesRegex(ValueError, "unexpected"):
            profile.patch_pve(code, rel)


if __name__ == "__main__":
    unittest.main()
