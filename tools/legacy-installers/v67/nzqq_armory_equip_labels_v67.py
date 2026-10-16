#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NZQQ v67: fix active localized Armory Equip captions (read-only --scan).

v66 identified two true button-label configuration keys rather than guessed GFX
string literals. Translate exactly these three entries to "Eqp.":
  Localization/CHT/TGameGfxUI.cht: EquipBtnLabelText = "Equip" (twice)
  Localization/CHT/UTGameUI.cht:   EquipBtnLabel = Equip (once)

No UPKs, item descriptions, server files, or other CHT text are modified.
Source counts, valid F4/AES/zlib containers, and original text byte order/BOM
are checked. Applies atomically per file with verified backups, SHA manifest,
and recoverable rollback. Keeps original F4 files backed up for --restore.

Usage:
  py -3.12 nzqq_armory_equip_labels_v67.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --scan
  py -3.12 nzqq_armory_equip_labels_v67.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --apply
  py -3.12 nzqq_armory_equip_labels_v67.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --restore
Requires pip package 'cryptography' used in previous F4 scripts. Close TGame
before apply/restore. Restore v67 before restoring older CHT translations.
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

VERSION = 67
KEY = b'TGAMEINIFILESKEY'
F4 = b'\xF4' * 4
TARGETS = (
    ('Localization/CHT/TGameGfxUI.cht', 'EquipBtnLabelText', 2, True),
    ('Localization/CHT/UTGameUI.cht', 'EquipBtnLabel', 1, False),
)
MANIFEST_REL = Path('Config/NZQQ_Armory_v67_manifest.json')
BKP = '.nzqq_v67.bak'


def sha(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def filehash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def resolve_root(arg: Path) -> Path:
    for root in (arg.expanduser().resolve(), arg.expanduser().resolve() / 'TGame'):
        if all((root / rel).is_file() for rel, *_ in TARGETS):
            return root
    raise FileNotFoundError('Both TGameGfxUI.cht and UTGameUI.cht were not found under ' + str(arg))


def game_running() -> bool:
    if os.name != 'nt':
        return False
    p = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True,
                       text=True, errors='replace', timeout=15)
    if p.returncode:
        raise RuntimeError('Cannot check whether TGame.exe is running')
    return any(row and row[0].casefold() == 'tgame.exe'
               for row in csv.reader(p.stdout.splitlines()))


def require_closed() -> None:
    if game_running():
        raise RuntimeError('Close all TGame.exe instances before applying/restoring')


def decode_f4(blob: bytes) -> tuple[str, str]:
    if not blob.startswith(F4) or len(blob) < 20 or (len(blob) - 4) % 16:
        raise ValueError('Unexpected F4 header/length')
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    crypt = Cipher(algorithms.AES(KEY), modes.ECB()).decryptor()
    packed = crypt.update(blob[4:]) + crypt.finalize()
    expected = struct.unpack_from('<I', packed)[0]
    if not 0 < expected <= 128 * 1024 * 1024:
        raise ValueError('Unexpected F4 plaintext length')
    z = zlib.decompressobj()
    plain = z.decompress(packed[4:], expected + 1)
    if len(plain) != expected or not z.eof or z.unconsumed_tail:
        raise ValueError('F4 zlib length/checksum mismatch')
    if plain.startswith(b'\xff\xfe'):
        codec, txt = 'utf-16-le-bom', plain[2:].decode('utf-16-le')
    elif plain.startswith(b'\xfe\xff'):
        codec, txt = 'utf-16-be-bom', plain[2:].decode('utf-16-be')
    elif plain.startswith(b'\xef\xbb\xbf'):
        codec, txt = 'utf-8-bom', plain[3:].decode('utf-8')
    else:
        for c in ('gbk', 'gb18030', 'utf-8'):
            try:
                txt = plain.decode(c)
                if txt.encode(c) == plain:
                    codec = c
                    break
            except UnicodeError:
                pass
        else:
            raise ValueError('Unrecognized plaintext encoding')
    if encode_text(txt, codec) != plain:
        raise ValueError('Plaintext encoding roundtrip failed')
    return txt, codec


def encode_text(text: str, codec: str) -> bytes:
    bom = {'utf-16-le-bom': (b'\xff\xfe', 'utf-16-le'),
           'utf-16-be-bom': (b'\xfe\xff', 'utf-16-be'),
           'utf-8-bom': (b'\xef\xbb\xbf', 'utf-8')}
    if codec in bom:
        prefix, c = bom[codec]
        return prefix + text.encode(c)
    if codec not in ('gbk', 'gb18030', 'utf-8'):
        raise ValueError('Unsupported text codec ' + repr(codec))
    return text.encode(codec)


def encode_f4(text: str, codec: str) -> bytes:
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    raw = encode_text(text, codec)
    stream = struct.pack('<I', len(raw)) + zlib.compress(raw)
    stream += b'\x00' * (-len(stream) % 16)
    e = Cipher(algorithms.AES(KEY), modes.ECB()).encryptor()
    result = F4 + e.update(stream) + e.finalize()
    if decode_f4(result) != (text, codec):
        raise RuntimeError('Repacked F4 roundtrip differs from expected output')
    return result


