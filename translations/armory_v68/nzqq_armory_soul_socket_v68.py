#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NZQQ v68: correct narrow Armory action captions in active AvatarRoom.

Source: v52 runtime GFX capture of TGUI_Movies_NewUI_Two/AvatarRoom.
Five *ActionConstantPool* strings, each next to its feature predicate:
  bCanResonate -> Resonance ('Res.')
  bCanEquipWeaponPack -> Socket ('Slot')
  bCanSoulBox -> Soul Box ('Soul')
  bCanModify -> Modify ('Mod')
  bCanUpgradePropID -> Ascend ('Asc.')

Only these five strings are changed in place. GFX bytecode lengths, movie
size, symbol identifiers, exported assets, and current translations remain
unchanged. This script uses a verified v66-installed UPK as its prerequisite;
v67 changes CHT files only, so v67 may remain installed.

Run after closing TGame:
  py -3.12 nzqq_armory_soul_socket_v68.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --scan
  py -3.12 nzqq_armory_soul_socket_v68.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --apply
  py -3.12 nzqq_armory_soul_socket_v68.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --restore

For rollback, restore v68 before v66 or earlier UPK patches.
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

VERSION = 68
REL_UPK = Path('CookedPC/UI/TGUI_Movies_NewUI_Two.upk')
REL_MF = Path('Config/NZQQ_Armory_v68_manifest.json')
REL_V66_MF = Path('Config/NZQQ_Armory_v66_manifest.json')
UPK_SIZE = 105570169
GFX_START = 0xC231D
GFX_SIZE = 935647
BACKUP_SUFFIX = '.nzqq_v68.bak'
# (GFX-relative UTF-8 string start, original, replacement, preceding feature key)
FIELDS = (
    (0xC081B, '共鸣', 'Res.  ', 'bCanResonate'),
    (0xC08D8, 'Socket', 'Slot  ', 'bCanEquipWeaponPack'),
    (0xC09E9, '魂匣', 'Soul  ', 'bCanSoulBox'),
    (0xC09FB, '改装', 'Mod   ', 'bCanModify'),
    (0xC0A14, '飞升', 'Asc.  ', 'bCanUpgradePropID'),
)

