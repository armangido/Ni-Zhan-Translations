"""v132 source-guarded UPK staging ONLY; no game installation mode.

Full v130 package cloned outside game. Replaces solely the 385448-byte
GeneralPlayerList embedded GFX with the independently parsed 103-byte-delta
Friends caption + header candidate. Preserves v130 Rank Chart GFX exactly.
"""
from pathlib import Path
import argparse,hashlib,os,struct
if not __debug__:raise RuntimeError("Safety checks disabled via Python -O")
GAME=next(p for p in Path("D:/WeGame").iterdir() if p.is_dir() and p.name.endswith("(30)"))/"TGame"
HOME=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
SRC=GAME/"CookedPC/UI/TGUI_Movies_NewUI.upk"
FIX=HOME/"FriendsPanel_v132_COMPACT_AND_HEADER_WIDTH_OFFLINE_CANDIDATE.gfx"
OUT=HOME/"TGUI_Movies_NewUI_v132_FRIENDS_OFFLINE_CANDIDATE.upk"
BASE_SHA="6e47ff68253e54c3758619f7c2e7167f9b53acf03a7392dce09002720a457159"
OLD_GFX_SHA="1c05f4a5493e97826007050d2e1767ad36d6d2ad618f316c70c30080e2b11177"
NEW_GFX_SHA="b592a41b460e15bbb5b93f740ed12836ad3cef79f84b417c14d4325423042f35"
SRC_BYTES=203473453
OFFSET=9858862
LENGTH=385448
def sha(b):return hashlib.sha256(b).hexdigest()
p=argparse.ArgumentParser(description=__doc__)
grp=p.add_mutually_exclusive_group(required=True)
grp.add_argument("--scan",action="store_true")
grp.add_argument("--stage",action="store_true")
args=p.parse_args()
assert SRC.is_file() and SRC.stat().st_size==SRC_BYTES
original=SRC.read_bytes()
assert sha(original)==BASE_SHA
replacement=FIX.read_bytes()
assert len(replacement)==LENGTH and sha(replacement)==NEW_GFX_SHA
prior=original[OFFSET:OFFSET+LENGTH]
assert sha(prior)==OLD_GFX_SHA
assert prior[:8]==replacement[:8] and prior[:4]==b"GFX\x09"
assert struct.unpack_from("<I",prior,4)[0]==LENGTH
assert struct.unpack_from("<I",replacement,4)[0]==LENGTH
target=bytearray(original)
target[OFFSET:OFFSET+LENGTH]=replacement
candidate=bytes(target)
assert len(candidate)==SRC_BYTES
assert candidate[:OFFSET]==original[:OFFSET]
assert candidate[OFFSET+LENGTH:]==original[OFFSET+LENGTH:]
assert candidate[OFFSET:OFFSET+LENGTH]==replacement
# Retain v130's existing Rank Chart resource unchanged.
RANK_OFFSET=1691492;RANK_BYTES=111058
assert candidate[RANK_OFFSET:RANK_OFFSET+RANK_BYTES]==original[RANK_OFFSET:RANK_OFFSET+RANK_BYTES]
assert sha(candidate[RANK_OFFSET:RANK_OFFSET+RANK_BYTES])=="b2dbe6a353e6040624b119a52657acbd54b1810bf266d1c227deb5caa6c4d198"
print("SOURCE",BASE_SHA,"BYTES",SRC_BYTES)
print("CANDIDATE_SHA",sha(candidate),"BYTES",len(candidate))
print("V130_RANK_TABS_GFX_PRESERVED")
print("FRIENDS_GFX_CHANGED_ONLY",OFFSET,LENGTH)
if args.scan:print("SCAN_PASS_NO_WRITES")
else:
 assert not OUT.resolve().is_relative_to(GAME.resolve())
 if OUT.exists():
    assert OUT.read_bytes()==candidate,"Refusing to replace different offline staged file"
    print("EXISTING_STAGE_VERIFIED",OUT)
 else:
    temp=OUT.with_name(OUT.name+".incomplete")
    assert not temp.exists()
    try:
      with temp.open("xb") as f:
       f.write(candidate);f.flush();os.fsync(f.fileno())
      assert temp.read_bytes()==candidate
      os.replace(temp,OUT)
    finally:
      if temp.exists():temp.unlink()
    print("LOCAL_OFFLINE_STAGE_CREATED",OUT)
 print("INSTALLED_GAME_NOT_MODIFIED")
