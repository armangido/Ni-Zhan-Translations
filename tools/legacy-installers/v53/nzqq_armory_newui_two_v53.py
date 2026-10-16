#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NZQQ v53: checked, reversible localization of the third AvatarRoom movie.

The v52 capture identified an UNPATCHED AvatarRoom movie inside:
  TGame/CookedPC/UI/TGUI_Movies_NewUI_Two.upk
This script is not a generic Chinese byte replacer. It edits only NUL-terminated
labelID property values within the independently verified 935647-byte movie.
All replacements are ASCII and exact byte length, padded with spaces. This keeps
UPK offsets, GFX movie length, and internal pointers unchanged.

Close TGame before applying/restoring. Backups are local and checksum verified.
Uncertain label 先行信物 is deliberately untouched.

  py -3.12 nzqq_armory_newui_two_v53.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --scan
  py -3.12 nzqq_armory_newui_two_v53.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --apply
  py -3.12 nzqq_armory_newui_two_v53.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --restore

Source confidence: runtime movie had matching header/size and 3 original 尾页 labels
in the NewUI_Two package on disk. The entire live/disk SHA differs, so this
script revalidates movie structure and original label counts at installation.
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

VERSION = 53
REL = Path('CookedPC') / 'UI' / 'TGUI_Movies_NewUI_Two.upk'
MOVIE_OFF = 0xC231D
MOVIE_SIZE = 935647
MOVIE_HEADER24 = bytes.fromhex('47465809df460e008800012c0000002a3000002801003ffa')
MOVIE_NAME = b'AvatarRoom'
BACKUP = 'TGUI_Movies_NewUI_Two.pre_v53.upk'
MANIFEST = 'v53_manifest.json'
LABEL_PATTERN = re.compile(rb'labelID\x00([^\x00]{1,120})\x00')

# Deliberately compact UI wording: the English MUST fit in the Chinese UTF-8
# byte allocation. Right padding is required to preserve binary layout.
TRANSLATIONS = {
    '批量分解': 'Bulk Salvage',
    '更多': 'More',
    '仓库': 'Depot',
    '卸下': 'Remove',
    '装备': 'Equip',
    '确认': 'Apply',
    '取消比较': 'Stop Compare',
    '删除': 'Delete',
    '下一页': 'Next',
    '返回': 'Back',
    '隐藏已装备': 'Hide Equipped',
    '显示已装备': 'Show Equipped',
    '首页': 'First',
    '上一页': 'Previous',
    '尾页': 'Last',
    '工程': 'Craft',
    '全选': 'All',
    '分解（100）': 'Salvage (100)',
    '退出分解': 'Exit Salvage',
    '工程制造': 'Craft',
    '搜索': 'Search',
    '删除全部物品': 'Delete All Items',
    '续费全部物品': 'Renew All Items',
    '天赋重置': 'Reset Perks',
    '保存': 'Save',
    '取消': 'Cancel',
    '陷阱': 'Trap',
    '英雄': 'Hero',
    '塔防英雄': 'TD Hero',
    '英雄部署装置': 'Hero Deploy',
    '确定': 'OK',
    '开启比赛语音': 'Enable Match Voice',
    '确认升级': 'Upgrade Now',
    '部署': 'Deploy',
    '换肤': 'Skins',
    '续费': 'Renew',
    '恢复默认': 'Reset',
    '兑换清单': 'Redeem List',
    '一键还原': 'Restore',
}
# The captured live GFX shows 39 translated phrases (57 field occurrences).
# Exact counts for all labels, not just the button used to validate the patch.
EXPECTED = {
    '批量分解': 1, '更多': 1, '仓库': 1, '卸下': 1, '装备': 1,
    '确认': 1, '取消比较': 1, '删除': 1, '下一页': 8, '返回': 1,
    '隐藏已装备': 1, '显示已装备': 1, '首页': 3, '上一页': 3,
    '尾页': 3, '工程': 1, '全选': 2, '分解（100）': 1,
    '退出分解': 1, '工程制造': 1, '搜索': 1,
    '删除全部物品': 1, '续费全部物品': 1, '天赋重置': 1,
    '保存': 2, '取消': 3, '陷阱': 1, '英雄': 1,
    '塔防英雄': 1, '英雄部署装置': 1, '确定': 1,
    '开启比赛语音': 1, '确认升级': 1, '部署': 1,
    '换肤': 2, '续费': 1, '恢复默认': 1,
    '兑换清单': 1, '一键还原': 1,
}
assert set(EXPECTED) == set(TRANSLATIONS)
for _cn, _en in TRANSLATIONS.items():
    assert _en.isascii() and len(_en.encode('ascii')) <= len(_cn.encode('utf-8')), (_cn, _en)


