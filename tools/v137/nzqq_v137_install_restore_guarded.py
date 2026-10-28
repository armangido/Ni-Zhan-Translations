"""v135 PREP+FRIENDS one-file installed-game patch, approval-gated.

Never install while TGame or WeGame is running. Requires both --install AND
--user-approved-install and actual explicit approval in chat. Preflight is
read-only and may run with game open. Restore requires closed game.
Retains separate original v132 backup and preserves v130 Rank Chart,
v127 rank names, v122 catalog, and deferred v131 Rebirth data.
"""
from pathlib import Path
from hashlib import sha256
import argparse,csv,io,json,os,shutil,subprocess,time
if not __debug__:raise RuntimeError("Python optimized mode disables critical safety assertions")
HOME=Path(r"C:\Users\Admin\Downloads")
WORK=HOME/"NZQQ_v132_Prep_Friends_Inspection"
GAME=next(p for p in Path("D:/WeGame").iterdir() if p.is_dir() and p.name.endswith("(30)"))/"TGame"
BACKS=HOME/"NZQQ_v137_Backups"
TARGET=GAME/"CookedPC/UI/TGUI_Movies_NewUI.upk"
STAGE=WORK/"TGUI_Movies_NewUI_v137_PREP_GIFTS_FRIENDS_SETTINGS_MEMBERS_OFFLINE_CANDIDATE.upk"
BACKUP=BACKS/"TGUI_Movies_NewUI_pre_v137.upk"
MANIFEST=BACKS/"v137_install_manifest.json"
FILE_BYTES=203473453
PREV_SHA="69b1657dcf1e3db43608669b2555133826d675a9d417d12126b347ba3819dca5"
NEW_SHA="b4b615b0374d7048675d9767a2f6c24690fabd42208fff6030f2f5197f9b2120"
UTGAME_SHA="9ec4dcdf75e45bb4efeb4f0838ae9ff7fa6c2bef6a0a3759d2780e7f0401cb5a"
RANK_SHA="4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa"
RANK_GFX_SHA="b2dbe6a353e6040624b119a52657acbd54b1810bf266d1c227deb5caa6c4d198"
SECTIONS=[
 (2079164,889253,"896fe58f8b09950709c8cd067bbd186c0054f3414685a95e7ae5bb635e5fb272",
  "163681cdcb809cfb7778c570e013740e0b6cfb4bc84c69408228d49d1685f630"),
 (9858862,385448,"b592a41b460e15bbb5b93f740ed12836ad3cef79f84b417c14d4325423042f35",
  "d59d3160156fd8046e98bed3e18ff804da3d6ec0988f81f42de16a116c9bfc40")
]
PROC_PREFIX=("tgame","wegame","tgp","crossproxy","nzgame","tencentwegame")
def hash_file(path):
 h=sha256()
 with path.open("rb") as f:
  for block in iter(lambda:f.read(4*1024*1024),b""):h.update(block)
 return h.hexdigest()
def exact(path,sha,size):
 assert path.is_file() and path.stat().st_size==size,f"Missing/changed file: {path}"
 actual=hash_file(path)
 assert actual==sha,f"Hash guard failed: {path}, actual {actual}"
def closed():
 t=subprocess.run(["tasklist.exe","/FO","CSV","/NH"],capture_output=True,text=True,errors="replace",check=True,timeout=20)
 matches=[row[:2] for row in csv.reader(io.StringIO(t.stdout)) if row and row[0].lower().removesuffix(".exe").startswith(PROC_PREFIX)]
 assert not matches,f"Game/launcher still running: {matches}"
def copy_unique(source,target,sha,size):
 assert not target.exists(),f"Unexpected temp/backup exists: {target}"
 try:
  with source.open("rb") as a,target.open("xb") as b:
   shutil.copyfileobj(a,b,4*1024*1024)
   b.flush();os.fsync(b.fileno())
  shutil.copystat(source,target)
  exact(target,sha,size)
 except BaseException:
  if target.exists():target.unlink()
  raise
def same_region(a,b,count):
 while count:
  length=min(count,4*1024*1024)
  if a.read(length)!=b.read(length):return False
  count-=length
 return True
def verify_ranges():
 with TARGET.open("rb") as a,STAGE.open("rb") as b:
  pos=0
  for offset,length,old_sha,new_sha in SECTIONS:
   assert same_region(a,b,offset-pos),"Unexpected change outside 2 UI movies"
   old=a.read(length);new=b.read(length)
   assert len(old)==len(new)==length
   assert sha256(old).hexdigest()==old_sha
   assert sha256(new).hexdigest()==new_sha
   assert old[:8]==new[:8]
   pos=offset+length
  assert same_region(a,b,FILE_BYTES-pos),"Unexpected change after Friends resource"
 with STAGE.open("rb") as f:
  f.seek(1691492)
  assert sha256(f.read(111058)).hexdigest()==RANK_GFX_SHA
