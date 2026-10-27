#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Synthetic-data safety tests; NEVER writes to installed game files."""
from __future__ import annotations
import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).with_name("nzqq_apply_reviewed_ui_v108.py")
SPEC = importlib.util.spec_from_file_location("nzqq_v108", SOURCE)
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="nzqq_v108_test_")
        self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        self.root = base / "TGame"
        self.backups = base / "Backups"
        self.target = self.root / "CookedPC" / "UI" / "fake_test.upk"
        self.target.parent.mkdir(parents=True)
        marker = b"prefix\x00labelID\x00"
        self.original = marker + "印记成长".encode("utf-8") + b"\x00trailer"
        self.position = len(marker)
        self.target.write_bytes(self.original)
        self.old_packages = module.PACKAGES
        self.old_running = module.game_running
        module.PACKAGES = {
            "fake_test.upk": {
                "size": len(self.original),
                "sha256": hashlib.sha256(self.original).hexdigest(),
                "edits": [(self.position, "印记成长", "Imprint XP", "label")],
            }
        }
        module.game_running = lambda: False
        self.addCleanup(self.restore_globals)

    def restore_globals(self):
        module.PACKAGES = self.old_packages
        module.game_running = self.old_running

    def test_scan_leaves_file_untouched(self):
        self.assertTrue(module.scan(self.root, self.backups))
        self.assertEqual(self.target.read_bytes(), self.original)
        self.assertFalse(self.backups.exists())

    def test_apply_then_restore_roundtrip(self):
        module.apply(self.root, self.backups)
        modified = self.target.read_bytes()
        self.assertEqual(len(modified), len(self.original))
        self.assertNotEqual(modified, self.original)
        self.assertEqual(
            modified[self.position:self.position + 12],
            b"Imprint XP  ",
        )
        backup = module.backup_path(self.backups, "fake_test.upk")
        self.assertEqual(backup.read_bytes(), self.original)
        self.assertTrue(module.scan(self.root, self.backups))
        module.restore(self.root, self.backups)
        self.assertEqual(self.target.read_bytes(), self.original)
        self.assertEqual(json.loads((self.backups / module.MANIFEST).read_text())["state"], "restored")
        # A verified restored installation can safely re-apply the same patch.
        module.apply(self.root, self.backups)
        self.assertEqual(self.target.read_bytes(), modified)

    def test_wrong_source_hash_never_changes_file(self):
        self.target.write_bytes(self.original[:-1] + b"Z")
        self.assertFalse(module.scan(self.root, self.backups))
        with self.assertRaises(ValueError):
            module.apply(self.root, self.backups)
        self.assertEqual(self.target.read_bytes(), self.original[:-1] + b"Z")

    def test_running_game_refuses_apply(self):
        module.game_running = lambda: True
        with self.assertRaises(RuntimeError):
            module.apply(self.root, self.backups)
        self.assertFalse(self.backups.exists())
        self.assertEqual(self.target.read_bytes(), self.original)

    def test_overlong_translation_and_external_edit_fail_closed(self):
        with self.assertRaises(ValueError):
            module.fixed_bytes("好", "This is too long")
        module.apply(self.root, self.backups)
        self.target.write_bytes(self.target.read_bytes()[:-1] + b"Z")
        with self.assertRaises(ValueError):
            module.restore(self.root, self.backups)
        self.assertEqual(self.target.read_bytes()[-1:], b"Z")


if __name__ == "__main__":
    unittest.main(verbosity=2)
