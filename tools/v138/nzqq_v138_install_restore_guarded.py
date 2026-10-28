"""v138 two-file Prep 5-entry config + Friends Setup headings installer.

--preflight is READ ONLY. --install requires --user-approved-install and a
separate explicit approval from the user. Never install with game/launcher
running. Unrelated native, rank and game assets remain unchanged.
"""
from pathlib import Path
from hashlib import sha256
import argparse,csv,io,json,os,shutil,subprocess,time
if not __debug__:raise RuntimeError("Optimized Python disables integrity guards")
HOME=Path(r"C:\Users\Admin\Downloads")
WORK=HOME/"NZQQ_v132_Prep_Friends_Inspection"
GAME=next(x for x in Path("D:/WeGame").iterdir() if x.is_dir() and x.name.endswith("(30)"))/"TGame"
BACKS=HOME/"NZQQ_v138_Backups"
MANIFEST=BACKS/"v138_install_manifest.json"
UPK_SHA_OLD="b4b615b0374d7048675d9767a2f6c24690fabd42208fff6030f2f5197f9b2120"
UPK_SHA_NEW="c80c70a60f6db8bf3390ab01e61f758aa5f5897b63c4e77cd02494c2af133b96"
INI_SHA_OLD="8cfe99cf6c07b9c9a6174672b07c61e2ccd56d84f758568bf20d2879eb76f8d8"
INI_SHA_NEW="919944ad07abdc623d72ae4bf9c70db5cf1c2774a9f2110ccd345ed61da2d0d7"
CUSTOM_UTGAME_SHA="313ad7e65ee871f177d74efb63de360775a4b049025fd26205d15b0dfb2535a1"
CUSTOM_UTGAME_BYTES=103963014
CUSTOM_UTGAME=GAME/"CookedPC/UTGame.u"
CUSTOM_UTGAME_BACKUP=BACKS/"UTGame_custom_pre_v138.u"
FILES=[
 {"key":"ui","target":GAME/"CookedPC/UI/TGUI_Movies_NewUI.upk","stage":WORK/"TGUI_Movies_NewUI_v138_FRIENDS_HEADER_FIT_OFFLINE_CANDIDATE.upk","backup":BACKS/"TGUI_Movies_NewUI_pre_v138.upk","bytes":203473453,"old":UPK_SHA_OLD,"new":UPK_SHA_NEW},
 {"key":"config","target":GAME/"Config/DefaultUI.ini","stage":WORK/"DefaultUI_v138_FIRST_FIVE_PREP_TABS_OFFLINE.ini","backup":BACKS/"DefaultUI_pre_v138.ini","bytes":89844,"old":INI_SHA_OLD,"new":INI_SHA_NEW}
]
PROC_PREFIX=("tgame","wegame","tgp","crossproxy","nzgame","tencentwegame")
def sha_file(p):
 h=sha256()
 with p.open("rb") as f:
  for block in iter(lambda:f.read(4*1024*1024),b""):h.update(block)
 return h.hexdigest()
def exact(p,length,sha):
 assert p.is_file() and p.stat().st_size==length,f"File missing or changed: {p}"
 actual=sha_file(p)
 assert actual==sha,f"SHA mismatch: {p}; actual {actual}"
def closed():
 run=subprocess.run(["tasklist.exe","/FO","CSV","/NH"],capture_output=True,text=True,errors="replace",check=True,timeout=20)
 hits=[row[:2] for row in csv.reader(io.StringIO(run.stdout)) if row and row[0].lower().removesuffix(".exe").startswith(PROC_PREFIX)]
 assert not hits,f"Refuse file writes; client/launcher running: {hits}"
def guarded_sources():
 # Must only be invoked when checking the original installed state, prior to --install.
 for d in FILES:
  exact(d["target"],d["bytes"],d["old"])
  exact(d["stage"],d["bytes"],d["new"])
  if d["backup"].exists():exact(d["backup"],d["bytes"],d["old"])
 # Read-only inspection of embedded movie and its preserved Rank Chart.
 with FILES[0]["target"].open("rb") as f,FILES[0]["stage"].open("rb") as g:
  pos=9858862;length=385448
  assert f.read(pos)==g.read(pos)
  old=f.read(length);new=g.read(length)
  assert sha256(old).hexdigest()=="d59d3160156fd8046e98bed3e18ff804da3d6ec0988f81f42de16a116c9bfc40"
  assert sha256(new).hexdigest()=="1856d11b1c01cecc6b81fbbf3ebb215344f44df763f8577f28f7d5817a4b1db9"
  assert f.read()==g.read(),"Unexpected outside-Friends UI changes"
 for d in FILES:
  assert shutil.disk_usage(d["target"].parent).free>d["bytes"]+30_000_000
 assert shutil.disk_usage(HOME).free>sum(d["bytes"] for d in FILES)+CUSTOM_UTGAME_BYTES+30_000_000
 exact(CUSTOM_UTGAME,CUSTOM_UTGAME_BYTES,CUSTOM_UTGAME_SHA)
 if CUSTOM_UTGAME_BACKUP.exists():exact(CUSTOM_UTGAME_BACKUP,CUSTOM_UTGAME_BYTES,CUSTOM_UTGAME_SHA)
 print("CUSTOM_UTGAME_PINNED_AND_WILL_NOT_BE_MODIFIED",CUSTOM_UTGAME_SHA)
 exact(GAME/"Config/DefaultRankData.ini",3108,"4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa")
 print("V138_PREFLIGHT_SHA_PASS_CONFIG_PLUS_FRIENDS_UI")
 print("PRESERVED_v137_MEMBERS_FRIENDS_AND_v130_RANK_CHART")
 print("READ_ONLY_NO_FILE_WRITES")
