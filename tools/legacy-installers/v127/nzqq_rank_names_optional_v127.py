#!/usr/bin/env python3
# -*- coding:utf-8 -*-
r"""v127 OPTIONAL short English rank-name catalog patch, post-v112 compatible.

Updates ONLY 100 RankName values (levels 1-100) in the GBK plaintext of
F4 AES/zlib Config/DefaultRankData.ini. All remaining rank records,
ExpValue, Node, Skill, reward item IDs, and abilities remain byte-identical.

All names are PROVISIONAL English translations, not official game names.
RankName is a shared source: profiles and other screens may also change.
This patch does NOT fix Rank Chart tab 'undefined', text-field layout,
subtitle RankInfo, or overlapping modal titles.

Default --scan is read-only while TGame runs.
--apply and --restore require game closed. Original bytes are saved with
a SHA-256 manifest outside the game. Do not restore an upstream rank-catalog
patch before restoring v127. Requires cryptography (Python 3.10+).
"""
from __future__ import annotations
import argparse,csv,hashlib,json,os,re,struct,subprocess,sys,tempfile,zlib
from pathlib import Path
from cryptography.hazmat.primitives.ciphers import Cipher,algorithms,modes

ROOT=Path(r"D:\WeGame\逆战(30)\TGame")
REL=Path("Config")/"DefaultRankData.ini"
EXPECTED_SHA="61a2a66f5d62605a78922b94867ce169c6c9bea18ffc07edc24aa9567267d57c"
EXPECTED_SIZE=3124
KEY=b"TGAMEINIFILESKEY"
MAGIC=b"\xf4"*4
MAPPING_FILE="nzqq_v127_rank_short_names.json"
MANIFEST="nzqq_v127_rank_catalog_manifest.json"
PATTERN=re.compile(rb'(?m)^[ \t]*RankDatas[ \t]*=[ \t]*\([ \t]*Level[ \t]*=[ \t]*(\d+)[ \t]*,[ \t]*RankName[ \t]*=[ \t]*"([^"]*)"')

def sha(b:bytes)->str:return hashlib.sha256(b).hexdigest()
def sha_file(p:Path)->str:
 h=hashlib.sha256()
 with p.open("rb") as f:
  for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
 return h.hexdigest()

def unpack_f4(data:bytes)->bytes:
 if data[:4]!=MAGIC or (len(data)-4)%16:raise ValueError("Invalid F4 header or block size")
 dec=Cipher(algorithms.AES(KEY),modes.ECB()).decryptor()
 payload=dec.update(data[4:])+dec.finalize()
 size=struct.unpack_from("<I",payload)[0]
 if size<=0 or size>2_000_000:raise ValueError("Invalid decompressed size")
 zd=zlib.decompressobj()
 plain=zd.decompress(payload[4:],size+1)+zd.flush()
 if not zd.eof or len(plain)!=size:raise ValueError("F4 content length mismatch")
 return plain

def pack_f4(data:bytes)->bytes:
 raw=struct.pack("<I",len(data))+zlib.compress(data)
 raw+=b"\x00"*((-len(raw))%16)
 enc=Cipher(algorithms.AES(KEY),modes.ECB()).encryptor()
 return MAGIC+enc.update(raw)+enc.finalize()

def load_names(mapping:Path)->dict[int,tuple[bytes,bytes]]:
 obj=json.loads(mapping.read_text(encoding="utf-8"))
 if obj.get("schema_version")!=1 or obj.get("version")!=127:
  raise ValueError("Unexpected mapping format")
 rows=obj.get("records",[])
 if len(rows)!=100:raise ValueError("Exactly 100 rank mappings required")
 out={}
 for row in rows:
  level=row["level"];zh=row["zh"];en=row["en"]
  if not type(level) is int or level<1 or level>100 or level in out:
   raise ValueError("Duplicate or invalid rank level")
  if not isinstance(en,str) or not 1<=len(en)<=16 or not en.isascii() or '"' in en:
   raise ValueError(f"Invalid short ASCII rank label for {level}")
  if not isinstance(zh,str) or not zh:
   raise ValueError(f"Missing original Chinese name for {level}")
  out[level]=(zh.encode("gbk"),en.encode("ascii"))
 if set(out)!=set(range(1,101)):raise ValueError("Rank levels 1-100 must be complete")
 return out

