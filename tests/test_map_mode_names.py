"""Every map and mode name uses one English name, taken from translations/v155/maps-modes.json."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import create_room_gfx as gfx  # noqa: E402

TABLE = json.loads((ROOT / "translations" / "v155" / "maps-modes.json").read_text("utf-8"))
NAMES = {**TABLE["modes"], **TABLE["maps"]}
HAN = re.compile(r"[\u4e00-\u9fff]")
# 普通 is also the generic word "Normal/Common"; ui-short.json holds deliberate short labels for tight slots.
GENERIC = {"普通"}
SHORT_LABEL_FILES = {"ui-short.json"}
# The AF loading art calls the training map "Tutorial"; the lobby button and map lists say Training Ground.
LOADING_ART_EXCEPTIONS = {"训练场"}
# Game code may look these fields up by their Chinese text, so the map/mode batch must leave them alone.
HELD = {("+GameMapSettings", "NickName"), ("+TGMapMappings", "MapName"), ("+TGMatchTypeMappings", "MatchTypeName"),
        ("+MapFpsBindArray", "MapName"), ("RougeMapElementa", "RMEL_BossName"), ("ItemDatas", "ItemName"),
        ("+PMLoadingTexSettings", "NickName"), (".SeasonSystemMainMenuMaps", "MainMenuName")}


def pairs():
    files = sorted((ROOT / "glossary").glob("*.json")) + sorted((ROOT / "overrides").glob("*.json"))
    for path in files:
        if path.name in SHORT_LABEL_FILES:
            continue
        data = json.loads(path.read_text("utf-8"))
        if isinstance(data, dict):
            for source, english in data.items():
                if isinstance(english, str):
                    yield path.name, source, english
    for path in sorted((ROOT / "translations" / "v155" / "incoming").glob("*.json")):
        for entry in json.loads(path.read_text("utf-8")).get("entries", []):
            yield path.name, entry["source"], entry["english"]


class MapModeNameTests(unittest.TestCase):
    def test_table_is_one_to_one(self):
        self.assertFalse(set(TABLE["modes"]) & set(TABLE["maps"]))
        seen = {}
        for source, english in NAMES.items():
            self.assertFalse(HAN.search(english), source)
            self.assertEqual(english, english.strip(), source)
            self.assertNotIn(english.lower(), seen, (source, seen.get(english.lower())))
            seen[english.lower()] = source
        self.assertFalse(set(TABLE["keep_chinese"]) & set(NAMES))

    def test_every_whole_name_translation_uses_the_table(self):
        wrong = [(f, s, e, NAMES[s]) for f, s, e in pairs()
                 if s in NAMES and s not in GENERIC and e != NAMES[s]]
        self.assertEqual(wrong, [])

    def test_batch_leaves_lookup_key_fields_chinese(self):
        batch = json.loads((ROOT / "translations" / "v155" / "incoming" / "maps-modes-20261218.json").read_text("utf-8"))
        touched = [(e["file"], e["key"], e["field"]) for e in batch["entries"] if (e["key"], e["field"]) in HELD]
        self.assertEqual(touched, [])
        self.assertEqual(len(TABLE["held_fields"]), len(HELD))

    def test_loading_screen_titles_use_the_table(self):
        maps = json.loads((ROOT / "translations" / "v155" / "loading-screens.json").read_text("utf-8"))["maps"]
        wrong = [(m, e["zh"], e["title"], NAMES[e["zh"]]) for m, e in maps.items()
                 if e.get("zh") in NAMES and e["zh"] not in LOADING_ART_EXCEPTIONS and e["title"] != NAMES[e["zh"]]]
        self.assertEqual(wrong, [])

    def test_short_labels_live_in_the_table_not_the_script(self):
        short = TABLE["short_labels"]["labels"]
        self.assertTrue(set(short) <= set(TABLE["modes"]))
        for source, label in short.items():
            self.assertNotEqual(label, TABLE["modes"][source], source)
        script = (ROOT / "tools" / "create_room_gfx.py").read_text("utf-8")
        self.assertIsNone(re.search(r"[\u4e00-\u9fff]", script))

    def test_create_room_labels_follow_the_table(self):
        for source, english in TABLE["modes"].items():
            with self.subTest(source=source):
                label = gfx.LABELS[source]
                self.assertEqual(gfx.LABELS.get(english, english), label)
                # A replaced label must never match another case, or the setter would chain.
                self.assertTrue(label == english or label not in gfx.LABELS, label)


if __name__ == "__main__":
    unittest.main()
