"""v133 ONLY Friends single-UPK closed-game guarded installer and restore.

Do not execute --install on a running game. One changed UI file, no changes to
installed UTGame.u / DefaultRankData.ini or any prior backups.
All file copies and hash checks use independent v133 backup folder.
"""
from pathlib import Path
import argparse,csv,hashlib,io,json,os,shutil,subprocess,time
if not __debug__:raise RuntimeError("Python -O disabled safety guards")
HOME=Path(r"C:\Users\Admin\Downloads")
GAME=next(x for x in Path("D:/WeGame").iterdir() if x.is_dir() and x.name.endswith("(30)"))/"TGame"
WORK=HOME/"NZQQ_v132_Prep_Friends_Inspection"
BACKDIR=HOME/"NZQQ_v133_Backups"
TARGET=GAME/"CookedPC/UI/TGUI_Movies_NewUI.upk"
STAGE=WORK/"TGUI_Movies_NewUI_v133_FRIENDS_ONLY_OFFLINE_CANDIDATE.upk"
BACKUP=BACKDIR/"TGUI_Movies_NewUI_pre_v133.upk"
MANIFEST=BACKDIR/"v133_install_manifest.json"
BYTES=203473453
SOURCE_SHA="69b1657dcf1e3db43608669b2555133826d675a9d417d12126b347ba3819dca5"
NEW_SHA="7f40e4a3290aad4fc6a294beb8de9bf10cbb41b36ca42798b2ea1411a0ea2e29"
NATIVE_SHA="9ec4dcdf75e45bb4efeb4f0838ae9ff7fa6c2bef6a0a3759d2780e7f0401cb5a"
RANK_SHA="4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa"
GFX_AT=9858862
GFX_LEN=385448
GFX_OLD_SHA="b592a41b460e15bbb5b93f740ed12836ad3cef79f84b417c14d4325423042f35"
GFX_NEW_SHA="1aa9cbf8a2bfab714ee62efcdd732963d383eca0e6c7abaae99d3f5a55cf1159"
RANK_AT=1691492
RANK_SIZE=111058
RANK_GFX_SHA="b2dbe6a353e6040624b119a52657acbd54b1810bf266d1c227deb5caa6c4d198"
PROCESSES=("tgame","wegame","tgp","crossproxy","nzgame","tencentwegame")

def file_sha(path):
 h=hashlib.sha256()
 with path.open("rb") as f:
  for chunk in iter(lambda:f.read(4*1024*1024),b""):h.update(chunk)
 return h.hexdigest()

def verify(path,sha,size):
 assert path.is_file() and path.stat().st_size==size,f"Unexpected file: {path}"
 found=file_sha(path)
 assert found==sha,f"Unexpected SHA: {path} actual={found}"
 return found

def closed_game():
 r=subprocess.run(["tasklist.exe","/FO","CSV","/NH"],capture_output=True,text=True,errors="replace",check=True,timeout=20)
 matches=[row[:2] for row in csv.reader(io.StringIO(r.stdout)) if row and row[0].lower().removesuffix(".exe").startswith(PROCESSES)]
 assert not matches,f"Game/launcher running; refusing changes: {matches}"

def preflight():
 verify(TARGET,SOURCE_SHA,BYTES)
 verify(STAGE,NEW_SHA,BYTES)
 verify(GAME/"CookedPC/UTGame.u",NATIVE_SHA,103963014)
 verify(GAME/"Config/DefaultRankData.ini",RANK_SHA,3108)
 with TARGET.open("rb") as a, STAGE.open("rb") as b:
  assert a.read(GFX_AT)==b.read(GFX_AT)
  old=a.read(GFX_LEN)
  new=b.read(GFX_LEN)
  assert hashlib.sha256(old).hexdigest()==GFX_OLD_SHA
  assert hashlib.sha256(new).hexdigest()==GFX_NEW_SHA
  assert a.read()==b.read(),"Unexpected non-Friends UPK changes"
 with STAGE.open("rb") as b:
  b.seek(RANK_AT)
  assert hashlib.sha256(b.read(RANK_SIZE)).hexdigest()==RANK_GFX_SHA
 assert shutil.disk_usage(TARGET.parent).free>BYTES+50_000_000
 assert shutil.disk_usage(HOME).free>BYTES+50_000_000
 if BACKUP.exists():verify(BACKUP,SOURCE_SHA,BYTES)
 print("PREFLIGHT_SHA_PASS_SRC",SOURCE_SHA)
 print("PREFLIGHT_SHA_PASS_CANDIDATE",NEW_SHA)
 print("V130_RANK_TABS_AND_V132_NATIVE_PRESERVED")
 print("PREFLIGHT_ONLY_NO_WRITES")

