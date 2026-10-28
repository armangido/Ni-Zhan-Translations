#!/usr/bin/env python3
# -*- coding:utf-8 -*-
r"""v122: scoped Skills Standard Heroine item-name correction (post-v112).

Fixes exactly ONE item catalog field: nItemID 101870 / nItemIconID 3001511,
ItemChineseName = "Transform into Female Hero (Standard Edition)"
-> "Heroine (Std.)".

The installed v120 localization tip is separate; v122 changes the shared ITEM
name used by the Skills-card catalog. As with v112, other views displaying this
item's name may show the short text too.

--scan (default) is READ-ONLY and permitted while TGame.exe runs.
--apply and --restore require TGame.exe fully closed.
Full original pre-v122 backup outside TGame; SHA256 guards and atomic writes.
RESTORE v122 BEFORE restoring v112. Requires Python 3.10+ and cryptography.
"""
from __future__ import annotations
import argparse,csv,hashlib,json,os,re,struct,subprocess,sys,tempfile,zlib
from pathlib import Path
from cryptography.hazmat.primitives.ciphers import Cipher,algorithms,modes

ROOT=Path(r"D:\WeGame\逆战(30)\TGame")
REL=Path("Config/DefaultItemLibrary.ini")
BASE_SHA="77ce61b735ab9bf40b18839efae8e466fa6dd42567cefd0e781dae3a809366dc"
BASE_SIZE=1333492
KEY=b"TGAMEINIFILESKEY"
MAGIC=b"\xf4"*4
MANIFEST="nzqq_v122_heroine_item_name_manifest.json"
OLD="Transform into Female Hero (Standard Edition)"
NEW="Heroine (Std.)"
ITEM_ID=101870
ICON_ID=3001511
FIELD=b'ItemChineseName = "'+OLD.encode("ascii")+b'"'
REPLACEMENT=b'ItemChineseName = "'+NEW.encode("ascii")+b'"'

def sha(data:bytes)->str:return hashlib.sha256(data).hexdigest()
def disk_sha(p:Path)->str:
 h=hashlib.sha256()
 with p.open("rb") as f:
  for part in iter(lambda:f.read(1024*1024),b""):h.update(part)
 return h.hexdigest()

def unpack_f4(data:bytes)->bytes:
 if not data.startswith(MAGIC) or (len(data)-4)%16:
  raise ValueError("Not F4 encrypted")
 decrypt=Cipher(algorithms.AES(KEY),modes.ECB()).decryptor()
 packed=decrypt.update(data[4:])+decrypt.finalize()
 length=struct.unpack_from("<I",packed,0)[0]
 if not 0<length<50_000_000:raise ValueError("Invalid uncompressed size")
 stream=zlib.decompressobj()
 plain=stream.decompress(packed[4:],length+1)+stream.flush()
 if not stream.eof or len(plain)!=length:
  raise ValueError("F4 decompression mismatch")
 return plain

def pack_f4(plain:bytes)->bytes:
 payload=struct.pack("<I",len(plain))+zlib.compress(plain)
 payload+=b"\x00"*((-len(payload))%16)
 encrypt=Cipher(algorithms.AES(KEY),modes.ECB()).encryptor()
 return MAGIC+encrypt.update(payload)+encrypt.finalize()

def build(source:bytes,expected_sha:str|None=None,expected_size:int|None=None)->tuple[bytes,dict]:
 if expected_sha is None:expected_sha=BASE_SHA
 if expected_size is None:expected_size=BASE_SIZE
 if len(source)!=expected_size or sha(source)!=expected_sha:
  raise ValueError("Unknown source build: requires exact post-v112 item catalog")
 plain=unpack_f4(source)
 if plain.count(FIELD)!=1:
  raise ValueError("Expected exactly one full Standard Heroine ItemChineseName field")
 offset=plain.index(FIELD)
 start=plain.rfind(b"\n",0,offset)+1
 end=plain.find(b"\n",offset)
 if end<0:raise ValueError("Catalog item record has no line terminator")
 line=plain[start:end]
 if not line.startswith(b"ItemDatas=("):
  raise ValueError("Unexpected record type")
 if not re.search(rb'\bnItemID\s*=\s*'+str(ITEM_ID).encode()+rb'\b',line):
  raise ValueError("Item ID does not match expected Skills ability")
 if not re.search(rb'\bnItemIconID\s*=\s*'+str(ICON_ID).encode()+rb'\b',line):
  raise ValueError("Icon ID does not match expected ability")
 patched=plain.replace(FIELD,REPLACEMENT,1)
 if patched.replace(REPLACEMENT,FIELD,1)!=plain:
  raise ValueError("Modified more than the single expected field")
 encrypted=pack_f4(patched)
 if unpack_f4(encrypted)!=patched:
  raise ValueError("F4 round-trip validation failed")
 return encrypted,{"item_id":ITEM_ID,"icon_id":ICON_ID,"old":OLD,"new":NEW,
                   "offset_unpacked":offset,"patched_sha256":sha(encrypted)}

