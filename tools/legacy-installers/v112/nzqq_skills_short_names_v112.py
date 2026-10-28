#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v112 OPTIONAL Skills long-name fix (shared item catalog).

This is not a Skills-only UI patch. It shortens ItemChineseName values in the
encrypted DefaultItemLibrary.ini, so affected names can also change in inventory
and other displays. It does not repair Slots layout or the Chinese tab bar.

Commands:
  python nzqq_skills_short_names_v112.py --scan
  python nzqq_skills_short_names_v112.py --apply    # EXIT TGame.exe FIRST
  python nzqq_skills_short_names_v112.py --restore  # EXIT TGame.exe FIRST

Python 3.10+ and cryptography required. Backups remain outside TGame.
Only the exact SHA-256 audited original can be patched.
"""
from __future__ import annotations
import argparse,csv,hashlib,json,os,re,struct,subprocess,sys,tempfile,zlib
from pathlib import Path
from cryptography.hazmat.primitives.ciphers import Cipher,algorithms,modes

ROOT=Path(r"D:\WeGame\逆战(30)\TGame")
REL=Path("Config/DefaultItemLibrary.ini")
ORIGINAL_SHA="c593e41b4f7b8c0ff1c9267b0ea6614847524c52e4b82b5b02b247885b45e406"
ORIGINAL_SIZE=1333588
KEY=b"TGAMEINIFILESKEY"
MAGIC=b"\xF4"*4
MANIFEST="nzqq_v112_skills_name_backup_manifest.json"
# Old name, new compact label, exact expected number of ItemChineseName fields
REPLACEMENTS=[
 ("All Evils Return to Their Origin","Evil Returns",1),
 ("Transforming Heroine Sarah","Heroine Sarah",1),
 ("Transforming Heroine Rita","Heroine Rita",1),
 ("Transforming Heroine Ciri","Heroine Ciri",1),
 ("Dragon Princess - Empress of Judgment","Dragon Empress",2),
 ("Transforming Heroine - Blasphemous Angel","Blasphemous Angel",1),
 ("Transforming Heroine - Longxi","Heroine Longxi",1),
 ("Transforming Heroine - Lingyu","Heroine Lingyu",1),
 ("Transforming Heroine - Loving Angel","Loving Angel",1),
 ("Transforming Heroine - Fallen Angel","Fallen Angel",1),
 ("Transforming Heroine - Radiant Night Angel","Radiant Night",1),
 ("Transforming Heroine - Lingshuang","Heroine Lingshuang",1),
 ("Transforming Heroine - Wangshu","Heroine Wangshu",1),
 ("Transforming Heroine - Liying","Heroine Liying",1),
 ("Transforming Heroine - Yingxuan","Heroine Yingxuan",1),
 ("Transform into a Hero","Hero Form",2),
 ("Female Hero Transformation (Advanced)","Heroine (Adv.)",1),
]

def sha(data:bytes)->str:return hashlib.sha256(data).hexdigest()
def disk_sha(path:Path)->str:
 h=hashlib.sha256()
 with path.open("rb") as f:
  for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
 return h.hexdigest()
def unpack_f4(ciphertext:bytes)->bytes:
 if ciphertext[:4]!=MAGIC or (len(ciphertext)-4)%16:
  raise ValueError("Not a supported F4-encrypted config file")
 dec=Cipher(algorithms.AES(KEY),modes.ECB()).decryptor()
 plain=dec.update(ciphertext[4:])+dec.finalize()
 size=struct.unpack_from("<I",plain)[0]
 if not 0<size<50_000_000:raise ValueError("Invalid decompressed length")
 z=zlib.decompressobj()
 payload=z.decompress(plain[4:],size+1)+z.flush()
 if not z.eof or len(payload)!=size:raise ValueError("Invalid F4 zlib body")
 return payload
def pack_f4(payload:bytes)->bytes:
 zipped=struct.pack("<I",len(payload))+zlib.compress(payload)
 zipped+=b"\x00"*((-len(zipped))%16)
 enc=Cipher(algorithms.AES(KEY),modes.ECB()).encryptor()
 return MAGIC+enc.update(zipped)+enc.finalize()
def build(source:bytes,original_sha:str|None=None,expected_size:int|None=None):
 if original_sha is None:original_sha=ORIGINAL_SHA
 if expected_size is None:expected_size=ORIGINAL_SIZE
 if len(source)!=expected_size or sha(source)!=original_sha:
  raise ValueError("Unknown DefaultItemLibrary.ini version. Source SHA-256/size differs.")
 clear=unpack_f4(source)
 patched=clear
 count=0
 for original,compact,expected in REPLACEMENTS:
  old=original.encode("ascii")
  new=compact.encode("ascii")
  pattern=rb'(\bItemChineseName\s*=\s*")'+re.escape(old)+rb'(")'
  def rewrite(match):
   return match.group(1)+new+match.group(2)
  patched,matches=re.subn(pattern,rewrite,patched)
  if matches!=expected:
   raise ValueError(f"Expected {expected} ItemChineseName matches for {original!r}; got {matches}")
  count+=matches
 if patched==clear:raise ValueError("No changes to the decrypted catalog")
 output=pack_f4(patched)
 if unpack_f4(output)!=patched:raise ValueError("F4 re-encryption self-check failed")
 return output,count
def stopped():
 if os.name!="nt":raise RuntimeError("Windows process check required")
 try:
  p=subprocess.run(["tasklist","/FI","IMAGENAME eq TGame.exe","/FO","CSV","/NH"],
                   capture_output=True,text=True,encoding="utf-8",errors="replace",
                   timeout=20,check=True)
 except Exception as exc:raise RuntimeError("Cannot verify TGame.exe is closed") from exc
 if any(r and r[0].lower()=="tgame.exe" for r in csv.reader(p.stdout.splitlines())):
  raise RuntimeError("TGame.exe is running. Exit the game completely first.")
def atomic_write(path:Path,blob:bytes):
 path.parent.mkdir(parents=True,exist_ok=True)
 fd,tmp=tempfile.mkstemp(prefix=".nzqq_v112_",suffix=".tmp",dir=path.parent)
 try:
  with os.fdopen(fd,"wb") as f:
   f.write(blob);f.flush();os.fsync(f.fileno())
  os.replace(tmp,path)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
def manifest_path(backup:Path)->Path:return backup/MANIFEST
def get_manifest(backup:Path):
 path=manifest_path(backup)
 return json.loads(path.read_text("utf-8")) if path.is_file() else None
def write_manifest(backup:Path,m:dict):
 atomic_write(manifest_path(backup),(json.dumps(m,indent=2)+"\n").encode())
def check_folder(root:Path,backups:Path):
 if not root.is_dir():raise ValueError("Game folder not found: "+str(root))
 if root==backups or root in backups.parents:
  raise ValueError("Backup directory cannot be inside the game")
def scan(root:Path,backup:Path):
 path=root/REL
 if not path.is_file():raise ValueError("Missing source: "+str(path))
 manifest=get_manifest(backup)
 digest=disk_sha(path)
 if manifest and manifest.get("root")==str(root) and digest==manifest.get("patched_sha256"):
  print("[INSTALLED] v112 Skills-name catalog patch",manifest["changed_fields"],"fields")
  return True
 output,n=build(path.read_bytes())
 print(f"[READY] {n} long-name item fields, {len(REPLACEMENTS)} distinct names")
 print("Source:",path)
 print("Encrypted output SHA-256:",sha(output))
 print("Other inventory names may change too; six Chinese tabs and layout are NOT fixed.")
 print("No files modified.")
 return True
def apply(root:Path,backup:Path):
 stopped();check_folder(root,backup)
 existing=get_manifest(backup)
 if existing and existing.get("state")=="installed":
  if existing.get("root")==str(root) and disk_sha(root/REL)==existing.get("patched_sha256"):
   print("[INSTALLED] Already applied");return
  raise ValueError("Unresolved existing v112 patch: restore before applying again")
 if existing and existing.get("state")!="restored":
  raise ValueError("Unresolved backup manifest")
 src=root/REL
 original=src.read_bytes()
 new,n=build(original)
 backup.mkdir(parents=True,exist_ok=True)
 copy=backup/"DefaultItemLibrary.ini.v112.original"
 if copy.exists():
  if disk_sha(copy)!=ORIGINAL_SHA:raise ValueError("Existing backup is not the verified original")
 else:
  atomic_write(copy,original)
 if disk_sha(copy)!=ORIGINAL_SHA:raise ValueError("Backup hash check failed")
 info={"version":112,"root":str(root),"original_sha256":ORIGINAL_SHA,"patched_sha256":sha(new),
       "backup":str(copy),"changed_fields":n,"state":"prepared"}
 write_manifest(backup,info)
 if disk_sha(src)!=ORIGINAL_SHA:raise ValueError("Source changed after backup")
 info["state"]="installing";write_manifest(backup,info)
 atomic_write(src,new)
 if disk_sha(src)!=sha(new):raise RuntimeError("Installed hash mismatch; run --restore")
 info["state"]="installed";write_manifest(backup,info)
 print("[INSTALLED] v112 Skills names. Restart the game to inspect.")
 print("Reminder: names are shared and may also change in other screens.")
def restore(root:Path,backup:Path):
 stopped()
 info=get_manifest(backup)
 if not info or info.get("version")!=112 or info.get("root")!=str(root):
  raise ValueError("No matching v112 backup manifest")
 src=root/REL
 original=Path(info["backup"])
 if not original.is_file() or disk_sha(original)!=info["original_sha256"]:
  raise ValueError("Cannot verify original catalog backup")
 current=disk_sha(src)
 if current not in (info["original_sha256"],info["patched_sha256"]):
  raise ValueError("Catalog modified by another installer; refusing to overwrite")
 if current!=info["original_sha256"]:atomic_write(src,original.read_bytes())
 if disk_sha(src)!=info["original_sha256"]:raise RuntimeError("Restore verification failed")
 info["state"]="restored";write_manifest(backup,info)
 print("[RESTORED] Original DefaultItemLibrary.ini verified. Backups retained.")
def main():
 p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
 p.add_argument("--game-dir",type=Path,default=ROOT)
 p.add_argument("--backup-dir",type=Path,default=Path(__file__).resolve().parent/"NZQQ_v112_Backups")
 a=p.add_mutually_exclusive_group()
 a.add_argument("--scan",action="store_true")
 a.add_argument("--apply",action="store_true")
 a.add_argument("--restore",action="store_true")
 args=p.parse_args()
 root=args.game_dir.resolve();backup=args.backup_dir.resolve()
 try:
  check_folder(root,backup)
  if args.apply:apply(root,backup)
  elif args.restore:restore(root,backup)
  else:scan(root,backup)
 except (ValueError,RuntimeError,OSError) as e:
  print("ERROR:",e,file=sys.stderr);sys.exit(1)
if __name__=="__main__":main()
