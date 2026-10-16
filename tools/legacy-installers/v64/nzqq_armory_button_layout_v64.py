#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NZQQ Armory v64: short buttons AND runtime-assigned ActionScript labels.

Based on the v52/v56 verified 935647-byte AvatarRoom movie, the in-game
v62 screenshot and the v63 no-visible-change report. Only two local files:
  TGame/CookedPC/UI/TGUI_Movies_NewUI_Two.upk
  TGame/Config/DefaultCommonDataLibrary.ini

Accepts a correctly installed v62 (with or without v63). No game executable,
no script logic, no numeric category IDs and no other configs are touched.
Requires the existing v62 manifest and SHA-matching install state.

Close TGame before --apply/--restore.
  py -3.12 nzqq_armory_button_layout_v64.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --scan
  py -3.12 nzqq_armory_button_layout_v64.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --apply
  py -3.12 nzqq_armory_button_layout_v64.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --restore

Restore v64 before v63, v62 or previous patch layers.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib

try:
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
except ImportError:
    raise SystemExit('ERROR: missing cryptography module; py -3.12 -m pip install cryptography')

VERSION = 64
F4KEY = b'TGAMEINIFILESKEY'
F4MAGIC = b'\xf4' * 4
CFG_REL = Path('Config') / 'DefaultCommonDataLibrary.ini'
UPK_REL = Path('CookedPC') / 'UI' / 'TGUI_Movies_NewUI_Two.upk'
V62_MANIFEST = Path('Config') / 'NZQQ_Armory_v62_manifest.json'
V63_MANIFEST = Path('Config') / 'NZQQ_Armory_v63_manifest.json'
OUR_MANIFEST = Path('Config') / 'NZQQ_Armory_v64_manifest.json'
MOVIE_OFFSET = 0xC231D
MOVIE_LENGTH = 935647
UPK_SIZE = 105570169
# Calculated from the v56 extracted movie using exact v62/v63 edits.
MOVIE_SHA_V62 = 'fe1d9fd3069f56e07fc9aa949ddc74b000088a34e18df5e002208d72e7beca40'
MOVIE_SHA_V63 = '8cd7a4fa34b5291d956b971cee77cce7e0c7d3e322b61eb49cdf285587c44472'

# AvatarRoom GFX-relative offsets. The five non-labelID strings are *verified*
# AVM1 ActionConstantPool entries, including the runtime __set__label paths.
# Source lengths stay constant to preserve GFX/UPK size and tag boundaries.
ACTION_FIELDS = (
    (0xC0D4B, b'Equip ', b'Eqp.  ', 'item-card equip text'),
    (0xCE3C0, b'Equip ', b'Eqp.  ', 'button __set__label equip text'),
    (0x8E5B8, b'Renew ', b'Ren.  ', 'item renderer renew text'),
    (0xBFEAB, b'Renew ', b'Ren.  ', 'repair/renew button text'),
    (0xCFBDC, b'Renew ', b'Ren.  ', 'item-card renewal text'),
    (0x50F2D, b'Hide Equipped           ', b'Hide Worn'.ljust(24, b' '), 'runtime hide-equipped text'),
)
LABEL_FIELDS = (
    (0x126DD, b'Equip ', b'Eqp.  ', 'equip button default'),
    (0x8D2EE, b'Renew ', b'Ren.  ', 'renew button default'),
    (0x61E31, b'Hide Equipped  ', b'Hide Worn'.ljust(15, b' '), 'hide-equipped button'),
    (0x62004, b'Show Equipped  ', b'Show Worn'.ljust(15, b' '), 'show-equipped button'),
)
# Source arrays already translated by v61; v62 does not change these three.
# Only short display strings, never numeric tags or item names.
ARRAYS = (
    ('TGAvatarTag2Array', {'Tag1Value': 1, 'Tag2Value': 0},
     ('All', 'Primary', 'Sidearm', 'Melee', 'Throw', 'Parts', 'Upgrade', 'Charms'),
     ('All', 'Main', 'Side', 'Melee', 'Throw', 'Parts', 'Upg.', 'Charm')),
    ('TGAvatarSubMenuArray', {'nBindType': 1},
     ('All', 'Primary', 'Sidearm', 'Melee', 'Throw', 'Parts', 'Upgrade'),
     ('All', 'Main', 'Side', 'Melee', 'Throw', 'Parts', 'Upg.')),
    ('TGAvatarTag3Array', {'Tag1Value': 1, 'Tag2Value': 0},
     ('Primary', 'Rifles', 'Snipers', 'LMGs', 'SMGs', 'Shotguns'),
     ('Main', 'Rifles', 'Snipers', 'LMGs', 'SMGs', 'Shotguns')),
)
QUOTED = re.compile(r'"([^"\r\n]*)"')
NAMES = re.compile(r'(?P<field>TagNameArray|MenuNameArray)\s*=\s*\((?P<items>[^\r\n)]*)\)')


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def read_manifest(p: Path, version: int) -> dict:
    if not p.is_file():
        raise RuntimeError(f'Prerequisite v{version} manifest missing: {p}')
    obj = json.loads(p.read_text(encoding='utf-8'))
    if not isinstance(obj, dict) or obj.get('version') != version:
        raise ValueError(f'Unexpected v{version} manifest format/version')
    return obj