def preflight():
 exact(TARGET,PREV_SHA,FILE_BYTES)
 exact(STAGE,NEW_SHA,FILE_BYTES)
 exact(GAME/"CookedPC/UTGame.u",UTGAME_SHA,103963014)
 exact(GAME/"Config/DefaultRankData.ini",RANK_SHA,3108)
 verify_ranges()
 if BACKUP.exists():exact(BACKUP,PREV_SHA,FILE_BYTES)
 assert shutil.disk_usage(TARGET.parent).free>FILE_BYTES+50_000_000
 assert shutil.disk_usage(HOME).free>FILE_BYTES+50_000_000
 print("V137_PREFLIGHT_PASS_BOTH_UI_REGIONS_SHA_GUARDED")
 print("SOURCE",PREV_SHA,"CANDIDATE",NEW_SHA)
 print("V130_RANK_CHART_NATIVE_V132_AND_V127_RANKDATA_UNCHANGED")
 print("READ_ONLY_NO_INSTALL")
def backup():
 BACKS.mkdir(exist_ok=True)
 if BACKUP.exists():
  exact(BACKUP,PREV_SHA,FILE_BYTES)
  print("EXISTING_V137_BACKUP_VERIFIED")
  return
 temp=BACKS/"TGUI_Movies_NewUI_pre_v137.upk.incomplete"
 copy_unique(TARGET,temp,PREV_SHA,FILE_BYTES)
 os.replace(temp,BACKUP)
 exact(BACKUP,PREV_SHA,FILE_BYTES)
 print("NEW_V137_BACKUP_SAVED_VERIFIED")
def atomic_switch(src,sha):
 temp=TARGET.with_name(TARGET.name+".v137-incomplete")
 assert not temp.exists(),"Unexpected stale install temp; manual inspection required"
 closed()
 copy_unique(src,temp,sha,FILE_BYTES)
 try:
  closed()
  os.replace(temp,TARGET)
  exact(TARGET,sha,FILE_BYTES)
 finally:
  if temp.exists():temp.unlink()
def manifest(state):
 record={"version":134,"state":state,"unix":time.time(),"target":str(TARGET),
         "backup":str(BACKUP),"source_sha":PREV_SHA,"candidate_sha":NEW_SHA,
         "native_utgame_changed":False,"rank_catalog_changed":False,
         "v130_rank_chart_gfx_preserved":True}
 temp=BACKS/"..v137_manifest.incomplete"
 assert not temp.exists()
 with temp.open("x",encoding="utf8") as f:
  json.dump(record,f,indent=2);f.flush();os.fsync(f.fileno())
 os.replace(temp,MANIFEST)
def install():
 closed()
 preflight()
 closed()
 backup()
 closed()
 exact(BACKUP,PREV_SHA,FILE_BYTES)
 try:
  atomic_switch(STAGE,NEW_SHA)
 except BaseException:
  print("V137_INSTALL_FAILED")
  try:
   closed()
   if hash_file(TARGET)==NEW_SHA:
    atomic_switch(BACKUP,PREV_SHA)
    print("AUTO_RECOVERED_V132_ORIGINAL")
   else:exact(TARGET,PREV_SHA,FILE_BYTES)
  except BaseException as e:
   print("MANUAL_RECOVERY_REQUIRED",repr(e))
  raise
 exact(TARGET,NEW_SHA,FILE_BYTES)
 exact(GAME/"Config/DefaultRankData.ini",RANK_SHA,3108)
 exact(GAME/"CookedPC/UTGame.u",UTGAME_SHA,103963014)
 manifest("installed_pre_live_QA")
 print("V137_PREP_AND_FRIENDS_INSTALLED_AND_SHA_VERIFIED")
def restore():
 closed()
 exact(TARGET,NEW_SHA,FILE_BYTES)
 exact(BACKUP,PREV_SHA,FILE_BYTES)
 atomic_switch(BACKUP,PREV_SHA)
 manifest("restored_v132")
 print("RESTORED_ORIGINAL_V132_UPK")
def main():
 p=argparse.ArgumentParser(description=__doc__)
 m=p.add_mutually_exclusive_group(required=True)
 m.add_argument("--preflight",action="store_true")
 m.add_argument("--install",action="store_true")
 m.add_argument("--restore",action="store_true")
 p.add_argument("--user-approved-install",action="store_true",help="Required only with --install, after explicit game-closed approval from user")
 args=p.parse_args()
 if args.preflight:preflight()
 elif args.install:
  if not args.user_approved_install:
   raise RuntimeError("REFUSING INSTALL: --user-approved-install missing; no disk changes")
  install()
 else:restore()
if __name__=="__main__":
 main()
