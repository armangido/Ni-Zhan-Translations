#!/usr/bin/env python3
"""v122 synthetic-only tests. Never reads or modifies installed game files."""
from pathlib import Path
from unittest.mock import patch
import importlib.util,tempfile,unittest

src=Path(__file__).with_name("nzqq_skills_standard_hero_item_v122.py")
spec=importlib.util.spec_from_file_location("v122",src)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class TestV122(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix="nzqq_v122_synthetic_")
  self.addCleanup(self.tmp.cleanup)
  base=Path(self.tmp.name)
  self.root=base/"FakeTGame";self.backups=base/"Backups"
  self.file=self.root/m.REL
  self.file.parent.mkdir(parents=True)
  line=(b'ItemDatas=(ItemName="Synthetic",nItemID = 101870,'
        b'nItemIconID = 3001511,Description = "Example",'
        +m.FIELD+b',bHidden = false)\r\n')
  self.plain=b'#MockItemCatalog\r\n'+line+b'ItemDatas=(nItemID=25,ItemChineseName = "Other Item")\r\n'
  self.original=m.pack_f4(self.plain)
  self.file.write_bytes(self.original)
  p1=patch.object(m,"BASE_SHA",m.sha(self.original))
  p2=patch.object(m,"BASE_SIZE",len(self.original))
  p3=patch.object(m,"stopped")
  for p in (p1,p2,p3):p.start();self.addCleanup(p.stop)

 def test_source_rewrite_is_scoped(self):
  encrypted,meta=m.build(self.original)
  patched=m.unpack_f4(encrypted)
  self.assertEqual(patched,self.plain.replace(m.FIELD,m.REPLACEMENT,1))
  self.assertEqual(meta["item_id"],101870)
  self.assertEqual(patched.count(b"Other Item"),1)

 def test_scan_does_not_write(self):
  self.assertTrue(m.scan(self.root,self.backups))
  self.assertEqual(self.file.read_bytes(),self.original)
  self.assertFalse(self.backups.exists())

 def test_apply_restore_reapply(self):
  m.apply(self.root,self.backups)
  patched=self.file.read_bytes()
  self.assertNotEqual(patched,self.original)
  self.assertEqual(m.unpack_f4(patched),self.plain.replace(m.FIELD,m.REPLACEMENT,1))
  self.assertTrue(m.scan(self.root,self.backups))
  self.assertEqual((self.backups/"DefaultItemLibrary.ini.v122.original").read_bytes(),self.original)
  m.restore(self.root,self.backups)
  self.assertEqual(self.file.read_bytes(),self.original)
  self.assertEqual(m.manifest(self.backups/m.MANIFEST)["state"],"restored")
  m.apply(self.root,self.backups)
  self.assertEqual(self.file.read_bytes(),patched)

 def test_unknown_source_rejected_before_backup(self):
  self.file.write_bytes(self.original+b'x')
  with self.assertRaisesRegex(ValueError,"Unknown source"):
   m.apply(self.root,self.backups)
  self.assertFalse(self.backups.exists())

 def test_wrong_item_id_rejected(self):
  changed=self.plain.replace(b'nItemID = 101870',b'nItemID = 101871')
  blob=m.pack_f4(changed)
  with self.assertRaisesRegex(ValueError,"Item ID"):
   m.build(blob,expected_sha=m.sha(blob),expected_size=len(blob))

 def test_running_game_rejected(self):
  with patch.object(m,"stopped",side_effect=RuntimeError("running")):
   with self.assertRaisesRegex(RuntimeError,"running"):
    m.apply(self.root,self.backups)
  self.assertFalse(self.backups.exists())

 def test_corrupted_backup_refuses_restore(self):
  m.apply(self.root,self.backups)
  (self.backups/"DefaultItemLibrary.ini.v122.original").write_bytes(b"wrong")
  with self.assertRaisesRegex(ValueError,"backup corrupted"):
   m.restore(self.root,self.backups)

 def test_unknown_external_edits_refuse_restore(self):
  m.apply(self.root,self.backups)
  self.file.write_bytes(self.file.read_bytes()+b"z")
  with self.assertRaisesRegex(ValueError,"Other changes"):
   m.restore(self.root,self.backups)

if __name__=="__main__":unittest.main(verbosity=2)
