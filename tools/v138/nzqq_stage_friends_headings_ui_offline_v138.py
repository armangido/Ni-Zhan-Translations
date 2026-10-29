"""v138 source-hash guarded Friends headings patch into full-size UPK clone.

Never writes any file under TGame. UI movie changes confined to two static
label strings in existing Friends resource. Preserves v137 Members, v130 ranks.
"""
from pathlib import Path
import argparse,hashlib,os,struct
assert __debug__
WORK=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
GAME=next(p for p in Path("D:/WeGame").iterdir() if p.is_dir() and p.name.endswith("(30)"))/"TGame"
SRC=GAME/"CookedPC/UI/TGUI_Movies_NewUI.upk"
GFX=WORK/"FriendsPanel_v138_SETTINGS_HEADER_FIT_OFFLINE_CANDIDATE.gfx"
OUT=WORK/"TGUI_Movies_NewUI_v138_FRIENDS_HEADER_FIT_OFFLINE_CANDIDATE.upk"
SOURCE_SHA="b4b615b0374d7048675d9767a2f6c24690fabd42208fff6030f2f5197f9b2120"
SOURCE_GFX_SHA="d59d3160156fd8046e98bed3e18ff804da3d6ec0988f81f42de16a116c9bfc40"
CANDIDATE_GFX_SHA="1856d11b1c01cecc6b81fbbf3ebb215344f44df763f8577f28f7d5817a4b1db9"
RANK_GFX_SHA="b2dbe6a353e6040624b119a52657acbd54b1810bf266d1c227deb5caa6c4d198"
AT=9858862;LENGTH=385448;SIZE=203473453
sha=lambda b:hashlib.sha256(b).hexdigest()
arg=argparse.ArgumentParser(description=__doc__)
choices=arg.add_mutually_exclusive_group(required=True)
choices.add_argument("--scan",action="store_true")
choices.add_argument("--stage",action="store_true")
args=arg.parse_args()
src=SRC.read_bytes()
assert len(src)==SIZE and sha(src)==SOURCE_SHA
old=src[AT:AT+LENGTH]
new=GFX.read_bytes()
assert len(new)==len(old)==LENGTH
assert sha(old)==SOURCE_GFX_SHA and sha(new)==CANDIDATE_GFX_SHA
assert old[:8]==new[:8] and struct.unpack_from("<I",new,4)[0]==LENGTH
diff=[i for i,(a,b) in enumerate(zip(old,new)) if a!=b]
assert len(diff)==22
assert all(61637<=i<61649 or 61770<=i<61788 for i in diff)
bundle=src[:AT]+new+src[AT+LENGTH:]
assert len(bundle)==SIZE
assert sha(bundle[1691492:1802550])==RANK_GFX_SHA
assert bundle[:AT]==src[:AT] and bundle[AT+LENGTH:]==src[AT+LENGTH:]
print("SOURCE_V137_UPK_SHA",sha(src))
print("OFFLINE_V138_UPK_SHA",sha(bundle))
print("SIZE",len(bundle),"CHANGED_BYTES",len(diff))
print("RANK_V130_GFX_AND_AVATARROOM_UNCHANGED")
if args.scan:print("SCAN_ONLY_NO_WRITES")
else:
 assert OUT.resolve().is_relative_to(WORK.resolve())
 if OUT.exists():assert OUT.read_bytes()==bundle,"Refuse overwrite unexpected stage"
 else:
  temp=OUT.with_name(OUT.name+".incomplete")
  assert not temp.exists()
  try:
   with temp.open("xb") as f:f.write(bundle);f.flush();os.fsync(f.fileno())
   assert sha(temp.read_bytes())==sha(bundle)
   os.replace(temp,OUT)
  finally:
   if temp.exists():temp.unlink()
 print("OFFLINE_STAGE_CREATED",OUT)
 print("INSTALLED_UI_UNMODIFIED")
