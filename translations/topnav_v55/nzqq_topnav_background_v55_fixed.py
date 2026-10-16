#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NZQQ v55 fixed — four verified top-navigation labelID values in Background GFX.

This follows the v54 read-only audit and the visibly successful v53 Armory patch.
Target: TGame/CookedPC/UI/TGUI_Movies_NewUI_Two.upk (v53-installed state).
The four fields are inside Background (GFX at package+0x1F213E), not AvatarRoom.

Only these four byte fields are replaced; no other translations are touched.
Exact UTF-8 byte lengths and NUL terminators are preserved. Full original
package is backed up and hashed before an atomic replacement. Reversible.

Close TGame before --apply or --restore.
  py -3.12 nzqq_topnav_background_v55.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --scan
  py -3.12 nzqq_topnav_background_v55.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --apply
  py -3.12 nzqq_topnav_background_v55.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --restore

Expected source SHA256 was observed in the user-supplied v54 audit AFTER v53.
Source mismatches are intentional hard failures. Do not bypass them.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

VERSION = 55
REL = Path('CookedPC') / 'UI' / 'TGUI_Movies_NewUI_Two.upk'
SOURCE_SIZE = 105570169
SOURCE_SHA256 = 'fb451d671911a5dbd422ebf42ce22cb58e85a78074d2c4d73e6b3640c7ffaeff'
BACKGROUND_OFF = 0x1F213E
BACKGROUND_GFX_SIZE = 260265
MANIFEST = 'v55_manifest.json'
BACKUP_FILE = 'TGUI_Movies_NewUI_Two.pre_v55.upk'
# Exact package offsets from the user's v54 report. Each is a NUL-terminated
# Scaleform GFx::Controls labelID property in MainMenuGroup / Background.
LABELS = (
    ('备战', 'Prep', 0x21D7F9),
    ('图鉴', 'Codex', 0x21DBF8),
    ('交易行', 'Market', 0x21DE17),
    ('史诗套', 'Epic Sets', 0x21E036),
)
assert len({v[2] for v in LABELS}) == len(LABELS)
for _cn, _en, _offset in LABELS:
    assert _en.isascii() and len(_en.encode('ascii')) <= len(_cn.encode('utf-8'))
    assert BACKGROUND_OFF < _offset < BACKGROUND_OFF + BACKGROUND_GFX_SIZE


def sha_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as fp:
        for chunk in iter(lambda: fp.read(4 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def process_running() -> bool:
    if os.name != 'nt':
        return False
    try:
        r = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True,
                           text=True, errors='replace', timeout=15)
        if r.returncode:
            raise RuntimeError('Unable to verify whether TGame is running')
        return any(row and row[0].casefold() == 'tgame.exe'
                   for row in csv.reader(r.stdout.splitlines()))
    except (OSError, subprocess.TimeoutExpired) as e:
        raise RuntimeError('Unable to verify TGame process status') from e


def require_closed() -> None:
    if process_running():
        raise RuntimeError('Close every TGame.exe instance before modifying files')


def byte_variants(cn: str, en: str) -> tuple[bytes, bytes]:
    original = cn.encode('utf-8')
    translated = en.encode('ascii').ljust(len(original), b' ')
    assert len(original) == len(translated)
    return original, translated


def check_sites(path: Path) -> dict:
    """Validate GFX header, bounded movie-name token, and four labelID contexts."""
    if path.stat().st_size != SOURCE_SIZE:
        raise ValueError('NewUI_Two UPK size changed: not the v54 source')
    with path.open('rb') as fp:
        fp.seek(BACKGROUND_OFF)
        header = fp.read(100)
        if header[:4] != b'GFX\x09' or int.from_bytes(header[4:8], 'little') != BACKGROUND_GFX_SIZE:
            raise ValueError('Background GFX header/length differs from v54')
        # v54 detects a movie name as an ASCII token, with an OPTIONAL NUL.
        # Requiring b'Background\x00' was the v55 bug: some GFX headers end the
        # movie name with other metadata instead of an immediate NUL.
        # The exact source SHA-256, GFX declared size, and four isolated
        # MainMenuGroup labelID fields remain required independently.
        movie_name = header[28:98]
        if b'Background' not in movie_name:
            raise ValueError('Background name missing in GFX header (name token): ' + movie_name.hex())
        states = {}
        for chinese, english, offset in LABELS:
            orig, new = byte_variants(chinese, english)
            fp.seek(offset - 160)
            context = fp.read(161 + len(orig))
            if context[160-len(b'labelID\x00'):160] != b'labelID\x00':
                raise ValueError(f'Missing labelID prefix for {chinese} at {offset:#x}')
            if context[160+len(orig)] != 0:
                raise ValueError(f'Missing NUL terminator for {chinese} at {offset:#x}')
            if b'MainMenuGroup\x00' not in context[:160]:
                raise ValueError(f'Not a confirmed MainMenuGroup field at {offset:#x}')
            present = context[160:160+len(orig)]
            if present == orig: state = 'chinese_original'
            elif present == new: state = 'english_v55'
            else: raise ValueError(f'Unexpected label field {chinese} at {offset:#x}: {present.hex()}')
            states[chinese] = {'english':english, 'package_offset':hex(offset), 'state':state}
    return states


def atomic_copy(source: Path, dest: Path, prefix: str) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=prefix, suffix='.tmp', dir=str(dest.parent))
    try:
        with source.open('rb') as src, os.fdopen(fd, 'wb') as dst:
            shutil.copyfileobj(src, dst, length=4*1024*1024)
            dst.flush(); os.fsync(dst.fileno())
        os.replace(temp_name, dest)
    finally:
        if os.path.exists(temp_name): os.unlink(temp_name)


