#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Synthetic-only safety tests for v111. NO writes to installed TGame."""
from __future__ import annotations
import importlib.util
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT=Path(__file__).with_name("nzqq_armory_stat_labels_v111.py")
spec=importlib.util.spec_from_file_location("nzqq_v111_test_target",SCRIPT)
subject=importlib.util.module_from_spec(spec)
spec.loader.exec_module(subject)

class SyntheticTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="nzqq_v111_synthetic_")
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/"FakeTGame"
        self.backups=Path(self.tmp.name)/"backups"
        self.file=self.root/subject.RELATIVE
        self.file.parent.mkdir(parents=True,exist_ok=True)
        self.orig_sha=subject.ORIGINAL_SHA
        self.real_running=subject.running
        self.addCleanup(self.reset_globals)

        # Invent a synthetic 15 MB blob; never read, use, or alter game assets.
        data=bytearray(b"\x00"*subject.SIZE)
        for offset,zh,en,prop in subject.CANDIDATES:
            data[offset:offset+4]=zh.encode("utf-16le")
        for a,b in ((3784721,3784929),(4190215,4190418)):
            data[a-10:a-5]=b"Power"
            data[a+90:a+98]=b"Accuracy"
        self.original=bytes(data)
        self.original_hash=hashlib.sha256(self.original).hexdigest()
        subject.ORIGINAL_SHA=self.original_hash
        subject.running=lambda:False
        self.file.write_bytes(self.original)
    def reset_globals(self):
        subject.ORIGINAL_SHA=self.orig_sha
        subject.running=self.real_running

    def test_scan_read_only(self):
        self.assertTrue(subject.scan(self.root,self.backups))
        self.assertEqual(subject.file_digest(self.file),self.original_hash)
        self.assertFalse(self.backups.exists())

    def test_apply_restore_reapply(self):
        subject.apply(self.root,self.backups)
        current=self.file.read_bytes()
        self.assertNotEqual(current,self.original)
        self.assertEqual(len(current),len(self.original))
        for off,zh,short,prop in subject.CANDIDATES:
            self.assertEqual(current[off:off+4],short.encode("utf-16le"))
        self.assertEqual((self.backups/"TGameGfxUI.u.v111.original").read_bytes(),self.original)
        self.assertTrue(subject.scan(self.root,self.backups))
        subject.restore(self.root,self.backups)
        self.assertEqual(self.file.read_bytes(),self.original)
        manifest=json.loads((self.backups/subject.MANIFEST).read_text())
        self.assertEqual(manifest["state"],"restored")
        subject.apply(self.root,self.backups)
        self.assertEqual(self.file.read_bytes(),current)

    def test_source_hash_failure_no_backups_or_modification(self):
        changed=bytearray(self.original)
        changed[14]=4
        self.file.write_bytes(changed)
        self.assertFalse(subject.scan(self.root,self.backups))
        with self.assertRaises(ValueError):
            subject.apply(self.root,self.backups)
        self.assertEqual(self.file.read_bytes(),changed)
        self.assertFalse(self.backups.exists())

    def test_game_running_blocks_write(self):
        subject.running=lambda:True
        with self.assertRaises(RuntimeError):
            subject.apply(self.root,self.backups)
        self.assertEqual(self.file.read_bytes(),self.original)
        self.assertFalse(self.backups.exists())

    def test_foreign_modification_blocks_restore(self):
        subject.apply(self.root,self.backups)
        modified=bytearray(self.file.read_bytes())
        modified[200]=7
        self.file.write_bytes(modified)
        with self.assertRaises(ValueError):
            subject.restore(self.root,self.backups)
        self.assertEqual(self.file.read_bytes(),modified)

    def test_corrupt_backup_blocks_restore(self):
        subject.apply(self.root,self.backups)
        back=self.backups/"TGameGfxUI.u.v111.original"
        with back.open("r+b") as h:
            h.seek(0);h.write(b"X")
        with self.assertRaises(ValueError):
            subject.restore(self.root,self.backups)

if __name__=="__main__":
    unittest.main(verbosity=2)
