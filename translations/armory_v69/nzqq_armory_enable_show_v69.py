#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NZQQ v69 - shorten narrow Armory item-card labels, with strict source checks.

Target: TGame/CookedPC/UI/TGUI_Movies_NewUI_Two.upk
Movie:  AvatarRoom GFX at offset 0xC231D, size 935647.
Edits:  Enable -> On; two padded Show captions -> View.
These are AVM1 ActionConstantPool values, NOT code identifiers, exported
symbols, or arbitrary text matches. The two Show fields are plausible
button captions, NOT yet proven to supply the screenshot's Show button.

Uses an existing *SHA-verified* v68 or v66 UPK state as its prerequisite.
Preserves all previous patches. Creates a separate full-file backup.

Close TGame before --apply or --restore.
  py -3.12 nzqq_armory_enable_show_v69.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --scan
  py -3.12 nzqq_armory_enable_show_v69.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --apply
  py -3.12 nzqq_armory_enable_show_v69.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --restore
Rollback order: v69 first, then v68/v66 if ever required.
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

VER = 69
REL_UPK = Path('CookedPC/UI/TGUI_Movies_NewUI_Two.upk')
REL_MF = Path('Config/NZQQ_Armory_v69_manifest.json')
UPK_SIZE = 105570169
GFX_START, GFX_SIZE = 0xC231D, 935647
BACKUP_EXT = '.nzqq_v69.bak'
# gfx offset, expected UTF-8 payload, replacement, context rule
FIELDS = (
    (0xC0FF6, b'Enable', b'On    ', 'equip_actions'),
    (0xC0072, b'Show  ', b'View  ', 'character_state'),
    (0xC06DB, b'Show  ', b'View  ', 'head_state'),
)


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as inp:
        for data in iter(lambda: inp.read(4 * 1024 * 1024), b''):
            h.update(data)
    return h.hexdigest()


def json_obj(path: Path) -> dict:
    result = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(result, dict):
        raise ValueError('Invalid manifest object: ' + str(path))
    return result


def find_root(d: Path) -> Path:
    for root in (d.expanduser().resolve(), d.expanduser().resolve() / 'TGame'):
        if (root / REL_UPK).is_file():
            return root
    raise FileNotFoundError('Target UPK not found under ' + str(d))


def close_guard() -> None:
    if os.name != 'nt':
        return
    p = subprocess.run(['tasklist', '/NH', '/FO', 'CSV'], capture_output=True,
                       text=True, errors='replace', timeout=15)
    if p.returncode:
        raise RuntimeError('Could not confirm TGame.exe is closed')
    if any(row and row[0].casefold() == 'tgame.exe'
           for row in csv.reader(p.stdout.splitlines())):
        raise RuntimeError('Close TGame.exe before --apply/--restore')


def previous_layer(root: Path, upk: Path, sha: str) -> int:
    for ver in (68, 66):
        mf = root / ('Config/NZQQ_Armory_v%d_manifest.json' % ver)
        if not mf.exists():
            continue
        info = json_obj(mf)
        if info.get('version') != ver or info.get('status') != 'installed' or \
           Path(str(info.get('package', ''))).resolve() != upk.resolve() or \
           info.get('new_sha') != sha:
            raise ValueError(f'v{ver} manifest/hash mismatch; refusing to guess package state')
        if ver == 66 and (root/'Config/NZQQ_Armory_v68_manifest.json').exists():
            raise ValueError('v68 manifest exists but does not match current UPK')
        return ver
    raise RuntimeError('No SHA-verified v68 or v66 prerequisite installed')


def movie(path: Path) -> bytes:
    if path.stat().st_size != UPK_SIZE:
        raise ValueError('Unexpected UPK size')
    with path.open('rb') as src:
        src.seek(GFX_START)
        out = src.read(GFX_SIZE)
    if len(out) != GFX_SIZE or out[:4] != b'GFX\x09' or \
       struct.unpack_from('<I', out, 4)[0] != GFX_SIZE or \
       b'AvatarRoom' not in out[30:55]:
        raise ValueError('Expected named AvatarRoom GFX not found')
    return out