def file_entry(meta: dict, p: Path) -> dict:
    candidates = [entry for entry in meta.get('files', [])
                  if isinstance(entry, dict) and
                  Path(str(entry.get('path', ''))).resolve() == p.resolve()]
    if len(candidates) != 1 or not isinstance(candidates[0].get('new_sha'), str):
        raise ValueError('Expected unique matching manifest record: ' + str(p))
    return candidates[0]


def locate(root: Path) -> Path:
    for candidate in (root, root / 'TGame'):
        if (candidate / CFG_REL).is_file() and (candidate / UPK_REL).is_file():
            return candidate.resolve()
    raise FileNotFoundError('TGame Config/ and CookedPC/UI files not found under ' + str(root))


def running() -> bool:
    if os.name != 'nt':
        return False
    try:
        r = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True,
                           text=True, errors='replace', timeout=15)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError('Cannot verify TGame process status') from exc
    if r.returncode:
        raise RuntimeError('tasklist failed; cannot verify whether TGame is closed')
    return any(row and row[0].casefold() == 'tgame.exe'
               for row in csv.reader(r.stdout.splitlines()))


def require_closed():
    if running():
        raise RuntimeError('Close TGame.exe before --apply or --restore')


def decode_text(raw: bytes) -> tuple[str, str]:
    for bom, codec, label in ((b'\xff\xfe', 'utf-16-le', 'utf16le'),
                              (b'\xfe\xff', 'utf-16-be', 'utf16be'),
                              (b'\xef\xbb\xbf', 'utf-8', 'utf8bom')):
        if raw.startswith(bom):
            value = raw[len(bom):].decode(codec)
            if bom + value.encode(codec) != raw:
                raise ValueError('BOM source not roundtrip stable')
            return value, label
    for codec in ('gbk', 'gb18030', 'utf-8'):
        try:
            txt = raw.decode(codec)
            if txt.encode(codec) == raw:
                return txt, codec
        except UnicodeError:
            pass
    raise ValueError('Unknown config text encoding; refusing to patch')


def encode_text(s: str, codec: str) -> bytes:
    spec = {'utf16le': (b'\xff\xfe', 'utf-16-le'),
            'utf16be': (b'\xfe\xff', 'utf-16-be'),
            'utf8bom': (b'\xef\xbb\xbf', 'utf-8')}
    if codec in spec:
        prefix, encoding = spec[codec]
        return prefix + s.encode(encoding)
    return s.encode(codec)


def decrypt(blob: bytes) -> tuple[str, str]:
    if len(blob) < 20 or blob[:4] != F4MAGIC or (len(blob) - 4) % 16:
        raise ValueError('Invalid F4 wrapper')
    c = Cipher(algorithms.AES(F4KEY), modes.ECB()).decryptor()
    decrypted = c.update(blob[4:]) + c.finalize()
    n = struct.unpack_from('<I', decrypted)[0]
    if n < 1 or n > 128 * 1024 * 1024:
        raise ValueError('Decrypted F4 payload has impossible length')
    try:
        d = zlib.decompressobj()
        plaintext = d.decompress(decrypted[4:], n + 1)
    except zlib.error as e:
        raise ValueError('Corrupt F4 compressed data: ' + str(e)) from e
    if len(plaintext) != n or not d.eof or d.unconsumed_tail:
        raise ValueError('F4 decompression size/checksum mismatch')
    return decode_text(plaintext)