def copy_exclusive(src,dst,sha,size):
 assert not dst.exists(),"Destination already exists: "+str(dst)
 try:
  with src.open("rb") as r,dst.open("xb") as w:
   shutil.copyfileobj(r,w,4*1024*1024);w.flush();os.fsync(w.fileno())
  shutil.copystat(src,dst)
  exact(dst,size,sha)
 except BaseException:
  if dst.exists():dst.unlink()
  raise
def make_backups():
 BACKS.mkdir(exist_ok=True)
 if CUSTOM_UTGAME_BACKUP.exists():
  exact(CUSTOM_UTGAME_BACKUP,CUSTOM_UTGAME_BYTES,CUSTOM_UTGAME_SHA)
  print("EXISTING_CUSTOM_UTGAME_BACKUP_VERIFIED")
 else:
  custom_tmp=CUSTOM_UTGAME_BACKUP.with_name(CUSTOM_UTGAME_BACKUP.name+".incomplete")
  exact(CUSTOM_UTGAME,CUSTOM_UTGAME_BYTES,CUSTOM_UTGAME_SHA)
  copy_exclusive(CUSTOM_UTGAME,custom_tmp,CUSTOM_UTGAME_SHA,CUSTOM_UTGAME_BYTES)
  os.replace(custom_tmp,CUSTOM_UTGAME_BACKUP)
  exact(CUSTOM_UTGAME_BACKUP,CUSTOM_UTGAME_BYTES,CUSTOM_UTGAME_SHA)
  print("NEW_CUSTOM_UTGAME_BACKUP_VERIFIED_NO_NATIVE_GAME_WRITE")
 for d in FILES:
  if d["backup"].exists():
   exact(d["backup"],d["bytes"],d["old"])
   print("EXISTING_BACKUP_VERIFIED",d["key"])
   continue
  temp=d["backup"].with_name(d["backup"].name+".incomplete")
  copy_exclusive(d["target"],temp,d["old"],d["bytes"])
  os.replace(temp,d["backup"])
  exact(d["backup"],d["bytes"],d["old"])
  print("NEW_BACKUP_VERIFIED",d["key"])
def atomic_replace(src,dst,sha,length):
 temp=dst.with_name(dst.name+".v138-incomplete")
 assert not temp.exists(),"Unexpected unfinished temp exists: "+str(temp)
 closed()
 copy_exclusive(src,temp,sha,length)
 try:
  closed()
  os.replace(temp,dst)
  exact(dst,length,sha)
 finally:
  if temp.exists():temp.unlink()
def log(state):
 record={"version":138,"state":state,"timestamp":time.time(),"file_state":[{"key":d["key"],"target":str(d["target"]),"backup":str(d["backup"]),"source_sha":d["old"],"candidate_sha":d["new"]} for d in FILES],"v137_ui_backup_preserved":True,"v127_rank_catalog_unchanged":True}
 temp=BACKS/"v138_manifest.incomplete"
 assert not temp.exists()
 with temp.open("x",encoding="utf8") as f:
  json.dump(record,f,indent=2);f.flush();os.fsync(f.fileno())
 os.replace(temp,MANIFEST)
def install():
 closed();guarded_sources();closed()
 make_backups()
 for d in FILES:exact(d["backup"],d["bytes"],d["old"])
 try:
  for d in FILES:
   closed();exact(d["target"],d["bytes"],d["old"])
   atomic_replace(d["stage"],d["target"],d["new"],d["bytes"])
 except BaseException:
  print("V138_INSTALL_ERROR_RECOVERY_ATTEMPT")
  for d in FILES:
   try:
    closed()
    if d["target"].is_file() and sha_file(d["target"])==d["new"]:
     atomic_replace(d["backup"],d["target"],d["old"],d["bytes"])
     print("RECOVERED",d["key"])
    else:exact(d["target"],d["bytes"],d["old"])
   except BaseException as e:print("MANUAL_RECOVERY_REQUIRED",d["key"],repr(e))
  raise
 for d in FILES:exact(d["target"],d["bytes"],d["new"])
 exact(CUSTOM_UTGAME,CUSTOM_UTGAME_BYTES,CUSTOM_UTGAME_SHA)
 exact(CUSTOM_UTGAME_BACKUP,CUSTOM_UTGAME_BYTES,CUSTOM_UTGAME_SHA)
 exact(GAME/"Config/DefaultRankData.ini",3108,"4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa")
 log("installed_pre_visual_QA")
 print("V138_INSTALLED_TWO_FILES_AND_VERIFIED_VISUAL_QA_PENDING")
def restore():
 closed()
 for d in FILES:
  exact(d["target"],d["bytes"],d["new"])
  exact(d["backup"],d["bytes"],d["old"])
 for d in FILES:
  closed()
  atomic_replace(d["backup"],d["target"],d["old"],d["bytes"])
 for d in FILES:exact(d["target"],d["bytes"],d["old"])
 exact(CUSTOM_UTGAME,CUSTOM_UTGAME_BYTES,CUSTOM_UTGAME_SHA)
 log("restored_v137")
 print("V138_RESTORED_TWO_PREVIOUS_FILES")
def main():
 p=argparse.ArgumentParser(description=__doc__)
 g=p.add_mutually_exclusive_group(required=True)
 g.add_argument("--preflight",action="store_true")
 g.add_argument("--install",action="store_true")
 g.add_argument("--restore",action="store_true")
 p.add_argument("--user-approved-install",action="store_true",help="Must be used with --install only after the user has explicitly approved")
 args=p.parse_args()
 if args.preflight:guarded_sources()
 elif args.install:
  if not args.user_approved_install:raise RuntimeError("INSTALL BLOCKED: approval flag missing; no writes")
  install()
 else:restore()
if __name__=="__main__":main()