def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as src:
        for chunk in iter(lambda: src.read(4*1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def root_path(given: Path) -> Path:
    for d in (given.expanduser().resolve(), given.expanduser().resolve()/'TGame'):
        if (d/REL_UPK).is_file():
            return d
    raise FileNotFoundError('TGUI_Movies_NewUI_Two.upk not found beneath '+str(given))


def close_guard():
    if os.name != 'nt':
        return
    check = subprocess.run(['tasklist','/NH','/FO','CSV'], capture_output=True,
                           text=True, errors='replace',timeout=15)
    if check.returncode != 0:
        raise RuntimeError('Unable to check whether TGame.exe is running')
    if any(row and row[0].casefold() == 'tgame.exe'
           for row in csv.reader(check.stdout.splitlines())):
        raise RuntimeError('Close all TGame.exe instances before --apply/--restore')


def read_json(path: Path) -> dict:
    obj=json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(obj,dict): raise ValueError('Unexpected manifest structure: '+str(path))
    return obj


def existing_v66(root: Path, upk: Path, current_sha: str):
    mf=root/REL_V66_MF
    if not mf.is_file():
        raise RuntimeError('v66 manifest missing. Do not apply v68 to a different patch layer.')
    v66=read_json(mf)
    if v66.get('version') != 66 or v66.get('status') != 'installed' or \
            Path(str(v66.get('package',''))).resolve() != upk.resolve() or \
            v66.get('new_sha') != current_sha:
        raise ValueError('v66 prerequisite manifest does not match the installed UPK')


def movie(upk: Path) -> bytes:
    if upk.stat().st_size != UPK_SIZE:
        raise ValueError('Unexpected UPK size; do not patch this version')
    with upk.open('rb') as src:
        src.seek(GFX_START)
        b=src.read(GFX_SIZE)
    if len(b)!=GFX_SIZE or b[:4]!=b'GFX\x09' or struct.unpack_from('<I',b,4)[0]!=GFX_SIZE \
        or b'AvatarRoom' not in b[30:55]:
        raise ValueError('Verified AvatarRoom GFX not present at expected offset')
    return b


def find_pool_offsets(g: bytes) -> set[int]:
    """Validate target offsets belong to AVM1 ActionConstantPool, not export symbols."""
    result=set()
    n=g[8]>>3
    start=8+(5+4*n+7)//8+4
    def tags(a,b,depth=0):
        p=a
        while p+2<=b:
            w=struct.unpack_from('<H',g,p)[0];tag=w>>6;size=w&63;header=2
            if size==63:
                if p+6>b: raise ValueError('Truncated GFX tag header')
                size=struct.unpack_from('<I',g,p+2)[0];header=6
            end=p+header+size
            if end>b: raise ValueError('GFX tag overrun')
            if tag in (12,59):
                x=p+header+(2 if tag==59 else 0)
                while x<end:
                    op=g[x];x+=1
                    if op==0: break
                    if op<0x80:continue
                    if x+2>end:break
                    l=struct.unpack_from('<H',g,x)[0];x+=2
                    stop=x+l
                    if stop>end:break
                    if op==0x88 and l>=2:
                        count=struct.unpack_from('<H',g,x)[0]
                        j=x+2
                        if count<10000:
                            for _ in range(count):
                                y=g.find(b'\0',j,stop)
                                if y<0:break
                                result.add(j)
                                j=y+1
                    x=stop
            if tag==39 and size>=4 and depth<15:
                tags(p+header+4,end,depth+1)
            p=end
            if tag==0:break
    tags(start,len(g))
    return result


def validate(g:bytes, state:str):
    if state not in ('source','patched'):
        raise ValueError('Bad state')
    pool_offsets=find_pool_offsets(g)
    for off,cn,en,key in FIELDS:
        before=cn.encode('utf-8');after=en.encode('ascii')
        if len(before)!=len(after): raise AssertionError('Replacement length mismatch')
        val=before if state=='source' else after
        prev=key.encode('ascii')+b'\0'
        if g[off:off+len(val)+1] != val+b'\0':
            raise ValueError(f'{key} {state} text mismatch at GFX+{off:#x}')
        if g[off-len(prev):off] != prev:
            raise ValueError(f'{key} feature anchor mismatch at GFX+{off:#x}')
        if off not in pool_offsets:
            raise ValueError(f'{key}: text is not an ActionConstantPool field')
        if g.count(prev+val+b'\0')!=1:
            raise ValueError(f'{key}: ambiguous source occurrence')


def stage_copy(src:Path, base:Path, prefix:str, change:bool=False) -> Path:
    fd,name=tempfile.mkstemp(prefix=prefix,suffix='.tmp',dir=base)
    tmp=Path(name)
    try:
        with src.open('rb') as inp,os.fdopen(fd,'w+b') as out:
            shutil.copyfileobj(inp,out,4*1024*1024)
            if change:
                for off,cn,en,_ in FIELDS:
                    before=cn.encode('utf-8')
                    after=en.encode('ascii')
                    out.seek(GFX_START+off)
                    if out.read(len(before)+1)!=before+b'\0':
                        raise ValueError(f'Source changed during staging at {off:#x}')
                    out.seek(GFX_START+off)
                    out.write(after)
            out.flush();os.fsync(out.fileno())
        return tmp
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def atomic_json(root:Path,data:dict) -> Path:
    target=root/REL_MF
    fd,name=tempfile.mkstemp(prefix='.v68_manifest_',suffix='.tmp',dir=target.parent)
    p=Path(name)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as out:
            json.dump(data,out,ensure_ascii=False,indent=2)
            out.write('\n');out.flush();os.fsync(out.fileno())
        return p
    except BaseException:
        p.unlink(missing_ok=True)
        raise


def apply(root:Path,upk:Path,old_sha:str):
    close_guard()
    existing_v66(root,upk,old_sha)
    validate(movie(upk),'source')
    mf=root/REL_MF
    backup=Path(str(upk)+BACKUP_SUFFIX)
    if mf.exists() or backup.exists():
        raise RuntimeError('v68 manifest or backup already exists; refusing to overwrite')
    tmp=stage_copy(upk,upk.parent,'.nzqq_v68_',change=True)
    mtmp=None
    committed=False
    try:
        validate(movie(tmp),'patched')
        newsha=sha_file(tmp)
        if newsha==old_sha:raise RuntimeError('No actual changes prepared')
        data={'version':68,'status':'installed','package':str(upk),
              'backup':str(backup),'previous_layer':66,'old_sha':old_sha,
              'new_sha':newsha,'gfx_start':hex(GFX_START),
              'changes':[{'gfx_offset':hex(a),'source':b,'english':c.strip()}
                         for a,b,c,_ in FIELDS]}
        mtmp=atomic_json(root,data)
        with upk.open('rb') as src,backup.open('xb') as dst:
            shutil.copyfileobj(src,dst,4*1024*1024)
            dst.flush();os.fsync(dst.fileno())
        if sha_file(backup)!=old_sha or sha_file(upk)!=old_sha:
            raise ValueError('Package/backup SHA changed; no modification')
        os.replace(tmp,upk);committed=True
        if sha_file(upk)!=newsha:raise RuntimeError('Post-install hash mismatch')
        os.replace(mtmp,mf)
        print('APPLIED V68: Soul / Slot / Mod / Asc. / Res. captions (5 verified fields)')
        print('BACKUP',backup)
        print('UPK SHA256',newsha)
    except BaseException:
        if committed and backup.is_file() and sha_file(backup)==old_sha:
            rollback=stage_copy(backup,upk.parent,'.nzqq_v68_rollback_')
            try:os.replace(rollback,upk)
            finally:rollback.unlink(missing_ok=True)
            if sha_file(upk)!=old_sha:
                raise RuntimeError('Unable to verify rollback; retain backup and report this error')
        # Safe cleanup of backup on any error only if source bytes restored.
        if not mf.exists() and backup.is_file() and sha_file(upk)==old_sha:
            backup.unlink()
        raise
    finally:
        tmp.unlink(missing_ok=True)
        if mtmp:mtmp.unlink(missing_ok=True)


def restore(root:Path,upk:Path):
    close_guard()
    mf=root/REL_MF
    if not mf.is_file(): raise FileNotFoundError('v68 manifest not found')
    m=read_json(mf)
    if m.get('version')!=68 or m.get('status')!='installed' or \
            Path(str(m.get('package',''))).resolve()!=upk.resolve():
        raise ValueError('Invalid v68 manifest')
    if sha_file(upk)!=m['new_sha']:
        raise ValueError('Installed UPK differs from v68 hash; restore later patches first')
    validate(movie(upk),'patched')
    b=Path(m['backup'])
    if not b.is_file() or sha_file(b)!=m['old_sha']:
        raise ValueError('Missing or changed v68 backup')
    validate(movie(b),'source')
    t=stage_copy(b,upk.parent,'.nzqq_v68_restore_')
    try:
        if sha_file(t)!=m['old_sha']:raise ValueError('Restore staging hash mismatch')
        os.replace(t,upk)
        if sha_file(upk)!=m['old_sha']:raise RuntimeError('Post-restore hash mismatch')
        mf.unlink();b.unlink()
        print('RESTORED V68: exact previous UPK bytes; prior translations kept')
    finally:t.unlink(missing_ok=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--game-dir',type=Path,required=True)
    opts=parser.add_mutually_exclusive_group(required=True)
    for a in ('scan','apply','restore'):opts.add_argument('--'+a,action='store_true')
    a=parser.parse_args()
    root=root_path(a.game_dir)
    upk=root/REL_UPK
    if a.restore:return restore(root,upk)
    current=sha_file(upk)
    mf=root/REL_MF
    if mf.is_file():
        m=read_json(mf)
        if m.get('version')!=68 or m.get('status')!='installed' or \
                Path(str(m.get('package',''))).resolve()!=upk.resolve() or m.get('new_sha')!=current:
            raise ValueError('v68 installed manifest/hash mismatch')
        validate(movie(upk),'patched')
        print('V68 ALREADY APPLIED: 5 source fields verified; visual result not asserted')
        return
    existing_v66(root,upk,current)
    validate(movie(upk),'source')
    print('SOURCE_CHECK PASS: 5 exact ActionConstantPool fields; v66 checksum matches')
    if a.apply:apply(root,upk,current)
    else:print('READ-ONLY: no modifications')

if __name__=='__main__':
    try:main()
    except (OSError,ValueError,RuntimeError,UnicodeError) as exc:
        print('ERROR',exc,file=sys.stderr)
        sys.exit(1)