import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import nzqq_tr as tr

class StructuredModeVersionTests(unittest.TestCase):
    def test_all_released_ranges_and_precursor(self):
        for first in range(3, tr.LATEST_REVIEWED_UI_MODE+1):
            for version in range(3, tr.LATEST_REVIEWED_UI_MODE+1):
                self.assertEqual(tr.mode_at_least(f'reviewed_ui_fields_v{version}', first),version>=first)
            self.assertFalse(tr.mode_at_least('reviewed_mission_fields_v2', first))
            self.assertTrue(tr.mode_at_least('reviewed_mission_fields_v2', first, include_mission_v2=True))
    def test_unknown_versions_remain_rejected(self):
        for mode in ('reviewed_ui_fields_v02','reviewed_ui_fields_v2','reviewed_ui_fields_v146','reviewed_ui_fields_v999','reviewed_ui_fields_vx','reviewed_mission_fields_v3',True):
            self.assertFalse(tr.supported_structured_mode(mode),mode)
        for mode in (None,'reviewed_mission_fields_v1','reviewed_mission_fields_v2','reviewed_ui_fields_v3','reviewed_ui_fields_v145'):
            self.assertTrue(tr.supported_structured_mode(mode),mode)

if __name__=='__main__': unittest.main()