def build(source:bytes,names:dict[int,tuple[bytes,bytes]],
          expected_sha:str|None=None,expected_size:int|None=None)->tuple[bytes,dict]:
 if expected_sha is None:expected_sha=EXPECTED_SHA
 if expected_size is None:expected_size=EXPECTED_SIZE
 if len(source)!=expected_size or sha(source)!=expected_sha:
  raise ValueError("Source SHA/size mismatch; expected original rank catalog")
 plain=unpack_f4(source)
 ranks=list(PATTERN.finditer(plain))
 if len(ranks)!=201:raise ValueError(f"Expected 201 rank records, found {len(ranks)}")
 ids=[int(m.group(1)) for m in ranks]
 if len(set(ids))!=201 or set(ids)!=set(range(201)):
  raise ValueError("Rank IDs are not exactly 0-200")
 buf=bytearray();pos=0;modified=[]
 for m in ranks:
  level=int(m.group(1))
  if level not in names:continue
  old,new=names[level]
  if m.group(2)!=old:raise ValueError(f"Unexpected Chinese rank name at level {level}")
  a,b=m.span(2)
  buf.extend(plain[pos:a]);buf.extend(new);pos=b
  modified.append(level)
 buf.extend(plain[pos:])
 after=bytes(buf)
 if len(modified)!=100 or modified!=list(range(1,101)):
  raise ValueError("Rank replacements incomplete or out of order")
 # Ensure every non-RankName byte is preserved via reverse substitution by parsed level.
 pairs=list(PATTERN.finditer(after))
 if len(pairs)!=201:raise ValueError("Modified rank record syntax")
 restored=bytearray();pos=0
 for m in pairs:
  level=int(m.group(1))
  if level not in names:continue
  old,new=names[level]
  if m.group(2)!=new:raise ValueError(f"Replacement mismatch in level {level}")
  a,b=m.span(2)
  restored.extend(after[pos:a]);restored.extend(old);pos=b
 restored.extend(after[pos:])
 if bytes(restored)!=plain:raise ValueError("Unexpected change outside RankName fields")
 result=pack_f4(after)
 if unpack_f4(result)!=after:raise ValueError("Encrypted catalog roundtrip failed")
 return result,{"changed_levels":modified,"shortest":min(len(e) for _,e in names.values()),
                "longest":max(len(e) for _,e in names.values()),"patched_sha256":sha(result)}

def game_stopped():
 if os.name!="nt":raise RuntimeError("Process-safety check requires Windows")
 try:
  r=subprocess.run(["tasklist","/FI","IMAGENAME eq TGame.exe","/FO","CSV","/NH"],
      capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=20,check=True)
 except Exception as e:raise RuntimeError("Cannot safely verify game process") from e
 if any(row and row[0].strip().lower()=="tgame.exe" for row in csv.reader(r.stdout.splitlines())):
  raise RuntimeError("Close TGame.exe before applying or restoring v127")

def atomic(path:Path,content:bytes):
 path.parent.mkdir(parents=True,exist_ok=True)
 fd,tmp=tempfile.mkstemp(prefix=".nzqq_v127_",suffix=".tmp",dir=path.parent)
 try:
  with os.fdopen(fd,"wb") as f:
   f.write(content);f.flush();os.fsync(f.fileno())
  os.replace(tmp,path)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)

def paths(root:Path,backups:Path):
 if not root.is_dir():raise ValueError("Game directory missing")
 if backups==root or root in backups.parents:
  raise ValueError("Backup folder must be outside game directory")
 return root/REL,backups/"DefaultRankData.ini.v127.prepatch",backups/MANIFEST

def load_manifest(path:Path)->dict|None:
 return json.loads(path.read_text("utf-8")) if path.is_file() else None
def save_manifest(path:Path,obj:dict):
 atomic(path,(json.dumps(obj,indent=2)+"\n").encode("utf-8"))