def pool_offsets(gfx: bytes) -> set[int]:
    result = set()
    n = gfx[8] >> 3
    start = 8 + (5 + 4 * n + 7) // 8 + 4

    def tags(begin: int, end: int, depth: int = 0) -> None:
        at = begin
        while at + 2 <= end:
            word = struct.unpack_from('<H', gfx, at)[0]
            tag, size, header = word >> 6, word & 63, 2
            if size == 63:
                if at + 6 > end:
                    raise ValueError('Truncated GFX tag')
                size, header = struct.unpack_from('<I', gfx, at + 2)[0], 6
            stop = at + header + size
            if stop > end:
                raise ValueError('GFX tag overrun')
            if tag in (12, 59):
                current = at + header + (2 if tag == 59 else 0)
                while current < stop:
                    opcode = gfx[current]
                    current += 1
                    if opcode == 0:
                        break
                    if opcode < 0x80:
                        continue
                    if current + 2 > stop:
                        break
                    length = struct.unpack_from('<H', gfx, current)[0]
                    current += 2
                    op_end = current + length
                    if op_end > stop:
                        break
                    if opcode == 0x88 and length >= 2:
                        count = struct.unpack_from('<H', gfx, current)[0]
                        point = current + 2
                        if count < 10000:
                            for _ in range(count):
                                null = gfx.find(b'\x00', point, op_end)
                                if null < 0:
                                    break
                                result.add(point)
                                point = null + 1
                    current = op_end
            if tag == 39 and size >= 4 and depth < 15:
                tags(at + header + 4, stop, depth + 1)
            at = stop
            if tag == 0:
                break

    tags(start, len(gfx))
    return result


def check_fields(gfx: bytes, state: str) -> None:
    valid = pool_offsets(gfx)
    for off, old, new, kind in FIELDS:
        if len(old) != len(new):
            raise AssertionError('GFX string lengths must remain constant')
        expected = old if state == 'source' else new
        if gfx[off:off + len(expected) + 1] != expected + b'\x00':
            raise ValueError(f'{kind}: {state} caption differs at GFX+{off:#x}')
        if off not in valid:
            raise ValueError(f'{kind}: not an ActionConstantPool string')
        if kind == 'equip_actions':
            if gfx[off-30:off].find(b'Info  \x00') < 0 or \
               b'OnEquipButtonClicked\x00' not in gfx[off:off+90]:
                raise ValueError('Enable button-handler anchors do not match')
        elif kind == 'character_state':
            if gfx[off-35:off].find(b'OnGoToEpicSystemByWeapon\x00') < 0 or \
               not gfx[off+len(expected)+1:].startswith(b'OnChangeCharacterStateClick\x00'):
                raise ValueError('Show character-state anchors do not match')
        else:
            if not gfx[:off].endswith(b'HeadState\x00') and gfx[off-10:off] != b'HeadState\x00':
                raise ValueError('Show head-state anchor does not match')
            if not gfx[off+len(expected)+1:].startswith(b'bCanWarframeBracelet\x00'):
                raise ValueError('Show following feature anchor does not match')


def stage_copy(src: Path, dest_folder: Path, modify: bool) -> Path:
    fd, name = tempfile.mkstemp(dir=dest_folder, prefix='.nzqq_v69_', suffix='.tmp')
    tmp = Path(name)
    try:
        with src.open('rb') as inp, os.fdopen(fd, 'w+b') as out:
            shutil.copyfileobj(inp, out, 4 * 1024 * 1024)
            if modify:
                for off, old, new, _ in FIELDS:
                    out.seek(GFX_START + off)
                    if out.read(len(old) + 1) != old + b'\x00':
                        raise ValueError('Source changed while staging at ' + hex(off))
                    out.seek(GFX_START + off)
                    out.write(new)
            out.flush()
            os.fsync(out.fileno())
        return tmp
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def create_json_tmp(folder: Path, info: dict) -> Path:
    fd, name = tempfile.mkstemp(dir=folder, prefix='.nzqq_v69_manifest_', suffix='.tmp')
    t = Path(name)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(info, stream, indent=2, ensure_ascii=False)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        return t
    except BaseException:
        t.unlink(missing_ok=True)
        raise