def translate(text: str, key: str, count: int, quoted: bool) -> tuple[str, str, int]:
    # Only the exact entire value of these specific keys is eligible. Other
    # longer descriptions containing "Equip" are never touched.
    k = re.escape(key)
    if quoted:
        pattern = re.compile(r'(?m)^(?P<p>[ \t]*' + k + r'[ \t]*=[ \t]*")'
                             r'(?P<v>Equip|Eqp\.)(?P<s>"[ \t]*)(?=\r?$)')
    else:
        pattern = re.compile(r'(?m)^(?P<p>[ \t]*' + k + r'[ \t]*=[ \t]*)'
                             r'(?P<v>Equip|Eqp\.)(?P<s>[ \t]*)(?=\r?$)')
    matches = list(pattern.finditer(text))
    # Catch any extra instances of the same key with unexpected values; never
    # silently patch a subset while leaving an overridden runtime key behind.
    keypat = re.compile(r'(?m)^[ \t]*' + k + r'[ \t]*=')
    keys = len(list(keypat.finditer(text)))
    if keys != count or len(matches) != count:
        raise ValueError(f'{key}: expected exactly {count} matching lines, got {len(matches)}/{keys}')
    values = [m.group('v') for m in matches]
    if all(v == 'Equip' for v in values):
        new = pattern.sub(lambda m: m.group('p') + 'Eqp.' + m.group('s'), text)
        return new, 'source', count
    if all(v == 'Eqp.' for v in values):
        return text, 'patched_without_manifest', count
    raise ValueError(f'{key}: mixed pre/post patch state; refusing')


def prepare(root: Path) -> list[dict]:
    files = []
    for rel, key, n, quoted in TARGETS:
        path = root / rel
        original = path.read_bytes()
        text, codec = decode_f4(original)
        modified, state, occurrences = translate(text, key, n, quoted)
        if state != 'source':
            raise RuntimeError(f'{rel} already contains Eqp. but has no v67 manifest; refusing to overwrite')
        out = encode_f4(modified, codec)
        if out == original:
            raise ValueError(f'{rel}: patch unexpectedly made no change')
        t2, codec2 = decode_f4(out)
        if (t2, codec2) != (modified, codec):
            raise ValueError(f'{rel}: translated F4 did not roundtrip')
        files.append({'path': path, 'key': key, 'count': occurrences, 'codec': codec,
                      'old_bytes': original, 'new_bytes': out})
    return files


def create_bytes_temp(dest: Path, content: bytes) -> Path:
    fd, name = tempfile.mkstemp(prefix='.nzqq_v67_', suffix='.tmp', dir=dest.parent)
    p = Path(name)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        if filehash(p) != sha(content):
            raise RuntimeError('Staging checksum mismatch: ' + str(dest))
        return p
    except BaseException:
        p.unlink(missing_ok=True)
        raise


def copy_verified(src: Path, dest: Path, expected: str, exclusive: bool = False) -> None:
    with src.open('rb') as fi, dest.open('xb' if exclusive else 'wb') as fo:
        shutil.copyfileobj(fi, fo, length=4 * 1024 * 1024)
        fo.flush()
        os.fsync(fo.fileno())
    if filehash(dest) != expected:
        raise RuntimeError('Copy checksum mismatch: ' + str(dest))


def load_manifest(mf: Path) -> dict:
    data = json.loads(mf.read_text('utf-8'))
    if data.get('version') != VERSION or data.get('status') not in ('pending', 'installed'):
        raise ValueError('Unexpected v67 manifest content')
    files = data.get('files')
    if not isinstance(files, list) or len(files) != len(TARGETS):
        raise ValueError('Unexpected v67 manifest file list')
    return data


