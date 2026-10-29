"""v139 Pass-only two-file SHA-guarded installer/restore. --preflight is READ ONLY.

Requires explicit user authorization AND verified closed TGame/WeGame for writes.
NEVER installs v139 when only given --preflight. Preserves all v138 UI, original
rank catalog and the user's separately installed custom native UTGame.u.
"""
from pathlib import Path
from hashlib import sha256
import argparse,subprocess,csv,io,os,shutil,json,time,runpy
assert __debug__,"Refuse optimized Python"
G=next(x for x in Path("D:/WeGame").iterdir() if x.is_dir() and x.name.endswith("(30)"))/"TGame"
HOME=Path(r"C:\Users\Admin\Downloads")
R=HOME/"NZQQ_v132_Prep_Friends_Inspection"
B=HOME/"NZQQ_v139_Backups"
MANIFEST=B/"v139_install_manifest.json"
FILES=[
 dict(name="BattlePass UPK",target=G/"CookedPC/UI/TGUI_Movies_NewUI_BattlePass.upk",stage=R/"TGUI_Movies_NewUI_BattlePass_v139_OFFLINE_CANDIDATE.upk",backup=B/"TGUI_Movies_NewUI_BattlePass_pre_v139.upk",length=8443578,old="d583a10b48c13056548e51017c36faa3ad2ece73d8ee210e3ec2086ff1e9d35b",new="80812fb0bd2a6ee8766ed44e47b1d23413bdea3e70dad6fbe1489a78f01f10a7"),
 dict(name="BattlePass config",target=G/"Config/DefaultBattlePassSystem.ini",stage=R/"DefaultBattlePassSystem_v139_FINAL_REWARD_OFFLINE.ini",backup=B/"DefaultBattlePassSystem_pre_v139.ini",length=1268,old="9bbc54b99727685799fa5b95b17952198ce2dae1fbf09beda1cfa8b1f8b2311a",new="a84541bfb7dff1c92961b412d120ee013e21d98f55a4b39ac3dc8ef15c59dfc1")
]
PROTECTED=[
 (G/"CookedPC/UI/TGUI_Movies_NewUI.upk",203473453,"c80c70a60f6db8bf3390ab01e61f758aa5f5897b63c4e77cd02494c2af133b96"),
 (G/"Config/DefaultUI.ini",89844,"919944ad07abdc623d72ae4bf9c70db5cf1c2774a9f2110ccd345ed61da2d0d7"),
 (G/"CookedPC/UTGame.u",103963014,"313ad7e65ee871f177d74efb63de360775a4b049025fd26205d15b0dfb2535a1"),
 (G/"Config/DefaultRankData.ini",3108,"4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa")
]
def sha(path):
 h=sha256()
 with path.open("rb") as f:
  for chunk in iter(lambda:f.read(4*1024*1024),b""):h.update(chunk)
 return h.hexdigest()
def verify(p,length,expected):
 assert p.is_file() and p.stat().st_size==length,("Missing/different length",p)
 digest=sha(p)
 assert digest==expected,("Unexpected SHA",p,digest,expected)
def closed():
 run=subprocess.run(["tasklist.exe","/FO","CSV","/NH"],capture_output=True,text=True,errors="replace",check=True,timeout=20)
 terms=("tgame","wegame","tgp","crossproxy","nzgame","tencentwegame")
 matches=[row[:2] for row in csv.reader(io.StringIO(run.stdout)) if row and row[0].lower().removesuffix(".exe").startswith(terms)]
 assert not matches,("Game/launcher still running",matches)
def preflight():
 for d in FILES:
  verify(d["target"],d["length"],d["old"])
  verify(d["stage"],d["length"],d["new"])
  if d["backup"].exists():verify(d["backup"],d["length"],d["old"])
 for p,size,digest in PROTECTED:verify(p,size,digest)
 assert shutil.disk_usage(B.parent).free>sum(d["length"] for d in FILES)+50_000_000
 for d in FILES:assert shutil.disk_usage(d["target"].parent).free>d["length"]+30_000_000
 # Source-only independent guard checks the full package and the XML structure.
 runpy.run_path(str(R/"v139_verify_pass_candidates_independent.py"))
 print("V139_PASS_PREFLIGHT_OK_TWO_ONLY_FILES_ALL_OTHER_GAME_ASSETS_PINNED")
 print("READ_ONLY_NO_INSTALL_NO_BACKUPS")
