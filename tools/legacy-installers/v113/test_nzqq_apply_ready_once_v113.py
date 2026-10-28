#!/usr/bin/env python3
"""Synthetic orchestration tests for v113. No game access or changes."""
import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SOURCE=Path(__file__).with_name("nzqq_apply_ready_once_v113.py")
spec=importlib.util.spec_from_file_location("nzqq_v113",SOURCE)
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class BatchRunnerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix="nzqq_v113_test_")
        self.addCleanup(self.temp.cleanup)
        root=Path(self.temp.name)
        self.game=root/"TGame"
        self.game.mkdir()
        self.entries={}
        for v in ("v108","v112"):
            folder=root/v
            folder.mkdir()
            self.entries[v]={"script":folder/f"{v}.py",
                             "backup_dir":folder/"backups",
                             "manifest":folder/"backups"/f"{v}.json"}

    def test_success_apply_order(self):
        actions=[]
        def fake_success(entry,game,action):
            number=entry["script"].stem
            actions.append((number,action))
        with patch.object(m,"must_be_closed"),\
             patch.object(m,"ensure_no_active_install"),\
             patch.object(m,"ensure_free_space"),\
             patch.object(m,"require_success",side_effect=fake_success),\
             patch.object(m,"manifest",return_value={"state":"installed"}):
            m.run_apply(self.game,self.entries)
        self.assertEqual(actions,[("v108","scan"),("v112","scan"),
                                  ("v108","apply"),("v112","apply")])

    def test_scan_failure_never_applies(self):
        actions=[]
        def fake_success(entry,game,action):
            name=entry["script"].stem
            actions.append((name,action))
            if name=="v112" and action=="scan":
                raise RuntimeError("source hash mismatch")
        with patch.object(m,"must_be_closed"),\
             patch.object(m,"ensure_no_active_install"),\
             patch.object(m,"ensure_free_space"),\
             patch.object(m,"require_success",side_effect=fake_success):
            with self.assertRaisesRegex(RuntimeError,"source hash mismatch"):
                m.run_apply(self.game,self.entries)
        self.assertEqual(actions,[("v108","scan"),("v112","scan")])

    def test_second_apply_failure_rolls_back(self):
        for entry in self.entries.values():
            entry["manifest"].parent.mkdir(exist_ok=True)
            entry["manifest"].write_text("{}")
        actions=[]
        def fake_success(entry,game,action):
            name=entry["script"].stem
            actions.append((name,action))
            if name=="v112" and action=="apply":
                raise RuntimeError("synthetic v112 install failure")
        with patch.object(m,"must_be_closed"),\
             patch.object(m,"ensure_no_active_install"),\
             patch.object(m,"ensure_free_space"),\
             patch.object(m,"require_success",side_effect=fake_success),\
             patch.object(m,"manifest",return_value={"state":"installed"}):
            with self.assertRaisesRegex(RuntimeError,"synthetic v112"):
                m.run_apply(self.game,self.entries)
        self.assertEqual(actions,[("v108","scan"),("v112","scan"),
                                  ("v108","apply"),("v112","apply"),
                                  ("v112","restore"),("v108","restore")])

    def test_running_game_blocks_everything(self):
        with patch.object(m,"must_be_closed",side_effect=RuntimeError("TGame running")):
            with self.assertRaisesRegex(RuntimeError,"TGame running"):
                m.run_apply(self.game,self.entries)

    def test_restoration_reverse_order(self):
        for entry in self.entries.values():
            entry["manifest"].parent.mkdir(exist_ok=True)
            entry["manifest"].write_text("{}")
        actions=[]
        def fake_success(entry,game,action):
            actions.append((entry["script"].stem,action))
        with patch.object(m,"must_be_closed"),\
             patch.object(m,"require_success",side_effect=fake_success):
            m.run_restore(self.game,self.entries)
        self.assertEqual(actions,[("v112","restore"),("v108","restore")])

if __name__=="__main__":
    unittest.main(verbosity=2)