def stopped():
 if os.name!="nt":raise RuntimeError("Windows-only process safety check")
 try:
  p=subprocess.run(["tasklist","/FI","IMAGENAME eq TGame.exe","/FO","CSV","/NH"],
    capture_output=True,encoding="utf8",errors="replace",text=True,check=True,timeout=20)
 except Exception as e:raise RuntimeError("Cannot determine game process status") from e
 if any(row and row[0].strip().lower()=="tgame.exe" for row in csv.reader(p.stdout.splitlines())):
  raise RuntimeError("TGame.exe still running; close game before patch/restore")

def atomic(path:Path,blob:bytes):
 path.parent.mkdir(parents=True,exist_ok=True)
 fd,tmp=tempfile.mkstemp(prefix=".nzqq_v122_",suffix=".tmp",dir=path.parent)
 try:
  with os.fdopen(fd,"wb") as f:
   f.write(blob);f.flush();os.fsync(f.fileno())
  os.replace(tmp,path)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)

def get_paths(root:Path,backups:Path):
 if not root.is_dir():raise ValueError("Game folder missing")
 if backups==root or root in backups.parents:
  raise ValueError("Backup folder must be outside game")
 return root/REL,backups/"DefaultItemLibrary.ini.v122.original",backups/MANIFEST

def manifest(path:Path):
 return json.loads(path.read_text("utf8")) if path.exists() else None

def save(path:Path,info:dict):
 atomic(path,(json.dumps(info,indent=2)+"\n").encode("utf8"))

def scan(root:Path,backups:Path):
 source,bk,mp=get_paths(root,backups)
 old=manifest(mp)
 current_sha=disk_sha(source)
 if old and old.get("root")==str(root) and current_sha==old.get("patched_sha256"):
  print("[INSTALLED] v122 matching installed catalog hash; no changes")
  return True
 patched,info=build(source.read_bytes())
 print("[READY] 1 post-v112 item-name field, item ID:",ITEM_ID)
 print("Old:",OLD,"-> New:",NEW)
 print("Installed source SHA-256:",BASE_SHA)
 print("Expected patched SHA-256:",sha(patched))
 print("No game files were written.")
 return True

def apply(root:Path,backups:Path):
 stopped()
 source,bk,mp=get_paths(root,backups)
 existing=manifest(mp)
 if existing:
  if existing.get("root")!=str(root):raise ValueError("Backup manifest for another game")
  if existing.get("state")=="installed" and disk_sha(source)==existing.get("patched_sha256"):
   print("v122 already installed");return
  if existing.get("state")!="restored":
   raise ValueError("Unresolved v122 manifest; do not overwrite")
 before=source.read_bytes()
 after,metadata=build(before)
 backups.mkdir(parents=True,exist_ok=True)
 if bk.exists():
  if disk_sha(bk)!=BASE_SHA:raise ValueError("Unexpected preexisting backup")
 else:atomic(bk,before)
 if disk_sha(bk)!=BASE_SHA:raise ValueError("Backup verification failed")
 rec={"version":122,"root":str(root),"backup":str(bk),
      "original_sha256":BASE_SHA,"patched_sha256":sha(after),
      "item_id":ITEM_ID,"state":"prepared"}
 save(mp,rec)
 stopped()
 if disk_sha(source)!=BASE_SHA:raise ValueError("Source changed after backup")
 rec["state"]="installing";save(mp,rec)
 atomic(source,after)
 if disk_sha(source)!=rec["patched_sha256"]:
  raise RuntimeError("Postwrite hash check failed; run --restore")
 rec["state"]="installed";save(mp,rec)
 print("SUCCESS v122 installed. Preserve backups; verify Skills page 3/6 on next launch.")

def restore(root:Path,backups:Path):
 stopped()
 source,bk,mp=get_paths(root,backups)
 rec=manifest(mp)
 if not rec or rec.get("version")!=122 or rec.get("root")!=str(root):
  raise ValueError("Matching v122 backup not found")
 if not bk.is_file() or disk_sha(bk)!=rec["original_sha256"]:
  raise ValueError("Original backup corrupted")
 current=disk_sha(source)
 if current not in (rec["original_sha256"],rec["patched_sha256"]):
  raise ValueError("Other changes present in game catalog; refusing overwrite")
 if current!=rec["original_sha256"]:atomic(source,bk.read_bytes())
 if disk_sha(source)!=rec["original_sha256"]:
  raise RuntimeError("Restore verification failed")
 rec["state"]="restored";save(mp,rec)
 print("RESTORED post-v112 catalog. v112 remains installed.")

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--game-dir",type=Path,default=ROOT)
 p.add_argument("--backup-dir",type=Path,default=Path(__file__).resolve().parent/"NZQQ_v122_Backups")
 op=p.add_mutually_exclusive_group()
 op.add_argument("--scan",action="store_true")
 op.add_argument("--apply",action="store_true")
 op.add_argument("--restore",action="store_true")
 args=p.parse_args()
 try:
  root=args.game_dir.resolve();backup=args.backup_dir.resolve()
  if args.apply:apply(root,backup)
  elif args.restore:restore(root,backup)
  else:scan(root,backup)
 except (OSError,ValueError,RuntimeError) as e:
  print("ERROR:",e,file=sys.stderr);sys.exit(1)
if __name__=="__main__":main()
