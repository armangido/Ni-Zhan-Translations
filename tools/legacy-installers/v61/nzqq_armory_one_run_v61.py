#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NZQQ Armory v61 — one-pass translation of photographed Armory menus.

Works directly on a verified v59-installed or v60-installed client. Do NOT run
v60 separately if you have not already; v61 includes its 15 menu changes plus
additional character/accessory/item/weapon subcategories and the rank caption.
Game files are never included. Config F4 AES/zlib containers are decoded in
memory; only reviewed quoted display names are changed, never numeric IDs.

Close TGame, then (ONE install command; no separate --scan required):
  py -3.12 nzqq_armory_one_run_v61.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --apply

Read-only preview: --scan. Revert: --restore (before restoring v60/v59).
Requires Python 3.12 and cryptography. No files from older patches required.
"""
from __future__ import annotations
import argparse, hashlib, json, os, re, struct, subprocess, sys, csv, zlib
from pathlib import Path
from dataclasses import dataclass
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

KEY=b'TGAMEINIFILESKEY'
MAGIC=b'\xf4'*4
MAX_PLAIN=128*1024*1024
REL=Path('Config')/'DefaultCommonDataLibrary.ini'
MANIFEST_NAME='NZQQ_Armory_v61_Manifest.json'
VALUES_RE=re.compile(r'\b(?P<field>TagNameArray|MenuNameArray)\s*=\s*\((?P<values>[^\r\n)]*)\)')
TOKEN_RE=re.compile(r'"([^"\r\n]*)"')
CN_RE=re.compile(r'[\u3400-\u9fff]')
VERSION=61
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


# Screenshot-specific supplemental entries in additional TGAvatar* dropdowns.
# These keys are DISPLAY arrays; no changes to IDs, paths or item definitions.
TRANSLATE={
 '武器':'Arms','角色':'Chars','道具':'Items','百宝箱':'Crates','收藏':'Favs','礼物':'Gifts','皮肤':'Skins',
 '全部':'All','主武器':'Primary','副武器':'Sidearm','近身武器':'Melee',
 '投掷武器':'Throw','武器零件':'Parts','升级武器':'Upgrade','挂件':'Charms',
 '步枪':'Rifles','狙击枪':'Snipers','机枪':'LMGs','冲锋枪':'SMGs','霰弹枪':'Shotguns',
 '高爆':'HE','闪光':'Flash','烟雾':'Smoke',
 '专属':'Unique','饰品':'Gear','头部':'Head','面部':'Face','腰部':'Waist',
 '头饰':'Headwear','背饰':'Back','手环':'Wrist','戒指':'Rings','其它':'Other','其他':'Other',
 '守卫者':'Defender','突击者':'Attacker','正规军':'Soldier','反抗军':'Rebel',
 '个性化':'Style','宠物':'Pets','伴生灵':'Companion','载具':'Rides','守护者':'Guardian',
 '宝箱':'Crates','功能':'Utility','角色边框':'Avatar Frame','大厅背景':'Lobby BG',
 '脚步特效':'Footsteps','喷漆':'Sprays','房间边框':'Room Frame','动作舞蹈':'Emotes','枪口特效':'Muzzle FX',
 '加成道具':'Boosts','变异':'Mutation','塔防':'Tower Def','猎场':'Zombie Hunt',
 '升级道具':'Upgrades','芯片':'Chips','契约':'Contracts','史诗镶嵌':'Epic Inlays',
 '活动道具':'Events','碎片':'Shards','喷漆道具':'Sprays','竞技类':'PvP',
 '闯关类':'PvE','弹匣类':'Mags','收到的礼物':'Received','发送的礼物':'Sent',
 '沙鹰':'Desert Eagle','匕首':'Knife','蝴蝶刀':'Butterfly Knife',
 '高爆雷':'HE Grenade','闪光弹':'Flashbang','烟雾弹':'Smoke Grenade',
 '通用':'General','臂章':'Patch','腰饰':'Waist','头饰道具':'Headwear',
 '背饰道具':'Backwear','兑换':'Redeem','过期':'Expired','天赋':'Perks',
}
# These two tiny independent source files correspond to the "新兵" banner.
# Exact v58 F4 ciphertext hashes are REQUIRED. Other modified versions are
# skipped and reported rather than overwritten, so previous translation layers
# outside this script remain intact.
RANK_SOURCES={
 'DefaultUI.ini':('a0bce4ac4cc780087dff4fa2ba8fd619a688ad61be1af6447dbe901fb8e66b84',
                   re.compile(r'(?m)^(?P<head>\s*\.RankInfo\s*=\s*\([^\r\n]*?\bName\s*=\s*")新兵(?P<tail>"[^\r\n]*?\bLevel\s*=\s*1\s*\)[^\r\n]*)$')),
 'DefaultRankData.ini':('61a2a66f5d62605a78922b94867ce169c6c9bea18ffc07edc24aa9567267d57c',
                   re.compile(r'(?m)^(?P<head>\s*RankDatas\s*=\s*\(\s*Level\s*=\s*1\s*,\s*RankName\s*=\s*")新兵(?P<tail>"[^\r\n]*)$')),
}

def sha(buf:bytes)->str:return hashlib.sha256(buf).hexdigest()

def decrypt(data:bytes)->bytes:
 if not data.startswith(MAGIC) or len(data)<20 or (len(data)-4)%16:raise ValueError('Not an F4 AES container')
 c=Cipher(algorithms.AES(KEY),modes.ECB()).decryptor()
 block=c.update(data[4:])+c.finalize()
 expect=struct.unpack_from('<I',block)[0]
 if not 0<expect<=MAX_PLAIN:raise ValueError('Unreasonable F4 decoded size')
 d=zlib.decompressobj()
 try:out=d.decompress(block[4:],expect+1)
 except zlib.error as e:raise ValueError('F4 integrity/zlib error: '+str(e)) from e
 if not d.eof or d.unconsumed_tail or len(out)!=expect:raise ValueError('F4 checksum/length mismatch')
 return out

def encrypt(plain:bytes)->bytes:
 if not 0<len(plain)<=MAX_PLAIN:raise ValueError('Invalid plaintext size')
 block=struct.pack('<I',len(plain))+zlib.compress(plain)
 block+=b'\x00'*(-len(block)%16)
 c=Cipher(algorithms.AES(KEY),modes.ECB()).encryptor()
 out=MAGIC+c.update(block)+c.finalize()
 if decrypt(out)!=plain:raise RuntimeError('F4 encryption roundtrip mismatch')
 return out

def decode(data:bytes):
 for enc in ('gbk','gb18030','utf-8'):
  try:
   txt=data.decode(enc)
   if txt.encode(enc)==data:return txt,enc
  except UnicodeError:pass
 raise ValueError('F4 text cannot roundtrip GBK/GB18030/UTF-8')

def find_paths(game_dir:Path):
 for base in (game_dir,game_dir/'TGame'):
  path=base/REL
  if path.is_file():return base,path
 raise FileNotFoundError('Missing Config/DefaultCommonDataLibrary.ini in TGame')

def inspect_f4(path:Path):
 data=path.read_bytes();plain=decrypt(data);text,codec=decode(plain)
 return data,text,codec

def parse_names(line:str, key:str, lineno:int,expected_field=None):
 m=VALUES_RE.search(line)
 if not m:raise ValueError(f'{key} line {lineno}: no menu labels')
 field=m.group('field')
 if expected_field and field!=expected_field:raise ValueError(f'{key} line {lineno}: expected {expected_field}, got {field}')
 v=m.group('values'); names=tuple(x.group(1) for x in TOKEN_RE.finditer(v))
 if not names or TOKEN_RE.sub('',v).strip(' ,\t'):
  raise ValueError(f'{key} line {lineno}: malformed quoted menu list')
 return m,names

def ids_on_line(line, field):
 m=re.search(r'\b'+re.escape(field)+r'\s*=\s*\(([^)]+)\)',line)
 if not m:return None
 try:return tuple(int(x.strip()) for x in m.group(1).split(','))
 except ValueError:return None

def match_menu(line, spec):
 if not re.match(r'^\s*'+re.escape(spec.key)+r'\s*=',line):return False
 return all(re.search(r'\b'+re.escape(k)+r'\s*=\s*'+str(v)+r'\b',line) for k,v in spec.discriminator)

def rewrite_menus(src:str,baseline:str):
 """Process all 15 exact source-checked rows + additional known TGAvatar dropdowns.

 baseline='v59' or 'v60': previous values and translated v60 values are both
 accepted only in their respective expected state. Unexpected edits hard-fail.
 """
 lines=src.splitlines(keepends=True);count=[0]*len(MENUS);edits=[];unresolved=[];extra=[];out=[]
 for no,line in enumerate(lines,1):
  if line.lstrip().startswith((';','#','//')):
   out.append(line);continue
  hits=[(i,s) for i,s in enumerate(MENUS) if match_menu(line,s)]
  if len(hits)>1:raise ValueError(f'Overlapping menu definitions at {no}')
  if hits:
   i,s=hits[0];count[i]+=1
   if ids_on_line(line,s.id_field)!=s.ids:raise ValueError(f'{s.key}:{dict(s.discriminator)} has changed numeric IDs at {no}')
   m,names=parse_names(line,s.key,no,'TagNameArray' if s.key.startswith('TGAvatarTag') else 'MenuNameArray')
   expected=s.previous if baseline=='v59' else s.target
   if names!=expected:raise ValueError(f'{s.key} at {no} expected {expected!r}; got {names!r}. No change made')
   replace=s.target
   if any(a!=b for a,b in zip(names,replace)):
    edits.append({'line':no,'field':s.key,'selector':dict(s.discriminator),
                  'changes':[{'from':a,'to':b} for a,b in zip(names,replace) if a!=b]})
  else:
   # Focus only on display-name arrays in menus that were present in the
   # screenshot. Do NOT translate arbitrary Chinese in configs/IDs/exports.
   km=re.match(r'^\s*(TGAvatar(?:Tag[123]Array|SubMenuArray|MenuArray|PVPMenuArray|AllPVPMenu)|WeaponThreeMenu)\s*=',line)
   if not km:
    out.append(line);continue
   key=km.group(1)
   field='TagNameArray' if 'Tag' in key or 'PVP' in key else 'MenuNameArray'
   try:m,names=parse_names(line,key,no,field)
   except ValueError as exc:
    unresolved.append({'line':no,'key':key,'issue':str(exc),'names':[]})
    out.append(line);continue
   idsfield='TagValueArray' if field=='TagNameArray' else 'MenuValueArray'
   ids=ids_on_line(line,idsfield)
   if ids is None or len(ids)!=len(names):
    # Source did not meet safe structured-menu assumptions; do not modify.
    unresolved.append({'line':no,'key':key,'issue':'unverified ID/label cardinality', 'names':list(names)[:12]})
    out.append(line);continue
   replace=tuple(TRANSLATE.get(name,name) for name in names)
   if any(a!=b for a,b in zip(names,replace)):
    extra.append({'line':no,'field':key,'selector':dict(re.findall(r'\b(Tag1Value|Tag2Value|nBindType)\s*=\s*(-?\d+)',line)),
                  'changes':[{'from':a,'to':b} for a,b in zip(names,replace) if a!=b]})
   remain=[n for n in replace if CN_RE.search(n)]
   if remain:unresolved.append({'line':no,'key':key,'issue':'untranslated names', 'names':remain[:20]})
  if names!=replace:
   it=iter(replace)
   value=TOKEN_RE.sub(lambda _: '"'+next(it)+'"', m.group('values'))
   line=line[:m.start('values')]+value+line[m.end('values'):]
  out.append(line)
 miss=[(s.key,dict(s.discriminator),n) for s,n in zip(MENUS,count) if n!=1]
 if miss:raise ValueError('Verified config rows missing/repeated: '+str(miss))
 return ''.join(out), edits,extra,unresolved

def translate_rank(text:str,pattern):
 matches=list(pattern.finditer(text))
 if len(matches)!=1:raise ValueError(f'Expected one rookie rank record; found {len(matches)}')
 m=matches[0]
 return text[:m.start()]+m.group('head')+'Rookie'+m.group('tail')+text[m.end():]

def process_running():
 if os.name!='nt':return False
 try:
  r=subprocess.run(['tasklist','/FO','CSV','/NH'],capture_output=True,text=True,timeout=12)
  if r.returncode:raise RuntimeError('Unable to check TGame process list')
  return any(row and row[0].lower()=='tgame.exe' for row in csv.reader(r.stdout.splitlines()))
 except (OSError,subprocess.TimeoutExpired) as e:raise RuntimeError('Unable to check whether TGame is running') from e

def new_file(path:Path,data:bytes):
 tmp=Path(str(path)+'.nzqq_v61.tmp')
 if tmp.exists():raise RuntimeError('Staging file exists: '+str(tmp))
 try:
  with tmp.open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  if sha(tmp.read_bytes())!=sha(data):raise RuntimeError('Stage hash mismatch')
  os.replace(tmp,path)
 finally:tmp.unlink(missing_ok=True)

def json_out(path,obj):
 tmp=Path(str(path)+'.tmp')
 if tmp.exists():raise RuntimeError('Unfinished manifest exists')
 try:
  with tmp.open('x',encoding='utf-8') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
  os.replace(tmp,path)
 finally:tmp.unlink(missing_ok=True)

def get_state(root:Path,main:Path,actual_sha:str):
 p59=Path(str(main)+'.nzqq_v59.json');p60=Path(str(main)+'.nzqq_v60.json')
 if not p59.is_file():raise RuntimeError('v59 must already be installed; its manifest was not found')
 a=json.loads(p59.read_text('utf-8'))
 if a.get('version')!=59 or Path(a.get('target','')).resolve()!=main.resolve():raise RuntimeError('Invalid v59 manifest')
 if p60.is_file():
  b=json.loads(p60.read_text('utf-8'))
  if b.get('version')!=60 or Path(b.get('target','')).resolve()!=main.resolve() or b.get('original_sha256')!=a.get('patched_sha256'):
   raise RuntimeError('Invalid v60 manifest linkage')
  if actual_sha!=b.get('patched_sha256'):raise RuntimeError('Current config differs from v60 manifest; no changes')
  return 'v60'
 if actual_sha!=a.get('patched_sha256'):raise RuntimeError('Current config differs from v59 manifest; no changes')
 return 'v59'

def inspect_manifest(root:Path,main:Path):
 f=root/'Config'/MANIFEST_NAME
 if not f.is_file():return None
 j=json.loads(f.read_text('utf-8'))
 if j.get('version')!=61 or Path(j.get('main','')).resolve()!=main.resolve():raise RuntimeError('v61 manifest target/version unexpected')
 return j

def preview(root,main,base):
 original,plaintext,codec=inspect_f4(main)
 result,e1,e2,unknown=rewrite_menus(plaintext,base)
 if result==plaintext:raise RuntimeError('No known UI labels need translation')
 changes=[{'path':str(main),'original':original,'updated':encrypt(result.encode(codec)),
           'labels':sum(len(x['changes']) for x in e1+e2)}]
 skips=[]
 for filename,(want_hash,pat) in RANK_SOURCES.items():
  path=root/'Config'/filename
  if not path.is_file():skips.append(filename+': file absent');continue
  original,data,codec=inspect_f4(path)
  if sha(original)!=want_hash:
   skips.append(filename+': previously edited since v58; not overwriting');continue
  try:text=translate_rank(data,pat)
  except ValueError as exc:
   skips.append(filename+': '+str(exc));continue
  revised=encrypt(text.encode(codec))
  changes.append({'path':str(path),'original':original,'updated':revised,'labels':1})
 print('V61 PREVIEW base='+base,'files='+str(len(changes)), 'menus='+str(len(e1)+len(e2)),
       'changed_labels='+str(sum(c['labels'] for c in changes)))
 for x in e2:print(' EXTRA',x['line'],x['field'],len(x['changes']))
 if unknown:
  print('REMAINING CONFIG MENU STRINGS (not guessed):')
  for x in unknown[:32]:print(' ',x['line'],x['key'],x['issue'], ', '.join(x['names'])[:130])
 for x in skips:print('SKIP',x)
 print('NOTE: rotating banners, localized item overlays, and graphical UI labels require other verified sources')
 return changes,e1,e2,unknown,skips

def apply(root,main,manifest,changes,base,edits,extras,unknown,skips):
 if process_running():raise RuntimeError('Close TGame.exe before applying')
 if manifest.exists():raise RuntimeError('v61 already installed; cannot apply again')
 backup_paths=[Path(x['path']+'.nzqq_v61.bak') for x in changes]
 if any(p.exists() for p in backup_paths):raise RuntimeError('v61 backup already exists; refusing overwrite')
 meta={'version':61,'main':str(main),'base':base,'files':[],
       'verified_menu_edits':len(edits),'extra_menu_edits':len(extras),
       'untranslated_candidates':unknown,'skipped_rank_sources':skips,
       'restore_instruction':'Restore v61 before v60/v59. This patch does not touch UPK assets.'}
 for x,b in zip(changes,backup_paths):
  meta['files'].append({'path':x['path'],'backup':str(b),'old_sha':sha(x['original']),
                        'new_sha':sha(x['updated']),'changed_labels':x['labels']})
 for x,b in zip(changes,backup_paths):
  if sha(Path(x['path']).read_bytes())!=sha(x['original']):raise RuntimeError('Input changed while preparing backups')
  with b.open('xb') as f:f.write(x['original']);f.flush();os.fsync(f.fileno())
  if sha(b.read_bytes())!=sha(x['original']):raise RuntimeError('Backup check failed')
 applied=[]
 try:
  for x in changes:
   path=Path(x['path'])
   if sha(path.read_bytes())!=sha(x['original']):raise RuntimeError('Input changed while applying: '+str(path))
   new_file(path,x['updated']);applied.append(x)
   if sha(path.read_bytes())!=sha(x['updated']):raise RuntimeError('Post-write checksum failed')
  json_out(manifest,meta)
 except BaseException:
  for x in reversed(applied):
   path=Path(x['path'])
   if sha(path.read_bytes())==sha(x['updated']):new_file(path,x['original'])
  raise
 print('APPLIED V61',len(changes),'config file(s)',sum(c['labels'] for c in changes),'label changes')
 print('BACKUPS',', '.join(str(p) for p in backup_paths))
 print('NEXT: launch TGame once and test Weapons / Characters / Items / Gifts dropdowns')

def restore(manifest,meta):
 if process_running():raise RuntimeError('Close TGame.exe before restore')
 files=meta['files']
 for f in files:
  p,b=Path(f['path']),Path(f['backup'])
  if not p.is_file() or sha(p.read_bytes())!=f['new_sha']:raise RuntimeError('Source differs from v61 installed hash: '+str(p))
  if not b.is_file() or sha(b.read_bytes())!=f['old_sha']:raise RuntimeError('Missing or corrupt backup: '+str(b))
 for f in reversed(files):
  p,b=Path(f['path']),Path(f['backup']);new_file(p,b.read_bytes())
  if sha(p.read_bytes())!=f['old_sha']:raise RuntimeError('Restore verification failed: '+str(p))
 for f in files:Path(f['backup']).unlink()
 manifest.unlink()
 print('RESTORED byte-for-byte previous v59/v60 and rank configurations')

def main():
 a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
 a.add_argument('--game-dir',required=True,type=Path)
 g=a.add_mutually_exclusive_group(required=True)
 for k in ('scan','apply','restore'):g.add_argument('--'+k,action='store_true')
 args=a.parse_args();root,main=find_paths(args.game_dir.expanduser().resolve())
 manifest=root/'Config'/MANIFEST_NAME
 installed=inspect_manifest(root,main)
 if args.restore:
  if not installed:raise RuntimeError('v61 manifest missing; nothing to restore')
  return restore(manifest,installed)
 if installed:
  mismatched=[f['path'] for f in installed['files'] if sha(Path(f['path']).read_bytes())!=f['new_sha']]
  if mismatched:raise RuntimeError('v61 files changed after installation: '+str(mismatched))
  print('ALREADY_INSTALLED V61; no changes');return
 state=get_state(root,main,sha(main.read_bytes()))
 changes,edits,extras,unknown,skips=preview(root,main,state)
 if args.scan:print('READ_ONLY: no files changed');return
 apply(root,main,manifest,changes,state,edits,extras,unknown,skips)

if __name__=='__main__':
 try:main()
 except (OSError,RuntimeError,ValueError,PermissionError) as exc:
  print('ERROR',exc,file=sys.stderr);sys.exit(1)