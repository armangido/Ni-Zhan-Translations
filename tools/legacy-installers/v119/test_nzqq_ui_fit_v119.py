#!/usr/bin/env python3
# -*- coding:utf-8 -*-
"""v119 isolated backup+rollback tests. No access to installed TGame."""
from pathlib import Path
from unittest.mock import patch
import importlib.util
import tempfile
import unittest

SCRIPT=Path(__file__).with_name("nzqq_ui_fit_patch_v119.py")
spec=importlib.util.spec_from_file_location("nzqq_v119",SCRIPT)
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class SyntheticTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix="nzqq_v119_synthetic_")
  self.addCleanup(self.tmp.cleanup)
  base=Path(self.tmp.name)
  self.root=base/"FakeGame"
  self.backups=base/"IndependentBackups"
  self.originals={}
  self.packs={}
  for name,offset,old,new,guard in [
    ("First.upk",175,"Talent Gear ","Talents","label"),
    ("Second.upk",180,"RANK RANK","Rank Info","html"),
    ("Third.upk",170,"中文","OK","field")
  ]:
   data=bytearray(b"\0"*512)
   if guard=="label":data[offset-9:offset]=b"labelID\x00" + b"X"
   if guard=="html":data[offset-3:offset]=b"<b>"
   original=old.encode("utf-8")
   data[offset:offset+len(original)]=original
   if guard=="html":
    data[offset+len(original):offset+len(original)+4]=b"</b>"
   else:
    data[offset+len(original)]=0
   data=bytes(data)
   self.originals[name]=data
   self.packs[name]={"size":len(data),"sha256":mod.digest(data),
                     "edits":[(offset,old,new,guard)]}
   target=self.root/mod.FOLDER/name
   target.parent.mkdir(parents=True,exist_ok=True)
   target.write_bytes(data)
  self.patcher=patch.object(mod,"PACKAGES",self.packs)
  self.patcher.start()
  self.addCleanup(self.patcher.stop)

 def run_safe(self,func,*args):
  with patch.object(mod,"stopped"),patch.object(mod,"preflight_backup_space"):
   return func(*args)

 def test_all_three_preflight_read_only(self):
  self.assertTrue(mod.scan(self.root,self.backups))
  for name,data in self.originals.items():
   self.assertEqual((self.root/mod.FOLDER/name).read_bytes(),data)
  self.assertFalse(self.backups.exists())

 def test_apply_and_restore(self):
  self.run_safe(mod.apply,self.root,self.backups)
  manifest=mod.read_manifest(self.backups)
  self.assertEqual(manifest["state"],"installed")
  self.assertEqual(len(manifest["files"]),3)
  for name,source in self.originals.items():
   installed=(self.root/mod.FOLDER/name).read_bytes()
   self.assertNotEqual(installed,source)
   self.assertEqual(len(installed),len(source))
   self.assertEqual(mod.file_sha(self.backups/(name+".v119.prepatch")),mod.digest(source))
  self.assertTrue(mod.scan(self.root,self.backups))
  self.run_safe(mod.restore,self.root,self.backups)
  self.assertEqual(mod.read_manifest(self.backups)["state"],"restored")
  for name,original in self.originals.items():
   self.assertEqual((self.root/mod.FOLDER/name).read_bytes(),original)
  self.run_safe(mod.apply,self.root,self.backups)
  self.assertEqual(mod.read_manifest(self.backups)["state"],"installed")

 def test_unknown_sha_fails_without_backup(self):
  one=self.root/mod.FOLDER/"First.upk"
  one.write_bytes(one.read_bytes()+b"\x00")
  self.assertFalse(mod.scan(self.root,self.backups))
  with self.assertRaises(ValueError):
   self.run_safe(mod.apply,self.root,self.backups)
  self.assertFalse(self.backups.exists())

 def test_running_game_blocks_apply(self):
  with patch.object(mod,"stopped",side_effect=RuntimeError("game running")):
   with self.assertRaisesRegex(RuntimeError,"game running"):
    mod.apply(self.root,self.backups)
  self.assertFalse(self.backups.exists())

 def test_restore_refuses_unrelated_modification(self):
  self.run_safe(mod.apply,self.root,self.backups)
  p=self.root/mod.FOLDER/"Second.upk"
  changed=bytearray(p.read_bytes())
  changed[490]=99
  p.write_bytes(changed)
  with self.assertRaisesRegex(ValueError,"external changes"):
   self.run_safe(mod.restore,self.root,self.backups)
  self.assertEqual(p.read_bytes(),changed)

 def test_restore_refuses_bad_backup(self):
  self.run_safe(mod.apply,self.root,self.backups)
  path=self.backups/"Third.upk.v119.prepatch"
  path.write_bytes(b"corrupt")
  with self.assertRaisesRegex(ValueError,"Invalid backup"):
   self.run_safe(mod.restore,self.root,self.backups)

if __name__=="__main__":
 unittest.main(verbosity=2)
