#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NZQQ Armory v65: repair two Equip ActionScript literals missed by v64.

Target only:
  TGame/CookedPC/UI/TGUI_Movies_NewUI_Two.upk
  AvatarRoom GFX at UPK+0xC231D, 935647 bytes.

The fields at GFX+0x865CE and +0xDDFB3 are verified AVM1
ActionConstantPool entries, confirmed using the captured v56 movie. v64
changed default button labels and several assigned strings, but left these
bare 'Equip' entries unchanged. This v65 patch changes 'Equip' to 'Eqp. '
with the exact same byte length, preserving the GFX and UPK structures.

Requires the *actual v64-installed* UPK and an SHA-matching v64 manifest.
Does not change configuration, other GFX resources, game code, or data IDs.
Creates one full-package backup and a v65 manifest; supports exact restore.

Close TGame before applying or restoring:
  py -3.12 nzqq_armory_equip_runtime_v65.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --scan
  py -3.12 nzqq_armory_equip_runtime_v65.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --apply
  py -3.12 nzqq_armory_equip_runtime_v65.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --restore

Important: These are confirmed unpatched source fields, NOT guaranteed proof
that the on-screen widget uses them. Verify the rendered text in-game.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

VERSION = 65
PACKAGE_REL = Path('CookedPC') / 'UI' / 'TGUI_Movies_NewUI_Two.upk'
V64_MF_REL = Path('Config') / 'NZQQ_Armory_v64_manifest.json'
MF_REL = Path('Config') / 'NZQQ_Armory_v65_manifest.json'
BACKUP_EXT = '.nzqq_v65.bak'
UPK_SIZE = 105570169
GFX_START = 0xC231D
GFX_SIZE = 935647
EDIT_FIELDS = (
    (0x865CE, b'Equip\x00', b'Eqp. \x00', 'ATD Hero equipment action'),
    (0xDDFB3, b'Equip\x00', b'Eqp. \x00', 'hero equipment UI action'),
)
# v64's patched fields, to demonstrate v64 really exists in this movie.
V64_FIELDS = (
    (0x126DD, b'Eqp.  \x00', b'labelID\x00'),
    (0xC0D4B, b'Eqp.  \x00', b'\x00'),
    (0xCE3C0, b'Eqp.  \x00', b'\x00'),
    (0x61E31, b'Hide Worn', b'labelID\x00'),
)


def digest_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def digest_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def find_root(root: Path) -> Path:
    for p in (root, root / 'TGame'):
        if (p / PACKAGE_REL).is_file() and (p / V64_MF_REL).is_file():
            return p.resolve()
    raise FileNotFoundError('Client UPK or v64 manifest not found below ' + str(root))


def process_running() -> bool:
    if os.name != 'nt':
        return False
    try:
        result = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'],
                                capture_output=True, text=True, errors='replace', timeout=15)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise RuntimeError('Unable to verify that TGame is closed') from e
    if result.returncode:
        raise RuntimeError('tasklist failed; refusing to modify game while status unknown')
    return any(row and row[0].casefold() == 'tgame.exe'
               for row in csv.reader(result.stdout.splitlines()))


def require_closed():
    if process_running():
        raise RuntimeError('Close TGame.exe before applying/restoring')


def manifest(path: Path, version: int) -> dict:
    result = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(result, dict) or result.get('version') != version:
        raise ValueError('Invalid or unexpected manifest ' + str(path))
    return result


def v64_check(root: Path, upk: Path, current_sha: str):
    record = manifest(root / V64_MF_REL, 64)
    if record.get('status') != 'installed':
        raise ValueError('v64 manifest does not report completed installation')
    fields = [e for e in record.get('files', [])
              if isinstance(e, dict) and
              Path(e.get('path', '')).resolve() == upk.resolve()]
    if len(fields) != 1 or fields[0].get('new_sha') != current_sha:
        raise ValueError('UPK does not match the verified v64-installed checksum')
    if upk.stat().st_size != UPK_SIZE:
        raise ValueError('UPK size differs from verified NewUI_Two build')