def copy_exclusive(src,target,expected,bytes_expected):
 assert not target.exists(),target
 try:
  with src.open("rb") as f,target.open("xb") as g:
   shutil.copyfileobj(f,g,4*1024*1024);g.flush();os.fsync(g.fileno())
  shutil.copystat(src,target)
  verify(target,bytes_expected,expected)
 except BaseException:
  if target.exists():target.unlink()
  raise
def backup():
 B.mkdir(exist_ok=True)
 for d in FILES:
  if d["backup"].exists():
   verify(d["backup"],d["length"],d["old"]);print("EXISTING_BACKUP_VERIFIED",d["name"]);continue
  tmp=d["backup"].with_name(d["backup"].name+".incomplete")
  assert not tmp.exists()
  closed()
  copy_exclusive(d["target"],tmp,d["old"],d["length"])
  os.replace(tmp,d["backup"])
  verify(d["backup"],d["length"],d["old"])
  print("NEW_BACKUP_VERIFIED",d["name"])
def replace(src,target,expected,size):
 tmp=target.with_name(target.name+".v139-incomplete")
 assert not tmp.exists(),"Unexpected unfinished staged file"
 closed()
 copy_exclusive(src,tmp,expected,size)
 try:
  closed()
  os.replace(tmp,target)
  verify(target,size,expected)
 finally:
  if tmp.exists():tmp.unlink()
def log(status):
 v=dict(version=139,state=status,time=time.time(),protected_custom_utgame_sha256=PROTECTED[2][2],changes=[dict(name=x["name"],target=str(x["target"]),backup=str(x["backup"]),old_sha256=x["old"],new_sha256=x["new"])for x in FILES])
 temp=B/"v139_manifest.incomplete"
 assert not temp.exists()
 with temp.open("x",encoding="utf8") as f:
  json.dump(v,f,indent=2);f.flush();os.fsync(f.fileno())
 os.replace(temp,MANIFEST)
def install():
 closed();preflight();closed()
 backup()
 try:
  for d in FILES:
   closed()
   verify(d["target"],d["length"],d["old"])
   replace(d["stage"],d["target"],d["new"],d["length"])
 except BaseException:
  print("V139_INSTALL_FAILED_ATTEMPT_BACKUP_RECOVERY")
  for d in FILES:
   try:
    closed()
    if d["target"].exists() and sha(d["target"])==d["new"]:
     replace(d["backup"],d["target"],d["old"],d["length"])
     print("RECOVERED",d["name"])
    else:verify(d["target"],d["length"],d["old"])
   except BaseException as e:print("MANUAL_RECOVERY_REQUIRED",d["name"],repr(e))
  raise
 for d in FILES:verify(d["target"],d["length"],d["new"])
 for p,size,digest in PROTECTED:verify(p,size,digest)
 log("installed_pre_visual_QA")
 print("V139_INSTALLED_TWO_PASS_FILES_WITH_VERIFIED_BACKUPS_VISUAL_QA_PENDING")
def restore():
 closed()
 for d in FILES:
  verify(d["target"],d["length"],d["new"])
  verify(d["backup"],d["length"],d["old"])
 for d in FILES:
  closed()
  replace(d["backup"],d["target"],d["old"],d["length"])
 for d in FILES:verify(d["target"],d["length"],d["old"])
 for p,size,digest in PROTECTED:verify(p,size,digest)
 log("restored_to_v138")
 print("V139_RESTORED_BATTLEPASS_ONLY")
def main():
 p=argparse.ArgumentParser(description=__doc__)
 modes=p.add_mutually_exclusive_group(required=True)
 modes.add_argument("--preflight",action="store_true")
 modes.add_argument("--install",action="store_true")
 modes.add_argument("--restore",action="store_true")
 p.add_argument("--user-approved-install",action="store_true")
 args=p.parse_args()
 if args.preflight:preflight()
 elif args.install:
  if not args.user_approved_install:raise RuntimeError("INSTALL BLOCKED: requires explicit approval flag")
  install()
 else:restore()
if __name__=="__main__":main()
