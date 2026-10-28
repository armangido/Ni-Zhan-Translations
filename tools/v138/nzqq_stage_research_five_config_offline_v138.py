"""v138 PREP ONLY offline DefaultUI.ini patch: six scoped Research menu captions.

Read encrypted installed F4 AES-ECB zlib and verify lossless roundtrip first.
This code *only writes* a candidate into Downloads, never installed TGame.
Matches the exact six Type IDs, preserves everything else including Gifts.
"""
from pathlib import Path
from cryptography.hazmat.primitives.ciphers import Cipher,algorithms,modes
from hashlib import sha256
import struct,zlib,os
if not __debug__:raise RuntimeError("Do not use -O")
R=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
GAME=next(x for x in Path("D:/WeGame").iterdir() if x.name.endswith("(30)"))/"TGame"
SOURCE=GAME/"Config/DefaultUI.ini"
OUTPUT=R/"DefaultUI_v138_FIRST_FIVE_PREP_TABS_OFFLINE.ini"
SOURCE_SHA="8cfe99cf6c07b9c9a6174672b07c61e2ccd56d84f758568bf20d2879eb76f8d8"
KEY=b"TGAMEINIFILESKEY"
original=SOURCE.read_bytes()
assert sha256(original).hexdigest()==SOURCE_SHA
assert original[:4]==bytes([0xf4]*4)
dec=Cipher(algorithms.AES(KEY),modes.ECB()).decryptor().update(original[4:])
plain=zlib.decompress(dec[4:])
assert len(plain)==struct.unpack_from("<I",dec,0)[0]
def encrypt(decompressed):
 comp=zlib.compress(decompressed,level=6)
 data=struct.pack("<I",len(decompressed))+comp
 data+=b"\x00"*((16-len(data)%16)%16)
 assert len(data)%16==0
 return bytes([0xf4]*4)+Cipher(algorithms.AES(KEY),modes.ECB()).encryptor().update(data)
assert encrypt(plain)==original,"AES/zlib roundtrip must match original byte-for-byte"
decoded=plain.decode("gb18030")
lines=decoded.splitlines(keepends=True)
begin=next(i for i,line in enumerate(lines) if line.startswith("[TGameGfxUI_New.TGUI_MenuHelp]"))
assert begin==3181
source_label=[(8,"猎场","Hunt"),(9,"塔防","Tower"),(11,"钢铁战士","Steel"),(3,"技能","Skill"),(13,"变异","Mut.")]
changed=[]
for typ,zh,en in source_label:
 indices=[]
 for index,line in enumerate(lines):
  expected_key="ResearchMainMenuList" if typ==8 else ".ResearchMainMenuList"
  if index>=begin+1 and index<begin+50 and line.lstrip().startswith(expected_key+" = (Type = "+str(typ)+",") and 'Name="'+zh+'"' in line:
   indices.append(index)
 assert len(indices)==1,(typ,zh,indices)
 i=indices[0]
 old=lines[i]
 lines[i]=old.replace('Name="'+zh+'"','Name="'+en+'"',1)
 assert lines[i]!=old and lines[i].count('Name="'+en+'"')==1
 changed.append((i+1,typ,zh,en))
new_plain="".join(lines).encode("gb18030")
out=encrypt(new_plain)
# Strictly verify by decrypting newly built file and checking all other lines.
de=zlib.decompress(Cipher(algorithms.AES(KEY),modes.ECB()).decryptor().update(out[4:])[4:])
assert de==new_plain
oldlines=decoded.splitlines()
newlines=new_plain.decode("gb18030").splitlines()
assert len(oldlines)==len(newlines)
diff=[i+1 for i,(a,b) in enumerate(zip(oldlines,newlines)) if a!=b]
assert diff==[x[0] for x in changed],(diff,changed)
assert len(diff)==5
# Important: existing AvatarMainMenuList Gifts names are already English.
assert 'Name="Gifts",SecondClassifyArray=((Type=0,Name="Received"),(Type=1,Name="Sent"))' in new_plain.decode("gb18030")
assert OUTPUT.resolve().is_relative_to(R.resolve())
if OUTPUT.exists():assert OUTPUT.read_bytes()==out,"Unrecognized candidate exists, refusing overwrite"
else:
 with OUTPUT.open("xb") as f:f.write(out);f.flush();os.fsync(f.fileno())
print("SOURCE_SHA",SOURCE_SHA,"FILE_BYTES",len(original))
print("CANDIDATE_SHA",sha256(out).hexdigest(),"FILE_BYTES",len(out),"DECRYPTED_BYTES",len(new_plain))
print("ONLY_CHANGED_UI_CONFIG_LINES",[(i,typ,old.encode("unicode_escape").decode("ascii"),new) for i,typ,old,new in changed])
print("AES_ZLIB_ENCRYPTION_EXACT_BASELINE_ROUNDTRIP_PASS")
print("OFFLINE_ONLY_GAME_FILE_UNMODIFIED_VISUAL_QA_PENDING")