def sha_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(4 * 1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def read_movie(p: Path) -> bytes:
    with p.open('rb') as f:
        f.seek(MOVIE_OFF)
        b = f.read(MOVIE_SIZE)
    if len(b) != MOVIE_SIZE or b[:24] != MOVIE_HEADER24:
        raise ValueError('NewUI_Two AvatarRoom has different size/header than v52. Refusing to patch.')
    if not (b[35:80].find(MOVIE_NAME) >= 0):
        raise ValueError('Expected AvatarRoom GFX name not found at verified movie offset.')
    return b


def byte_targets() -> dict[bytes, tuple[str, bytes]]:
    result = {}
    for cn, en in TRANSLATIONS.items():
        old = cn.encode('utf-8')
        new = en.encode('ascii').ljust(len(old), b' ')
        if len(new) != len(old):
            raise AssertionError(cn)
        result[old] = (cn, new)
    return result

TARGETS = byte_targets()


def plan_movie(movie: bytes) -> tuple[list[tuple[int, bytes, bytes, str]], dict]:
    """Return exact movie-relative byte edits only inside labelID NUL fields."""
    changes = []
    source_counts = collections.Counter()
    replacement_counts = collections.Counter()
    for m in LABEL_PATTERN.finditer(movie):
        orig = m.group(1)
        v = TARGETS.get(orig)
        if v is not None:
            name, replacement = v
            source_counts[name] += 1
            changes.append((m.start(1), orig, replacement, name))
        for name, en in TRANSLATIONS.items():
            if orig == en.encode('ascii').ljust(len(name.encode('utf-8')), b' '):
                replacement_counts[name] += 1
    stats = {'original': dict(source_counts), 'already_english': dict(replacement_counts),
             'total_changes': len(changes), 'distinct_changes': len(source_counts)}
    return changes, stats


def validate_plan(stats: dict) -> None:
    if stats['original'] != EXPECTED:
        missing = {k: [stats['original'].get(k, 0), v] for k, v in EXPECTED.items()
                   if stats['original'].get(k, 0) != v}
        raise ValueError('Original labelID counts do not match captured v52 GFX: '
                         + json.dumps(missing, ensure_ascii=False)
                         + '. Avoid forcing this patch on a different build or prior translation.')


def game_running() -> bool:
    if os.name != 'nt':
        return False
    try:
        ret = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True,
                             text=True, errors='replace', timeout=15)
        if ret.returncode:
            raise RuntimeError('Unable to inspect TGame process state')
        return any(row and row[0].casefold() == 'tgame.exe'
                   for row in csv.reader(ret.stdout.splitlines()))
    except (OSError, subprocess.TimeoutExpired) as e:
        raise RuntimeError('Unable to confirm TGame is closed') from e


def assert_closed() -> None:
    if game_running():
        raise RuntimeError('TGame is open. Close it before --apply or --restore.')


def safe_write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.nzqq_v53_manifest_', suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(obj, f, indent=2, ensure_ascii=False)
            f.write('\n')
            f.flush(); os.fsync(f.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name): os.unlink(name)


def safe_copy(source: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix='.nzqq_v53_backup_', suffix='.tmp', dir=dest.parent)
    try:
        with source.open('rb') as inp, os.fdopen(fd, 'wb') as out:
            shutil.copyfileobj(inp, out, 4 * 1024 * 1024)
            out.flush(); os.fsync(out.fileno())
        os.replace(temp, dest)
    finally:
        if os.path.exists(temp): os.unlink(temp)


def manifest_at(folder: Path) -> dict | None:
    p = folder / MANIFEST
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else None


