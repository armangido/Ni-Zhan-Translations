#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NZQQ v66: correct clipped Reskin caption, audit why Equip still overflows.

The visible 'Resk' is clipped Reskin. In the verified NewUI_Two AvatarRoom
movie (935647 bytes), the AVM1 constant 'Reskin' at GFX+0xBFF35 occurs next
to OnSkinButtonClicked. In-place patch to 'Skin  ' preserves all GFX layout,
bytecode lengths, symbols, and other translation layers.

This does NOT claim to fix Equip: v63-v65 changed other strings without
changing that rendered caption. The audit searches local F4 localization,
UI packages, and relevant native script resources; it only exports label
candidates and never whole catalogs, game files, or account information.

Usage (close TGame first for --apply/--restore):
  py -3.12 nzqq_armory_button_source_v66.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --scan
  py -3.12 nzqq_armory_button_source_v66.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --apply
  py -3.12 nzqq_armory_button_source_v66.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --restore

Report: NZQQ_Armory_v66_Equip_Source.json in the working directory.
Restore v66 before reverting v65/v64.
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

VERSION = 66
UPK_REL = Path('CookedPC/UI/TGUI_Movies_NewUI_Two.upk')
MANIFEST_REL = Path('Config/NZQQ_Armory_v66_manifest.json')
BACKUP_EXT = '.nzqq_v66.bak'
START = 0xC231D
SIZE = 935647
REL = 0xBFF35
FROM = b'Reskin\x00'
TO = b'Skin  \x00'
UPK_SIZE = 105570169
REPORT_NAME = 'NZQQ_Armory_v66_Equip_Source.json'


def digest(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(4*1024*1024), b''): h.update(b)
    return h.hexdigest()


def locate(root: Path) -> Path:
    for p in (root, root / 'TGame'):
        if (p / UPK_REL).is_file():
            return p.resolve()
    raise FileNotFoundError('NewUI_Two UPK not found below ' + str(root))


def is_running():
    if os.name != 'nt': return False
    p = subprocess.run(['tasklist','/FO','CSV','/NH'],text=True,errors='replace',
                       capture_output=True,timeout=15)
    if p.returncode: raise RuntimeError('Cannot check running TGame.exe')
    return any(row and row[0].lower() == 'tgame.exe'
               for row in csv.reader(p.stdout.splitlines()))


def check_closed():
    if is_running(): raise RuntimeError('Please close TGame.exe before patching or restoring')


def current_layer(root: Path, upk: Path, sha: str) -> int:
    """Require a consistent v65 or v64 manifest; never trust existence alone."""
    for version in (65, 64):
        mf = root / ('Config/NZQQ_Armory_v%d_manifest.json' % version)
        if not mf.is_file(): continue
        meta = json.loads(mf.read_text(encoding='utf-8'))
        if meta.get('version') != version: raise ValueError(f'Invalid v{version} manifest')
        if version == 65:
            if meta.get('status') != 'installed' or \
                Path(str(meta.get('target', ''))).resolve() != upk.resolve() or \
                meta.get('new_sha') != sha:
                raise ValueError('v65 manifest/hash mismatch: refusing to modify UPK')
        else:
            entries = [x for x in meta.get('files', []) if isinstance(x,dict) and
                       Path(str(x.get('path',''))).resolve() == upk.resolve()]
            if len(entries) != 1 or entries[0].get('new_sha') != sha:
                raise ValueError('v64 manifest/hash mismatch: refusing to modify UPK')
        return version
    raise RuntimeError('Neither v65 nor v64 verified manifest exists; refusing to patch')


