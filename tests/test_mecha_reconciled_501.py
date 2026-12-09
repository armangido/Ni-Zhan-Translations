"""Regression checks for versioned armor-chip display corrections."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import nzqq_tr as tr
from formats import structured_mecha_chips as chips


class MechaReconciledTests(unittest.TestCase):
    def test_old_mode_stays_stable_and_new_mode_reconciles(self):
        old = tr.mecha_chip_mappings(additional=True)
        new = tr.mecha_chip_mappings(additional=True, latest=True)
        corrected = tr.load(tr.ROOT / 'overrides/v155_mecha_chip_descriptions_batch501_reconciled.json')
        glossary = tr.load(tr.ROOT / 'glossary/v155-ui-reviewed-batch501.json')
        provenance = tr.load(tr.ROOT / 'reports/v155-mecha-batch501-reconciliation-provenance.json')
        self.assertEqual(len(corrected), 16)
        self.assertEqual({row['source'] for row in provenance}, set(corrected))
        for row in provenance:
            source = row['source']
            self.assertEqual(old[source], row['previous_field_english'])
            self.assertEqual(new[source], row['english'])
            self.assertEqual(glossary[source], row['english'])
        self.assertEqual(set(old), set(new))
        self.assertEqual(sum(old[k] != new[k] for k in corrected), 2)
        self.assertTrue(tr.mode_at_least('reviewed_ui_fields_v153', 153))
        self.assertFalse(tr.mode_at_least('reviewed_ui_fields_v152', 153))

    def test_only_valid_record_description_is_replaced(self):
        corrected = tr.load(tr.ROOT / 'overrides/v155_mecha_chip_descriptions_batch501_reconciled.json')
        source = next(k for k in corrected if '高能喷射' in k)
        row = ('MecaWarFramClientChipsInfoList=(MecaChipsID=1,MecaChipsName="名称",'
               'MecaChipsType="类型",MecaChipsSecondType="次类",MecaChipsIconId=2,'
               'MecaChipsBGColor="颜色",MecaICONSuperURL="路径",MecaICONTipsURL="路径",'
               f'ChipDisInfosStr="{source}",ChipWordDisStr="说明",DefaultNoSuitValue=0.2)\r\n')
        got, n = chips.replace(row, tr.mecha_chip_mappings(additional=True, latest=True))
        self.assertEqual(n, 1)
        self.assertEqual(got, row.replace(source, corrected[source]))
        malformed = row.replace('MecaChipsID=1', 'MecaChipsID=1,Unexpected=2')
        self.assertEqual(chips.replace(malformed, corrected), (malformed, 0))


if __name__ == '__main__':
    unittest.main()
