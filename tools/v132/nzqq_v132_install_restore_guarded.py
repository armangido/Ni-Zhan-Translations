"""v132 closed-game guarded installer/restore for TWO pinned files.

IMPORTANT: DO NOT RUN --install before user approval and client closed.
This script is intentionally only prepared and preflight-tested in v132 PR #35.
Both packages must match full SHA-256 guards. Restores both independently
back to original bytes; does not modify v127 rank catalog or older backups.
"""
from pathlib import Path
from hashlib import sha256
import argparse,csv,io,json,os,shutil,subprocess,time
if not __debug__:raise RuntimeError("Python -O disables safety checks")
BASE=Path(r"C:\Users\Admin\Downloads")
WORK=BASE/"NZQQ_v132_Prep_Friends_Inspection"
BACKUPS=BASE/"NZQQ_v132_Backups"
MANIFEST=BACKUPS/"v132_install_manifest.json"
GAME=next(p for p in Path("D:/WeGame").iterdir() if p.is_dir() and p.name.endswith("(30)"))/"TGame"
UI_BASE_SHA="6e47ff68253e54c3758619f7c2e7167f9b53acf03a7392dce09002720a457159"
NATIVE_BASE_SHA="424caea554fee4683241da9229addea9ab93b796df065f29e4dddee5be601c9e"
UI_NEW_SHA="69b1657dcf1e3db43608669b2555133826d675a9d417d12126b347ba3819dca5"
NATIVE_NEW_SHA="9ec4dcdf75e45bb4efeb4f0838ae9ff7fa6c2bef6a0a3759d2780e7f0401cb5a"
SPECS={
 "ui":{
  "target":GAME/"CookedPC/UI/TGUI_Movies_NewUI.upk",
  "stage":WORK/"TGUI_Movies_NewUI_v132_FRIENDS_OFFLINE_CANDIDATE.upk",
  "backup":BACKUPS/"TGUI_Movies_NewUI_pre_v132.upk",
  "bytes":203473453,"old":UI_BASE_SHA,"new":UI_NEW_SHA,
  "region":(9858862,385448)
 },
 "prep":{
  "target":GAME/"CookedPC/UTGame.u",
  "stage":WORK/"UTGame_v132_SIX_PREP_TABS_OFFLINE_CANDIDATE.u",
  "backup":BACKUPS/"UTGame_pre_v132.u",
  "bytes":103963014,"old":NATIVE_BASE_SHA,"new":NATIVE_NEW_SHA,
  "region":(14862897,72)
 }
}
RANK_SHA="4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa"
GFX_NEW_SHA="b592a41b460e15bbb5b93f740ed12836ad3cef79f84b417c14d4325423042f35"
CLOSED_PREFIXES=("tgame","wegame","tgp","crossproxy","nzgame","tencentwegame")

def hash_file(path):
 h=sha256()
 with path.open("rb") as f:
  for chunk in iter(lambda:f.read(4*1024*1024),b""):h.update(chunk)
 return h.hexdigest()

def expect_file(path,n,sha):
 assert path.is_file(),f"Missing: {path}"
 assert path.stat().st_size==n,f"Unexpected length: {path}"
 found=hash_file(path)
 assert found==sha,f"Hash mismatch for {path}, got {found}"

def check_closed():
 r=subprocess.run(["tasklist.exe","/FO","CSV","/NH"],capture_output=True,text=True,errors="replace",timeout=20,check=True)
 found=[]
 for row in csv.reader(io.StringIO(r.stdout)):
  if not row:continue
  proc=row[0].lower().removesuffix(".exe")
  if any(proc.startswith(pre) for pre in CLOSED_PREFIXES):found.append(row[:2])
 assert not found,f"Game/launcher not closed: {found}"
 return True

def compare_outside_region(a,b,region):
 start,length=region
 with a.open("rb") as old,b.open("rb") as candidate:
  def equal_bytes(n):
   while n:
    block=min(n,4*1024*1024)
    if old.read(block)!=candidate.read(block):return False
    n-=block
   return True
  assert equal_bytes(start),"Unexpected changes before target region"
  a_region=old.read(length)
  b_region=candidate.read(length)
  assert a_region!=b_region
  assert equal_bytes(a.stat().st_size-start-length),"Unexpected changes after target region"
 return a_region,b_region

def preflight():
 expect_file(GAME/"Config/DefaultRankData.ini",3108,RANK_SHA)
 for name,s in SPECS.items():
  expect_file(s["target"],s["bytes"],s["old"])
  expect_file(s["stage"],s["bytes"],s["new"])
  old,new=compare_outside_region(s["target"],s["stage"],s["region"])
  assert len(old)==len(new)==s["region"][1]
  if name=="ui":
   assert sha256(new).hexdigest()==GFX_NEW_SHA
  if s["backup"].exists():expect_file(s["backup"],s["bytes"],s["old"])
  assert shutil.disk_usage(s["target"].parent).free>s["bytes"]+50_000_000
  print("PREFLIGHT",name,"original/candidate SHA and bounded region PASS")
 assert shutil.disk_usage(BASE).free>sum(s["bytes"] for s in SPECS.values())+50_000_000
 print("V127_RANK_CATALOG_UNTOUCHED; V130_UI_PRESERVED_IN_CANDIDATE")
 print("PREFLIGHT_COMPLETE_NO_WRITES")