def scan(root:Path,backups:Path,names:dict):
 p,bk,mp=paths(root,backups)
 old=load_manifest(mp)
 if old and old.get("root")==str(root) and sha_file(p)==old.get("patched_sha256"):
  print("[INSTALLED] v127 rank names, 100 translated RankName fields. No changes.")
  return
 source=p.read_bytes()
 result,meta=build(source,names)
 print("[READY] 100 exact Chinese RankName fields, levels 1-100; no data fields changed")
 print("Installed SHA:",sha(source),"Expected output SHA:",meta["patched_sha256"])
 print("English label length:",meta["shortest"],"to",meta["longest"],"chars")
 print("Read-only scan. v127 is NOT installed.")

def apply(root:Path,backups:Path,names:dict):
 game_stopped()
 p,bk,mp=paths(root,backups)
 prior=load_manifest(mp)
 if prior:
  if prior.get("root")!=str(root):raise ValueError("Foreign backup manifest")
  if prior.get("state")=="installed" and sha_file(p)==prior.get("patched_sha256"):
   print("v127 already installed; nothing done");return
  if prior.get("state")!="restored":raise ValueError("Unresolved installation; restore first")
 source=p.read_bytes()
 patched,meta=build(source,names)
 backups.mkdir(parents=True,exist_ok=True)
 if bk.exists():
  if sha_file(bk)!=EXPECTED_SHA:raise ValueError("Unrecognized original backup")
 else:atomic(bk,source)
 if sha_file(bk)!=EXPECTED_SHA:raise RuntimeError("Backup verification failed")
 obj={"version":127,"root":str(root),"state":"prepared","original_sha256":EXPECTED_SHA,
      "patched_sha256":meta["patched_sha256"],"backup":str(bk),"count":100}
 save_manifest(mp,obj)
 game_stopped()
 if sha_file(p)!=EXPECTED_SHA:raise RuntimeError("Rank source changed after backup")
 obj["state"]="installing";save_manifest(mp,obj)
 atomic(p,patched)
 if sha_file(p)!=obj["patched_sha256"]:
  raise RuntimeError("Rank catalog post-write hash failed; restore using original backup")
 obj["state"]="installed";save_manifest(mp,obj)
 print("SUCCESS: v127 rank catalog installed. Verify first page after one game launch.")

def restore(root:Path,backups:Path):
 game_stopped()
 p,bk,mp=paths(root,backups)
 rec=load_manifest(mp)
 if not rec or rec.get("version")!=127 or rec.get("root")!=str(root):
  raise ValueError("Matching v127 restore manifest not found")
 if not bk.is_file() or sha_file(bk)!=EXPECTED_SHA or rec.get("original_sha256")!=EXPECTED_SHA:
  raise ValueError("Original rank backup corrupted")
 current=sha_file(p)
 if current not in (rec["original_sha256"],rec["patched_sha256"]):
  raise ValueError("Unknown external rank catalog changes; refusing overwrite")
 if current!=rec["original_sha256"]:atomic(p,bk.read_bytes())
 if sha_file(p)!=rec["original_sha256"]:raise RuntimeError("Rank restore verification failed")
 rec["state"]="restored";save_manifest(mp,rec)
 print("RESTORED original pre-v127 RankData; other installed patches remain intact")

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--game-dir",type=Path,default=ROOT)
 p.add_argument("--backup-dir",type=Path,default=Path(__file__).resolve().parent/"NZQQ_v127_Backups")
 p.add_argument("--mapping",type=Path,default=Path(__file__).resolve().parent/MAPPING_FILE)
 act=p.add_mutually_exclusive_group()
 act.add_argument("--scan",action="store_true")
 act.add_argument("--apply",action="store_true")
 act.add_argument("--restore",action="store_true")
 a=p.parse_args()
 try:
  root=a.game_dir.resolve();backups=a.backup_dir.resolve()
  if a.restore:restore(root,backups)
  else:
   names=load_names(a.mapping)
   if a.apply:apply(root,backups,names)
   else:scan(root,backups,names)
 except (OSError,ValueError,RuntimeError) as exc:
  print("ERROR:",exc,file=sys.stderr);sys.exit(1)
if __name__=="__main__":main()
