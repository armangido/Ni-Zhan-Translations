#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""v128: optional one-login batch for prepared v122 + v127 translations.

- v122 fixes ItemChineseName 101870 -> Heroine (Std.) (post-v112 catalog).
- v127 translates 100 shared RankName values (provisional English).

This orchestrator never writes game files itself: it invokes the separate
SHA-guarded, reversible v122 and v127 installers.

Default --scan is read-only with Ni Zhan running.
--apply and --restore require fully exiting TGame.exe.
Both sources are validated before either is installed.
Existing v108, v111, v112, v119, v120 are not touched.
Keep NZQQ_v122_Backups and NZQQ_v127_Backups.
Restore v127 and v122 before restoring upstream v112, if ever needed.

Rank names are PROVISIONAL and can affect other screens that share RankName.
Neither patch repairs rank-chart 'undefined' tabs, text layout, or artwork.
"""
from __future__ import annotations
import argparse,csv,json,os,subprocess,sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=Path(r"D:\WeGame\逆战(30)\TGame")
PATCHES=(
 ("v122","nzqq_skills_standard_hero_item_v122.py","NZQQ_v122_Backups","nzqq_v122_heroine_item_name_manifest.json"),
 ("v127","nzqq_rank_names_optional_v127.py","NZQQ_v127_Backups","nzqq_v127_rank_catalog_manifest.json"),
)

def find_file(version:str,basename:str)->Path:
 candidates=(HERE/basename,HERE.parent/version/basename,
             HERE.parent/"tools"/"legacy-installers"/version/basename)
 for p in candidates:
  if p.is_file():return p.resolve()
 raise RuntimeError(f"Missing {basename}. Place v122 and v127 files alongside this batch.")

def entries()->dict:
 return {version:{"script":(path:=find_file(version,filename)),
                  "backups":(bdir:=path.parent/backup_name),
                  "manifest":bdir/manifest_name}
         for version,filename,backup_name,manifest_name in PATCHES}

def state(entry:dict)->str:
 p=entry["manifest"]
 if not p.is_file():return "absent"
 try:
  j=json.loads(p.read_text(encoding="utf8"))
  return str(j.get("state","unknown"))
 except (OSError,ValueError):return "invalid manifest"

def game_running()->bool:
 if os.name!="nt":raise RuntimeError("Process guard requires Windows")
 try:
  p=subprocess.run(["tasklist","/FI","IMAGENAME eq TGame.exe","/FO","CSV","/NH"],
       text=True,capture_output=True,encoding="utf8",errors="replace",timeout=20,check=True)
 except (OSError,subprocess.CalledProcessError,subprocess.TimeoutExpired) as exc:
  raise RuntimeError("Cannot safely check TGame.exe status") from exc
 return any(row and row[0].strip().lower()=="tgame.exe" for row in csv.reader(p.stdout.splitlines()))

def stopped():
 if game_running():raise RuntimeError("TGame.exe still running. Exit Ni Zhan before apply/restore.")

def child_run(ver:str,entry:dict,game:Path,command:str):
 args=[sys.executable,str(entry["script"]),f"--{command}","--game-dir",str(game),
       "--backup-dir",str(entry["backups"])]
 print(f"\n>>> {ver} --{command}",flush=True)
 r=subprocess.run(args,check=False)
 if r.returncode:raise RuntimeError(f"{ver} --{command} failed (exit code {r.returncode})")

def status(game:Path,entries:dict):
 print("Ni Zhan process running:",game_running())
 for ver,item in entries.items():
  print(f"{ver}: {state(item)}, source={item['script']}")

def scan(game:Path,items:dict):
 print("READ ONLY: both exact original source guards must pass.",flush=True)
 for version in ("v122","v127"):
  child_run(version,items[version],game,"scan")
 print("\nBoth candidates passed --scan; installed client was not changed.",flush=True)

def apply(game:Path,items:dict):
 stopped()
 old={version:state(item) for version,item in items.items()}
 if all(st=="installed" for st in old.values()):
  print("Both patches have installed manifests. Run --scan to verify file hashes.")
  scan(game,items)
  return
 for version,st in old.items():
  if st not in ("absent","restored"):
   raise RuntimeError(f"{version} is {st!r}; resolve partial/conflicting manifest first.")
 # Preflight both before writing a single game asset.
 scan(game,items)
 attempted=[]
 try:
  for version in ("v122","v127"):
   stopped()
   attempted.append(version)
   child_run(version,items[version],game,"apply")
   if state(items[version])!="installed":
    raise RuntimeError(f"{version} failed to complete installed manifest")
  print("\nSUCCESS: v122 + v127 installed. Launch game once for QA.",flush=True)
  print("Rank translations are provisional. Preserve both backups.",flush=True)
 except Exception:
  print("Batch failure: attempting guarded rollback of newly attempted versions.",flush=True)
  failed=[]
  for version in reversed(attempted):
   item=items[version]
   if not item["manifest"].is_file():continue
   try:
    stopped()
    child_run(version,item,game,"restore")
   except Exception as exc:failed.append((version,str(exc)))
  if failed:print("WARNING incomplete rollback:",failed,file=sys.stderr)
  raise

def restore(game:Path,items:dict):
 stopped()
 for version in ("v127","v122"):
  entry=items[version]
  if state(entry) in ("absent","restored"):
   print(f"[SKIP] {version}: {state(entry)}")
   continue
  child_run(version,entry,game,"restore")
 print("Both new patches restored; preexisting patches remain installed.",flush=True)

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--game-dir",type=Path,default=ROOT)
 option=p.add_mutually_exclusive_group()
 option.add_argument("--scan",action="store_true")
 option.add_argument("--apply",action="store_true")
 option.add_argument("--restore",action="store_true")
 option.add_argument("--status",action="store_true")
 a=p.parse_args()
 try:
  game=a.game_dir.resolve()
  if not game.is_dir():raise RuntimeError("Game folder not found")
  items=entries()
  if a.apply:apply(game,items)
  elif a.restore:restore(game,items)
  elif a.status:status(game,items)
  else:scan(game,items)
 except (OSError,ValueError,RuntimeError) as e:
  print("ERROR:",e,file=sys.stderr);sys.exit(1)
if __name__=="__main__":main()