def check_caption(upk: Path, state: str):
    if upk.stat().st_size != UPK_SIZE:
        raise ValueError('Unexpected NewUI_Two package size')
    with upk.open('rb') as f:
        f.seek(START)
        head = f.read(64)
        f.seek(START + REL - 48)
        around = f.read(115)
    if len(head)<64 or head[:4] != b'GFX\x09' or struct.unpack_from('<I',head,4)[0] != SIZE \
       or b'AvatarRoom' not in head[30:55]:
        raise ValueError('Missing named AvatarRoom GFX at verified offset')
    expect = FROM if state == 'source' else TO
    if around[48:48+len(expect)] != expect:
        raise ValueError('Reskin caption mismatch: expected ' + repr(expect))
    if b'OnSkinButtonClicked\x00' not in around[48+len(expect):]:
        raise ValueError('Caption not adjacent to expected OnSkinButtonClicked')
    if b'OnExpiredDeleteButtonClicked\x00' not in around[:48]:
        raise ValueError('Caption not adjacent to preceding button handler')


def read_manifest(p: Path):
    a=json.loads(p.read_text(encoding='utf-8'))
    if a.get('version') != VERSION or a.get('status') != 'installed':
        raise ValueError('Invalid v66 manifest')
    return a


def encrypted_text(b: bytes):
    if not b.startswith(b'\xf4'*4): return b
    if (len(b)-4)%16 or len(b)<20:raise ValueError('Invalid F4 length')
    try:
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    except ImportError:
        raise ValueError('cryptography Python package unavailable')
    d = Cipher(algorithms.AES(b'TGAMEINIFILESKEY'),modes.ECB()).decryptor()
    enc = d.update(b[4:])+d.finalize()
    expected = struct.unpack_from('<I',enc)[0]
    if not 0 < expected <= 128*1024*1024: raise ValueError('F4 size check failed')
    z = zlib.decompressobj()
    try:plain = z.decompress(enc[4:],expected+1)
    except zlib.error as ex: raise ValueError('F4 checksum: '+str(ex))
    if not z.eof or len(plain)!=expected or z.unconsumed_tail:
        raise ValueError('F4 payload did not roundtrip')
    return plain


def decode_text(raw: bytes):
    for bom,enc in ((b'\xff\xfe','utf-16-le'),(b'\xfe\xff','utf-16-be'),(b'\xef\xbb\xbf','utf-8')):
        if raw.startswith(bom):return raw[len(bom):].decode(enc),enc
    for enc in ('gb18030','utf-8'):
        try:
            s=raw.decode(enc)
            if s.encode(enc)==raw:return s,enc
        except UnicodeError: pass
    raise ValueError('Unsupported encoding')


def audit_text(root: Path):
    roots=[root/'Config',root/'Localization',root/'CookedPC'/'Localization']
    files=sorted({p for base in roots if base.is_dir()
                  for p in base.rglob('*') if p.is_file() and p.suffix.lower() in ('.ini','.cht','.int','.loc')})
    result=[]; skipped=[]
    # English captions may be defined in CHT, INI or translation tables. Only
    # store short candidate lines; never whole game tables or player data.
    exact=re.compile(r'(?i)(?<![a-z])(?:Equip|Reskin|Resk)(?![a-z])')
    native_zh=re.compile(r'(?:^|[\s=\"(,])(?:装备|换肤)(?:[\s\"),;]|$)')
    for path in files:
        try:
            data=path.read_bytes()
            raw=encrypted_text(data)
            content,enc=decode_text(raw)
            found=[];hits=0
            for ln,s in enumerate(content.splitlines(),1):
                # Skip very long item descriptions, generic key names and
                # suspicious account metadata to keep report small/portable.
                if len(s)>5000 or re.search(r'(?i)(password|secret|token|email|uin|accountid)\s*[=:]',s): continue
                if not exact.search(s) and not (len(s)<300 and native_zh.search(s)):
                    continue
                hits+=1
                if len(found)>=20:continue
                trimmed=s.strip()
                if len(trimmed)>260:
                    m=exact.search(trimmed) or native_zh.search(trimmed)
                    start=max(0,m.start()-95); trimmed=trimmed[start:start+215]
                found.append({'line':ln,'snippet':trimmed})
            if found:
                result.append({'path':str(path.relative_to(root)).replace('\\','/'),
                               'encoding':enc,'hits':hits,'examples':found})
        except (OSError,UnicodeError,ValueError,zlib.error) as ex:
            if len(skipped)<40:skipped.append({'file':path.name,'reason':str(ex)[:90]})
    return {'scanned':len(files),'matching_files':len(result),'matches':result,'skipped':skipped}


