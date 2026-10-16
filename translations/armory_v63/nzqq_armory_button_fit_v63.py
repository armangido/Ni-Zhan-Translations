#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NZQQ Armory v63 — minimal Equip/Renew button overflow fix.

Targets the two verified AvatarRoom GFX labelID fields within
TGame/CookedPC/UI/TGUI_Movies_NewUI_Two.upk. Requires v62 installed;
changes NO configuration, other localization, or gameplay values.

    py -3.12 nzqq_armory_button_fit_v63.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --scan
    py -3.12 nzqq_armory_button_fit_v63.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --apply
    py -3.12 nzqq_armory_button_fit_v63.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --restore

Close TGame before apply or restore. Restores exactly the v62-installed UPK;
restore v63 before v62 or older translation layers.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

VERSION = 63
UPK_REL = Path('CookedPC') / 'UI' / 'TGUI_Movies_NewUI_Two.upk'
V62_MANIFEST_REL = Path('Config') / 'NZQQ_Armory_v62_manifest.json'
V63_MANIFEST_REL = Path('Config') / 'NZQQ_Armory_v63_manifest.json'
MOVIE_START = 0xC231D
MOVIE_SIZE = 935647
PACKAGE_SIZE = 105570169
# Offsets from the v52 runtime capture. v53 converts original Chinese labelID
# strings to ASCII with trailing spaces (six-byte fields).
EDITS = (
    ('Equip', 0x126dd, b'Equip ', b'Eqp.  '),
    ('Renew', 0x8d2ee, b'Renew ', b'Ren.  '),
)
PREFIX = b'labelID\x00'
BACKUP_SUFFIX = '.nzqq_v63.bak'


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def game_is_running() -> bool:
    if os.name != 'nt':
        return False
    try:
        r = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], text=True,
                           capture_output=True, timeout=15, errors='replace')
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError('Cannot verify TGame process state') from exc
    if r.returncode:
        raise RuntimeError('Cannot verify TGame process state: tasklist failed')
    return any(row and row[0].casefold() == 'tgame.exe'
               for row in csv.reader(r.stdout.splitlines()))


def require_closed() -> None:
    if game_is_running():
        raise RuntimeError('Close every TGame.exe process before modifying the UPK')


def locate(arg: Path) -> Path:
    for p in (arg, arg / 'TGame'):
        if (p / UPK_REL).is_file():
            return p.resolve()
    raise FileNotFoundError('TGUI_Movies_NewUI_Two.upk not found below ' + str(arg))


def read_json(path: Path) -> dict:
    obj = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(obj, dict):
        raise ValueError('Invalid manifest format: ' + str(path))
    return obj


def require_v62(root: Path, target: Path, actual_sha: str) -> None:
    path = root / V62_MANIFEST_REL
    if not path.is_file():
        raise RuntimeError('v62 manifest missing; install v62 fixed first')
    meta = read_json(path)
    if meta.get('version') != 62:
        raise ValueError('Unexpected v62 manifest version')
    matches = [x for x in meta.get('files', [])
               if isinstance(x, dict) and
               Path(str(x.get('path', ''))).resolve() == target.resolve()]
    if len(matches) != 1:
        raise ValueError('Cannot identify exactly one UPK entry in v62 manifest')
    expected = matches[0].get('new_sha')
    if not isinstance(expected, str) or len(expected) != 64:
        raise ValueError('Invalid UPK digest in v62 manifest')
    if actual_sha != expected:
        raise ValueError('UPK differs from v62-installed checksum: refusing to modify')


def check_fields(target: Path, expected: str) -> None:
    if target.stat().st_size != PACKAGE_SIZE:
        raise ValueError('Unexpected UPK file size')
    with target.open('rb') as f:
        f.seek(MOVIE_START)
        header = f.read(48)
        if header[:4] != b'GFX\x09' or len(header) < 48 or \
                struct.unpack_from('<I', header, 4)[0] != MOVIE_SIZE or \
                b'AvatarRoom' not in header[30:48]:
            raise ValueError('Expected 935647-byte AvatarRoom GFX not at known offset')
        for name, rel, old, new in EDITS:
            if len(old) != len(new):
                raise AssertionError('Variable-length edit prohibited: ' + name)
            f.seek(MOVIE_START + rel - len(PREFIX))
            found = f.read(len(PREFIX) + len(old) + 1)
            wanted = PREFIX + (old if expected == 'old' else new) + b'\x00'
            if found != wanted:
                raise ValueError(name + ' labelID field mismatch; no changes made')
        # Ensure no duplicate target field elsewhere in this movie.
        f.seek(MOVIE_START)
        movie = f.read(MOVIE_SIZE)
    for name, rel, old, new in EDITS:
        token = PREFIX + (old if expected == 'old' else new) + b'\x00'
        if movie.count(token) != 1 or movie.find(token) != rel-len(PREFIX):
            raise ValueError('Ambiguous ' + name + ' labelID match; refusing')
    print('LABEL_CHECK PASS:', ', '.join(n for n, *_ in EDITS), 'state=' + expected)


def atomic_json(path: Path, record: dict) -> None:
    tmp = path.with_name(path.name + '.tmp')
    if tmp.exists():
        raise RuntimeError('Unfinished manifest staging file: ' + str(tmp))
    with tmp.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(record, f, indent=2, ensure_ascii=False)
        f.write('\n')
        f.flush(); os.fsync(f.fileno())
    os.replace(tmp, path)