def apply(root: Path) -> None:
    require_closed()
    mf = root / MANIFEST_REL
    if mf.exists():
        meta = load_manifest(mf)
        if meta['status'] != 'installed':
            raise RuntimeError('A prior v67 installation is incomplete; use --restore')
        check(root)
        return
    rows = prepare(root)  # No change before both sources fully validated.
    entries = []
    for row in rows:
        path = row['path']
        backup = Path(str(path) + BKP)
        if backup.exists():
            raise RuntimeError(f'Existing v67 backup without manifest: {backup}')
        entries.append({'path': str(path), 'backup': str(backup),
                        'key': row['key'], 'occurrences': row['count'],
                        'codec': row['codec'], 'old_sha': sha(row['old_bytes']),
                        'new_sha': sha(row['new_bytes'])})
    staged: list[Path] = []
    touched: list[Path] = []
    published = False
    try:
        for row, entry in zip(rows, entries):
            stage = create_bytes_temp(row['path'], row['new_bytes'])
            staged.append(stage)
        # Backups exist before the first original is replaced.
        for row, entry in zip(rows, entries):
            bak = Path(entry['backup'])
            with bak.open('xb') as f:
                f.write(row['old_bytes'])
                f.flush()
                os.fsync(f.fileno())
            if filehash(bak) != entry['old_sha']:
                raise RuntimeError('Backup verification failed: ' + str(bak))
        metadata = {'version': VERSION, 'status': 'pending',
                    'notes': 'Restore v67 before older CHT layers; UPKs and GFX untouched.',
                    'files': entries}
        mf_stage = create_bytes_temp(mf, (json.dumps(metadata, indent=2) + '\n').encode('utf-8'))
        os.replace(mf_stage, mf)
        published = True
        for row, stage, entry in zip(rows, staged, entries):
            if filehash(row['path']) != entry['old_sha']:
                raise RuntimeError('Input changed while patching: ' + str(row['path']))
            os.replace(stage, row['path'])
            touched.append(row['path'])
            if filehash(row['path']) != entry['new_sha']:
                raise RuntimeError('Post-install checksum mismatch: ' + str(row['path']))
        metadata['status'] = 'installed'
        final_stage = create_bytes_temp(mf, (json.dumps(metadata, indent=2) + '\n').encode('utf-8'))
        os.replace(final_stage, mf)
        print('APPLIED V67: 2 TGameGfxUI EquipBtnLabelText + 1 UTGameUI EquipBtnLabel -> Eqp.')
        print('Changed ONLY', ', '.join(row['path'].name for row in rows))
        print('Backup manifest', mf)
    except BaseException:
        # If anything fails, roll back every installed file from its backup;
        # keep pending manifest/backups if an unexpected state prevents repair.
        if published:
            recovered = True
            for entry in reversed(entries):
                dst, backup = Path(entry['path']), Path(entry['backup'])
                try:
                    if not backup.is_file() or filehash(backup) != entry['old_sha']:
                        recovered = False
                        continue
                    current = filehash(dst)
                    if current == entry['new_sha']:
                        stage = create_bytes_temp(dst, backup.read_bytes())
                        os.replace(stage, dst)
                    elif current != entry['old_sha']:
                        recovered = False
                except Exception:
                    recovered = False
            if recovered:
                mf.unlink(missing_ok=True)
                for entry in entries:
                    Path(entry['backup']).unlink(missing_ok=True)
        raise
    finally:
        for p in staged:
            p.unlink(missing_ok=True)


def check(root: Path) -> None:
    mf = root / MANIFEST_REL
    if not mf.is_file():
        rows = prepare(root)
        print('SOURCE_CHECK PASS: all three Equip localization values are original')
        for row in rows:
            print(' ', row['path'].name, row['key'], row['count'], 'encoding', row['codec'])
        print('READ_ONLY: no changes made')
        return
    metadata = load_manifest(mf)
    states = []
    for entry in metadata['files']:
        path = Path(entry['path'])
        if path.resolve() not in [(root / x[0]).resolve() for x in TARGETS]:
            raise RuntimeError('Manifest references unexpected file')
        digest = filehash(path)
        state = 'patched' if digest == entry['new_sha'] else 'original' if digest == entry['old_sha'] else 'unknown'
        states.append(state)
        print(' ', path.name, state, 'SHA', digest[:16])
    if metadata['status'] == 'installed' and states == ['patched'] * len(TARGETS):
        print('V67 ALREADY INSTALLED: all three localized captions verified')
    elif metadata['status'] == 'pending':
        print('WARNING: Pending v67 operation. Run --restore to restore the original files.')
    else:
        raise RuntimeError('v67 manifest/hash mismatch; refusing to claim installation')


def restore(root: Path) -> None:
    require_closed()
    mf = root / MANIFEST_REL
    if not mf.is_file():
        raise RuntimeError('v67 manifest not found; cannot restore without verified original backup')
    meta = load_manifest(mf)
    for entry in meta['files']:
        path, backup = Path(entry['path']), Path(entry['backup'])
        if path.resolve() not in [(root / x[0]).resolve() for x in TARGETS]:
            raise ValueError('Unexpected path in manifest')
        if not backup.is_file() or filehash(backup) != entry['old_sha']:
            raise RuntimeError('Missing/bad backup ' + str(backup))
        if filehash(path) not in (entry['old_sha'], entry['new_sha']):
            raise RuntimeError('File changed since v67; cannot safely restore ' + str(path))
    for entry in reversed(meta['files']):
        path, backup = Path(entry['path']), Path(entry['backup'])
        if filehash(path) == entry['old_sha']:
            continue
        stage = create_bytes_temp(path, backup.read_bytes())
        os.replace(stage, path)
        if filehash(path) != entry['old_sha']:
            raise RuntimeError('Restore verification failed for ' + str(path))
    for entry in meta['files']:
        Path(entry['backup']).unlink()
    mf.unlink()
    print('RESTORED V67: both localization files exactly restored')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game-dir', required=True, type=Path)
    modes = parser.add_mutually_exclusive_group(required=True)
    for mode in ('scan', 'apply', 'restore'):
        modes.add_argument('--' + mode, action='store_true')
    args = parser.parse_args()
    root = resolve_root(args.game_dir)
    if args.restore:
        restore(root)
    elif args.apply:
        apply(root)
    else:
        check(root)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, UnicodeError, zlib.error, ImportError) as err:
        print('ERROR', err, file=sys.stderr)
        sys.exit(1)