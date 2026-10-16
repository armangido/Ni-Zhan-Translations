#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NZQQ v60: Armory nested category translation + text-width cleanup.

Incremental, reversible patch for v59-installed F4 Config/DefaultCommonDataLibrary.ini.
Uses exact menu names, binding IDs, and ordered names found in the user-supplied
v58 audit. Does not touch UPK files, executables, non-UI settings, menu IDs,
or other config entries. No game assets are distributed.

Close TGame before --apply/--restore.
py -3.12 nzqq_armory_config_menus_v60.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --scan
py -3.12 nzqq_armory_config_menus_v60.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --apply
py -3.12 nzqq_armory_config_menus_v60.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --restore
Requires Python 3.12 and cryptography.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import re
import struct
import sys
import zlib
from dataclasses import dataclass
from pathlib import Path
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

KEY = b'TGAMEINIFILESKEY'
MAGIC = b'\xf4' * 4
REL = Path('Config') / 'DefaultCommonDataLibrary.ini'
VERSION = 60
MAX_PLAINTEXT = 128 * 1024 * 1024
VALUES_RE = re.compile(r'\b(?P<field>TagNameArray|MenuNameArray)\s*=\s*\((?P<values>[^\r\n)]*)\)')
TOKEN_RE = re.compile(r'"([^"\r\n]*)"')

@dataclass(frozen=True)
class Menu:
    key: str
    discriminator: tuple[tuple[str,int], ...]
    id_field: str
    ids: tuple[int, ...]
    previous: tuple[str, ...]
    target: tuple[str, ...]


def m(key, disc, field, ids, old, new):
    return Menu(key, tuple(disc.items()), field, tuple(ids), tuple(old), tuple(new))

# Four entries installed by v59 are shortened to fit the screenshot's fixed-width tabs.
# All other entries are exact Chinese source lines documented by the user's v58 F4 report.
MENUS = (
    m('TGAvatarTag1Array', {'Tag1Value':0, 'Tag2Value':0}, 'TagValueArray', (1,2,3,15,11,5,18),
      ('Weapons','Characters','Items','Crates','Favorites','Gifts','Skins'),
      ('Arms','Chars','Items','Crates','Favs','Gifts','Skins')),
    m('TGAvatarTag2Array', {'Tag1Value':1, 'Tag2Value':0}, 'TagValueArray', (-1,0,1,2,3,4,5,6),
      ('All','Primary','Secondary','Melee','Throwables','Parts','Upgrades','Charms'),
      ('All','Primary','Sidearm','Melee','Throw','Parts','Upgrade','Charms')),
    m('TGAvatarMenuArray', {'nBindType':0}, 'MenuValueArray', (1,2,3,15,11,5,18),
      ('Weapons','Characters','Items','Crates','Favorites','Gifts','Skins'),
      ('Arms','Chars','Items','Crates','Favs','Gifts','Skins')),
    m('TGAvatarSubMenuArray', {'nBindType':1}, 'MenuValueArray', (-1,0,1,2,3,4,5),
      ('All','Primary','Secondary','Melee','Throwables','Parts','Upgrades'),
      ('All','Primary','Sidearm','Melee','Throw','Parts','Upgrade')),
    m('TGAvatarTag2Array', {'Tag1Value':2,'Tag2Value':0}, 'TagValueArray', (-1,0,1,13),
      ('全部','角色','专属','饰品'), ('All','Chars','Unique','Gear')),
    m('TGAvatarTag2Array', {'Tag1Value':3,'Tag2Value':0}, 'TagValueArray', (-1,21,22,23,24,25,9,27),
      ('全部','个性化','宠物','伴生灵','载具','守护者','宝箱','功能'),
      ('All','Style','Pets','Partners','Rides','Guard','Crates','Utility')),
    m('TGAvatarTag3Array', {'Tag1Value':1,'Tag2Value':0}, 'TagValueArray', (-1,0,1,2,3,4),
      ('主武器','步枪','狙击枪','机枪','冲锋枪','霰弹枪'),
      ('Primary','Rifles','Snipers','LMGs','SMGs','Shotguns')),
    m('TGAvatarTag3Array', {'Tag1Value':1,'Tag2Value':3}, 'TagValueArray', (-1,0,1,2),
      ('投掷武器','高爆','闪光','烟雾'), ('Throw','HE','Flash','Smoke')),
    m('TGAvatarTag3Array', {'Tag1Value':2,'Tag2Value':0}, 'TagValueArray', (-1,10,11,12),
      ('角色','PVE','守卫者','突击者'), ('Chars','PvE','Defender','Attacker')),
    m('TGAvatarTag3Array', {'Tag1Value':3,'Tag2Value':21}, 'TagValueArray', (-1,30,31,47,33,34,35,36),
      ('个性化','角色边框','大厅背景','脚步特效','喷漆','房间边框','动作舞蹈','枪口特效'),
      ('Style','Avatar Frame','Lobby BG','Footsteps','Sprays','Room Frame','Emotes','Muzzle FX')),
    m('TGAvatarTag3Array', {'Tag1Value':3,'Tag2Value':27}, 'TagValueArray', (-1,41,42,38,37,43,44,45,46,49,50,60),
      ('功能','加成道具','变异','塔防','猎场','升级道具','芯片','契约','史诗镶嵌','活动道具','碎片','其它'),
      ('Utility','Boosts','Mutation','Tower Def','Zombie Hunt','Upgrades','Chips','Contracts','Epic Inlays','Events','Shards','Other')),
    m('TGAvatarSubMenuArray', {'nBindType':2}, 'MenuValueArray', (-1,0,1,2,3,4,5),
      ('全部','角色','专属','头饰','背饰','手环','戒指'),
      ('All','Chars','Unique','Head','Back','Wrist','Rings')),
    m('TGAvatarSubMenuArray', {'nBindType':3}, 'MenuValueArray', (-1,1,4,5,6,7,8,9,12),
      ('全部','喷漆道具','竞技类','闯关类','弹匣类','其他','活动道具','宝箱','芯片'),
      ('All','Sprays','PvP','PvE','Magazines','Other','Events','Crates','Chips')),
    m('TGAvatarSubMenuArray', {'nBindType':5}, 'MenuValueArray', (0,1),
      ('收到的礼物','发送的礼物'), ('Received','Sent')),
    m('WeaponThreeMenu', {}, 'MenuValueArray', (-1,0,1,2,3,4),
      ('主武器','步枪','狙击枪','机枪','冲锋枪','霰弹枪'),
      ('Primary','Rifles','Snipers','LMGs','SMGs','Shotguns')),
)