def apply(root: Path, upk: Path, before: str, base: int) -> None:
    close_guard()
    mf = root / REL_MF
    backup = Path(str(upk) + BACKUP_EXT)
    if mf.exists() or backup.exists():
        raise RuntimeError('v69 backup or manifest already exists; not overwriting')
    tmp = stage_copy(upk, upk.parent, True)
    manifest_tmp = None
    committed = False
    try:
        check_fields(movie(tmp), 'patched')
        after = sha_file(tmp)
        if after == before:
            raise RuntimeError('Patch produced no changes')
        info = {'version': 69, 'status': 'installed', 'package': str(upk),
                'backup': str(backup), 'previous_layer': base,
                'old_sha': before, 'new_sha': after,
                'changes': [{'gfx_offset': hex(o), 'from': s.decode('ascii').strip(),
                             'to': d.decode('ascii').strip()} for o,s,d,_ in FIELDS],
                'warning': 'Confirmed pool constants, not proven rendered captions.'}
        manifest_tmp = create_json_tmp(mf.parent, info)
        with upk.open('rb') as source, backup.open('xb') as dest:
            shutil.copyfileobj(source, dest, 4 * 1024 * 1024)
            dest.flush()
            os.fsync(dest.fileno())
        if sha_file(backup) != before or sha_file(upk) != before:
            raise RuntimeError('Backup verification or concurrent-change check failed')
        os.replace(tmp, upk)
        committed = True
        if sha_file(upk) != after:
            raise RuntimeError('Installed UPK checksum mismatch')
        os.replace(manifest_tmp, mf)
        print('APPLIED V69: Enable -> On; 2 Show -> View (3 ActionScript captions)')
        print('BACKUP', backup)
        print('SHA256', after)
        print('VISUAL RESULT: not yet confirmed; source-only patch')
    except BaseException:
        if committed and backup.is_file() and sha_file(backup) == before:
            restored = stage_copy(backup, upk.parent, False)
            try:
                os.replace(restored, upk)
            finally:
                restored.unlink(missing_ok=True)
            if sha_file(upk) != before:
                raise RuntimeError('Rollback hash failed. Preserve backup and report error')
        if not mf.exists() and backup.exists() and sha_file(upk) == before:
            backup.unlink()
        raise
    finally:
        tmp.unlink(missing_ok=True)
        if manifest_tmp:
            manifest_tmp.unlink(missing_ok=True)


def restore(root: Path, upk: Path) -> None:
    close_guard()
    mf = root / REL_MF
    if not mf.is_file():
        raise FileNotFoundError('v69 manifest not found')
    info = json_obj(mf)
    if info.get('version') != 69 or info.get('status') != 'installed' or \
       Path(str(info.get('package', ''))).resolve() != upk.resolve():
        raise ValueError('Invalid v69 manifest')
    if sha_file(upk) != info.get('new_sha'):
        raise ValueError('UPK differs from installed v69 state; restore newer patches first')
    check_fields(movie(upk), 'patched')
    backup = Path(str(info['backup']))
    if not backup.is_file() or sha_file(backup) != info.get('old_sha'):
        raise ValueError('Missing or invalid v69 backup')
    check_fields(movie(backup), 'source')
    temp = stage_copy(backup, upk.parent, False)
    try:
        if sha_file(temp) != info['old_sha']:
            raise ValueError('Restore staging differs from verified backup')
        os.replace(temp, upk)
        if sha_file(upk) != info['old_sha']:
            raise RuntimeError('Restored UPK hash verification failed')
        mf.unlink()
        backup.unlink()
        print('RESTORED V69: byte-for-byte previous UPK state')
    finally:
        temp.unlink(missing_ok=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--game-dir', required=True, type=Path)
    actions = ap.add_mutually_exclusive_group(required=True)
    for name in ('scan', 'apply', 'restore'):
        actions.add_argument('--' + name, action='store_true')
    args = ap.parse_args()
    root = find_root(args.game_dir)
    upk = root / REL_UPK
    if args.restore:
        return restore(root, upk)
    current = sha_file(upk)
    mf = root / REL_MF
    if mf.exists():
        info = json_obj(mf)
        if info.get('version') != 69 or info.get('status') != 'installed' or \
           Path(str(info.get('package', ''))).resolve() != upk.resolve() or \
           current != info.get('new_sha'):
            raise ValueError('v69 manifest does not match actual UPK')
        check_fields(movie(upk), 'patched')
        print('V69 FILE CHECK PASS: On / View captions verified in movie; on-screen result not inferred')
        return
    base = previous_layer(root, upk, current)
    check_fields(movie(upk), 'source')
    print('SOURCE_CHECK PASS: existing v%d SHA-verified; 3 verified ActionConstantPool captions' % base)
    if args.apply:
        apply(root, upk, current, base)
    else:
        print('READ ONLY. Apply only after TGame is closed.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, UnicodeError) as exc:
        print('ERROR', exc, file=sys.stderr)
        sys.exit(1)