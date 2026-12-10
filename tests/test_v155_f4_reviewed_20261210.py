"""Data contracts for the exact v155 F4 display translations."""
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import incoming
import nzqq_tr as tr
from formats import ini, structured_skills


class F4Reviewed20261210Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = tr.load(ROOT / "translations/v155/incoming/f4-reviewed-20261210.json")
        cls.entries = incoming.validate(cls.document, "v155")
        cls.held_talents = [f"进入生存状态，体力上限会幅度达到{number}%"
                            for number in ("5.5", "6", "6.5", "7", "7.5")]

    def test_all_entries_validate_and_preserve_extra_game_tokens(self):
        tokens = re.compile(r"NumValue\d*|StrValue\d*|strValue")
        identities = set()
        for entry in self.entries:
            with self.subTest(file=entry["file"], key=entry["key"], occurrence=entry["occurrence"]):
                identity = tuple(entry[k] for k in ("file", "section", "key", "occurrence", "field", "source"))
                self.assertNotIn(identity, identities)
                identities.add(identity)
                self.assertEqual(tokens.findall(entry["source"]), tokens.findall(entry["english"]))
                self.assertEqual(ini.TOKEN.findall(entry["source"]), ini.TOKEN.findall(entry["english"]))
                self.assertEqual(ini.NUMBER.findall(entry["source"]), ini.NUMBER.findall(entry["english"]))

    def test_identifier_color_and_resource_fields_are_not_registered(self):
        held = {"MecaChipsBGColor", "MecaChipsType", "MecaChipsSecondType", "SolutionName",
                "NewPVPSeasonIDName", "sAnimName", "ModeType", "AmmoCount", "OccupationType",
                "FrameStyle", "GameModeType", "WebAddress", "Node", "TC_ItemType", "SkillKey",
                "WeaponTypes", "VoiceName", "MapName", "CharName", "FragmentType"}
        for entry in self.entries:
            self.assertNotIn(entry["field"], held)
            self.assertRegex(entry["key"], r"^[A-Za-z_]")
            self.assertFalse(entry["file"] == "Config/DefaultItemLibrary.ini"
                             and entry["key"] == "ItemDatas" and entry["field"] == "ItemName")

    def test_notification_changes_only_the_selected_display_field(self):
        entry = next(e for e in self.entries if e["file"] == "Localization/CHT/MechaGame.cht"
                     and e["key"] == "MessageInfoList[8]")
        source, target = entry["source"], entry["english"]
        row = f'{entry["key"]}=(Message="{source}",InternalName="{source}",ID=91,Color="#FE6F5F")\r\n'
        original = f'[{entry["section"]}]\r\n' + row
        expected = original.replace(f'Message="{source}"', f'Message="{target}"', 1)
        changed, count = incoming.apply_fields(entry["file"], original, [entry])
        self.assertEqual(count, 1)
        self.assertEqual(changed, expected)
        self.assertEqual(incoming.apply_fields("Localization/CHT/Other.cht", original, [entry]), (original, 0))
        wrong_section = original.replace(f'[{entry["section"]}]', '[Other]')
        self.assertEqual(incoming.apply_fields(entry["file"], wrong_section, [entry]), (wrong_section, 0))

    def test_numeric_repairs_are_scoped_without_changing_the_glossary(self):
        entry = next(e for e in self.entries if e["key"] == "AchiDescription_10193_0")
        glossary, bindings = tr.dictionary()
        self.assertNotEqual(glossary[entry["source"]], entry["english"])
        merged = incoming.merge_bindings(bindings, [entry])
        original = f'[{entry["section"]}]\n{entry["key"]}={entry["source"]}\n'
        result, count = ini.replace(original, lambda row: tr.lookup(entry["file"], row, glossary, merged))
        self.assertEqual(count, 1)
        self.assertEqual(result, original.replace(entry["source"], entry["english"]))
        self.assertEqual(ini.NUMBER.findall(entry["source"]), ["15000", "10"])
        self.assertEqual(ini.NUMBER.findall(entry["english"]), ["15000", "10"])

    def test_ambiguous_talent_effects_remain_held(self):
        glossary = tr.dictionary()[0]
        approved = tr.talent_field_mappings(glossary, more=True, extra=True)
        holds = (ROOT / "reports/v155-remaining-holds-20261209.md").read_text()
        active = {entry["source"] for entry in self.entries}
        for source in self.held_talents:
            self.assertNotIn(source, glossary)
            self.assertNotIn(source, approved)
            self.assertNotIn(source, active)
            self.assertIn(source, holds)
            original = ('.TGMassacreTalentList=(nTalentID=1, nGunType=0, nItemID=2, '
                        'nTalentType=1, nTalentLevel=5, nSubTalentLevel=3, '
                        f'nTalentName="internal_name", nTalentDescription="{source}")\r\n')
            self.assertEqual(structured_skills.replace_talent(original, approved), (original, 0))

    def test_canonical_menu_terms_are_scoped(self):
        for source, target in (("仓库", "Depot"), ("闯关模式", "Mission Mode")):
            rows = [entry for entry in self.entries if entry["source"] == source]
            self.assertTrue(rows)
            self.assertEqual({entry["english"] for entry in rows}, {target})
        row = next(entry for entry in self.entries if entry["source"] == "交易行折扣券宝箱")
        self.assertEqual(row["english"], "Market Discount Voucher Chest")


if __name__ == "__main__":
    unittest.main()