def atomic_json(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix='.v55_manifest_', suffix='.tmp',dir=str(path.parent))
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as out:
            json.dump(record, out, ensure_ascii=False, indent=2)
            out.write('\n');out.flush();os.fsync(out.fileno())
        os.replace(temp_name,path)
    finally:
        if os.path.exists(temp_name): os.unlink(temp_name)


def load_manifest(folder: Path, target: Path) -> dict | None:
    p=folder / MANIFEST
    if not p.is_file():return None
    data=json.loads(p.read_text(encoding='utf-8'))
    if data.get('version')!=VERSION or data.get('target')!=str(target) or data.get('original_sha256')!=SOURCE_SHA256:
        raise ValueError('Backup directory holds an unexpected v55 manifest; refusing')
    return data


def scan(target: Path, backup_dir: Path) -> tuple[str, dict, dict | None]:
    state_sha = sha_file(target)
    sites = check_sites(target)
    manifest = load_manifest(backup_dir,target)
    if state_sha == SOURCE_SHA256:
        state = 'v53_installed_v55_not_applied'
        if any(info['state']!='chinese_original' for info in sites.values()):
            raise ValueError('Verified source SHA and label states disagree')
    elif manifest is not None and state_sha == manifest.get('patched_sha256'):
        state = 'v55_installed'
        if any(info['state']!='english_v55' for info in sites.values()):
            raise ValueError('Manifest SHA and label states disagree')
    else:
        state = 'unrecognized_package_no_changes_allowed'
    print('TARGET',target)
    print('SIZE',target.stat().st_size)
    print('SHA256',state_sha)
    print('STATE',state)
    for cn,data in sites.items():
        print('LABEL',cn,'=>',data['english'],data['state'],data['package_offset'])
    print('BACKUP',backup_dir/BACKUP_FILE)
    return state_sha, sites, manifest