def audit_gfx(root: Path):
    """Check other available GFX movies for exact raw captions; no edits."""
    results=[]
    for name in ('TGUI_Movies_NewUI_Two.upk','TGUI_Movies_NewUI.upk','TGUI_Movies.upk'):
        p=root/'CookedPC'/'UI'/name
        if not p.is_file():continue
        # Match only small readable windows around these terms, not any binary
        # code or texture blobs. For report privacy, output no raw binary data.
        b=p.read_bytes()
        found=[]; at=0
        for phrase in (b'\x00Equip\x00',b'\x00Equip \x00',b'\x00Reskin\x00'):
            offsets=[];cur=0
            while (cur:=b.find(phrase,cur))!=-1:
                if len(offsets)<35:offsets.append(hex(cur+1))
                cur+=len(phrase)
            found.append({'text':phrase[1:-1].decode('ascii'), 'count':b.count(phrase),
                          'first_offsets':offsets})
        results.append({'package':name,'size':len(b),'exact_literals':found})
    return results


def create_audit(root: Path, layer: int, state: str):
    report={'version':VERSION,'mode':'READ_ONLY_SOURCE_AUDIT',
            'layer':layer,'skin_caption_state':state,
            'note':'Exact source matches do not prove a button uses that resource. Equip remains unconfirmed.',
            'config_sources':audit_text(root),'gfx_literals':audit_gfx(root)}
    path=Path.cwd()/REPORT_NAME
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('EQUIP SOURCE REPORT',path)
    print('CONFIGS',report['config_sources']['scanned'],'matching',report['config_sources']['matching_files'])
    return path


def stage(upk: Path):
    fd,name=tempfile.mkstemp(prefix='.nzqq_v66_',suffix='.tmp',dir=upk.parent)
    p=Path(name)
    try:
        with upk.open('rb') as src,os.fdopen(fd,'w+b') as dest:
            shutil.copyfileobj(src,dest,4*1024*1024)
            dest.seek(START+REL)
            if dest.read(len(FROM))!=FROM:raise ValueError('Source changed before staging')
            dest.seek(START+REL); dest.write(TO)
            dest.flush();os.fsync(dest.fileno())
        check_caption(p,'patched')
        return p
    except BaseException:
        p.unlink(missing_ok=True)
        raise


def apply(root: Path, upk: Path, sha: str, layer: int):
    check_closed()
    mf=root/MANIFEST_REL
    backup=Path(str(upk)+BACKUP_EXT)
    if mf.exists() or backup.exists():raise RuntimeError('v66 installation files already present; check --scan')
    check_caption(upk,'source')
    tmp=stage(upk)
    manifest_stage=None
    committed=False
    try:
        newsha=digest(tmp)
        manifest={'version':VERSION,'status':'installed','package':str(upk),
                  'previous_layer':layer,'old_sha':sha,'new_sha':newsha,
                  'backup':str(backup),'gfx_offset':hex(REL),
                  'patch':'Reskin -> Skin  (same-length GFX ActionConstantPool)',
                  'note':'Equip intentionally NOT patched; report collected separately'}
        fd, name = tempfile.mkstemp(prefix='.nzqq_v66_manifest_',suffix='.tmp',dir=mf.parent)
        manifest_stage=Path(name)
        with os.fdopen(fd,'w',encoding='utf-8') as dst:
            json.dump(manifest,dst,indent=2)
            dst.write('\n');dst.flush();os.fsync(dst.fileno())
        with upk.open('rb') as src,backup.open('xb') as dst:
            shutil.copyfileobj(src,dst,4*1024*1024)
            dst.flush();os.fsync(dst.fileno())
        if digest(backup)!=sha:raise RuntimeError('Backup SHA mismatch; original unchanged')
        if digest(upk)!=sha:raise RuntimeError('Game UPK changed; original unchanged')
        os.replace(tmp,upk)
        committed=True
        if digest(upk)!=newsha:raise RuntimeError('Installed UPK did not match staged hash')
        os.replace(manifest_stage,mf)
        print('APPLIED V66: Reskin -> Skin (one verified string); Equip unchanged pending source identification')
        print('UPK SHA256',newsha)
        print('BACKUP',backup)
    except BaseException:
        # Never leave an unmanifested game modification behind if publishing
        # the manifest fails. The verified full-package backup is immutable.
        if committed and backup.is_file() and digest(backup)==sha:
            fd,name=tempfile.mkstemp(prefix='.nzqq_v66_rollback_',suffix='.tmp',dir=upk.parent)
            rollback=Path(name)
            try:
                with backup.open('rb') as src,os.fdopen(fd,'wb') as dst:
                    shutil.copyfileobj(src,dst,4*1024*1024)
                    dst.flush();os.fsync(dst.fileno())
                if digest(rollback)!=sha:raise RuntimeError('Rollback staging SHA mismatch')
                os.replace(rollback,upk)
                if digest(upk)!=sha:raise RuntimeError('Rollback verification failed; retain backup')
            finally:rollback.unlink(missing_ok=True)
        raise
    finally:
        tmp.unlink(missing_ok=True)
        if manifest_stage is not None:manifest_stage.unlink(missing_ok=True)


