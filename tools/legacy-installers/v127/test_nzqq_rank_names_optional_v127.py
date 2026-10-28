#!/usr/bin/env python3
# -*- coding:utf-8 -*-
"""v127 synthetic-only tests: never access installed TGame."""
import importlib.util,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sp=Path(__file__).with_name("nzqq_rank_names_optional_v127.py")
spec=importlib.util.spec_from_file_location("v127",sp)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class RankTests(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory(prefix="nzqq_v127_rank_test_")
  self.addCleanup(t.cleanup)
  base=Path(t.name)
  self.root=base/"FakeGame"
  self.backups=base/"Backups"
  self.path=self.root/m.REL
  self.path.parent.mkdir(parents=True)
  self.names=m.load_names(sp.with_name(m.MAPPING_FILE))
  lines=[b"[UTGame.TGPlayerScoreData]\r\n"]
  for i in range(201):
   zh=self.names[i][0] if 1<=i<=100 else (b"" if i==0 else (f"Extra Rank {i}".encode()))
   row=(b'RankDatas = (Level = '+str(i).encode()+b', RankName = "'+zh+
        b'", ExpValue = '+str(i*360).encode()+b', Node = "Unchanged", Skill = "Unchanged", CommodityIDList = (123), ItemIDList = (987))\r\n')
   lines.append(row)
  self.plain=b"\r\n".join(lines)
  self.original=m.pack_f4(self.plain)
  self.path.write_bytes(self.original)
  for attr,value in [("EXPECTED_SHA",m.sha(self.original)),("EXPECTED_SIZE",len(self.original))]:
   p=patch.object(m,attr,value);p.start();self.addCleanup(p.stop)
  stop=patch.object(m,"game_stopped");stop.start();self.addCleanup(stop.stop)

 def test_build_is_only_ranknames(self):
  patched,info=m.build(self.original,self.names)
  after=m.unpack_f4(patched)
  self.assertEqual(info["changed_levels"],list(range(1,101)))
  self.assertEqual(len(m.PATTERN.findall(after)),201)
  self.assertEqual(after.count(b'ExpValue = '),201)
  restored=after
  for i in range(1,101):
   old,new=self.names[i]
   needle=b'Level = '+str(i).encode()+b', RankName = "'+new+b'"'
   assert restored.count(needle)==1
   restored=restored.replace(needle,b'Level = '+str(i).encode()+b', RankName = "'+old+b'"')
  self.assertEqual(restored,self.plain)

 def test_scan_does_not_write(self):
  m.scan(self.root,self.backups,self.names)
  self.assertEqual(self.path.read_bytes(),self.original)
  self.assertFalse(self.backups.exists())

 def test_apply_restore_reapply(self):
  m.apply(self.root,self.backups,self.names)
  installed=self.path.read_bytes()
  self.assertNotEqual(installed,self.original)
  self.assertEqual(m.load_manifest(self.backups/m.MANIFEST)["state"],"installed")
  m.scan(self.root,self.backups,self.names)
  m.restore(self.root,self.backups)
  self.assertEqual(self.path.read_bytes(),self.original)
  self.assertEqual(m.load_manifest(self.backups/m.MANIFEST)["state"],"restored")
  m.apply(self.root,self.backups,self.names)
  self.assertEqual(self.path.read_bytes(),installed)

 def test_unknown_source_refused_before_backup(self):
  self.path.write_bytes(self.original+b"X")
  with self.assertRaisesRegex(ValueError,"Source SHA/size mismatch"):
   m.apply(self.root,self.backups,self.names)
  self.assertFalse(self.backups.exists())

 def test_wrong_rank_chinese_refused(self):
  bad=dict(self.names);old,new=bad[20];bad[20]=(b"Wrong",new)
  with self.assertRaisesRegex(ValueError,"Unexpected Chinese rank name"):
   m.build(self.original,bad)

 def test_missing_level_refused(self):
  bad=dict(self.names);bad.pop(50)
  with self.assertRaisesRegex(ValueError,"incomplete"):
   m.build(self.original,bad)

 def test_running_game_refuses_apply(self):
  with patch.object(m,"game_stopped",side_effect=RuntimeError("running")):
   with self.assertRaisesRegex(RuntimeError,"running"):
    m.apply(self.root,self.backups,self.names)
  self.assertFalse(self.backups.exists())

 def test_corrupt_backup_refuses_restore(self):
  m.apply(self.root,self.backups,self.names)
  (self.backups/"DefaultRankData.ini.v127.prepatch").write_bytes(b"corrupt")
  with self.assertRaisesRegex(ValueError,"backup corrupted"):
   m.restore(self.root,self.backups)

 def test_external_modification_refuses_restore(self):
  m.apply(self.root,self.backups,self.names)
  self.path.write_bytes(self.path.read_bytes()+b"tamper")
  with self.assertRaisesRegex(ValueError,"Unknown external rank catalog"):
   m.restore(self.root,self.backups)

if __name__=="__main__":unittest.main(verbosity=2)