def clone_exclusive(src,out,sha):
 assert not out.exists(),f"Refuse overwrite: {out}"
 try:
  with src.open("rb") as f,out.open("xb") as w:
   shutil.copyfileobj(f,w,4*1024*1024)
   w.flush()
   os.fsync(w.fileno())
  shutil.copystat(src,out)
  verify(out,sha,BYTES)
 except BaseException:
  if out.exists():out.unlink()
  raise

def make_backup():
 BACKDIR.mkdir(exist_ok=True)
 if BACKUP.exists():
  verify(BACKUP,SOURCE_SHA,BYTES)
  print("V133_BACKUP_ALREADY_VALID")
  return
 temp=BACKDIR/"TGUI_Movies_NewUI_pre_v133.upk.incomplete"
 clone_exclusive(TARGET,temp,SOURCE_SHA)
 os.replace(temp,BACKUP)
 verify(BACKUP,SOURCE_SHA,BYTES)
 print("V133_ORIGINAL_BACKUP_CREATED_AND_VERIFIED")

def replace_offline(src,sha):
 temp=TARGET.with_name(TARGET.name+".v133-incomplete")
 assert not temp.exists(),f"Unknown temp present: {temp}"
 closed_game()
 clone_exclusive(src,temp,sha)
 try:
  closed_game()
  os.replace(temp,TARGET)
  verify(TARGET,sha,BYTES)
 finally:
  if temp.exists():temp.unlink()

def log(state):
 data={"version":133,"status":state,"timestamp":time.time(),
       "target":str(TARGET),"backup":str(BACKUP),
       "source_sha256":SOURCE_SHA,"candidate_sha256":NEW_SHA,
       "native_UTGame_unchanged":True,"rank_catalog_unchanged":True}
 temp=BACKDIR/"v133_manifest.incomplete"
 assert not temp.exists()
 with temp.open("x",encoding="utf8") as f:
  json.dump(data,f,indent=2);f.flush();os.fsync(f.fileno())
 os.replace(temp,MANIFEST)

def install():
 closed_game()
 preflight()
 closed_game()
 make_backup()
 closed_game()
 verify(TARGET,SOURCE_SHA,BYTES)
 verify(BACKUP,SOURCE_SHA,BYTES)
 try:
  replace_offline(STAGE,NEW_SHA)
 except BaseException:
  print("V133_INSTALL_ERROR")
  if TARGET.exists() and file_sha(TARGET)==NEW_SHA:
   try:
    closed_game()
    replace_offline(BACKUP,SOURCE_SHA)
    print("V133_RECOVERED_V132_ORIGINAL")
   except BaseException as e:
    print("V133_AUTO_RECOVERY_FAILED_MANUAL_CHECK_REQUIRED",repr(e))
  raise
 verify(TARGET,NEW_SHA,BYTES)
 log("installed_pre_screenshot_QA")
 print("V133_FRIENDS_ONLY_INSTALLED_AND_VERIFIED")

def restore():
 closed_game()
 verify(TARGET,NEW_SHA,BYTES)
 verify(BACKUP,SOURCE_SHA,BYTES)
 replace_offline(BACKUP,SOURCE_SHA)
 log("restored")
 print("V133_RESTORED_TO_V132_VERIFIED")

def main():
 p=argparse.ArgumentParser(description=__doc__)
 group=p.add_mutually_exclusive_group(required=True)
 group.add_argument("--preflight",action="store_true")
 group.add_argument("--install",action="store_true")
 group.add_argument("--restore",action="store_true")
 p.add_argument("--user-approved-install",action="store_true",help="Required with --install after explicit user approval; never use for negative tests")
 args=p.parse_args()
 if args.preflight:preflight()
 elif args.install:
  if not args.user_approved_install:
   raise RuntimeError("INSTALL BLOCKED: explicit user approval flag missing; no files changed")
  install()
 else:restore()

if __name__=="__main__":
 main()
