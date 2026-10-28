"""v133 offline-only Friends GFX staging into the SHA-pinned installed v132 UPK.

NEVER installs or changes the running game. Two modes: --scan / --stage.
Entire UPK size stays fixed. Original Rank Chart GFX remains exactly intact.
"""
from pathlib import Path
import argparse,hashlib,os,struct
if not __debug__:raise RuntimeError("Python -O disables guards")
GAME=next(p for p in Path("D:/WeGame").iterdir() if p.is_dir() and p.name.endswith("(30)"))/"TGame"
R=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
SRC=GAME/"CookedPC/UI/TGUI_Movies_NewUI.upk"
NEW=R/"FriendsPanel_v133_ROW_ACTION_AND_NICKNAME_OFFLINE.gfx"
OUT=R/"TGUI_Movies_NewUI_v133_FRIENDS_ONLY_OFFLINE_CANDIDATE.upk"
SRC_SHA="69b1657dcf1e3db43608669b2555133826d675a9d417d12126b347ba3819dca5"
OLD_GFX_SHA="b592a41b460e15bbb5b93f740ed12836ad3cef79f84b417c14d4325423042f35"
NEW_GFX_SHA="1aa9cbf8a2bfab714ee62efcdd732963d383eca0e6c7abaae99d3f5a55cf1159"
NATIVE_SHA="9ec4dcdf75e45bb4efeb4f0838ae9ff7fa6c2bef6a0a3759d2780e7f0401cb5a"
UPK_LEN=203473453
GFX_AT=9858862;GFX_LEN=385448
RANK_AT=1691492;RANK_LEN=111058
RANK_SHA="b2dbe6a353e6040624b119a52657acbd54b1810bf266d1c227deb5caa6c4d198"
sha=lambda a:hashlib.sha256(a).hexdigest()
p=argparse.ArgumentParser(description=__doc__)
g=p.add_mutually_exclusive_group(required=True)
g.add_argument("--scan",action="store_true");g.add_argument("--stage",action="store_true")
args=p.parse_args()
src=SRC.read_bytes()
assert len(src)==UPK_LEN and sha(src)==SRC_SHA
assert sha((GAME/"CookedPC/UTGame.u").read_bytes())==NATIVE_SHA
old=src[GFX_AT:GFX_AT+GFX_LEN];new=NEW.read_bytes()
assert len(new)==len(old)==GFX_LEN
assert sha(old)==OLD_GFX_SHA and sha(new)==NEW_GFX_SHA
assert old[:8]==new[:8] and old[:4]==b"GFX\x09"
assert struct.unpack_from("<I",old,4)[0]==GFX_LEN
changes=[i for i,(a,b) in enumerate(zip(old,new)) if a!=b]
assert len(changes)==11
allowed=set(range(85547,85553))|set(range(100668,100674))|{331059}
assert set(changes).issubset(allowed)
candidate=src[:GFX_AT]+new+src[GFX_AT+GFX_LEN:]
assert len(candidate)==UPK_LEN
assert candidate[:GFX_AT]==src[:GFX_AT]
assert candidate[GFX_AT+GFX_LEN:]==src[GFX_AT+GFX_LEN:]
assert sha(candidate[RANK_AT:RANK_AT+RANK_LEN])==RANK_SHA
print("INSTALLED_SOURCE_SHA",SRC_SHA,"SOURCE_BYTES",UPK_LEN)
print("CANDIDATE_UPK_SHA",sha(candidate),"BYTES",len(candidate))
print("GFX_11_BYTES_ONLY",changes,"V130_RANK_CHART_UNCHANGED")
if args.scan:print("READONLY_SCAN_PASS")
else:
 assert not OUT.resolve().is_relative_to(GAME.resolve())
 if OUT.exists():
  assert OUT.read_bytes()==candidate,"Existing offline stage has changed; refusing overwrite"
  print("OFFLINE_STAGE_ALREADY_MATCHES")
 else:
  temp=OUT.with_name(OUT.name+".incomplete")
  assert not temp.exists()
  try:
   with temp.open("xb") as f:f.write(candidate);f.flush();os.fsync(f.fileno())
   assert temp.stat().st_size==UPK_LEN and sha(temp.read_bytes())==sha(candidate)
   os.replace(temp,OUT)
  finally:
   if temp.exists():temp.unlink()
  print("STAGED_OFFLINE",OUT)
 print("NO_GAME_FILE_MODIFIED")