def encrypt(text: str, codec: str) -> bytes:
    plain = encode_text(text, codec)
    content = struct.pack('<I', len(plain)) + zlib.compress(plain)
    content += b'\x00' * (-len(content) % 16)
    c = Cipher(algorithms.AES(F4KEY), modes.ECB()).encryptor()
    blob = F4MAGIC + c.update(content) + c.finalize()
    if decrypt(blob) != (text, codec):
        raise RuntimeError('Encrypted config roundtrip check failed')
    return blob


def patch_cfg(text: str) -> tuple[str, list[dict]]:
    lines = text.splitlines(keepends=True)
    matches = [0] * len(ARRAYS)
    changes = []
    for line_no, line in enumerate(lines):
        if line.lstrip().startswith((';', '#', '//')):
            continue
        for idx, (key, discriminator, before, after) in enumerate(ARRAYS):
            if not re.match(r'^\s*' + re.escape(key) + r'\s*=', line):
                continue
            if not all(re.search(r'\b' + re.escape(k) + r'\s*=\s*' + str(v) + r'\b', line)
                       for k, v in discriminator.items()):
                continue
            m = NAMES.search(line)
            if not m:
                raise ValueError(f'Array at line {line_no+1} cannot be parsed: {key}')
            inner = m.group('items')
            q = list(QUOTED.finditer(inner))
            if QUOTED.sub('', inner).strip(' \t,'):
                raise ValueError('Unexpected non-quoted content in ' + key)
            actual = tuple(e.group(1) for e in q)
            if actual != before:
                raise ValueError(f'{key} menu text differs from expected v62 state: {actual!r}')
            if len(q) != len(after):
                raise ValueError('Menu names/counts differ unexpectedly')
            source_values = iter(after)
            updated = QUOTED.sub(lambda _: '"' + next(source_values) + '"', inner)
            lines[line_no] = line[:m.start('items')] + updated + line[m.end('items'):]
            matches[idx] += 1
            changes.extend({'array': key, 'line': line_no + 1, 'before': x, 'after': y}
                           for x, y in zip(before, after) if x != y)
            break
    if matches != [1] * len(ARRAYS) or len(changes) != 8:
        raise ValueError(f'Config selectors/change counts mismatched: {matches}, changes={len(changes)}')
    return ''.join(lines), changes


def patch_gfx(movie: bytes, v63: bool) -> tuple[bytes, list[dict]]:
    if len(movie) != MOVIE_LENGTH or movie[:4] != b'GFX\x09' or \
            struct.unpack_from('<I', movie, 4)[0] != MOVIE_LENGTH or b'AvatarRoom' not in movie[32:56]:
        raise ValueError('Expected AvatarRoom GFX header missing')
    required_sha = MOVIE_SHA_V63 if v63 else MOVIE_SHA_V62
    if sha(movie) != required_sha:
        raise ValueError('GFX source hash differs from verified v62/v63; no changes')
    result = bytearray(movie)
    changes = []
    for offset, before, after, label in ACTION_FIELDS + LABEL_FIELDS:
        if len(before) != len(after):
            raise AssertionError('Variable-length GFX edit')
        if offset in (0x126DD, 0x8D2EE) and v63:
            # v63 already patched default labelIDs; skip only those exact bytes.
            if result[offset:offset + len(after)] != after:
                raise ValueError('v63 label default missing at ' + hex(offset))
            continue
        if result[offset:offset + len(before)] != before:
            raise ValueError(label + ' source field mismatch at ' + hex(offset))
        if (offset in (0x126DD, 0x8D2EE, 0x61E31, 0x62004) and
                result[offset - 8:offset] != b'labelID\x00'):
            raise ValueError('Not a verified labelID field: ' + label)
        if result[offset + len(before)] != 0:
            raise ValueError('Expected terminating NUL after ' + label)
        result[offset:offset + len(before)] = after
        changes.append({'label': label, 'gfx_offset': hex(offset),
                        'before': before.decode('ascii').strip(),
                        'after': after.decode('ascii').strip()})
    if len(result) != len(movie):
        raise AssertionError('GFX size changed')
    return bytes(result), changes


