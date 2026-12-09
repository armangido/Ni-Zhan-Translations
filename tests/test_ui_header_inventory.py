import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import audit_v155_ui_headers as audit

class UIHeaderInventoryTests(unittest.TestCase):
    def test_counts_sizes_and_missing_without_extracting(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/'a.upk').write_bytes(b'\x01\x02\x03\x04x');(root/'b.upk').write_bytes(b'\x01\x02\x03\x04')
            manifest={'files':{'a.upk':{'format':'binary_ui','size':5},'b.upk':{'format':'binary_ui','size':8},'c.upk':{'format':'binary_ui','size':1},'other':{'format':'plain_ini'}}}
            r=audit.audit(root,manifest)
            self.assertEqual(r['resource_count'],3);self.assertEqual(r['missing'],1)
            self.assertEqual(r['size_matches'],1);self.assertEqual(r['size_mismatches'],1)
            self.assertEqual(r['prefix_counts'],{'01020304':2});self.assertFalse(r['content_extracted']);self.assertFalse(r['hashes_verified'])
    def test_manifest_path_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):audit.audit(Path(td),{'files':{'../escape':{'format':'binary_ui','size':0}}})

if __name__=='__main__':unittest.main()
