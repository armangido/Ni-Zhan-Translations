#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NZQQ v59 - exact-source Armory menu translation for F4 config.

Targets only four active menu definitions in Config/DefaultCommonDataLibrary.ini:
TGAvatarTag1Array, TGAvatarTag2Array, TGAvatarMenuArray, TGAvatarSubMenuArray.
Verified using the user's v58 F4 Source Report (2026-10-16).
Preserves the complete structure and numeric menu IDs. Does not alter UPKs.

Usage (close TGame before apply/restore):
 py -3.12 nzqq_armory_config_menus_v59.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --scan
 py -3.12 nzqq_armory_config_menus_v59.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --apply
 py -3.12 nzqq_armory_config_menus_v59.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --restore
Requires: cryptography, Python 3.12. Scan does not write anything.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import re
import shutil
import struct
import sys
import zlib
from pathlib import Path
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

VERSION = 59
KEY = b'TGAMEINIFILESKEY'
MAGIC = b'\xf4' * 4
REL = Path('Config') / 'DefaultCommonDataLibrary.ini'
SOURCE_SHA256 = 'a4713d6a67ef80635961beaef49de369aca24a480c64d34d599721b07352beeb'
MAX_OUTPUT = 128 * 1024 * 1024
# Exactly the original arrays identified in v58; do not edit other keys or numeric IDs.
# spec: (key, discriminator, exact source labels, English labels)
SPECS = (
    ('TGAvatarTag1Array', 'Tag1Value = 0',
     ('武器', '角色', '道具', '百宝箱', '收藏', '礼物', '皮肤'),
     ('Weapons', 'Characters', 'Items', 'Crates', 'Favorites', 'Gifts', 'Skins')),
    ('TGAvatarTag2Array', 'Tag1Value = 1',
     ('全部', '主武器', '副武器', '近身武器', '投掷武器', '武器零件', '升级武器', '挂件'),
     ('All', 'Primary', 'Secondary', 'Melee', 'Throwables', 'Parts', 'Upgrades', 'Charms')),
    ('TGAvatarMenuArray', 'nBindType = 0',
     ('武器', '角色', '道具', '百宝箱', '收藏', '礼物', '皮肤'),
     ('Weapons', 'Characters', 'Items', 'Crates', 'Favorites', 'Gifts', 'Skins')),
    ('TGAvatarSubMenuArray', 'nBindType= 1',
     ('全部', '主武器', '副武器', '近身武器', '投掷武器', '武器零件', '升级武器'),
     ('All', 'Primary', 'Secondary', 'Melee', 'Throwables', 'Parts', 'Upgrades')),
)
# Each token must be one quoted string; whitespace, order, all numeric arrays are preserved.
ARRAY = re.compile(r'(?P<head>\b(?:TagNameArray|MenuNameArray)\s*=\s*\()(?P<values>[^\r\n)]*)(?P<tail>\))')
TOKEN = re.compile(r'"([^"\r\n]*)"')


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def decrypt(blob: bytes) -> bytes:
    if not blob.startswith(MAGIC) or len(blob) < 20 or (len(blob)-4) % 16:
        raise ValueError('File is not a supported AES-ECB F4 configuration container')
    enc = Cipher(algorithms.AES(KEY), modes.ECB()).decryptor()
    p = enc.update(blob[4:]) + enc.finalize()
    expected = struct.unpack_from('<I', p, 0)[0]
    if not 0 < expected <= MAX_OUTPUT:
        raise ValueError('Invalid decrypted size')
    dz = zlib.decompressobj()
    try:
        plain = dz.decompress(p[4:], expected+1)
        plain += dz.flush()
    except zlib.error as e:
        raise ValueError('F4 zlib stream invalid: ' + str(e)) from e
    if len(plain) != expected or not dz.eof:
        raise ValueError('F4 data size / checksum invalid')
    return plain


def encrypt(plain: bytes) -> bytes:
    if not 0 < len(plain) <= MAX_OUTPUT:
        raise ValueError('Plaintext too large or empty')
    p = struct.pack('<I', len(plain)) + zlib.compress(plain)
    p += b'\x00' * (-len(p) % 16)
    enc = Cipher(algorithms.AES(KEY), modes.ECB()).encryptor()
    result = MAGIC + enc.update(p) + enc.finalize()
    if decrypt(result) != plain:
        raise RuntimeError('Re-encryption verification failed')
    return result