def plan(root: Path) -> tuple[list[tuple[Path, bytes, bytes]], dict]:
    cfg = root / CFG_REL
    upk = root / UPK_REL
    source_cfg = cfg.read_bytes()
    cfg_sha = sha(source_cfg)
    v62 = read_manifest(root / V62_MANIFEST, 62)
    c62 = file_entry(v62, cfg)
    u62 = file_entry(v62, upk)
    if c62['new_sha'] != cfg_sha:
        raise ValueError('Config SHA differs from v62-installed state; no changes')
    has_v63 = (root / V63_MANIFEST).is_file()
    source_upk_sha = sha_file(upk)
    if has_v63:
        v63 = read_manifest(root / V63_MANIFEST, 63)
        if str(upk.resolve()) != str(Path(v63.get('target', '')).resolve()) or \
                v63.get('old_sha') != u62['new_sha'] or v63.get('new_sha') != source_upk_sha:
            raise ValueError('v63 UPK source/manifests inconsistent; no changes')
    elif u62['new_sha'] != source_upk_sha:
        raise ValueError('UPK SHA differs from v62-installed state; expected v63? No changes')
    if upk.stat().st_size != UPK_SIZE:
        raise ValueError('UPK size differs from verified game build')
    plain, codec = decrypt(source_cfg)
    new_text, config_changes = patch_cfg(plain)
    new_cfg = encrypt(new_text, codec)
    with upk.open('rb') as f:
        f.seek(MOVIE_OFFSET)
        movie = f.read(MOVIE_LENGTH)
    new_movie, gfx_changes = patch_gfx(movie, has_v63)
    new_upk = bytearray(upk.read_bytes())
    new_upk[MOVIE_OFFSET:MOVIE_OFFSET+MOVIE_LENGTH] = new_movie
    if len(new_upk) != UPK_SIZE:
        raise AssertionError('Changed UPK length unexpectedly')
    items = [(cfg, source_cfg, new_cfg), (upk, upk.read_bytes(), bytes(new_upk))]
    if any(before == after for _, before, after in items):
        raise ValueError('No change for one of the two target files')
    report = {'base': 'v63' if has_v63 else 'v62', 'config_changes': config_changes,
              'gfx_changes': gfx_changes, 'enc': codec,
              'files': [{'path': str(p), 'old_sha': sha(old), 'new_sha': sha(new)}
                        for p, old, new in items]}
    return items, report


def copy_verified(source: Path, destination: Path, expected_sha: str):
    with source.open('rb') as r, destination.open('xb') as w:
        shutil.copyfileobj(r, w, 4 * 1024 * 1024)
        w.flush(); os.fsync(w.fileno())
    if sha_file(destination) != expected_sha:
        raise RuntimeError('Backup hash mismatch: ' + str(destination))


