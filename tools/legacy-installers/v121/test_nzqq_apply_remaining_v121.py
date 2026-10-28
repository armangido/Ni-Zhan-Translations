#!/usr/bin/env python3
"""Five synthetic-only v121 orchestrator tests; installed game never edited."""
from pathlib import Path
from unittest.mock import patch
import importlib.util,tempfile,unittest
src=Path(__file__).with_name("nzqq_apply_remaining_once_v121.py")
spec=importlib.util.spec_from_file_location("v121",src)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class BatchTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(prefix="nzqq_v121_test_");self.addCleanup(self.temp.cleanup)
  base=Path(self.temp.name)
  self.game=base/"FakeTGame";self.game.mkdir()
  self.items={}
  for num in ("v119","v120"):
   dir=base/num;dir.mkdir()
   self.items[num]={"script":dir/(num+".py"),"backups":dir/"backups","manifest":dir/"backups"/"state.json"}
 def test_install_order(self):
  calls=[]
  def run(num,entry,root,act):
   calls.append((num,act))
  with patch.object(m,"stopped"),patch.object(m,"run_patch",side_effect=run),\
       patch.object(m,"read_state",side_effect=lambda e:"installed" if calls and calls[-1][1]=="apply" else "not installed"):
   m.apply(self.game,self.items)
  self.assertEqual(calls,[("v119","scan"),("v120","scan"),("v119","apply"),("v120","apply")])
 def test_preflight_failed_prevents_install(self):
  calls=[]
  def run(num,entry,root,act):
   calls.append((num,act))
   if num=="v120" and act=="scan":raise RuntimeError("source mismatch")
  with patch.object(m,"stopped"),patch.object(m,"run_patch",side_effect=run),\
       patch.object(m,"read_state",return_value="not installed"):
   with self.assertRaisesRegex(RuntimeError,"source mismatch"):m.apply(self.game,self.items)
  self.assertEqual(calls,[("v119","scan"),("v120","scan")])
 def test_second_failure_rolls_back_first(self):
  for e in self.items.values():
   e["manifest"].parent.mkdir()
   e["manifest"].write_text("{}")
  calls=[]
  def run(num,entry,root,act):
   calls.append((num,act))
   if num=="v120" and act=="apply":raise RuntimeError("synthetic second step failure")
  def state(entry):
   return "installed" if calls and calls[-1][1]=="apply" else "not installed"
  with patch.object(m,"stopped"),patch.object(m,"run_patch",side_effect=run),\
       patch.object(m,"read_state",side_effect=state):
   with self.assertRaisesRegex(RuntimeError,"second step failure"):m.apply(self.game,self.items)
  self.assertEqual(calls,[("v119","scan"),("v120","scan"),("v119","apply"),("v120","apply"),("v120","restore"),("v119","restore")])
 def test_running_game_prevents_attempt(self):
  with patch.object(m,"stopped",side_effect=RuntimeError("game running")):
   with self.assertRaisesRegex(RuntimeError,"game running"):m.apply(self.game,self.items)
 def test_restore_order(self):
  calls=[]
  def run(num,entry,root,act):calls.append((num,act))
  with patch.object(m,"stopped"),patch.object(m,"read_state",return_value="installed"),\
       patch.object(m,"run_patch",side_effect=run):
   m.restore(self.game,self.items)
  self.assertEqual(calls,[("v120","restore"),("v119","restore")])
if __name__=="__main__":unittest.main(verbosity=2)
