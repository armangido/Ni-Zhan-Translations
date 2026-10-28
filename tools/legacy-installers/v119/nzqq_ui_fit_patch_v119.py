#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""NZQQ v119: guarded, reversible post-v108 UI fit fixes (experimental).

Default --scan is read-only, works with TGame running.
--apply/--restore require exiting TGame.exe completely first.

Only patches the source-verified post-v108 UI package state. Makes full
separate original-to-v119 backups outside the game. Never modifies v108 backups,
v111 Armory script, v112 item names, or encrypted configuration catalog.

IMPORTANT: if v119 is installed, use this script --restore BEFORE v108 --restore.
v108 cannot recognize further edited UPKs until v119 is reverted.
No GFX art or font/layout geometry is modified by this patch.
"""
from __future__ import annotations
import argparse,csv,hashlib,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path

VERSION=119
ROOT=Path(r"D:\WeGame\逆战(30)\TGame")
FOLDER=Path("CookedPC")/"UI"
MANIFEST="nzqq_v119_backup_manifest.json"

# byte offset, exact post-v108 current text, replacement, proof of field identity
PACKAGES={
 "TGUI_Movies_NewUI.upk":{
  "size":203473453,
  "sha256":"2d42557770545d125b8d7518e7d366a5c34ba882b7c80a099e56f3e3e9aa17b6",
  "edits":[
   (2658093,"Talent Gear ","Talents","label"),
   (2658317,"Mutant Setup","Mutants","label"),
   (37284023,"Ranked Stats   ","Rank Stats","label"),
   (37284457,"New Ranked  ","New Rank","label"),
   (37284243,"Versus Mode ","Versus","label"),
   (37432491,"Hide Clan Name    ","Hide Clan","label"),
   (37433527,"Show Match Privacy      ","Match Privacy","label"),
   (37433030,"显示天梯赛等级 (取代军衔等级)","Ranked Lv.","label"),
   (1732421,"RANK RANK","Rank Info","html"),
   (37171437,"胜率","Win %","field"),
   (37224954,"胜率","Win %","field"),
  ]},
 "TGUI_Movies_NewUI_Two.upk":{
  "size":105570169,
  "sha256":"840095fa5f1037c06c6247f56c253f8b56a6f72c8538fee42cbfc87ea0325be4",
  "edits":[
   (1412481,"Talent Gear ","Talents","label"),
   (1412705,"Mutant Setup","Mutants","label"),
   (7025898,"Hide Clan Name    ","Hide Clan","label"),
  ]},
 "TGUI_Movies_NewUI_Mark.upk":{
  "size":30351504,
  "sha256":"d08fc7150b64e24872ba14a17f180068d5759bc7686638c082b0b4da8cb94187",
  "edits":[
   (469735,"How to Play ","Help","field"),
   (469841,"Imprint XP  ","Growth","label"),
   (470538,"Epic Gallery","Epic","label"),
   (470887,"Weapon Dye  ","Dye","label"),
   (471236,"Imprint Aura","Auras","label"),
  ]},
}

def digest(data:bytes|bytearray)->str:
 return hashlib.sha256(data).hexdigest()

def file_sha(path:Path)->str:
 h=hashlib.sha256()
 with path.open("rb") as f:
  for data in iter(lambda:f.read(4*1024*1024),b""):h.update(data)
 return h.hexdigest()

def assert_folder(root:Path,backups:Path):
 if not root.is_dir():raise ValueError(f"Game folder not found: {root}")
 if backups==root or root in backups.parents:
  raise ValueError("Backup directory must be outside TGame")

def build(data:bytes,spec:dict)->tuple[bytes,str]:
 if len(data)!=spec["size"] or digest(data)!=spec["sha256"]:
  raise ValueError("Installed source is not the exact audited post-v108 package")
 result=bytearray(data);spans=[]
 for off,old,new,guard in spec["edits"]:
  expected=old.encode("utf-8")
  replacement=new.encode("ascii")
  end=off+len(expected)
  if len(replacement)>len(expected):
   raise ValueError(f"Too long: {old!r} to {new!r}")
  if data[off:end]!=expected:
   raise ValueError(f"Unexpected text at byte offset {off}: {old!r}")
  if end>=len(data) or data[end:end+1]!=b"\x00":
   if guard!="html":
    raise ValueError(f"Field NUL sentinel missing at offset {off}")
  before=data[max(0,off-125):off]
  after=data[end:end+8]
  if guard=="label" and b"labelID\x00" not in before:
   raise ValueError(f"Scaleform labelID anchor missing at {off}")
  if guard=="html" and not (before.endswith(b"<b>") and after.startswith(b"</b>")):
   raise ValueError(f"HTML bold anchors missing at {off}")
  if guard not in ("label","field","html"):
   raise ValueError(f"Unknown guard type: {guard}")
  if any(off<b and end>a for a,b in spans):
   raise ValueError("Overlapping patches")
  spans.append((off,end))
  result[off:end]=replacement.ljust(len(expected),b" ")
 if len(result)!=len(data):raise AssertionError("UPK length changed")
 return bytes(result),digest(result)

def game_running()->bool:
 if os.name!="nt":raise RuntimeError("Process safety check requires Windows")
 try:
  p=subprocess.run(["tasklist","/FI","IMAGENAME eq TGame.exe","/FO","CSV","/NH"],
     capture_output=True,encoding="utf8",errors="replace",text=True,timeout=20,check=True)
 except (OSError,subprocess.CalledProcessError,subprocess.TimeoutExpired) as exc:
  raise RuntimeError("Could not verify TGame.exe process status") from exc
 return any(row and row[0].strip().lower()=="tgame.exe"
            for row in csv.reader(p.stdout.splitlines()))

def stopped():
 if game_running():raise RuntimeError("TGame.exe is running: close the game before apply/restore")

def atomic(path:Path,blob:bytes):
 path.parent.mkdir(parents=True,exist_ok=True)
 fd,tmp=tempfile.mkstemp(prefix=".nzqq_v119_",suffix=".tmp",dir=path.parent)
 try:
  with os.fdopen(fd,"wb") as f:
   f.write(blob);f.flush();os.fsync(f.fileno())
  os.replace(tmp,path)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)

def backup_path(bdir:Path,name:str)->Path:
 return bdir/(name+".v119.prepatch")

def read_manifest(bdir:Path)->dict|None:
 p=bdir/MANIFEST
 return json.loads(p.read_text(encoding="utf8")) if p.is_file() else None

def manifest_write(bdir:Path,d:dict):
 atomic(bdir/MANIFEST,(json.dumps(d,indent=2)+"\n").encode("utf8"))

def scan(root:Path,bdir:Path)->bool:
 print("NZQQ v119 post-v108 read-only scan. No installed files modified.",flush=True)
 old=read_manifest(bdir)
 ok=True
 for name,spec in PACKAGES.items():
  p=root/FOLDER/name
  try:
   if old and old.get("game_dir")==str(root) and name in old.get("files",{}):
    info=old["files"][name]
    if file_sha(p)==info.get("patched_sha256"):
     print(f"[INSTALLED] {name}: {len(spec['edits'])} edits",flush=True)
     continue
   blob=p.read_bytes()
   _,result_sha=build(blob,spec)
   print(f"[READY] {name}: {len(spec['edits'])} guarded edits, output hash {result_sha[:16]}",flush=True)
  except (OSError,ValueError) as exc:
   ok=False;print(f"[BLOCKED] {name}: {exc}",flush=True)
 return ok

def preflight_backup_space(root:Path,bdir:Path):
 size=sum(int(x["size"]) for x in PACKAGES.values())
 # Source drive requires room for largest atomic temp; backup drive full originals.
 if shutil.disk_usage(root).free < max(x["size"] for x in PACKAGES.values())+120_000_000:
  raise RuntimeError("Insufficient game drive space for safe atomic replacement")
 bdir.parent.mkdir(parents=True,exist_ok=True)
 if shutil.disk_usage(bdir.parent).free < size+120_000_000:
  raise RuntimeError("Insufficient backup drive space for three complete originals")

def apply(root:Path,bdir:Path):
 stopped();assert_folder(root,bdir)
 old=read_manifest(bdir)
 if old:
  if old.get("game_dir")!=str(root):
   raise ValueError("Existing backup belongs to another client")
  if old.get("state")=="installed" and all(file_sha(root/FOLDER/n)==x["patched_sha256"] for n,x in old.get("files",{}).items()) and set(old.get("files",{}))==set(PACKAGES):
   print("Already installed; nothing changed.");return
  if old.get("state")!="restored":
   raise ValueError("Unresolved v119 installation manifest; restore first")
 if not scan(root,bdir):raise ValueError("Preflight failed; no game files changed")
 preflight_backup_space(root,bdir)
 bdir.mkdir(parents=True,exist_ok=True)
 receipt={"version":119,"game_dir":str(root),"state":"prepared","files":{}}
 # Verify all backup copies before writing a single game package.
 for name,spec in PACKAGES.items():
  source=root/FOLDER/name
  backup=backup_path(bdir,name)
  current=source.read_bytes()
  _,target_sha=build(current,spec)
  if backup.exists():
   if file_sha(backup)!=spec["sha256"]:raise ValueError(f"Foreign backup present: {backup}")
  else:atomic(backup,current)
  if file_sha(backup)!=spec["sha256"]:raise ValueError(f"Bad backup for {name}")
  receipt["files"][name]={"original_sha256":spec["sha256"],"patched_sha256":target_sha,
                          "backup":str(backup),"edit_count":len(spec["edits"])}
  manifest_write(bdir,receipt)
 receipt["state"]="installing";manifest_write(bdir,receipt)
 for name,spec in PACKAGES.items():
  stopped()
  source=root/FOLDER/name
  raw=source.read_bytes()
  patched,new_sha=build(raw,spec)
  if new_sha!=receipt["files"][name]["patched_sha256"]:
   raise RuntimeError("Patch hash changed during installation")
  atomic(source,patched)
  if file_sha(source)!=new_sha:
   raise RuntimeError(f"Post-write verification failed for {name}; run --restore")
  print("PATCHED",name,flush=True)
 receipt["state"]="installed";manifest_write(bdir,receipt)
 print("SUCCESS: v119 short-text UI patch installed, v108/v111/v112 preserved.",flush=True)
 print("Close any subsequent game session before --restore; restore v119 before v108.",flush=True)

def restore(root:Path,bdir:Path):
 stopped();assert_folder(root,bdir)
 receipt=read_manifest(bdir)
 if not receipt or receipt.get("version")!=119 or receipt.get("game_dir")!=str(root):
  raise ValueError("Matching v119 backup manifest not found")
 if set(receipt["files"])!=set(PACKAGES):
  raise ValueError("Incomplete manifest; inspect original backups manually")
 for name,info in receipt["files"].items():
  bk=backup_path(bdir,name);src=root/FOLDER/name
  if not bk.is_file() or file_sha(bk)!=info["original_sha256"]:
   raise ValueError(f"Invalid backup for {name}")
  if file_sha(src) not in (info["original_sha256"],info["patched_sha256"]):
   raise ValueError(f"Unknown external changes in {name}; refusing to restore anything")
 for name,info in receipt["files"].items():
  src=root/FOLDER/name
  if file_sha(src)!=info["original_sha256"]:
   atomic(src,backup_path(bdir,name).read_bytes())
  if file_sha(src)!=info["original_sha256"]:
   raise RuntimeError(f"Restore verification failed: {name}")
  print("RESTORED",name,flush=True)
 receipt["state"]="restored";manifest_write(bdir,receipt)
 print("All v119 files restored to post-v108 source hashes; original v108 still installed.",flush=True)

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--game-dir",type=Path,default=ROOT)
 p.add_argument("--backup-dir",type=Path,default=Path(__file__).resolve().parent/"NZQQ_v119_Backups")
 acts=p.add_mutually_exclusive_group()
 acts.add_argument("--scan",action="store_true")
 acts.add_argument("--apply",action="store_true")
 acts.add_argument("--restore",action="store_true")
 args=p.parse_args();root=args.game_dir.resolve();backups=args.backup_dir.resolve()
 try:
  assert_folder(root,backups)
  if args.apply:apply(root,backups)
  elif args.restore:restore(root,backups)
  elif not scan(root,backups):sys.exit(2)
 except (RuntimeError,ValueError,OSError) as exc:
  print("ERROR:",exc,file=sys.stderr);sys.exit(1)
if __name__=="__main__":main()
