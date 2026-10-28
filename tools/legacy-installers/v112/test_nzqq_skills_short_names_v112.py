#!/usr/bin/env python3
"""Synthetic-only v112 catalog tests. No writes to the real game directory."""
import hashlib,importlib.util,json,tempfile,unittest
from pathlib import Path

source=Path(__file__).with_name("nzqq_skills_short_names_v112.py")
sp=importlib.util.spec_from_file_location("v112",source)
m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)

class SkillsCatalogTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix="nzqq_v112_test_")
  self.addCleanup(self.tmp.cleanup)
  t=Path(self.tmp.name)
  self.root=t/"MockTGame"
  self.target=self.root/m.REL
  self.target.parent.mkdir(parents=True)
  self.backup=t/"Backups"
  # Invent a text catalog containing precisely the expected ItemChineseName fields.
  plain=b"[UTGame.MockItemLibrary]\r\n"+b"".join(
   b'ItemDatas=(nItemID=123, ItemChineseName = "'+old.encode()+b'", Description="placeholder")\r\n'
   for old,new,n in m.REPLACEMENTS for _ in range(n))
  plain+=b"# unrelated binary: \xbf\xfe\x83 \r\n"
  self.original=m.pack_f4(plain)
  self.target.write_bytes(self.original)
  self.orig_sha=m.ORIGINAL_SHA
  self.orig_size=m.ORIGINAL_SIZE
  self.orig_stopped=m.stopped
  m.ORIGINAL_SHA=m.sha(self.original)
  m.ORIGINAL_SIZE=len(self.original)
  m.stopped=lambda:None
  self.addCleanup(self.reset)
 def reset(self):
  m.ORIGINAL_SHA=self.orig_sha
  m.ORIGINAL_SIZE=self.orig_size
  m.stopped=self.orig_stopped
 def test_pack_roundtrip(self):
  original=m.unpack_f4(self.original)
  self.assertEqual(m.unpack_f4(m.pack_f4(original)),original)
 def test_scan_is_read_only(self):
  self.assertTrue(m.scan(self.root,self.backup))
  self.assertEqual(self.target.read_bytes(),self.original)
  self.assertFalse(self.backup.exists())
 def test_apply_restore_reapply(self):
  m.apply(self.root,self.backup)
  modified=self.target.read_bytes()
  decoded=m.unpack_f4(modified)
  for old,new,n in m.REPLACEMENTS:
   self.assertNotIn(b'ItemChineseName = "'+old.encode()+b'"',decoded)
   self.assertEqual(decoded.count(b'ItemChineseName = "'+new.encode()+b'"'),n)
  self.assertNotEqual(modified,self.original)
  self.assertEqual((self.backup/"DefaultItemLibrary.ini.v112.original").read_bytes(),self.original)
  m.restore(self.root,self.backup)
  self.assertEqual(self.target.read_bytes(),self.original)
  m.apply(self.root,self.backup)
  self.assertEqual(self.target.read_bytes(),modified)
 def test_unknown_source_fails_before_backup(self):
  self.target.write_bytes(self.original+b"x")
  with self.assertRaises(ValueError):m.apply(self.root,self.backup)
  self.assertFalse(self.backup.exists())
 def test_game_running_guard(self):
  m.stopped=lambda:(_ for _ in ()).throw(RuntimeError("TGame running"))
  with self.assertRaises(RuntimeError):m.apply(self.root,self.backup)
  self.assertFalse(self.backup.exists())
 def test_corrupt_backup_refuses_restore(self):
  m.apply(self.root,self.backup)
  original=self.backup/"DefaultItemLibrary.ini.v112.original"
  original.write_bytes(b"tampered")
  with self.assertRaises(ValueError):m.restore(self.root,self.backup)
 def test_external_edit_refuses_restore(self):
  m.apply(self.root,self.backup)
  self.target.write_bytes(self.target.read_bytes()+b"X")
  with self.assertRaises(ValueError):m.restore(self.root,self.backup)

if __name__=="__main__":unittest.main(verbosity=2)
