#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NZQQ Armory v62 fixed: focused screenshot-confirmed localization & clipping corrections.

Prerequisites: working v53 + v55 Fixed UPK patches and v61 F4 menu installer.
Applies incremental corrections to one UPK, one config INI and one localization
CHT; no game data is supplied. Unverified Crates/Gifts tabs are NOT patched.

Close TGame first, then run:
  py -3.12 nzqq_armory_polish_v62.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --apply
Read-only preview: --scan. Exact restore: --restore, before older patch layers.
Requires cryptography package, as do v59/v61. Written for Python 3.12.
Fixed: CHT UTF-16 BOM/byte-order handling (confirmed by v58 report).
"""
from __future__ import annotations
import argparse, csv, hashlib, json, os, re, shutil, struct, subprocess, sys, zlib
from pathlib import Path
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

VERSION=62
KEY=b'TGAMEINIFILESKEY'; MAGIC=b'\xf4'*4
UPK_REL=Path('CookedPC')/'UI'/'TGUI_Movies_NewUI_Two.upk'
CFG_REL=Path('Config')/'DefaultCommonDataLibrary.ini'
CHT_REL=Path('Localization')/'CHT'/'UTGameUI.cht'
MANIFEST='NZQQ_Armory_v62_manifest.json'
UPK_SIZE=105570169
UPK_SHA='02d678ecd1d467a9456eeecc28f453335f4b510f2fcda2a4568e4ac7bc824fd5'  # v57 report, v55 installed
AVATAR_OFFSET=0xC231D
AVATAR_LEN=935647
AVATAR_SHA='f6ab44eab0f5c62624fa98f2c045c67b339e2cf0399edb2423acdae74f1548ed'  # v56 extracted v53+v55 movie
EPIC_OFF=0x21E036 # v55 confirmed Background.MainMenuGroup labelID field
TOPNAV_CN='Epic Sets'

# Only edit exact quoted menu values of the screenshot-confirmed config arrays.
# Match on both array key AND discriminator; never change menu IDs or item metadata.
SHORT = [
 ('TGAvatarTag3Array', {'Tag1Value':3,'Tag2Value':21}, {
  'Avatar Frame':'Frame','Lobby BG':'Lobby','Footsteps':'Steps',
  'Room Frame':'Room','Muzzle FX':'Muzzle'}),
 ('TGAvatarTag3Array', {'Tag1Value':3,'Tag2Value':27}, {
  'Tower Def':'TD','Zombie Hunt':'Hunt','Epic Inlays':'Inlays',
  'Contracts':'Pacts','Upgrades':'Upgrade'}),
]
# 'Headwear' lives in an accessory dropdown, not a free-text description.
ACCESSORY_KEYS={'TGAvatarTag3Array','TGAvatarSubMenuArray','TGAvatarTag2Array'}
VALUES=re.compile(r'\b(?P<field>TagNameArray|MenuNameArray)\s*=\s*\((?P<values>[^\r\n)]*)\)')
QUOTED=re.compile(r'"([^"\r\n]*)"')
CHT_TRANSLATIONS={
 'DesGrowLevelTip_0':('1.\t玩家通过【游戏内-商城或游戏内-仓库-百宝箱】购买/续费的闯关百宝箱道具及每日累计闯关游戏时长可获得闯关点，通过闯关点提升百宝箱等级后可解锁更多的闯关收益。',
  '1. Earn Chest Points by buying or renewing a PvE Treasure Chest in the Store or Armory, or by playing PvE daily. Use points to raise its level and unlock more rewards.'),
 'DesGrowLevelTip_1':('2.\t百宝箱到期后，闯关点会缓慢下降。',
  '2. Chest Points slowly decrease after the chest expires.'),
 'DesGrowLevelTip_2':('3.\t百宝箱可不定期通过活动等渠道免费获得。',
  '3. PvE Treasure Chests may also be offered free during events.'),
}

def sha(b:bytes)->str:return hashlib.sha256(b).hexdigest()
def sha_file(p:Path):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for buf in iter(lambda:f.read(4*1024*1024),b''):h.update(buf)
 return h.hexdigest()

def decode_bytes(p:bytes)->tuple[str,str]:
 # The actual UTGameUI.cht is UTF-16 with a BOM (v58 F4 audit).
 # Keep the BOM *and* the original byte order when re-encoding the F4 file.
 if p.startswith(b'\xff\xfe'):
  text=p[2:].decode('utf-16-le')
  if b'\xff\xfe'+text.encode('utf-16-le')!=p:raise ValueError('UTF-16LE roundtrip mismatch')
  return text,'utf-16-le-bom'
 if p.startswith(b'\xfe\xff'):
  text=p[2:].decode('utf-16-be')
  if b'\xfe\xff'+text.encode('utf-16-be')!=p:raise ValueError('UTF-16BE roundtrip mismatch')
  return text,'utf-16-be-bom'
 if p.startswith(b'\xef\xbb\xbf'):
  text=p[3:].decode('utf-8')
  if b'\xef\xbb\xbf'+text.encode('utf-8')!=p:raise ValueError('UTF-8 BOM roundtrip mismatch')
  return text,'utf-8-bom'
 for codec in ('gbk','gb18030','utf-8'):
  try:
   text=p.decode(codec)
   if text.encode(codec)==p:return text,codec
  except UnicodeError:pass
 raise ValueError('Unrecognized text encoding (expected GBK/GB18030/UTF-8 or BOM-marked UTF-16)')

def encode_bytes(text:str,codec:str)->bytes:
 if codec=='utf-16-le-bom':return b'\xff\xfe'+text.encode('utf-16-le')
 if codec=='utf-16-be-bom':return b'\xfe\xff'+text.encode('utf-16-be')
 if codec=='utf-8-bom':return b'\xef\xbb\xbf'+text.encode('utf-8')
 if codec not in ('gbk','gb18030','utf-8'):
  raise ValueError('Unsupported output encoding: '+codec)
 return text.encode(codec)

def dec(blob:bytes)->tuple[str,str]:
 if not blob.startswith(MAGIC) or len(blob)<20 or (len(blob)-4)%16:raise ValueError('Unexpected F4 container')
 c=Cipher(algorithms.AES(KEY),modes.ECB()).decryptor()
 raw=c.update(blob[4:])+c.finalize()
 n=struct.unpack_from('<I',raw)[0]
 if not 0<n<=128*1024*1024:raise ValueError('F4 plaintext size outside bounds')
 d=zlib.decompressobj()
 try:p=d.decompress(raw[4:],n+1)
 except zlib.error as exc:raise ValueError('Invalid F4 zlib checksum: '+str(exc)) from exc
 if len(p)!=n or not d.eof or d.unconsumed_tail:raise ValueError('F4 decompressed data truncated')
 return decode_bytes(p)

def enc(text:str,codec:str)->bytes:
 p=encode_bytes(text,codec)
 v=struct.pack('<I',len(p))+zlib.compress(p)
 v+=b'\x00'*(-len(v)%16)
 c=Cipher(algorithms.AES(KEY),modes.ECB()).encryptor()
 blob=MAGIC+c.update(v)+c.finalize()
 if dec(blob)!=(text,codec):raise RuntimeError('F4 encoding/roundtrip failed')
 return blob

def running():
 if os.name!='nt':return False
 r=subprocess.run(['tasklist','/NH','/FO','CSV'],capture_output=True,text=True,timeout=12)
 if r.returncode:raise RuntimeError('Could not confirm TGame process status')
 return any(row and row[0].casefold()=='tgame.exe' for row in csv.reader(r.stdout.splitlines()))

def require_closed():
 if running():raise RuntimeError('Close all TGame.exe instances before applying/restoring')

def locate(arg:Path):
 for p in [arg,arg/'TGame']:
  if (p/UPK_REL).is_file() and (p/CFG_REL).is_file():return p.resolve()
 raise FileNotFoundError('Could not find client TGame installation (UPK and DefaultCommonDataLibrary.ini)')

def parsed(line:str):
 m=VALUES.search(line)
 if not m:return None
 v=m.group('values');vals=tuple(x.group(1) for x in QUOTED.finditer(v))
 if not vals or QUOTED.sub('',v).strip(' ,\t'):return None
 return m,vals

def target_key(line,key,disc):
 if not re.match(r'^\s*'+re.escape(key)+r'\s*=',line):return False
 return all(re.search(r'\b'+re.escape(k)+r'\s*=\s*'+str(v)+r'\b',line) for k,v in disc.items())

def patch_config(txt:str):
 rows=txt.splitlines(keepends=True);changes=[];hits=[0]*len(SHORT);extra=0
 for idx,line in enumerate(rows):
  if line.lstrip().startswith((';','#','//')):continue
  key=re.match(r'^\s*(TGAvatarTag[123]Array|TGAvatarSubMenuArray)\s*=',line)
  if not key:continue
  parse=parsed(line)
  if parse is None:continue
  m,old=parse;mapping={};spec_idx=None
  for si,(k,disc,shorts) in enumerate(SHORT):
   if target_key(line,k,disc):
    mapping.update(shorts);spec_idx=si;hits[si]+=1
  if key.group(1) in ACCESSORY_KEYS and 'Headwear' in old:
   mapping['Headwear']='Hats';extra+=1
  if not mapping:continue
  new=tuple(mapping.get(x,x) for x in old)
  if new==old:continue
  # Preserve numeric structure, delimiters and all unselected columns verbatim.
  it=iter(new)
  val=QUOTED.sub(lambda _: '"'+next(it)+'"',m.group('values'))
  rows[idx]=line[:m.start('values')]+val+line[m.end('values'):]
  changes.extend({'line':idx+1,'source':a,'english':b} for a,b in zip(old,new) if a!=b)
 if hits!=[1,1]:raise ValueError('Config array selectors not unique: '+repr(hits))
 if extra<1:raise ValueError('Accessory Headwear source not found in expected menu arrays')
 if len(changes)<10:raise ValueError('Unexpected v62 config source state: '+str(len(changes))+' changes')
 return ''.join(rows),changes

def patch_help(txt:str):
 lines=txt.splitlines(keepends=True);changes=[]
 for key,(old,new) in CHT_TRANSLATIONS.items():
  found=[]
  pat=re.compile(r'^(?P<left>\s*'+re.escape(key)+r'\s*=\s*)(?P<value>[^\r\n]*)(?P<end>\r?\n?)$')
  for i,line in enumerate(lines):
   m=pat.match(line)
   if m:found.append((i,m))
  if len(found)!=1:raise ValueError(f'Expected one {key} help line; got {len(found)}')
  i,m=found[0]
  val=m.group('value')
  if val.strip()!=old:raise ValueError(f'{key} text differs from v58; not overwriting the user translation')
  # Preserve leading/trailing whitespace outside the actual value.
  left=val[:len(val)-len(val.lstrip())];right=val[len(val.rstrip()):]
  lines[i]=m.group('left')+left+new+right+m.group('end')
  changes.append({'line':i+1,'source':key,'english':new})
 return ''.join(lines),changes

def label_edit(movie:bytearray,original:bytes,replacement:bytes,expected:int,desc:str):
 if len(original)!=len(replacement):raise ValueError('Length change for '+desc)
 needle=b'labelID\x00'+original+b'\x00'
 found=[];st=0
 while (at:=movie.find(needle,st))>=0:
  found.append(at+len(b'labelID\x00'));st=at+len(needle)
 if len(found)!=expected:raise ValueError(f'{desc}: expected {expected} verified labelIDs, found {len(found)}')
 for at in found:movie[at:at+len(original)]=replacement
 return found

def patch_upk(data:bytes):
 if len(data)!=UPK_SIZE or sha(data)!=UPK_SHA:raise ValueError('NewUI_Two UPK not exact v55-installed state from v57: refusing')
 raw=data[AVATAR_OFFSET:AVATAR_OFFSET+AVATAR_LEN]
 if sha(raw)!=AVATAR_SHA or raw[:4]!=b'GFX\x09' or int.from_bytes(raw[4:8],'little')!=AVATAR_LEN:
  raise ValueError('AvatarRoom GFX bytes differ from v56 reference')
 m=bytearray(raw)
 # One known labelID, three v53 pagination buttons, one verified EditText UTF8 field.
 early='先行信物'.encode('utf8')
 a=label_edit(m,early,b'Early Token'.ljust(len(early),b' '),1,'Early Token')
 b=label_edit(m,b'Previous ',b'Prev'.ljust(9,b' '),3,'Prev pagination')
 off=0x4CF6E
 original='好感度'.encode('utf8');replacement=b'Affinity '
 if len(original)!=len(replacement) or m[off:off+len(original)]!=original or m[off+len(original)]!=0:
  raise ValueError('Affinity EditText source mismatched')
 m[off:off+len(original)]=replacement
 # v55 Background.MainMenuGroup labelID; abbreviated because screenshot clips Epic Sets.
 top=b'Epic Sets';top_edit=b'Epic'.ljust(len(top),b' ')
 if data[EPIC_OFF:EPIC_OFF+len(top)]!=top or data[EPIC_OFF-8:EPIC_OFF]!=b'labelID\x00' or data[EPIC_OFF+len(top)]!=0:
  raise ValueError('Top navigation field changed; no patch')
 out=bytearray(data)
 out[AVATAR_OFFSET:AVATAR_OFFSET+AVATAR_LEN]=m
 out[EPIC_OFF:EPIC_OFF+len(top)]=top_edit
 if len(out)!=len(data):raise AssertionError('UPK unexpectedly resized')
 return bytes(out),{'early_token':len(a),'pagination_prev':len(b),'affinity':1,'topnav_epic':1}

def safe_write(path:Path,source:Path):
 temp=Path(str(path)+'.v62_tmp')
 if temp.exists():raise RuntimeError('Unfinished temp file: '+str(temp))
 try:
  with source.open('rb') as fp, temp.open('xb') as dst:
   shutil.copyfileobj(fp,dst,4*1024*1024);dst.flush();os.fsync(dst.fileno())
  if sha_file(temp)!=sha_file(source):raise RuntimeError('Staging copy corrupted')
  os.replace(temp,path)
 finally:temp.unlink(missing_ok=True)

def staged_bytes(path:Path,contents:bytes):
 temp=Path(str(path)+'.v62_tmp')
 if temp.exists():raise RuntimeError('Staging file already exists: '+str(temp))
 try:
  with temp.open('xb') as f:f.write(contents);f.flush();os.fsync(f.fileno())
  if sha_file(temp)!=sha(contents):raise RuntimeError('Staged output mismatch')
  return temp
 except BaseException:
  temp.unlink(missing_ok=True);raise

def plan(root:Path):
 cfg=root/CFG_REL;cht=root/CHT_REL;upk=root/UPK_REL
 v61=root/'Config'/'NZQQ_Armory_v61_Manifest.json'
 if not v61.is_file():raise RuntimeError('v61 must be installed before v62 (v61 manifest missing)')
 v61_meta=json.loads(v61.read_text('utf8'))
 if v61_meta.get('version')!=61:raise ValueError('Unexpected v61 manifest')
 for entry in v61_meta.get('files',[]):
  if Path(entry['path']).resolve()==cfg.resolve() and entry.get('new_sha')!=sha_file(cfg):
   raise ValueError('DefaultCommonDataLibrary.ini differs from v61 installed state')
 cfg_orig=cfg.read_bytes()
 try:txt,codec=dec(cfg_orig)
 except ValueError as exc:raise ValueError(f'Cannot decode {CFG_REL}: {exc}') from exc
 cfg_new,cc=patch_config(txt)
 cht_orig=cht.read_bytes()
 try:txt2,codec2=dec(cht_orig)
 except ValueError as exc:raise ValueError(f'Cannot decode {CHT_REL}: {exc}') from exc
 cht_new,hc=patch_help(txt2)
 print('ENCODINGS', CFG_REL.name, codec, CHT_REL.name, codec2)
 upk_orig=upk.read_bytes()
 upk_new,uc=patch_upk(upk_orig)
 arr=[(cfg,cfg_orig,enc(cfg_new,codec)),(cht,cht_orig,enc(cht_new,codec2)),(upk,upk_orig,upk_new)]
 return arr,{'config_labels':cc,'chest_help':hc,'gfx':uc}

def apply(root,items,notes):
 require_closed()
 mf=root/'Config'/MANIFEST
 if mf.exists():raise RuntimeError('v62 is already installed')
 for p,old,new in items:
  if old==new:raise ValueError('Expected modification absent: '+p.name)
  if Path(str(p)+'.nzqq_v62.bak').exists() or Path(str(p)+'.v62_tmp').exists():
   raise RuntimeError('Backup or staging already exists for '+p.name)
 entries=[]
 for p,old,new in items:
  bak=Path(str(p)+'.nzqq_v62.bak')
  with bak.open('xb') as f:f.write(old);f.flush();os.fsync(f.fileno())
  if sha_file(bak)!=sha(old):raise RuntimeError('Verified backup mismatch for '+p.name)
  entries.append({'path':str(p),'backup':str(bak),'old_sha':sha(old),'new_sha':sha(new)})
 staged=[];applied=[]
 try:
  for p,old,new in items:staged.append((p,staged_bytes(p,new)))
  for p,tmp in staged:
   entry=next(x for x in entries if x['path']==str(p))
   if sha_file(p)!=entry['old_sha']:raise RuntimeError('File changed during install: '+p.name)
   os.replace(tmp,p);applied.append(p)
   if sha_file(p)!=entry['new_sha']:raise RuntimeError('Installed file hash mismatch: '+p.name)
  meta={'version':VERSION,'files':entries,'details':notes,'notes':
        'Restore v62 before restoring v61/v55. Crates and Gifts tab labels are not yet verified as patchable.'}
  mtmp=staged_bytes(mf,(json.dumps(meta,indent=2,ensure_ascii=False)+'\n').encode('utf8'))
  os.replace(mtmp,mf)
 except BaseException:
  for p in reversed(applied):
   entry=next(x for x in entries if x['path']==str(p));bak=Path(entry['backup'])
   if p.exists() and sha_file(p)==entry['new_sha']:safe_write(p,bak)
  raise
 finally:
  for _,tmp in staged:tmp.unlink(missing_ok=True)
 print('APPLIED V62','config labels',len(notes['config_labels']),'chest help',len(notes['chest_help']),'GFX',notes['gfx'])
 print('MANIFEST',mf)

def restore(root,metadata):
 require_closed()
 mf=root/'Config'/MANIFEST
 for item in metadata['files']:
  p=Path(item['path']);b=Path(item['backup'])
  if not p.exists() or sha_file(p)!=item['new_sha']:raise RuntimeError('v62-installed file changed: '+str(p))
  if not b.exists() or sha_file(b)!=item['old_sha']:raise RuntimeError('Missing/corrupt v62 backup: '+str(b))
 for item in reversed(metadata['files']):
  p=Path(item['path']);b=Path(item['backup'])
  safe_write(p,b)
  if sha_file(p)!=item['old_sha']:raise RuntimeError('Failed restoration '+str(p))
 for item in metadata['files']:Path(item['backup']).unlink()
 mf.unlink();print('RESTORED V62 to exact pre-v62 versions')

def main():
 ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
 ap.add_argument('--game-dir',required=True,type=Path)
 mode=ap.add_mutually_exclusive_group(required=True)
 for s in ['apply','scan','restore']:mode.add_argument('--'+s,action='store_true')
 a=ap.parse_args();root=locate(a.game_dir.expanduser().resolve())
 mf=root/'Config'/MANIFEST
 if a.restore:
  if not mf.is_file():raise RuntimeError('v62 is not installed')
  meta=json.loads(mf.read_text('utf8'))
  if meta.get('version')!=62:raise ValueError('Unexpected v62 manifest version')
  return restore(root,meta)
 if mf.is_file():
  data=json.loads(mf.read_text('utf8'))
  if data.get('version')!=62:raise ValueError('Unexpected version in v62 manifest')
  if any(not Path(x['path']).exists() or sha_file(Path(x['path']))!=x['new_sha'] for x in data['files']):
   raise RuntimeError('v62 installed files differ from manifest')
  print('ALREADY_INSTALLED V62; no changes');return
 arr,notes=plan(root)
 print('SOURCE_CHECK PASS','files',len(arr),'shortened_labels',len(notes['config_labels']),
       'chest_paragraphs',len(notes['chest_help']),'gfx_fields',sum(notes['gfx'].values()))
 if a.scan:print('READ_ONLY. Nothing modified.');return
 return apply(root,arr,notes)

if __name__=='__main__':
 try:main()
 except (RuntimeError,ValueError,OSError,PermissionError) as exc:
  print('ERROR',exc,file=sys.stderr);sys.exit(1)