def movie_check(upk: Path, state: str):
    with upk.open('rb') as f:
        f.seek(GFX_START)
        gfx = f.read(GFX_SIZE)
    if len(gfx) != GFX_SIZE or gfx[:4] != b'GFX\x09' or \
            struct.unpack_from('<I', gfx, 4)[0] != GFX_SIZE or \
            b'AvatarRoom' not in gfx[30:55]:
        raise ValueError('Active AvatarRoom GFX is not at the expected offset')
    for rel, value, prefix in V64_FIELDS:
        if gfx[rel:rel + len(value)] != value or \
                gfx[rel - len(prefix):rel] != prefix:
            raise ValueError('v64 field not found at GFX+' + hex(rel))
    # No loose substring replacements. Check both exact fields AND that these
    # are the ONLY unmodified bare 'Equip' string entries in this movie.
    expected = b'Equip\x00' if state == 'old' else b'Eqp. \x00'
    for rel, before, after, desc in EDIT_FIELDS:
        want = before if state == 'old' else after
        if gfx[rel:rel + len(want)] != want or gfx[rel - 1] != 0:
            raise ValueError(f'{desc}: exact ActionConstantPool field mismatch at GFX+{hex(rel)}')
    # There is one additional bare 'Equip' name at GFX+0x1FF6 in SWF
    # ExportAssets tag 56. That is a *symbol identifier*, not a button
    # caption; do NOT rename it or event/symbol linking could break.
    export_tag_name = 0x1FF6
    if gfx[export_tag_name:export_tag_name + 6] != b'Equip\x00':
        raise ValueError('ExportAssets symbol identifier unexpectedly changed')
    hits = [i for i in range(len(gfx)) if gfx.startswith(b'\x00Equip\x00', i)]
    expected = ([export_tag_name - 1] + [rel - 1 for rel, *_ in EDIT_FIELDS]
                if state == 'old' else [export_tag_name - 1])
    if sorted(hits) != sorted(expected):
        raise ValueError('Unexpected extra bare Equip strings: ' + str([hex(x) for x in hits]))
    return digest_bytes(gfx)


def stage_modified(upk: Path, mode: str) -> Path:
    fd, name = tempfile.mkstemp(prefix='.nzqq_v65_', suffix='.tmp', dir=upk.parent)
    p = Path(name)
    try:
        with upk.open('rb') as inp, os.fdopen(fd, 'w+b') as out:
            shutil.copyfileobj(inp, out, 4 * 1024 * 1024)
            for rel, before, after, _ in EDIT_FIELDS:
                old, new = (before, after) if mode == 'apply' else (after, before)
                offset = GFX_START + rel
                out.seek(offset)
                if out.read(len(old)) != old:
                    raise ValueError('Staging source mismatch at ' + hex(offset))
                out.seek(offset)
                out.write(new)
            out.flush()
            os.fsync(out.fileno())
        return p
    except BaseException:
        p.unlink(missing_ok=True)
        raise


def stage_copy(src: Path, dest_dir: Path) -> Path:
    fd, name = tempfile.mkstemp(prefix='.nzqq_v65_restore_', suffix='.tmp', dir=dest_dir)
    out = Path(name)
    try:
        with src.open('rb') as inp, os.fdopen(fd, 'wb') as dst:
            shutil.copyfileobj(inp, dst, 4 * 1024 * 1024)
            dst.flush()
            os.fsync(dst.fileno())
        if digest_file(src) != digest_file(out):
            raise RuntimeError('Staged restore file hash mismatch')
        return out
    except BaseException:
        out.unlink(missing_ok=True)
        raise