def decode_text(raw: bytes) -> tuple[str, str]:
    for enc in ('gbk', 'gb18030', 'utf-8'):
        try:
            s = raw.decode(enc)
            if s.encode(enc) == raw:
                return s, enc
        except UnicodeError:
            pass
    raise ValueError('Plaintext not losslessly decoded as GBK/GB18030/UTF-8')


def edit_menus(text: str):
    lines = text.splitlines(keepends=True)
    results = []
    new_lines = []
    for line_no, line in enumerate(lines, 1):
        stripped = line.lstrip()
        if not stripped or stripped.startswith((';', '#', '//')):
            new_lines.append(line)
            continue
        eligible = [s for s in SPECS if re.match(r'^' + re.escape(s[0]) + r'\s*=', stripped)]
        if not eligible:
            new_lines.append(line)
            continue
        spec = eligible[0]
        key, discriminator, source, english = spec
        # Ignore any alternative bindings or submenus other than four exact records.
        pair = discriminator.split('=')
        if not re.search(r'\b' + re.escape(pair[0].strip()) + r'\s*=\s*' + re.escape(pair[1].strip()) + r'\b', line):
            new_lines.append(line)
            continue
        if key == 'TGAvatarTag2Array' and not re.search(r'\bTag2Value\s*=\s*0\b', line):
            new_lines.append(line)
            continue
        match = ARRAY.search(line)
        if match is None:
            raise ValueError(f'Cannot parse {key} TagName/MenuNameArray at line {line_no}')
        values = match.group('values')
        original = tuple(x.group(1) for x in TOKEN.finditer(values))
        if len(original) != len(source):
            raise ValueError(f'{key} has {len(original)} labels; expected {len(source)} at line {line_no}')
        if original == source:
            state = 'original'
        elif original == english:
            state = 'translated'
        else:
            raise ValueError(f'{key} at line {line_no} does not match either the verified v58 values or v59 translations: {original!r}')
        # Check values area contains ONLY string tokens, commas and whitespace.
        clean = TOKEN.sub('', values)
        if not re.fullmatch(r'[\s,]*', clean):
            raise ValueError(f'Unexpected content in menu name array for {key} at line {line_no}')
        # Assert numeric ordering verbatim, with source-specific expected IDs.
        want_ids = {
            'TGAvatarTag1Array': (1,2,3,15,11,5,18),
            'TGAvatarTag2Array': (-1,0,1,2,3,4,5,6),
            'TGAvatarMenuArray': (1,2,3,15,11,5,18),
            'TGAvatarSubMenuArray': (-1,0,1,2,3,4,5),
        }
        id_expr = 'TagValueArray' if key.startswith('TGAvatarTag') else 'MenuValueArray'
        ids = re.search(r'\b' + id_expr + r'\s*=\s*\(([^)]*)\)', line)
        if ids is None or tuple(int(x.strip()) for x in ids.group(1).split(',')) != want_ids[key]:
            raise ValueError(f'Unexpected numeric menu IDs in {key} at line {line_no}')
        results.append({'key': key, 'line': line_no, 'state': state,
                        'source': list(source), 'english': list(english)})
        if state == 'original':
            it = iter(english)
            replaced = TOKEN.sub(lambda m: '"' + next(it) + '"', values)
            line = line[:match.start('values')] + replaced + line[match.end('values'):]
        new_lines.append(line)
    if len(results) != len(SPECS) or {r['key'] for r in results} != {s[0] for s in SPECS}:
        raise ValueError(f'Expected exactly 4 verified active arrays, found {[r["key"] for r in results]}')
    states = {r['state'] for r in results}
    if len(states) != 1:
        raise ValueError('Mixed original and translated menu-array states; refusing partial patch')
    translated = ''.join(new_lines)
    # The only changed lines must be the four identified records.
    return translated, results, states.pop()


def paths(root: Path):
    roots = (root, root/'TGame')
    for base in roots:
        path = base / REL
        if path.is_file():
            return path, Path(str(path) + '.nzqq_v59.bak'), Path(str(path) + '.nzqq_v59.json')
    raise FileNotFoundError(f'Could not locate {REL} under {root}')


