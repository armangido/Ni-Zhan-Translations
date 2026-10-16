#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NZQQ v45: controlled legacy-Armory Last Page label test.

Read-only source audit identified three `labelID` properties containing 尾页
in AvatarRoom.swf embedded inside the *legacy* TGUI_Movies.upk. Previous v42
patched a DIFFERENT TGUI_Movies_NewUI.upk, but the visible button stayed Chinese.

This is an intentional A/B test of the unpatched legacy resource, NOT a claim
that every Chinese Armory tab can be fixed with raw-byte substitutions.

Run with TGame CLOSED:
  py -3.12 nzqq_armory_legacy_labels_v45.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --scan
  py -3.12 nzqq_armory_legacy_labels_v45.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --apply
  py -3.12 nzqq_armory_legacy_labels_v45.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --restore

The original 110-MB UPK is saved under ./NZQQ_Armory_v45_Backup on --apply.
Every apply/restore operation is SHA-256 checked and uses an atomic file swap.
No external dependencies, game launch or background services required.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

TARGET = Path('CookedPC') / 'UI' / 'TGUI_Movies.upk'
ORIGINAL_PACKAGE_SHA = '634a6869959d5d259d9a527d19fa0328e686bcb789e7ff1b358ca379247fb786'
ORIGINAL_PACKAGE_SIZE = 110372279
MOVIE_OFFSET = 0x1c6443
MOVIE_LEN = 733975
MOVIE_SHA = '1e56a9795220a6a77e7bec839458839d7463a89b329cb18a142e74c6b887abbc'
OLD = '尾页'.encode('utf-8')
NEW = b'Last  '  # exact same 6-byte field, with harmless right padding
# Byte offsets within the exact AvatarRoom.swf extracted by v44.
LABEL_VALUE_OFFSETS = (365898, 508945, 514447)
BACKUP_NAME = 'TGUI_Movies.original_v45.upk'
MANIFEST_NAME = 'v45_manifest.json'