def sha(buf:bytes)->str: return hashlib.sha256(buf).hexdigest()

def decrypt(data:bytes)->bytes:
    if not data.startswith(MAGIC) or len(data)<20 or (len(data)-4)%16:
        raise ValueError('Not a supported F4 container')
    dec = Cipher(algorithms.AES(KEY),modes.ECB()).decryptor()
    block = dec.update(data[4:])+dec.finalize()
    declared = struct.unpack_from('<I',block)[0]
    if not 0 < declared <= MAX_PLAINTEXT:raise ValueError('Invalid F4 declared size')
    z = zlib.decompressobj()
    try:
        plain = z.decompress(block[4:],declared+1)
        plain += z.flush()
    except zlib.error as exc:
        raise ValueError('F4 zlib checksum or decompression error') from exc
    if not z.eof or len(plain)!=declared or z.unconsumed_tail:
        raise ValueError('F4 data length or checksum invalid')
    return plain

def encrypt(plain:bytes)->bytes:
    raw=struct.pack('<I',len(plain))+zlib.compress(plain)
    raw+=b'\0'*(-len(raw)%16)
    en=Cipher(algorithms.AES(KEY),modes.ECB()).encryptor()
    out=MAGIC+en.update(raw)+en.finalize()
    if decrypt(out)!=plain:raise RuntimeError('F4 round-trip failed')
    return out

def decode(raw):
    for codec in ('gbk','gb18030','utf-8'):
        try:
            result=raw.decode(codec)
            if result.encode(codec)==raw:return result,codec
        except UnicodeError:pass
    raise ValueError('F4 plaintext cannot be decoded and re-encoded losslessly')


def ids_on_line(line:str,field:str):
    found=re.search(r'\b'+field+r'\s*=\s*\(([^)]+)\)',line)
    if not found:return None
    try:return tuple(int(q.strip()) for q in found.group(1).split(','))
    except ValueError:return None