def stage_file(target: Path, contents: bytes) -> Path:
    fd, filename = tempfile.mkstemp(prefix='.nzqq_v64_', suffix='.tmp', dir=target.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(contents)
            f.flush(); os.fsync(f.fileno())
        candidate = Path(filename)
        if sha_file(candidate) != sha(contents):
            raise RuntimeError('Staged data corrupted: ' + str(target))
        return candidate
    except BaseException:
        Path(filename).unlink(missing_ok=True)
        raise


def apply(root: Path, items: list, report: dict) -> None:
    require_closed()
    mf = root / OUR_MANIFEST
    if mf.exists():
        raise RuntimeError('v64 manifest exists; use --scan or --restore')
    backups = [Path(str(p) + '.nzqq_v64.bak') for p, _, _ in items]
    if any(p.exists() for p in backups):
        raise RuntimeError('A v64 backup already exists; do not overwrite it')
    entries = []
    for (p, old, new), backup in zip(items, backups):
        if sha_file(p) != sha(old):
            raise RuntimeError('Source changed after scan: ' + str(p))
        copy_verified(p, backup, sha(old))
        entries.append({'path': str(p), 'backup': str(backup),
                        'old_sha': sha(old), 'new_sha': sha(new)})
    staged = []
    applied = []
    try:
        for p, _, new in items:
            staged.append((p, stage_file(p, new)))
        for p, stage in staged:
            e = next(x for x in entries if x['path'] == str(p))
            if sha_file(p) != e['old_sha']:
                raise RuntimeError('Source changed during staging: ' + str(p))
            os.replace(stage, p)
            applied.append(p)
            if sha_file(p) != e['new_sha']:
                raise RuntimeError('Installed data checksum mismatch: ' + str(p))
        record = {'version': VERSION, 'status': 'installed', 'files': entries,
                  'base': report['base'], 'gfx_changes': report['gfx_changes'],
                  'config_changes': report['config_changes'],
                  'notes': 'Restore v64 before v63/v62 or any older translation layer'}
        temp = stage_file(mf, (json.dumps(record, indent=2, ensure_ascii=False) + '\n').encode('utf-8'))
        try:
            os.replace(temp, mf)
        finally:
            temp.unlink(missing_ok=True)
    except BaseException:
        for p in reversed(applied):
            e = next(x for x in entries if x['path'] == str(p))
            backup = Path(e['backup'])
            if p.exists() and sha_file(p) == e['new_sha'] and sha_file(backup) == e['old_sha']:
                temp = stage_file(p, backup.read_bytes())
                try:
                    os.replace(temp, p)
                finally:
                    temp.unlink(missing_ok=True)
        raise
    finally:
        for _, p in staged:
            p.unlink(missing_ok=True)
    print('APPLIED V64:', len(report['gfx_changes']), 'GFX text fields,',
          len(report['config_changes']), 'config values. Starting state:', report['base'])
    print('UPK backup:', backups[1])
    print('Config backup:', backups[0])
    print('MANIFEST', mf)


def restore(root: Path) -> None:
    require_closed()
    mf = root / OUR_MANIFEST
    meta = read_manifest(mf, VERSION)
    entries = meta.get('files', [])
    expected_paths = {str((root / CFG_REL).resolve()), str((root / UPK_REL).resolve())}
    if len(entries) != 2 or {str(Path(e.get('path','')).resolve()) for e in entries} != expected_paths:
        raise ValueError('v64 restore manifest file list does not match client paths')
    for e in entries:
        target = Path(e['path']); backup = Path(e['backup'])
        if not target.is_file() or sha_file(target) != e['new_sha']:
            raise ValueError('Current file differs from v64 install: ' + str(target))
        if not backup.is_file() or sha_file(backup) != e['old_sha']:
            raise ValueError('v64 backup missing/corrupt: ' + str(backup))
    for e in reversed(entries):
        target = Path(e['path']); backup = Path(e['backup'])
        stage = stage_file(target, backup.read_bytes())
        try:
            os.replace(stage, target)
        finally:
            stage.unlink(missing_ok=True)
        if sha_file(target) != e['old_sha']:
            raise RuntimeError('Restore digest mismatch: ' + str(target))
    for e in entries:
        Path(e['backup']).unlink()
    mf.unlink()
    print('RESTORED V64: both files match their pre-v64 checksums')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--game-dir', type=Path, required=True)
    mode = p.add_mutually_exclusive_group(required=True)
    for m in ('scan', 'apply', 'restore'):
        mode.add_argument('--' + m, action='store_true')
    args = p.parse_args()
    root = locate(args.game_dir.expanduser().resolve())
    mf = root / OUR_MANIFEST
    if args.restore:
        return restore(root)
    if mf.is_file():
        record = read_manifest(mf, VERSION)
        for e in record.get('files', []):
            if sha_file(Path(e['path'])) != e['new_sha']:
                raise ValueError('v64 installed files have changed: ' + e['path'])
        print('V64 ALREADY INSTALLED. Nothing to change.')
        return
    items, report = plan(root)
    print('SOURCE_CHECK PASS: base', report['base'],
          'ActionScript+button fields', len(report['gfx_changes']),
          'menu abbreviations', len(report['config_changes']))
    if args.scan:
        print('READ ONLY. Close TGame before --apply.')
    else:
        apply(root, items, report)


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, ValueError, UnicodeError, json.JSONDecodeError) as e:
        print('ERROR', str(e), file=sys.stderr)
        raise SystemExit(1)