def sha(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def file_sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as fp:
        while part := fp.read(4 * 1024 * 1024):
            h.update(part)
    return h.hexdigest()


def patch_original(blob: bytes) -> tuple[bytes, str]:
    """Patch exactly three verified Sprite labelID properties, no other data."""
    if len(blob) != ORIGINAL_PACKAGE_SIZE or sha(blob) != ORIGINAL_PACKAGE_SHA:
        raise ValueError('Unexpected legacy UPK version or existing edits; refusing to patch.')
    movie = blob[MOVIE_OFFSET:MOVIE_OFFSET + MOVIE_LEN]
    if sha(movie) != MOVIE_SHA or movie[:4] != b'GFX\x09':
        raise ValueError('Legacy AvatarRoom.swf does not match v44 original.')
    changes = bytearray(blob)
    for offset in LABEL_VALUE_OFFSETS:
        if movie[offset - len(b'labelID\x00'):offset] != b'labelID\x00':
            raise ValueError(f'Missing original labelID at GFX+{offset:#x}')
        if movie[offset:offset + len(OLD)] != OLD or movie[offset + len(OLD)] != 0:
            raise ValueError(f'Missing exact Chinese text at GFX+{offset:#x}')
        where = MOVIE_OFFSET + offset
        changes[where:where + len(OLD)] = NEW
    changed = bytes(changes)
    if len(changed) != len(blob):
        raise AssertionError('A fixed-width replacement must preserve UPK size.')
    altered = changed[MOVIE_OFFSET:MOVIE_OFFSET + MOVIE_LEN]
    for offset in LABEL_VALUE_OFFSETS:
        assert altered[offset-len(b'labelID\x00'):offset+len(NEW)+1] == b'labelID\x00'+NEW+b'\x00'
    return changed, sha(changed)


def atomic_write(path: Path, blob: bytes) -> None:
    fd, name = tempfile.mkstemp(prefix='.nzqq_v45_', suffix='.tmp', dir=str(path.parent))
    try:
        with os.fdopen(fd, 'wb') as fp:
            fp.write(blob)
            fp.flush()
            os.fsync(fp.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def running() -> bool:
    if os.name != 'nt':
        return False
    try:
        result = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True,
                                text=True, errors='replace', timeout=15)
        if result.returncode:
            raise RuntimeError('Cannot verify TGame process status.')
        return any(row and row[0].casefold() == 'tgame.exe'
                   for row in csv.reader(result.stdout.splitlines()))
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError('Cannot inspect TGame process status.') from exc


def require_closed() -> None:
    if running():
        raise RuntimeError('TGame.exe is running. Close the client before modifying UPKs.')


def manifest_read(folder: Path) -> dict | None:
    path = folder / MANIFEST_NAME
    if not path.exists():
        return None
    obj = json.loads(path.read_text(encoding='utf-8'))
    if obj.get('version') != 45 or obj.get('source_sha256') != ORIGINAL_PACKAGE_SHA:
        raise ValueError('Unexpected v45 recovery manifest; refusing changes.')
    return obj


def save_manifest(folder: Path, obj: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    atomic_write(folder / MANIFEST_NAME, (json.dumps(obj, indent=2) + '\n').encode('utf-8'))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--game-dir', required=True, type=Path)
    action = p.add_mutually_exclusive_group(required=True)
    action.add_argument('--scan', action='store_true', help='Read-only, checks current package and manifest')
    action.add_argument('--apply', action='store_true', help='Patch three Last Page labels after backup')
    action.add_argument('--restore', action='store_true', help='Restore exact verified original package')
    p.add_argument('--backup-dir', type=Path, default=Path.cwd() / 'NZQQ_Armory_v45_Backup')
    args = p.parse_args()
    target = args.game_dir.resolve() / TARGET
    if not target.is_file():
        p.error(f'Package not found: {target}')
    current_size = target.stat().st_size
    current_sha = file_sha(target)
    backup_dir = args.backup_dir.resolve()
    manifest = manifest_read(backup_dir)
    print('TARGET', target)
    print('SIZE', current_size)
    print('CURRENT_SHA256', current_sha)
    print('SOURCE_STATE', 'v44_original' if current_sha == ORIGINAL_PACKAGE_SHA else
          'v45_patched' if manifest and current_sha == manifest.get('patched_sha256') else 'unrecognized')
    print('BACKUP', backup_dir / BACKUP_NAME)
    if args.scan:
        if manifest:
            print('MANIFEST_STATE', manifest.get('state', '?'))
            print('EXPECTED_PATCHED_SHA256', manifest.get('patched_sha256', '?'))
        else:
            print('MANIFEST_STATE', 'absent')
        if current_sha == ORIGINAL_PACKAGE_SHA:
            # Verify the target movie and labelID bytes without preparing large copy.
            with target.open('rb') as fp:
                fp.seek(MOVIE_OFFSET)
                movie = fp.read(MOVIE_LEN)
            print('LEGACY_MOVIE', 'verified' if sha(movie) == MOVIE_SHA else 'mismatch')
            print('LAST_PAGE_LABEL_IDS', sum(movie[off-len(b'labelID\0'):off+len(OLD)+1]
                      == b'labelID\0'+OLD+b'\0' for off in LABEL_VALUE_OFFSETS))
        elif manifest and current_sha == manifest.get('patched_sha256'):
            print('LAST_PAGE_LABEL_IDS', 'already patched')
        else:
            print('NOTICE', 'Unrecognized current version: do not force an update')
        return
    require_closed()
    if args.apply:
        if current_sha != ORIGINAL_PACKAGE_SHA:
            if manifest and current_sha == manifest.get('patched_sha256'):
                print('ALREADY_INSTALLED; no files changed')
                return
            raise ValueError('Legacy UPK differs from verified v44 source; refusing update.')
        if manifest and manifest.get('game_root') != str(args.game_dir.resolve()):
            raise ValueError('Backup manifest belongs to another game installation.')
        original = target.read_bytes()
        patched, patched_sha = patch_original(original)
        original_backup = backup_dir / BACKUP_NAME
        backup_dir.mkdir(parents=True, exist_ok=True)
        if original_backup.exists():
            if file_sha(original_backup) != ORIGINAL_PACKAGE_SHA:
                raise ValueError('Existing backup is not the verified v44 original.')
        else:
            atomic_write(original_backup, original)
        if file_sha(original_backup) != ORIGINAL_PACKAGE_SHA:
            raise IOError('Cannot verify saved backup; refused.')
        new_manifest = dict(version=45, game_root=str(args.game_dir.resolve()),
                            relative_path=str(TARGET), source_sha256=ORIGINAL_PACKAGE_SHA,
                            patched_sha256=patched_sha, state='prepared',
                            modified_labels={'尾页': 'Last (3 locations)'})
        save_manifest(backup_dir, new_manifest)
        # Re-check the file because it may have been changed after the scan.
        if file_sha(target) != ORIGINAL_PACKAGE_SHA:
            raise RuntimeError('Package changed after backup, before installation.')
        atomic_write(target, patched)
        if file_sha(target) != patched_sha:
            raise IOError('Installed package checksum mismatch. Original backup is preserved.')
        new_manifest['state'] = 'installed'
        save_manifest(backup_dir, new_manifest)
        print('INSTALLED', 'Last Page: 3 legacy labelID replacements')
        print('PATCHED_SHA256', patched_sha)
        print('BACKUP_VERIFIED', original_backup)
        print('NEXT', 'Launch once and check whether bottom-right 尾页 now says Last.')
    else:
        if not manifest or manifest.get('game_root') != str(args.game_dir.resolve()):
            raise ValueError('A matching v45 manifest is required for safe restore.')
        original_backup = backup_dir / BACKUP_NAME
        if not original_backup.is_file() or file_sha(original_backup) != ORIGINAL_PACKAGE_SHA:
            raise ValueError('Verified v45 original backup not found.')
        if current_sha == ORIGINAL_PACKAGE_SHA:
            print('ALREADY_RESTORED; no files changed')
            return
        if current_sha != manifest.get('patched_sha256'):
            raise ValueError('Package modified outside v45; refusing to overwrite newer edits.')
        atomic_write(target, original_backup.read_bytes())
        if file_sha(target) != ORIGINAL_PACKAGE_SHA:
            raise IOError('Restore verification failed; original backup remains available.')
        manifest['state'] = 'restored'
        save_manifest(backup_dir, manifest)
        print('RESTORED', 'byte-for-byte original TGUI_Movies.upk')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, IOError, RuntimeError, PermissionError) as exc:
        print('ERROR', exc, file=sys.stderr)
        sys.exit(1)
