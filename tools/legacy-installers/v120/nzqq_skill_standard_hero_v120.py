#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""v120 optional localized Skills Standard Heroine label patch.

Source: TGame/Localization/CHT/TGATD4Game.cht, F4 encrypted UTF-16LE.
Only rewrites the value of ChangeToFemaleHeroLowVersionBuffTips from
"Transform into Female Hero (Standard Edition)" to "Heroine (Std.)".

This may affect any place using that localized buff tip, not just Skills.
Read-only --scan (default) works while game runs.
Exit TGame.exe before --apply or --restore.
Backups and a manifest are saved outside TGame. Requires cryptography.
"""
from __future__ import annotations
import argparse,csv,hashlib,json,os,re,struct,subprocess,sys,tempfile,zlib
from pathlib import Path
from cryptography.hazmat.primitives.ciphers import Cipher,algorithms,modes

ROOT=Path(r"D:\WeGame\逆战(30)\TGame")
REL=Path("Localization")/"CHT"/"TGATD4Game.cht"
ORIGINAL_SHA="272a80fb625d56edb468197804e05701b0c2ad9d87b44ea4e154ca8745aec617"
ORIGINAL_SIZE=1428
KEY=b"TGAMEINIFILESKEY"
MAGIC=b"\xf4"*4
MANIFEST="nzqq_v120_heroine_std_backup_manifest.json"
PROPERTY="ChangeToFemaleHeroLowVersionBuffTips"
ORIGINAL_LABEL="Transform into Female Hero (Standard Edition)"
SHORT_LABEL="Heroine (Std.)"

def digest(data:bytes)->str:return hashlib.sha256(data).hexdigest()
def disk_sha(path:Path)->str:
 h=hashlib.sha256()
 with path.open("rb") as f:
  for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
 return h.hexdigest()

def unpack_f4(data:bytes)->bytes:
 if data[:4]!=MAGIC or (len(data)-4)%16:
  raise ValueError("Not an F4-encrypted CHT source")
 c=Cipher(algorithms.AES(KEY),modes.ECB()).decryptor()
 payload=c.update(data[4:])+c.finalize()
 length=struct.unpack_from("<I",payload)[0]
 if not 0<length<10_000_000:raise ValueError("Invalid F4 decompressed length")
 z=zlib.decompressobj()
 content=z.decompress(payload[4:],length+1)+z.flush()
 if not z.eof or len(content)!=length:raise ValueError("F4 zlib mismatch")
 return content

def pack_f4(content:bytes)->bytes:
 block=struct.pack("<I",len(content))+zlib.compress(content)
 block+=b"\x00"*((-len(block))%16)
 c=Cipher(algorithms.AES(KEY),modes.ECB()).encryptor()
 return MAGIC+c.update(block)+c.finalize()

def build(data:bytes,expected_sha:str|None=None,expected_size:int|None=None)->bytes:
 if expected_sha is None:expected_sha=ORIGINAL_SHA
 if expected_size is None:expected_size=ORIGINAL_SIZE
 if digest(data)!=expected_sha or len(data)!=expected_size:
  raise ValueError("Unknown TGATD4Game.cht build (size/hash mismatch)")
 plain=unpack_f4(data)
 try:text=plain.decode("utf-16le")
 except UnicodeDecodeError as e:raise ValueError("Localization source not UTF-16LE") from e
 needle=PROPERTY+'="'+ORIGINAL_LABEL+'"'
 new=PROPERTY+'="'+SHORT_LABEL+'"'
 if text.count(needle)!=1:
  raise ValueError("Expected exactly one Standard Heroine localization key")
 out=text.replace(needle,new,1)
 # Require absolutely no unrelated cleartext changes.
 if out.replace(new,needle,1)!=text:
  raise ValueError("Unexpected localization rewrite")
 original_bom=plain[:2]==b"\xff\xfe"
 output=out.encode("utf-16le")
 if original_bom:
  # decode UTF-16LE preserved leading U+FEFF; re-encode does likewise.
  if output[:2]!=b"\xff\xfe":raise ValueError("BOM not preserved")
 result=pack_f4(output)
 if unpack_f4(result)!=output:raise ValueError("F4 roundtrip failed")
 return result

def stopped():
 if os.name!="nt":raise RuntimeError("Windows required")
 try:
  p=subprocess.run(["tasklist","/FI","IMAGENAME eq TGame.exe","/FO","CSV","/NH"],
    capture_output=True,text=True,encoding="utf8",errors="replace",check=True,timeout=20)
 except Exception as e:raise RuntimeError("Could not verify game-process status") from e
 if any(row and row[0].lower()=="tgame.exe" for row in csv.reader(p.stdout.splitlines())):
  raise RuntimeError("Exit TGame.exe completely before patch or restore")

def atomic(path:Path,data:bytes):
 path.parent.mkdir(parents=True,exist_ok=True)
 fd,temp=tempfile.mkstemp(prefix=".nzqq_v120_",suffix=".tmp",dir=path.parent)
 try:
  with os.fdopen(fd,"wb") as f:
   f.write(data);f.flush();os.fsync(f.fileno())
  os.replace(temp,path)
 finally:
  if os.path.exists(temp):os.unlink(temp)

def paths(root:Path,backups:Path):
 if not root.is_dir():raise ValueError("Game path not found: "+str(root))
 if root==backups or root in backups.parents:
  raise ValueError("Backups must be outside TGame")
 return root/REL,backups/"TGATD4Game.cht.v120.original",backups/MANIFEST

def read_manifest(p:Path):
 return json.loads(p.read_text("utf8")) if p.is_file() else None

def write_manifest(p:Path,info:dict):
 atomic(p,(json.dumps(info,indent=2)+"\n").encode("utf8"))

def scan(root:Path,backups:Path):
 source,backup,mp=paths(root,backups)
 manifest=read_manifest(mp)
 current=disk_sha(source)
 if manifest and manifest.get("root")==str(root) and current==manifest.get("patched_sha256"):
  print("[INSTALLED] v120 Standard Heroine localization patch. No files changed.")
  return True
 patched=build(source.read_bytes())
 print("[READY] One scoped UTF-16LE localization value: "+ORIGINAL_LABEL+" -> "+SHORT_LABEL)
 print("Source SHA-256:",ORIGINAL_SHA)
 print("Patched SHA-256:",digest(patched))
 print("Read-only check; game unchanged")
 return True

def apply(root:Path,backups:Path):
 stopped();source,backup,mp=paths(root,backups)
 previous=read_manifest(mp)
 if previous:
  if previous.get("root")!=str(root):raise ValueError("Previous backup belongs to another game")
  if previous.get("state")=="installed" and disk_sha(source)==previous["patched_sha256"]:
   print("Already installed");return
  if previous.get("state")!="restored":
   raise ValueError("Unresolved prior install; restore before reapplying")
 original=source.read_bytes()
 patched=build(original)
 backups.mkdir(parents=True,exist_ok=True)
 if backup.exists():
  if disk_sha(backup)!=ORIGINAL_SHA:raise ValueError("Unexpected backup contents")
 else:atomic(backup,original)
 if disk_sha(backup)!=ORIGINAL_SHA:raise ValueError("Failed source backup verification")
 info={"version":120,"root":str(root),"state":"prepared","backup":str(backup),
       "original_sha256":ORIGINAL_SHA,"patched_sha256":digest(patched)}
 write_manifest(mp,info)
 stopped()
 if disk_sha(source)!=ORIGINAL_SHA:raise ValueError("Source changed after backup")
 info["state"]="installing";write_manifest(mp,info)
 atomic(source,patched)
 if disk_sha(source)!=digest(patched):
  raise RuntimeError("Post-patch checksum mismatch. Run --restore.")
 info["state"]="installed";write_manifest(mp,info)
 print("SUCCESS v120 installed. Keep backup; test after next game launch.")

def restore(root:Path,backups:Path):
 stopped();source,backup,mp=paths(root,backups)
 info=read_manifest(mp)
 if not info or info.get("version")!=120 or info.get("root")!=str(root):
  raise ValueError("Matching v120 backup manifest not found")
 if not backup.is_file() or disk_sha(backup)!=info["original_sha256"]:
  raise ValueError("Original localization backup invalid")
 current=disk_sha(source)
 if current not in (info["original_sha256"],info["patched_sha256"]):
  raise ValueError("CHT file has unrelated modifications; refusing overwrite")
 if current!=info["original_sha256"]:atomic(source,backup.read_bytes())
 if disk_sha(source)!=info["original_sha256"]:
  raise RuntimeError("Restore verification failed")
 info["state"]="restored";write_manifest(mp,info)
 print("RESTORED original Standard Heroine text and backup preserved")

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--game-dir",type=Path,default=ROOT)
 p.add_argument("--backup-dir",type=Path,default=Path(__file__).resolve().parent/"NZQQ_v120_Backups")
 opt=p.add_mutually_exclusive_group()
 opt.add_argument("--scan",action="store_true")
 opt.add_argument("--apply",action="store_true")
 opt.add_argument("--restore",action="store_true")
 a=p.parse_args()
 try:
  root=a.game_dir.resolve();backups=a.backup_dir.resolve()
  if a.apply:apply(root,backups)
  elif a.restore:restore(root,backups)
  else:scan(root,backups)
 except (OSError,ValueError,RuntimeError) as e:
  print("ERROR:",e,file=sys.stderr);sys.exit(1)
if __name__=="__main__":main()
