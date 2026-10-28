"""v137 source-guarded two-region UI stage: Prep six tab captions + Friends row fit.

OFFLINE ONLY. Never writes installed TGame files. Requires v132 live UPK hash.
Read-only scan and separate Downloads stage modes; no install/restore modes.
Embedded v130 Rank Chart and all other GFX packages remain exact byte-identical.
"""
from pathlib import Path
import argparse,hashlib,os,shutil,struct
if not __debug__:raise RuntimeError("Do not run -O")
ROOT=next(p for p in Path("D:/WeGame").iterdir() if p.is_dir() and p.name.endswith("(30)"))/"TGame"
WORK=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
UPK=ROOT/"CookedPC/UI/TGUI_Movies_NewUI.upk"
OUT=WORK/"TGUI_Movies_NewUI_v137_PREP_GIFTS_FRIENDS_SETTINGS_MEMBERS_OFFLINE_CANDIDATE.upk"
LIVE_SHA="69b1657dcf1e3db43608669b2555133826d675a9d417d12126b347ba3819dca5"
LIVE_SIZE=203473453
NATIVE_V132_SHA="9ec4dcdf75e45bb4efeb4f0838ae9ff7fa6c2bef6a0a3759d2780e7f0401cb5a"
RANKDATA_V127_SHA="4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa"
SECTIONS=[
("AvatarRoom Prep",2079164,889253,"896fe58f8b09950709c8cd067bbd186c0054f3414685a95e7ae5bb635e5fb272",
 "v135_Prep_WITH_GIFTS_EXACT_SIZE.gfx","163681cdcb809cfb7778c570e013740e0b6cfb4bc84c69408228d49d1685f630"),
("GeneralPlayerList Friends",9858862,385448,"b592a41b460e15bbb5b93f740ed12836ad3cef79f84b417c14d4325423042f35",
 "FriendsPanel_v137_MEMBERS_AND_SETTINGS_OFFLINE_CANDIDATE.gfx","d59d3160156fd8046e98bed3e18ff804da3d6ec0988f81f42de16a116c9bfc40")
]
RANK_AT=1691492;RANK_LEN=111058
RANK_SHA="b2dbe6a353e6040624b119a52657acbd54b1810bf266d1c227deb5caa6c4d198"
def digest(b):return hashlib.sha256(b).hexdigest()
parser=argparse.ArgumentParser(description=__doc__)
m=parser.add_mutually_exclusive_group(required=True)
m.add_argument("--scan",action="store_true")
m.add_argument("--stage",action="store_true")
args=parser.parse_args()
assert UPK.is_file() and UPK.stat().st_size==LIVE_SIZE
src=UPK.read_bytes()
assert digest(src)==LIVE_SHA
assert digest((ROOT/"CookedPC/UTGame.u").read_bytes())==NATIVE_V132_SHA
assert digest((ROOT/"Config/DefaultRankData.ini").read_bytes())==RANKDATA_V127_SHA
target=bytearray(src)
regions=[]
for name,offset,length,oldsha,file,newsha in SECTIONS:
 original=src[offset:offset+length]
 candidate=(WORK/file).read_bytes()
 assert len(original)==len(candidate)==length
 assert digest(original)==oldsha,(name,"source hash mismatch")
 assert digest(candidate)==newsha,(name,"candidate hash mismatch")
 assert original[:8]==candidate[:8] and original[:4]==b"GFX\x09"
 assert struct.unpack_from("<I",original,4)[0]==struct.unpack_from("<I",candidate,4)[0]==length
 target[offset:offset+length]=candidate
 regions.append((offset,offset+length))
 print("REPLACED_REGION",name,"absolute_offset",offset,"bytes",length,"source",oldsha,"candidate",newsha)
assert regions[0][1]<regions[1][0]
result=bytes(target)
assert len(result)==len(src)==LIVE_SIZE
pos=0
for start,end in regions:
 assert result[pos:start]==src[pos:start]
 pos=end
assert result[pos:]==src[pos:]
assert digest(result[RANK_AT:RANK_AT+RANK_LEN])==RANK_SHA
print("ORIGINAL_UI_SHA",LIVE_SHA)
print("COMBINED_CANDIDATE_SHA",digest(result))
print("UI_BYTES",len(result),"RANK_CHART_V130_UNCHANGED",True)
if args.scan:
 print("SCAN_PASS_NO_WRITES")
else:
 assert not OUT.resolve().is_relative_to(ROOT.resolve())
 assert shutil.disk_usage(OUT.parent).free>LIVE_SIZE+50_000_000
 if OUT.exists():
  assert OUT.read_bytes()==result,"Refusing overwrite of unexpected v137 stage"
  print("STAGED_FILE_ALREADY_VALID")
 else:
  temp=OUT.with_name(OUT.name+".incomplete")
  assert not temp.exists(),"Unexpected temp: investigate before retry"
  try:
   with temp.open("xb") as f:
    f.write(result);f.flush();os.fsync(f.fileno())
   assert temp.stat().st_size==LIVE_SIZE and digest(temp.read_bytes())==digest(result)
   os.replace(temp,OUT)
  finally:
   if temp.exists():temp.unlink()
  print("STAGED_OUTSIDE_GAME",OUT)
 print("INSTALLED_GAME_NOT_MODIFIED")