def write_staged(path: Path, data: bytes):
    tmp = Path(str(path) + '.nzqq_v59.tmp')
    if tmp.exists():
        raise RuntimeError('Staging file already exists; do not overwrite it')
    try:
        with tmp.open('xb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        if tmp.read_bytes() != data:
            raise RuntimeError('Staging file verification failed')
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--game-dir', type=Path, required=True)
    g = p.add_mutually_exclusive_group(required=True)
    for mode in ('scan','apply','restore'):
        g.add_argument('--'+mode, action='store_true')
    a = p.parse_args()
    path, backup, manifest = paths(a.game_dir.expanduser().resolve())
    current = path.read_bytes()
    current_sha = sha(current)
    print('TARGET', path)
    print('SOURCE_SHA256', current_sha)
    if a.restore:
        if not manifest.is_file() or not backup.is_file():
            raise RuntimeError('v59 manifest or backup missing; refusing restore')
        meta = json.loads(manifest.read_text(encoding='utf-8'))
        saved = backup.read_bytes()
        if meta.get('version') != VERSION or Path(meta.get('target', '')).resolve() != path.resolve():
            raise RuntimeError('v59 manifest target/version mismatch')
        if sha(saved) != meta['original_sha256'] or current_sha != meta['patched_sha256']:
            raise RuntimeError('v59 hashes differ; perhaps newer translations were applied. Restore those first.')
        write_staged(path, saved)
        if sha(path.read_bytes()) != meta['original_sha256']:
            raise RuntimeError('Restore verification failed')
        backup.unlink()
        manifest.unlink()
        print('RESTORED exact pre-v59 encrypted configuration; v59 backup/manifest cleared')
        return
    plain = decrypt(current)
    text, codec = decode_text(plain)
    updated, entries, state = edit_menus(text)
    print('ENCODING', codec, 'ARRAYS', len(entries), 'LABELS', sum(len(x['source']) for x in entries))
    for item in entries:
        print(' ', item['key'], 'line', item['line'], item['state'], 'labels', len(item['source']))
    if state == 'translated':
        if not manifest.exists():
            print('STATE translated_without_v59_manifest; no changes made')
            if a.apply: raise RuntimeError('Already translated; refusing overwrite without its v59 manifest')
        else:
            meta = json.loads(manifest.read_text(encoding='utf-8'))
            print('STATE already_installed_v59' if current_sha == meta.get('patched_sha256') else 'STATE edited_since_v59')
            if a.apply: raise RuntimeError('Already installed or changed; nothing to apply')
        return
    if current_sha != SOURCE_SHA256:
        print('STATE unexpected_source_hash; exact v58 snapshot required')
        if a.apply: raise RuntimeError('Source differs from v58 audited file, refusing modification')
        return
    print('SOURCE_CHECK PASS: exact v58 source hash, menu values and numeric IDs')
    if a.scan:
        print('READ_ONLY: no changes made')
        return
    if backup.exists() or manifest.exists():
        raise RuntimeError('v59 backup/manifest already present; refusing overwrite')
    encoded = updated.encode(codec)
    if updated == text or encoded == plain:
        raise RuntimeError('No change planned')
    if updated != text and edit_menus(updated)[2] != 'translated':
        raise RuntimeError('Menu transition failed')
    new_blob = encrypt(encoded)
    newsha = sha(new_blob)
    # Hash-check and make a non-overwriting original copy first.
    with backup.open('xb') as f:
        f.write(current)
        f.flush(); os.fsync(f.fileno())
    if sha(backup.read_bytes()) != current_sha:
        raise RuntimeError('Backup mismatch; original left untouched')
    meta = {'version': VERSION, 'target': str(path.resolve()), 'original_sha256': current_sha,
            'patched_sha256': newsha, 'encoding': codec, 'changed_arrays': [x['key'] for x in entries],
            'labels': sum(len(x['source']) for x in entries),
            'note': 'All other encrypted config files and v53/v55 UPK translations are untouched.'}
    try:
        write_staged(path, new_blob)
        if sha(path.read_bytes()) != newsha:
            raise RuntimeError('Post-install hash mismatch')
        # Create manifest after validated install (never overwrite an existing one).
        with manifest.open('x', encoding='utf-8') as f:
            json.dump(meta, f, indent=2)
            f.write('\n')
        print('APPLIED v59', len(entries), 'Armory menu arrays;', meta['labels'], 'label occurrences')
        print('BACKUP', backup)
        print('MANIFEST', manifest)
        print('REOPEN TGame and check Armory tabs and weapon filters.')
    except BaseException:
        if not manifest.exists() and sha(backup.read_bytes()) == current_sha and path.exists() and sha(path.read_bytes()) != current_sha:
            write_staged(path, current)
        raise

if __name__ == '__main__':
    try:
        main()
    except (ValueError, RuntimeError, FileNotFoundError, PermissionError, OSError) as exc:
        print('ERROR', exc, file=sys.stderr)
        sys.exit(1)