def apply(root: Path, upk: Path, current_sha: str):
    require_closed()
    mf = root / MF_REL
    backup = Path(str(upk) + BACKUP_EXT)
    if mf.exists() or backup.exists():
        raise RuntimeError('v65 manifest or backup already exists; refusing to overwrite')
    v64_check(root, upk, current_sha)
    old_movie_sha = movie_check(upk, 'old')
    stage = stage_modified(upk, 'apply')
    try:
        movie_check(stage, 'new')
        new_sha = digest_file(stage)
        if current_sha == new_sha:
            raise RuntimeError('Patch produced no changes')
        if digest_file(upk) != current_sha:
            raise RuntimeError('UPK changed during installation')
        # Backup first, verify before committing the new game file.
        with upk.open('rb') as inp, backup.open('xb') as dst:
            shutil.copyfileobj(inp, dst, 4 * 1024 * 1024)
            dst.flush()
            os.fsync(dst.fileno())
        if digest_file(backup) != current_sha:
            raise RuntimeError('Backup verification failed: original left untouched')
        committed = False
        try:
            os.replace(stage, upk)
            committed = True
            if digest_file(upk) != new_sha:
                raise RuntimeError('Installed file does not match staged hash; backup retained')
            record = {
                'version': VERSION, 'status': 'installed', 'target': str(upk),
                'backup': str(backup), 'old_sha': current_sha, 'new_sha': new_sha,
                'original_movie_sha': old_movie_sha,
                'edits': [{'gfx_offset': hex(rel), 'old': before[:-1].decode('ascii'),
                           'new': after[:-1].decode('ascii'), 'purpose': desc}
                          for rel, before, after, desc in EDIT_FIELDS],
                'notes': 'Restore v65 before v64; visible UI effect must be tested in TGame.'
            }
            fd, tempname = tempfile.mkstemp(prefix='.nzqq_v65_manifest_', suffix='.tmp', dir=mf.parent)
            mp = Path(tempname)
            try:
                with os.fdopen(fd, 'w', encoding='utf-8') as out:
                    json.dump(record, out, indent=2, ensure_ascii=False)
                    out.write('\n')
                    out.flush()
                    os.fsync(out.fileno())
                os.replace(mp, mf)
            finally:
                mp.unlink(missing_ok=True)
            print('APPLIED V65: 2 remaining Equip ActionScript strings -> Eqp.')
            print('CHECK: UPK SHA256', new_sha)
            print('BACKUP', backup)
            print('MANIFEST', mf)
            print('NOTE: visible Equip button still requires one in-game test')
        except BaseException:
            # A manifest/staging failure after replacing the UPK must not
            # leave a patched game file without a usable restore record.
            if committed and backup.is_file() and upk.is_file() and \
                    digest_file(backup) == current_sha and digest_file(upk) == new_sha:
                recovery = stage_copy(backup, upk.parent)
                try:
                    os.replace(recovery, upk)
                finally:
                    recovery.unlink(missing_ok=True)
                if digest_file(upk) != current_sha:
                    raise RuntimeError('Automatic rollback did not restore v64 checksum')
            raise
    finally:
        stage.unlink(missing_ok=True)


def installed_check(root: Path, upk: Path) -> dict:
    meta = manifest(root / MF_REL, VERSION)
    if Path(meta.get('target','')).resolve() != upk.resolve():
        raise ValueError('v65 manifest target mismatch')
    if digest_file(upk) != meta.get('new_sha'):
        raise ValueError('v65-installed UPK checksum mismatch')
    movie_check(upk, 'new')
    return meta


def restore(root: Path, upk: Path):
    require_closed()
    info = installed_check(root, upk)
    backup = Path(info['backup'])
    if not backup.is_file() or digest_file(backup) != info['old_sha']:
        raise RuntimeError('Missing or invalid v65 backup')
    if backup.stat().st_size != UPK_SIZE:
        raise RuntimeError('Backup has wrong size')
    # Verify that the backup still meets v64 base constraints.
    v64files = manifest(root / V64_MF_REL, 64).get('files', [])
    v64entries = [entry for entry in v64files if isinstance(entry, dict)
                  and Path(entry.get('path', '')).resolve() == upk.resolve()]
    if len(v64entries) != 1 or info['old_sha'] != v64entries[0].get('new_sha'):
        raise ValueError('v65 backup hash differs from v64 UPK manifest')
    movie_check(backup, 'old')
    staged = stage_copy(backup, upk.parent)
    try:
        os.replace(staged, upk)
        if digest_file(upk) != info['old_sha']:
            raise RuntimeError('v65 restore verification failed; backup retained')
        backup.unlink()
        (root / MF_REL).unlink()
        print('RESTORED V65: UPK matches pre-v65 / v64-installed checksum')
    finally:
        staged.unlink(missing_ok=True)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--game-dir', type=Path, required=True)
    actions = p.add_mutually_exclusive_group(required=True)
    for name in ('scan', 'apply', 'restore'):
        actions.add_argument('--' + name, action='store_true')
    args = p.parse_args()
    root = find_root(args.game_dir.expanduser().resolve())
    upk = root / PACKAGE_REL
    if args.restore:
        restore(root, upk)
        return
    if (root / MF_REL).is_file():
        installed_check(root, upk)
        print('V65 FILE CHECK PASS: two Equip constants changed. No changes made.')
        print('NOTE: this is NOT confirmation that the in-game label is fixed')
        return
    actual_sha = digest_file(upk)
    v64_check(root, upk, actual_sha)
    movie_sha = movie_check(upk, 'old')
    print('SOURCE_CHECK PASS: v64 manifest+SHA verified')
    print('GFX', 'AvatarRoom', 'SHA256', movie_sha)
    print('FOUND', len(EDIT_FIELDS), 'additional ActionScript Equip strings not patched by v64')
    if args.scan:
        print('READ ONLY: apply with --apply after closing TGame')
    else:
        apply(root, upk, actual_sha)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as exc:
        print('ERROR', exc, file=sys.stderr)
        sys.exit(1)