def install(target: Path, backupdir: Path, current_sha: str, movie: bytes,
            edits: list, stats: dict) -> None:
    assert_closed()
    existing = manifest_at(backupdir)
    if existing is not None:
        if existing.get('version') != VERSION or existing.get('target') != str(target):
            raise ValueError('An unrelated v53 manifest exists in this backup directory.')
        if current_sha == existing.get('patched_sha256'):
            print('ALREADY_INSTALLED; no action'); return
        if current_sha != existing.get('source_sha256'):
            raise ValueError('Package changed since the recorded v53 backup; refusing.')
    validate_plan(stats)
    backup = backupdir / BACKUP
    if backup.exists():
        if sha_file(backup) != current_sha:
            raise ValueError('Existing pre-v53 backup does not match package; refusing.')
    else:
        safe_copy(target, backup)
    if sha_file(backup) != current_sha or sha_file(target) != current_sha:
        raise ValueError('Backup/source SHA mismatch. Original package was not modified.')
    fd, temp = tempfile.mkstemp(prefix='.nzqq_v53_apply_', suffix='.tmp', dir=target.parent)
    try:
        with target.open('rb') as inp, os.fdopen(fd, 'w+b') as out:
            shutil.copyfileobj(inp, out, 4 * 1024 * 1024)
            for off, original, replacement, name in edits:
                out.seek(MOVIE_OFF + off)
                assert out.read(len(original)) == original, name
                out.seek(MOVIE_OFF + off)
                out.write(replacement)
            out.flush(); os.fsync(out.fileno())
        temp_path = Path(temp)
        patched = read_movie(temp_path)
        _, after = plan_movie(patched)
        if after['original'] or after['already_english'] != EXPECTED:
            raise RuntimeError('Patched movie verification failed; original unchanged.')
        patched_sha = sha_file(temp_path)
        if sha_file(target) != current_sha:
            raise RuntimeError('Original package changed during patch preparation; original unchanged.')
        record = {
            'version': VERSION, 'target': str(target), 'movie_offset': hex(MOVIE_OFF),
            'movie_size': MOVIE_SIZE, 'source_sha256': current_sha,
            'patched_sha256': patched_sha, 'backup': str(backup),
            'label_occurrences': stats['total_changes'], 'source_movie_sha256': sha_bytes(movie),
            'patched_movie_sha256': sha_bytes(patched), 'state': 'prepared'
        }
        safe_write_json(backupdir / MANIFEST, record)
        os.replace(temp, target)
        if sha_file(target) != patched_sha:
            raise IOError('Installed file verification failed. Verified backup retained.')
        record['state'] = 'installed'
        safe_write_json(backupdir / MANIFEST, record)
        print('INSTALLED', len(edits), 'labelID values in NewUI_Two AvatarRoom')
        print('SHA256', patched_sha)
        print('BACKUP', backup)
        print('NEXT Open TGame and check Last, Craft, First, Previous, Next in Armory.')
    finally:
        if os.path.exists(temp): os.unlink(temp)


def restore(target: Path, backupdir: Path, current_sha: str) -> None:
    assert_closed()
    record = manifest_at(backupdir)
    if not record or record.get('version') != VERSION or record.get('target') != str(target):
        raise ValueError('No matching v53 manifest for this game installation.')
    backup = backupdir / BACKUP
    if not backup.is_file() or sha_file(backup) != record.get('source_sha256'):
        raise ValueError('Missing or invalid pre-v53 backup.')
    if current_sha == record['source_sha256']:
        print('ALREADY_RESTORED'); return
    if current_sha != record.get('patched_sha256'):
        raise ValueError('Package modified since v53; refusing to overwrite newer changes.')
    if sha_file(target) != current_sha:
        raise ValueError('Target changed during restore preparation.')
    safe_copy(backup, target)
    if sha_file(target) != record['source_sha256']:
        raise IOError('Restore checksum mismatch; backup retained.')
    record['state'] = 'restored'
    safe_write_json(backupdir / MANIFEST, record)
    print('RESTORED byte-for-byte pre-v53 package', target)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--game-dir', type=Path, required=True)
    actions = p.add_mutually_exclusive_group(required=True)
    actions.add_argument('--scan', action='store_true')
    actions.add_argument('--apply', action='store_true')
    actions.add_argument('--restore', action='store_true')
    p.add_argument('--backup-dir', type=Path, default=Path.cwd() / 'NZQQ_Armory_v53_Backup')
    args = p.parse_args()
    target = (args.game_dir.resolve() / REL)
    if not target.is_file():
        p.error(f'NewUI_Two package missing: {target}')
    backupdir = args.backup_dir.resolve()
    current_sha = sha_file(target)
    print('TARGET', target)
    print('BYTES', target.stat().st_size)
    print('CURRENT_SHA256', current_sha)
    record = manifest_at(backupdir)
    if args.restore:
        restore(target, backupdir, current_sha)
        return 0
    movie = read_movie(target)
    edits, stats = plan_movie(movie)
    if record and record.get('target') == str(target) and current_sha == record.get('patched_sha256'):
        print('STATE', 'v53_installed')
        print('ALREADY_ENGLISH', stats['already_english'])
        if args.apply:
            print('ALREADY_INSTALLED; no action')
        return 0
    print('SOURCE_MOVIE_SHA256', sha_bytes(movie))
    print('ORIGINAL_LABELS', json.dumps(stats['original'], ensure_ascii=False))
    print('MATCHED', stats['total_changes'], 'occurrences,', stats['distinct_changes'], 'unique labels')
    try:
        validate_plan(stats)
        print('SOURCE_CHECK', 'PASS: 39 expected source labels match v52')
    except ValueError as e:
        print('SOURCE_CHECK', 'FAIL:', str(e))
        if args.apply: raise
        return 2
    if args.scan:
        print('NO_CHANGES: use --apply after closing TGame')
    else:
        install(target, backupdir, current_sha, movie, edits, stats)
    return 0

if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, IOError, RuntimeError, PermissionError, OSError) as exc:
        print('ERROR', exc, file=sys.stderr)
        sys.exit(1)