def matches(line:str, menu:Menu):
    if not re.match(r'^\s*'+re.escape(menu.key)+r'\s*=',line):return False
    return all(re.search(r'\b'+re.escape(k)+r'\s*=\s*'+str(n)+r'\b',line) for k,n in menu.discriminator)


def rewrite(plain:str):
    lines=plain.splitlines(keepends=True)
    hit_counts=[0]*len(MENUS)
    states=[];edits=[];out=[]
    for lineno,line in enumerate(lines,1):
        if line.lstrip().startswith((';','#','//')):
            out.append(line);continue
        hits=[(i,s) for i,s in enumerate(MENUS) if matches(line,s)]
        if not hits:
            out.append(line);continue
        if len(hits)!=1:raise ValueError(f'Overlapping menu definitions at line {lineno}')
        i,s=hits[0];hit_counts[i]+=1
        if ids_on_line(line,s.id_field)!=s.ids:
            raise ValueError(f'Unexpected menu ID values in {s.key} at line {lineno}')
        mm=VALUES_RE.search(line)
        if not mm:raise ValueError(f'Missing menu string array in {s.key} at line {lineno}')
        field=mm.group('field')
        if field!=('TagNameArray' if s.key.startswith('TGAvatarTag') or s.key.startswith('TGAvatarPVP') else 'MenuNameArray'):
            raise ValueError(f'Unexpected array type {field} at line {lineno}')
        body=mm.group('values')
        tokens=tuple(t.group(1) for t in TOKEN_RE.finditer(body))
        if TOKEN_RE.sub('',body).strip(' ,\t'):
            raise ValueError(f'Unexpected menu string-list structure in {s.key} at line {lineno}')
        if tokens == s.previous:state='previous';new=s.target
        elif tokens==s.target:state='target';new=tokens
        else:raise ValueError(f'Unexpected menu source labels in {s.key} at line {lineno}: {tokens!r}')
        states.append(state)
        edits.append({'line':lineno,'key':s.key,'selector':dict(s.discriminator),'labels':len(tokens),'state':state,
                      'changed':sum(a!=b for a,b in zip(tokens,s.target))})
        if state=='previous':
            labels=iter(new)
            replacement=TOKEN_RE.sub(lambda _: '"'+next(labels)+'"',body)
            line=line[:mm.start('values')]+replacement+line[mm.end('values'):]
        out.append(line)
    invalid=[f'{MENUS[i].key}:{dict(MENUS[i].discriminator)} (found {num})' for i,num in enumerate(hit_counts) if num!=1]
    if invalid:raise ValueError('Expected each verified menu once; discrepancies: '+'; '.join(invalid))
    if len(set(states))!=1:raise ValueError('Partially patched menu configuration: mixed source states')
    return ''.join(out), states[0], edits


def installed_paths(game_dir:Path):
    for root in (game_dir,game_dir/'TGame'):
        f=root/REL
        if f.exists():
            return f,Path(str(f)+'.nzqq_v59.json'),Path(str(f)+'.nzqq_v60.bak'),Path(str(f)+'.nzqq_v60.json')
    raise FileNotFoundError('DefaultCommonDataLibrary.ini not located below TGame/Config')

def checked_manifest(path:Path,manifest:Path,version:int):
    try:m=json.loads(manifest.read_text(encoding='utf-8'))
    except FileNotFoundError:raise RuntimeError(f'v{version} manifest missing. v59 must be installed first.')
    if m.get('version')!=version or Path(m.get('target','')).resolve()!=path.resolve():
        raise RuntimeError(f'v{version} manifest does not match target')
    return m

def atomic_write(path:Path,content:bytes):
    stage=Path(str(path)+'.nzqq_v60.tmp')
    if stage.exists():raise RuntimeError('Temporary file already exists; no changes made')
    try:
        with stage.open('xb') as f:
            f.write(content);f.flush();os.fsync(f.fileno())
        if sha(stage.read_bytes())!=sha(content):raise RuntimeError('Stage verification failed')
        os.replace(stage,path)
    finally:stage.unlink(missing_ok=True)