def copy_and_validate(src,dest,sha,size):
 assert not dest.exists(),"Refusing overwrite: "+str(dest)
 try:
  with src.open("rb") as f,dest.open("xb") as w:
   shutil.copyfileobj(f,w,4*1024*1024)
   w.flush();os.fsync(w.fileno())
  shutil.copystat(src,dest)
  expect_file(dest,size,sha)
 except BaseException:
  if dest.exists():dest.unlink()
  raise

def backup_originals():
 BACKUPS.mkdir(exist_ok=True)
 for name,s in SPECS.items():
  if s["backup"].exists():
   expect_file(s["backup"],s["bytes"],s["old"])
   print("BACKUP_EXISTS_VALID",name)
   continue
  temp=BACKUPS/(s["backup"].name+".incomplete")
  assert not temp.exists(),"Stale backup temp"
  copy_and_validate(s["target"],temp,s["old"],s["bytes"])
  os.replace(temp,s["backup"])
  expect_file(s["backup"],s["bytes"],s["old"])
  print("BACKUP_CREATED_VALID",name)

def atomic_replace(src,target,expected_sha,size):
 temp=target.with_name(target.name+".v132-incomplete")
 assert not temp.exists(),"Unexpected install temp; manual review"
 check_closed()
 copy_and_validate(src,temp,expected_sha,size)
 try:
  check_closed()
  os.replace(temp,target)
  expect_file(target,size,expected_sha)
 finally:
  if temp.exists():temp.unlink()

def manifest(state):
 item={"version":132,"state":state,"utc_unix":time.time(),
 "files":{name:{"target":str(s["target"]),"backup":str(s["backup"]),
                "sha_original":s["old"],"sha_candidate":s["new"]} for name,s in SPECS.items()},
 "rank_catalog_altered":False,"v131_rebirth_altered":False}
 temp=BACKUPS/"v132_manifest.tmp"
 assert not temp.exists(),"Unresolved temp manifest"
 with temp.open("x",encoding="utf8") as f:
  json.dump(item,f,indent=2);f.flush();os.fsync(f.fileno())
 os.replace(temp,MANIFEST)

def install():
 check_closed()
 preflight()
 check_closed()
 backup_originals()
 try:
  for name in ("ui","prep"):
   s=SPECS[name]
   check_closed()
   expect_file(s["target"],s["bytes"],s["old"])
   atomic_replace(s["stage"],s["target"],s["new"],s["bytes"])
   print("INSTALLED_SHA_VERIFIED",name)
 except BaseException:
  # Best-effort recovery of any complete, verified replacement.
  # If game restarted or unknown file state, abort and retain backups.
  try:
   check_closed()
   for name in ("prep","ui"):
    s=SPECS[name]
    current=hash_file(s["target"])
    if current==s["new"]:
     atomic_replace(s["backup"],s["target"],s["old"],s["bytes"])
     print("RECOVERED_ORIGINAL",name)
    else:
     assert current==s["old"],f"Unknown {name} state; manual recovery"
  except BaseException as restoration_error:
   print("PARTIAL_INSTALL_RECOVERY_NEEDS_MANUAL_REVIEW",repr(restoration_error))
  raise
 expect_file(GAME/"Config/DefaultRankData.ini",3108,RANK_SHA)
 manifest("installed_pre_visual_QA")
 print("V132_INSTALLED_TWO_FILES_VERIFIED; GAME_WAS_CLOSED")

def restore():
 check_closed()
 for name,s in SPECS.items():
  expect_file(s["backup"],s["bytes"],s["old"])
  expect_file(s["target"],s["bytes"],s["new"])
 for name in ("prep","ui"):
  s=SPECS[name]
  check_closed()
  atomic_replace(s["backup"],s["target"],s["old"],s["bytes"])
  print("RESTORED_ORIGINAL_SHA_VERIFIED",name)
 manifest("restored")
 print("V132_ORIGINALS_RESTORED; GAME_WAS_CLOSED")

def main():
 p=argparse.ArgumentParser(description=__doc__)
 m=p.add_mutually_exclusive_group(required=True)
 m.add_argument("--preflight",action="store_true")
 m.add_argument("--install",action="store_true")
 m.add_argument("--restore",action="store_true")
 args=p.parse_args()
 if args.preflight:preflight()
 elif args.install:install()
 else:restore()

if __name__=="__main__":main()