def apply(target: Path, backup_dir: Path, current_sha: str, manifest: dict | None):
    require_closed()
    if manifest and current_sha == manifest.get('patched_sha256'):
        print('ALREADY_INSTALLED; no files changed');return
    if current_sha != SOURCE_SHA256:
        raise ValueError('Exact v53-installed package checksum required. No changes made.')
    backup_dir.mkdir(parents=True, exist_ok=True)
    orig_backup=backup_dir/BACKUP_FILE
    if orig_backup.is_file():
        if sha_file(orig_backup)!=SOURCE_SHA256:
            raise ValueError('Existing v55 backup is not exact v54 source')
    else:
        atomic_copy(target,orig_backup,'.v55_backup_')
    if sha_file(orig_backup)!=SOURCE_SHA256 or sha_file(target)!=SOURCE_SHA256:
        raise ValueError('Backup and source hashes must match before any installation')
    fd,tmppath=tempfile.mkstemp(prefix='.nzqq_v55_',suffix='.tmp',dir=str(target.parent))
    try:
        with target.open('rb') as src, os.fdopen(fd,'w+b') as output:
            shutil.copyfileobj(src,output,length=4*1024*1024)
            for cn,en,offset in LABELS:
                orig,new=byte_variants(cn,en)
                output.seek(offset)
                existing=output.read(len(orig))
                if existing!=orig:raise ValueError('Source changed during copy: '+cn)
                output.seek(offset);output.write(new)
            output.flush();os.fsync(output.fileno())
        temp=Path(tmppath)
        installed_sites=check_sites(temp)
        if any(x['state']!='english_v55' for x in installed_sites.values()):
            raise ValueError('Staged file did not verify all new labels')
        staged_sha=sha_file(temp)
        if staged_sha==SOURCE_SHA256:raise ValueError('Staged file unexpectedly unchanged')
        pending={'version':VERSION,'target':str(target),'original_sha256':SOURCE_SHA256,
                 'patched_sha256':staged_sha,'backup':str(orig_backup),'status':'prepared',
                 'labels':{cn:en for cn,en,_ in LABELS}}
        atomic_json(backup_dir/MANIFEST,pending)
        if sha_file(target)!=SOURCE_SHA256:
            raise ValueError('Original package changed since staging')
        os.replace(tmppath,target)
        if sha_file(target)!=staged_sha:
            raise IOError('Post-install verification failed; backup remains saved')
        pending['status']='installed'
        atomic_json(backup_dir/MANIFEST,pending)
        print('APPLIED',len(LABELS),'topbar labels')
        print('PATCHED_SHA256',staged_sha)
        print('BACKUP_VERIFIED',orig_backup)
        print('NEXT','Launch TGame and review Epic Sets, Codex, Market, Prep in upper navigation')
    finally:
        if os.path.exists(tmppath):os.unlink(tmppath)


def restore(target: Path, backup_dir: Path,current_sha: str,manifest: dict | None):
    require_closed()
    if not manifest:raise ValueError('No valid v55 recovery manifest')
    backup=backup_dir/BACKUP_FILE
    if not backup.is_file() or sha_file(backup)!=SOURCE_SHA256:
        raise ValueError('Missing or damaged v55 original backup')
    if current_sha==SOURCE_SHA256:
        print('ALREADY_RESTORED; no files changed');return
    if current_sha!=manifest.get('patched_sha256'):
        raise ValueError('Target was modified after v55. Refusing to overwrite newer changes')
    atomic_copy(backup,target,'.v55_restore_')
    if sha_file(target)!=SOURCE_SHA256:
        raise IOError('Restoration checksum mismatch. Verified backup remains')
    manifest['status']='restored'
    atomic_json(backup_dir/MANIFEST,manifest)
    print('RESTORED','Exact pre-v55 package, including all v53 Armory translations')


def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--game-dir',type=Path,required=True)
    actions=p.add_mutually_exclusive_group(required=True)
    actions.add_argument('--scan',action='store_true')
    actions.add_argument('--apply',action='store_true')
    actions.add_argument('--restore',action='store_true')
    p.add_argument('--backup-dir',type=Path,default=Path.cwd()/'NZQQ_Topnav_v55_Backup')
    a=p.parse_args()
    target=(a.game_dir.resolve()/REL)
    if not target.is_file():p.error(f'Package does not exist: {target}')
    backup_dir=a.backup_dir.resolve()
    current_sha,_,manifest=scan(target,backup_dir)
    if a.apply:apply(target,backup_dir,current_sha,manifest)
    elif a.restore:restore(target,backup_dir,current_sha,manifest)


if __name__=='__main__':
    try:main()
    except (OSError,ValueError,RuntimeError,PermissionError) as exc:
        print('ERROR',exc,file=sys.stderr)
        sys.exit(1)