def main():
    a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--game-dir',type=Path,required=True)
    g=a.add_mutually_exclusive_group(required=True)
    for action in ('scan','apply','restore'):g.add_argument('--'+action,action='store_true')
    x=a.parse_args()
    path,v59_manifest,backup,manifest=installed_paths(x.game_dir.expanduser().resolve())
    actual=path.read_bytes(); actual_sha=sha(actual)
    m59=checked_manifest(path,v59_manifest,59)
    print('V60 ARMORY CONFIG TARGET',path)
    print('SHA256',actual_sha)
    if x.restore:
        m60=checked_manifest(path,manifest,60)
        if actual_sha!=m60['patched_sha256']:
            raise RuntimeError('Current config changed since v60; do not overwrite a later patch')
        if not backup.is_file() or sha(backup.read_bytes())!=m60['original_sha256']:
            raise RuntimeError('Original v60 backup missing or corrupted')
        saved=backup.read_bytes()
        if sha(saved)!=m59.get('patched_sha256'):
            raise RuntimeError('v60 backup does not match the verified v59 state')
        atomic_write(path,saved)
        if sha(path.read_bytes())!=m60['original_sha256']:
            raise RuntimeError('Restore verification failed')
        backup.unlink();manifest.unlink()
        print('RESTORED original v59 config, v53/v55 UPK untouched');return
    plain=decrypt(actual);txt,codec=decode(plain)
    revised,state,edits=rewrite(txt)
    print('ENCODING',codec,'MENU_ARRAYS',len(edits),'CHANGED_LABELS',sum(e['changed'] for e in edits))
    print('STATE',state)
    for e in edits:print(' ',e['line'],e['key'],e['selector'],e['changed'],e['state'])
    if state=='target':
        if not manifest.is_file():
            raise RuntimeError('Already v60-translated without v60 manifest. Refusing to touch existing modifications.')
        m60=checked_manifest(path,manifest,60)
        if actual_sha != m60['patched_sha256']:
            raise RuntimeError('Translated values present but file differs from installed v60 manifest')
        print('ALREADY_INSTALLED: no changes');return
    if actual_sha != m59.get('patched_sha256'):
        raise RuntimeError('v59 installed checksum mismatch; do not patch later/unknown edits')
    print('SOURCE_CHECK PASS: exact v59 installed SHA and v58 menu arrays match')
    if x.scan:
        print('READ_ONLY: no changes');return
    if backup.exists() or manifest.exists():
        raise RuntimeError('v60 backup/manifest already exist; refusing overwrite')
    updated=revised.encode(codec)
    if updated==plain:raise RuntimeError('No changes planned')
    # Independently parse all target rows in the changed text before installation.
    _,newstate,newrows=rewrite(revised)
    if newstate!='target' or len(newrows)!=len(edits):
        raise RuntimeError('Post-translation menu validation failed')
    output=encrypt(updated); output_sha=sha(output)
    with backup.open('xb') as f:
        f.write(actual);f.flush();os.fsync(f.fileno())
    if sha(backup.read_bytes())!=actual_sha:raise RuntimeError('Backup checksum failed; source unchanged')
    try:
        atomic_write(path,output)
        if sha(path.read_bytes())!=output_sha:raise RuntimeError('Installed checksum mismatch')
        data={'version':60,'target':str(path.resolve()),'original_sha256':actual_sha,
              'patched_sha256':output_sha,'previous_version':59,'encoding':codec,
              'menu_arrays':len(edits),'changed_labels':sum(e['changed'] for e in edits),
              'backup':str(backup),'note':'Restore v60 before v59. UPK files unchanged.'}
        with manifest.open('x',encoding='utf-8') as f:json.dump(data,f,indent=2);f.write('\n')
        print('APPLIED v60:',len(edits),'checked menu arrays;',data['changed_labels'],'label changes')
        print('BACKUP',backup,'MANIFEST',manifest)
    except BaseException:
        if path.is_file() and sha(path.read_bytes())!=actual_sha and not manifest.exists() and sha(backup.read_bytes())==actual_sha:
            atomic_write(path,actual)
        raise

if __name__=='__main__':
    try:main()
    except (OSError,ValueError,RuntimeError) as exc:
        print('ERROR',exc,file=sys.stderr);sys.exit(1)