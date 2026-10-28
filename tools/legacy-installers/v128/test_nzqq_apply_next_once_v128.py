#!/usr/bin/env python3
"""Five isolated v128 orchestration tests; never modifies the installed game."""
from pathlib import Path
from unittest.mock import patch
import importlib.util,tempfile,unittest
p=Path(__file__).with_name("nzqq_apply_next_once_v128.py")
spec=importlib.util.spec_from_file_location("v128",p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class BatchTests(unittest.TestCase):
 def setUp(self):
  temp=tempfile.TemporaryDirectory(prefix="v128_synthetic_");self.addCleanup(temp.cleanup)
  root=Path(temp.name)
  self.game=root/"FakeTGame";self.game.mkdir()
  self.items={}
  for name in ("v122","v127"):
   p=root/name/"backups"/"manifest.json"
   self.items[name]={"script":root/name/(name+".py"),"backups":p.parent,"manifest":p}
 def test_scan_order(self):
  calls=[]
  with patch.object(m,"child_run",side_effect=lambda n,e,g,act:calls.append((n,act))):
   m.scan(self.game,self.items)
  self.assertEqual(calls,[("v122","scan"),("v127","scan")])
 def test_apply_order(self):
  calls=[]
  def run(n,e,g,act):calls.append((n,act))
  def state(e):
   last=calls[-1] if calls else None
   return "installed" if last and last[1]=="apply" else "absent"
  with patch.object(m,"stopped"),patch.object(m,"child_run",side_effect=run),\
       patch.object(m,"state",side_effect=state):
   m.apply(self.game,self.items)
  self.assertEqual(calls,[("v122","scan"),("v127","scan"),("v122","apply"),("v127","apply")])
 def test_failed_second_preflight_prevents_install(self):
  calls=[]
  def run(n,e,g,act):
   calls.append((n,act))
   if n=="v127" and act=="scan":raise RuntimeError("source mismatch")
  with patch.object(m,"stopped"),patch.object(m,"state",return_value="absent"),\
       patch.object(m,"child_run",side_effect=run):
   with self.assertRaisesRegex(RuntimeError,"mismatch"):m.apply(self.game,self.items)
  self.assertEqual(calls,[("v122","scan"),("v127","scan")])
 def test_second_apply_failure_reverses_new_changes(self):
  for e in self.items.values():
   e["manifest"].parent.mkdir(parents=True,exist_ok=True)
   e["manifest"].write_text("{}")
  calls=[]
  def run(n,e,g,act):
   calls.append((n,act))
   if n=="v127" and act=="apply":raise RuntimeError("disk failure")
  def state(e):
   return "installed" if calls and calls[-1][1]=="apply" else "absent"
  with patch.object(m,"stopped"),patch.object(m,"state",side_effect=state),\
       patch.object(m,"child_run",side_effect=run):
   with self.assertRaisesRegex(RuntimeError,"disk failure"):m.apply(self.game,self.items)
  self.assertEqual(calls,[("v122","scan"),("v127","scan"),("v122","apply"),("v127","apply"),("v127","restore"),("v122","restore")])
 def test_running_refusal_and_restore_order(self):
  with patch.object(m,"stopped",side_effect=RuntimeError("game running")):
   with self.assertRaisesRegex(RuntimeError,"game running"):m.apply(self.game,self.items)
  calls=[]
  with patch.object(m,"stopped"),patch.object(m,"state",return_value="installed"),\
       patch.object(m,"child_run",side_effect=lambda n,e,g,a:calls.append((n,a))):
   m.restore(self.game,self.items)
  self.assertEqual(calls,[("v127","restore"),("v122","restore")])

if __name__=="__main__":unittest.main(verbosity=2)
