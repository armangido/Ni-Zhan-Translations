#!/usr/bin/env python3
# -*- coding:utf-8 -*-
r"""NZQQ v121: install v119 and v120 together, BEFORE a single game login.

Read-only --scan checks both exact post-v108/v112 source versions.
--apply and --restore require TGame.exe fully stopped.
This script does not directly edit game files. It invokes the already
source-hash-guarded v119 UI and v120 CHT localization installers, each
with its own separate full backup and SHA-256 restore.
v108, v111 and v112 remain installed and untouched.

If restore is ever needed: v121 --restore before restoring v108.
"""
from __future__ import annotations
import argparse,csv,json,os,subprocess,sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=Path(r"D:\WeGame\逆战(30)\TGame")
PATCHES=(
 ("v119","nzqq_ui_fit_patch_v119.py","NZQQ_v119_Backups","nzqq_v119_backup_manifest.json"),
 ("v120","nzqq_skill_standard_hero_v120.py","NZQQ_v120_Backups","nzqq_v120_heroine_std_backup_manifest.json")
)

def locate(number:str,name:str)->Path:
 choices=(HERE/name,HERE.parent/number/name,HERE.parent/"tools"/"legacy-installers"/number/name)
 for p in choices:
  if p.is_file():return p.resolve()
 raise RuntimeError(f"Cannot find {name}. Place v119 and v120 installers alongside this batch file.")

def entries()->dict:
 result={}
 for number,name,folder,manifest in PATCHES:
  script=locate(number,name)
  backups=script.parent/folder
  result[number]={"script":script,"backups":backups,"manifest":backups/manifest}
 return result

def read_state(entry:dict)->str:
 p=entry["manifest"]
 if not p.exists():return "not installed"
 try:
  info=json.loads(p.read_text(encoding="utf8"))
  return str(info.get("state","unknown"))
 except (OSError,ValueError):return "unreadable manifest"

def running()->bool:
 if os.name!="nt":raise RuntimeError("Windows process verification required")
 try:
  p=subprocess.run(["tasklist","/FI","IMAGENAME eq TGame.exe","/FO","CSV","/NH"],
                   capture_output=True,text=True,encoding="utf8",
                   errors="replace",check=True,timeout=20)
 except (OSError,subprocess.CalledProcessError,subprocess.TimeoutExpired) as exc:
  raise RuntimeError("Cannot verify whether TGame.exe is running") from exc
 return any(row and row[0].strip().lower()=="tgame.exe" for row in csv.reader(p.stdout.splitlines()))

def stopped():
 if running():raise RuntimeError("Exit TGame.exe completely before applying/restoring")

def run_patch(name:str,entry:dict,game:Path,action:str):
 cmd=[sys.executable,str(entry["script"]),f"--{action}",
      "--game-dir",str(game),"--backup-dir",str(entry["backups"])]
 print("\n>>>",name,action,flush=True)
 r=subprocess.run(cmd,check=False)
 if r.returncode:
  raise RuntimeError(f"{name} {action} failed with exit code {r.returncode}")

def scan(game:Path,items:dict):
 print("READ-ONLY: checking both post-v108/v112 patch sources",flush=True)
 for number in ("v119","v120"):
  run_patch(number,items[number],game,"scan")
 print("\nBoth source scans passed. No game files changed by this batch.",flush=True)

def apply(game:Path,items:dict):
 stopped()
 for number,e in items.items():
  state=read_state(e)
  if state not in ("not installed","restored"):
   raise RuntimeError(f"{number} prior installation is {state!r}. Resolve it first.")
 # All sources must validate BEFORE either script touches any game file.
 scan(game,items)
 attempted=[]
 try:
  for number in ("v119","v120"):
   stopped()
   attempted.append(number)
   run_patch(number,items[number],game,"apply")
   if read_state(items[number])!="installed":
    raise RuntimeError(f"{number} did not leave an installed manifest")
  print("\nSUCCESS: v119+v120 staged for ONE game startup.",flush=True)
  print("v108, v111 and v112 remain untouched. Keep v119/v120 backups.",flush=True)
 except Exception:
  print("\nBATCH FAILED. Trying hash-guarded rollback of newly attempted patches.",flush=True)
  failed=[]
  for number in reversed(attempted):
   e=items[number]
   if not e["manifest"].is_file():continue
   try:
    stopped();run_patch(number,e,game,"restore")
   except Exception as exc:failed.append((number,str(exc)))
  if failed:print("WARNING: incomplete rollback; inspect backups:",failed,file=sys.stderr)
  raise

def restore(game:Path,items:dict):
 stopped()
 for number in ("v120","v119"):
  e=items[number]
  if read_state(e) in ("not installed","restored"):
   print(f"[SKIP] {number}: {read_state(e)}",flush=True)
   continue
  run_patch(number,e,game,"restore")
 print("v119 and v120 restored; existing v108/v111/v112 patches untouched.",flush=True)

def status(game:Path,items:dict):
 print("TGame.exe running:",running())
 for number,e in items.items():
  print(number,read_state(e),e["script"])

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--game-dir",type=Path,default=ROOT)
 opt=p.add_mutually_exclusive_group()
 opt.add_argument("--scan",action="store_true")
 opt.add_argument("--apply",action="store_true")
 opt.add_argument("--restore",action="store_true")
 opt.add_argument("--status",action="store_true")
 args=p.parse_args()
 try:
  game=args.game_dir.resolve()
  if not game.is_dir():raise RuntimeError("Game directory does not exist: "+str(game))
  items=entries()
  if args.apply:apply(game,items)
  elif args.restore:restore(game,items)
  elif args.status:status(game,items)
  else:scan(game,items)
 except (RuntimeError,OSError,ValueError) as exc:
  print("ERROR:",exc,file=sys.stderr);sys.exit(1)
if __name__=="__main__":main()
