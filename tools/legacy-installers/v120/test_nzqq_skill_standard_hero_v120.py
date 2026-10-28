#!/usr/bin/env python3
# -*- coding:utf-8 -*-
"""Synthetic-only v120 F4 localization guard tests. Real game never accessed."""
import importlib.util,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
s=Path(__file__).with_name("nzqq_skill_standard_hero_v120.py")
spec=importlib.util.spec_from_file_location("v120",s)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class TestLocalization(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix="nzqq_v120_mock_");self.addCleanup(self.tmp.cleanup)
  root=Path(self.tmp.name)
  self.game=root/"MockTGame";self.back=root/"Backups";self.file=self.game/m.REL
  self.file.parent.mkdir(parents=True)
  text='[Mock]\r\n'+m.PROPERTY+'="'+m.ORIGINAL_LABEL+'"\r\nOtherField="Stable"\r\n'
  self.plain=text.encode("utf-16le")
  self.orig=m.pack_f4(self.plain)
  self.file.write_bytes(self.orig)
  self.sha=patch.object(m,"ORIGINAL_SHA",m.digest(self.orig))
  self.sz=patch.object(m,"ORIGINAL_SIZE",len(self.orig))
  self.stop=patch.object(m,"stopped")
  for p in (self.sha,self.sz,self.stop):p.start();self.addCleanup(p.stop)

 def test_scan_is_read_only(self):
  self.assertTrue(m.scan(self.game,self.back))
  self.assertEqual(self.file.read_bytes(),self.orig)
  self.assertFalse(self.back.exists())

 def test_build_only_changes_selected_property(self):
  result=m.build(self.orig)
  after=m.unpack_f4(result).decode("utf-16le")
  before=self.plain.decode("utf-16le")
  self.assertEqual(after,before.replace(m.ORIGINAL_LABEL,m.SHORT_LABEL))
  self.assertEqual(after.count("OtherField="),1)

 def test_apply_restore_reapply(self):
  m.apply(self.game,self.back)
  new=self.file.read_bytes()
  self.assertNotEqual(new,self.orig)
  self.assertEqual(m.unpack_f4(new).decode("utf-16le").count(m.SHORT_LABEL),1)
  self.assertTrue(m.scan(self.game,self.back))
  m.restore(self.game,self.back)
  self.assertEqual(self.file.read_bytes(),self.orig)
  m.apply(self.game,self.back)
  self.assertEqual(self.file.read_bytes(),new)

 def test_invalid_sha_fails_before_backup(self):
  self.file.write_bytes(self.orig+b"\x00")
  with self.assertRaises(ValueError):m.apply(self.game,self.back)
  self.assertFalse(self.back.exists())

 def test_running_blocks_apply(self):
  with patch.object(m,"stopped",side_effect=RuntimeError("game running")):
   with self.assertRaisesRegex(RuntimeError,"running"):m.apply(self.game,self.back)
  self.assertFalse(self.back.exists())

 def test_corrupt_backup_refuses_restore(self):
  m.apply(self.game,self.back)
  (self.back/"TGATD4Game.cht.v120.original").write_bytes(b"bad")
  with self.assertRaises(ValueError):m.restore(self.game,self.back)

 def test_foreign_modification_refuses_restore(self):
  m.apply(self.game,self.back)
  self.file.write_bytes(self.file.read_bytes()+b"X")
  with self.assertRaises(ValueError):m.restore(self.game,self.back)

if __name__=="__main__":unittest.main(verbosity=2)
