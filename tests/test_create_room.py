import hashlib
import json
from pathlib import Path
import shutil
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import create_room_gfx as gfx
import ui_install
from formats import create_room as room, ini
import label_width
import nzqq_f4_codec as codec


DROPDOWN_EM = 6.5


class CreateRoomTests(unittest.TestCase):
    def test_only_proven_caption_arrays_are_admitted(self):
        self.assertEqual({scope[1:] for scope in room.CAPTIONS}, {
            ("UTGame.TGOnlineLogic", "TGPlayerCountMappings", "PlayerCounts"),
            ("UTGame.TGOnlineLogic", "TGObserverCountMappings", "PlayerCounts"),
            ("UTGame.TGOnlineLogic", "TGPVESubModeTypeMappings", "SubModeTypeNames"),
            ("UTGame.TGOnlineLocalPlayerData", "TGMatchWorldMappings", "ModeTypeNameArray"),
            ("UTGame.TGOnlineLogic", "TGRuleMappings", "RuleNames"),
        } | {(row["section"], row["key"], row["field"]) for row in json.loads(
            (Path(room.__file__).resolve().parents[2] / "overrides/depot-captions.json").read_text("utf-8"))})
        original = (
            '[UTGame.TGOnlineLogic]\r\n'
            '+TGMatchTypeMappings=(MatchTypeName="僵尸猎场",MatchTypeId=260,Maps=(113))\r\n'
            'TGPlayerCountMappings=(PlayerCounts=("10人"),CountValues=(10))\r\n'
            'TGPVESubModeTypeMappings=(SubModeTypeNames=("普通", "深渊难度1"),SubModeTypeValues=(4097, 16385))\r\n'
            '[UTGame.TGModeGuideController]\r\n'
            '.TGPVEMODELIST=(ModeTitle="僵尸猎场",ModeId=260)\r\n'
            'TGPlayerCountMappings=(PlayerCounts=("10人"),CountValues=(10))\r\n'
        )
        changed, count = room.replace(room.ENGINE, original)
        expected = original.replace('PlayerCounts=("10人")', 'PlayerCounts=("10")', 1)
        expected = expected.replace('"普通", "深渊难度1"', '"Normal", "Abyss 1"')
        self.assertEqual((changed, count), (expected, 3))
        self.assertEqual(room.replace(room.ENGINE, changed), (changed, 0))
        self.assertEqual(room.replace("Config/Other.ini", original), (original, 0))

    def test_labels_preserve_numbers_and_fit_budget(self):
        for pair in (*room.CAPTIONS.values(), gfx.LABELS, gfx.MAP_LABELS):
            for source, english in pair.items():
                with self.subTest(source=source):
                    self.assertTrue(ini.valid(source, english))
                    # Dropdown items sit in a fixed box (~6.5 em at the dialog font, owner screenshot
                    # 2026-12-10), so the budget is the box, not 1.10 x the Chinese width.
                    self.assertLessEqual(label_width.width_units(english) / 100, DROPDOWN_EM, english)

    def test_help_needs_exact_key_source_number_and_delimiter(self):
        source = "测试：@@坚持30分钟，等待%02d名队员。"
        raw = f"[{room.HELP_SECTION}]\r\n  260Type = {source}  \r\n[Other]\r\n260Type = {source}\r\n"
        entry = dict(source_sha256=hashlib.sha256(source.encode()).hexdigest(),
                     english="Test:@@Hold out for 30 minutes while you wait for %02d players.")
        with patch.object(room, "help_translations", return_value={"260Type": entry}):
            result, edits = room.replace(room.HELP_FILE, raw)
            self.assertEqual(edits, 1)
            self.assertEqual(result, raw.replace(source, entry["english"], 1))
            for invalid in ("Test:@@Hold for 31 minutes and wait for %02d players.",
                            "Test: Hold for 30 minutes and wait for %02d players.",
                            "Test:@@Hold for 30 minutes and wait for %d players."):
                entry["english"] = invalid
                self.assertEqual(room.replace(room.HELP_FILE, raw), (raw, 0))

    @unittest.skipUnless(shutil.which("openssl"), "requires OpenSSL")
    def test_f4_round_trip_keeps_encoding_with_and_without_edits(self):
        fixture = '[UTGame.TGOnlineLogic]\r\nTGPlayerCountMappings=(PlayerCounts=("10人"),CountValues=(10))\r\n'
        original = codec.encode(fixture.encode("utf-16"))
        text, encoding, bom = ini.decode(codec.decode(original))
        self.assertEqual(codec.encode(bom + text.encode(encoding)), original)
        updated, edits = room.replace(room.ENGINE, text)
        encoded = codec.encode(bom + updated.encode(encoding))
        self.assertEqual(ini.decode(codec.decode(encoded)), (updated, encoding, bom))
        self.assertEqual(edits, 1)

    def test_every_shipped_new_room_movie_is_patched(self):
        # The lobby preloads TGUI_Movies_NewUI, so CreateRoom.upk alone left the list Chinese.
        self.assertEqual(set(gfx.PATHS), {"CookedPC/UI/CreateRoom.upk",
                                          "CookedPC/UI/TGUI_Movies_NewUI.upk",
                                          "CookedPC/UI/TGUI_Movies.upk"})
        manifest = json.loads((Path(__file__).resolve().parents[1] / "versions" / "v155"
                               / "ui-manifest.json").read_text(encoding="utf-8"))
        self.assertTrue(set(gfx.PATHS) <= set(manifest["files"]))
        self.assertEqual(len(gfx.BODY_SHA256S), 2)
        with patch.object(ui_install.ui_package, "patch_package", lambda raw, translate: (raw, [])), \
                patch.object(ui_install.create_room_gfx, "patch_package", lambda raw: raw + b"!"), \
                patch.object(ui_install.help_menu_gfx, "patch_package", lambda raw: (raw, [])), \
                patch.object(ui_install.channel_list_gfx, "patch_package", lambda raw: raw), \
                patch.object(ui_install.quick_game_gfx, "patch_package", lambda raw: raw), \
                patch.object(ui_install.quick_game_gfx, "shrink_package", lambda raw: raw), \
                patch.object(ui_install.room_settings_gfx, "patch_package", lambda raw: raw), \
                patch.object(ui_install.profile_gfx, "patch_package", lambda raw, rel: raw), \
                patch.object(ui_install.find_room_gfx, "patch_package", lambda raw: raw), \
                patch.object(ui_install.room_list_gfx, "patch_package", lambda raw: raw), \
                patch.object(ui_install.end_score_gfx, "patch_package", lambda raw: raw), \
                patch.object(ui_install.depot_fit_gfx, "patch_package", lambda raw, report=None: raw), \
                patch.object(ui_install.ui_texture_captions, "patch_package", lambda raw, rel, report=None: raw):
            for rel in gfx.PATHS:
                self.assertEqual(ui_install.patch_ui_package(b"x", None, "v155", rel)[0], b"x!", rel)
            other = "CookedPC/UI/TGUI_Movies_NewUI_Two.upk"
            self.assertEqual(ui_install.patch_ui_package(b"x", None, "v155", other)[0], b"x")

    def test_display_prefix_preserves_existing_setter_and_rejects_drift(self):
        original = b"\x99\x02\x00\x00\x00"
        header = gfx.SETTER + len(original).to_bytes(2, "little")
        with patch.object(gfx, "BODY_LENGTH", len(original)), patch.object(
                gfx, "BODY_SHA256S", {hashlib.sha256(original).hexdigest()}):
            prefix = gfx.setter_prefix()
            result = gfx.extend_setter(header + original + b"trailer", prefix)
            self.assertEqual(result, gfx.SETTER + (len(original) + len(prefix)).to_bytes(2, "little")
                             + prefix + original + b"trailer")
            with self.assertRaisesRegex(ValueError, "unexpected"):
                gfx.extend_setter(header + bytes(len(original)), prefix)