def restore(root: Path, upk: Path):
    check_closed()
    mf=root/MANIFEST_REL
    m=read_manifest(mf)
    if Path(m['package']).resolve()!=upk.resolve() or digest(upk)!=m['new_sha']:
        raise ValueError('Installed v66 file differs from manifest')
    check_caption(upk,'patched')
    b=Path(m['backup'])
    if not b.is_file() or digest(b)!=m['old_sha']:raise ValueError('v66 backup missing or damaged')
    check_caption(b,'source')
    fd,name=tempfile.mkstemp(prefix='.nzqq_v66_restore_',suffix='.tmp',dir=upk.parent)
    p=Path(name)
    try:
        with b.open('rb') as src,os.fdopen(fd,'wb') as dst:
            shutil.copyfileobj(src,dst,4*1024*1024)
            dst.flush();os.fsync(dst.fileno())
        if digest(p)!=m['old_sha']:raise ValueError('Restore staging failed')
        os.replace(p,upk)
        if digest(upk)!=m['old_sha']:raise RuntimeError('Restore verification failed')
        mf.unlink();b.unlink()
        print('RESTORED V66: original byte-for-byte pre-v66 package')
    finally:p.unlink(missing_ok=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--game-dir',type=Path,required=True)
    actions=parser.add_mutually_exclusive_group(required=True)
    for a in ('scan','apply','restore'):actions.add_argument('--'+a,action='store_true')
    a=parser.parse_args()
    root=locate(a.game_dir.expanduser().resolve());upk=root/UPK_REL
    if a.restore:return restore(root,upk)
    sha=digest(upk)
    mf=root/MANIFEST_REL
    if mf.exists():
        m=read_manifest(mf)
        if Path(m.get('package','')).resolve()!=upk.resolve() or sha!=m.get('new_sha'):
            raise ValueError('Existing v66 manifest disagrees with current UPK')
        check_caption(upk,'patched')
        print('V66 INSTALLED: Skin caption bytes verified; no changes made')
        layer=m.get('previous_layer');state='patched'
    else:
        layer=current_layer(root,upk,sha)
        check_caption(upk,'source');state='source'
        print(f'VERIFIED v{layer} source state, Reskin caption at GFX+{hex(REL)}')
        if a.apply:
            apply(root,upk,sha,layer);state='patched'
    # Keep the audit read-only; run in the same invocation so no second game
    # launch is needed. Report failures don't invalidate an installed patch.
    try:create_audit(root,layer,state)
    except (OSError,ValueError) as exc:
        print('WARNING: report could not be generated:',exc)
    if a.scan and state=='source':print('READ ONLY: no modifications')

if __name__=='__main__':
    try:main()
    except (OSError,ValueError,RuntimeError,UnicodeError) as e:
        print('ERROR',e,file=sys.stderr);sys.exit(1)