def prepare_file(source: Path, replacements: tuple[tuple[int, bytes, bytes], ...]) -> Path:
    fd, name = tempfile.mkstemp(prefix='.nzqq_v63_', suffix='.tmp', dir=source.parent)
    try:
        with source.open('rb') as reader, os.fdopen(fd, 'w+b') as writer:
            shutil.copyfileobj(reader, writer, 4 * 1024 * 1024)
            for offset, before, after in replacements:
                writer.seek(offset)
                found = writer.read(len(before))
                if found != before:
                    raise RuntimeError('Staged field changed at ' + hex(offset))
                writer.seek(offset); writer.write(after)
            writer.flush(); os.fsync(writer.fileno())
        return Path(name)
    except BaseException:
        try: os.unlink(name)
        except OSError: pass
        raise


def apply(root: Path, target: Path, old_sha: str) -> None:
    require_closed()
    manifest = root / V63_MANIFEST_REL
    if manifest.exists():
        raise RuntimeError('v63 manifest already exists; use --scan or --restore')
    backup = Path(str(target) + BACKUP_SUFFIX)
    if backup.exists():
        raise RuntimeError('v63 backup already exists; refusing overwrite')
    check_fields(target, 'old')
    require_v62(root, target, old_sha)
    try:
        with target.open('rb') as f, backup.open('xb') as b:
            shutil.copyfileobj(f, b, 4 * 1024 * 1024)
            b.flush(); os.fsync(b.fileno())
        if sha_file(backup) != old_sha:
            raise RuntimeError('v63 backup verification failed')
        stage = prepare_file(target, tuple((MOVIE_START + rel, old, new)
                                           for _, rel, old, new in EDITS))
        try:
            check_fields(stage, 'new')
            new_sha = sha_file(stage)
            if sha_file(target) != old_sha:
                raise RuntimeError('Source UPK changed during preparation')
            record = {
                'version': VERSION, 'target': str(target), 'backup': str(backup),
                'old_sha': old_sha, 'new_sha': new_sha, 'state': 'prepared',
                'v62_manifest': str(root / V62_MANIFEST_REL),
                'fields': [{'name': n, 'absolute_offset': hex(MOVIE_START + rel),
                            'before': old.decode('ascii').strip(),
                            'after': new.decode('ascii').strip()}
                           for n, rel, old, new in EDITS],
            }
            atomic_json(manifest, record)
            os.replace(stage, target)
            if sha_file(target) != new_sha:
                raise RuntimeError('Post-apply digest failed; restore using verified backup')
            record['state'] = 'installed'
            # Update via temporary atomic metadata replacement.
            tmp = manifest.with_name(manifest.name + '.tmp')
            if tmp.exists(): raise RuntimeError('Unexpected manifest temporary file')
            with tmp.open('x', encoding='utf-8') as f:
                json.dump(record, f, indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
            os.replace(tmp, manifest)
            print('APPLIED V63: Equip -> Eqp., Renew -> Ren.')
            print('UPK SHA256', new_sha)
            print('BACKUP', backup)
        finally:
            stage.unlink(missing_ok=True)
    except BaseException:
        # No game file was changed before os.replace(stage, target).
        # If a late failure occurred, retain backup and prepared manifest.
        raise


def restore(root: Path, target: Path, old_sha: str) -> None:
    require_closed()
    mf = root / V63_MANIFEST_REL
    if not mf.is_file():
        raise RuntimeError('v63 is not installed')
    meta = read_json(mf)
    if meta.get('version') != VERSION or Path(meta.get('target', '')).resolve() != target.resolve():
        raise ValueError('v63 manifest target/version mismatch')
    if old_sha != meta.get('new_sha'):
        raise ValueError('Current UPK does not match v63 manifest; restore newer patches first')
    check_fields(target, 'new')
    backup = Path(meta['backup'])
    if not backup.exists() or sha_file(backup) != meta.get('old_sha'):
        raise RuntimeError('Missing/corrupt v63 backup')
    stage = prepare_file(backup, ())
    try:
        if sha_file(stage) != meta['old_sha']:
            raise RuntimeError('Restore copy checksum mismatch')
        if sha_file(target) != old_sha:
            raise RuntimeError('UPK changed during restore')
        os.replace(stage, target)
        if sha_file(target) != meta['old_sha']:
            raise RuntimeError('Post-restore hash mismatch')
        backup.unlink();mf.unlink()
        print('RESTORED V63: UPK identical to pre-v63/v62-installed version')
    finally:
        stage.unlink(missing_ok=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--game-dir', type=Path, required=True)
    modes = ap.add_mutually_exclusive_group(required=True)
    for mode in ('scan', 'apply', 'restore'):
        modes.add_argument('--' + mode, action='store_true')
    a = ap.parse_args()
    root = locate(a.game_dir.expanduser().resolve())
    target = root / UPK_REL
    manifest = root / V63_MANIFEST_REL
    actual_sha = sha_file(target)
    if a.restore:
        restore(root, target, actual_sha)
        return
    if manifest.exists():
        data = read_json(manifest)
        if data.get('version') != VERSION:
            raise ValueError('Unrecognized v63 manifest')
        if actual_sha != data.get('new_sha'):
            raise ValueError('Installed v63 checksum differs from manifest')
        check_fields(target, 'new')
        print('V63 ALREADY INSTALLED, no changes')
        return
    require_v62(root, target, actual_sha)
    check_fields(target, 'old')
    print('SOURCE_CHECK PASS: v62 UPK, exactly 2 target labels, no other edits')
    if a.scan:
        print('READ ONLY; use --apply after closing TGame')
        return
    apply(root, target, actual_sha)


if __name__ == '__main__':
    try: main()
    except (RuntimeError, ValueError, OSError, PermissionError, json.JSONDecodeError) as exc:
        print('ERROR', str(exc), file=sys.stderr)
        sys.exit(1)