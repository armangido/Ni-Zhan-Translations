"""Independent v132 UTGame package-array verification; read-only."""
from pathlib import Path
import hashlib,struct
ROOT=next(p for p in Path("D:/WeGame").iterdir() if p.is_dir() and p.name.endswith("(30)"))/"TGame"
GFX=ROOT/"CookedPC/UI/TGUI_Movies_NewUI.upk"
RANK=ROOT/"Config/DefaultRankData.ini"
ORIG=ROOT/"CookedPC/UTGame.u"
CAND=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection\UTGame_v132_SIX_PREP_TABS_OFFLINE_CANDIDATE.u")
h=lambda b:hashlib.sha256(b).hexdigest()
a=ORIG.read_bytes();b=CAND.read_bytes()
assert len(a)==len(b)==103963014
assert h(a)=="424caea554fee4683241da9229addea9ab93b796df065f29e4dddee5be601c9e"
assert h(b)=="9ec4dcdf75e45bb4efeb4f0838ae9ff7fa6c2bef6a0a3759d2780e7f0401cb5a"
count_at=14862897;data_at=14862901;end_at=14862969
assert a[:data_at]==b[:data_at] and a[end_at:]==b[end_at:]
assert struct.unpack_from("<i",a,count_at)[0]==struct.unpack_from("<i",b,count_at)[0]==6
assert struct.unpack_from("<Q",a,count_at-8)[0]==struct.unpack_from("<Q",b,count_at-8)[0]==72
def parse(package):
 out=[];pos=data_at
 for _ in range(6):
  n=struct.unpack_from("<i",package,pos)[0];pos+=4
  if n<0:
   payload=package[pos:pos-2*n];pos-=2*n
   assert payload[-2:]==b"\x00\x00"
   out.append(payload[:-2].decode("utf-16le"))
  else:
   payload=package[pos:pos+n];pos+=n
   assert payload[-1:]==b"\x00"
   out.append(payload[:-1].decode("ascii").strip())
 assert pos==end_at
 return out
old=parse(a);new=parse(b)
assert old==["猎场","塔防","钢铁战士","技能","变异","宠物觉醒"]
assert new==["Hunt","Tower","Steel","Skill","Mut.","Pet Awk."]
diff=sum(i!=j for i,j in zip(a[data_at:end_at],b[data_at:end_at]))
assert diff==61
assert h(GFX.read_bytes())=="6e47ff68253e54c3758619f7c2e7167f9b53acf03a7392dce09002720a457159"
assert h(RANK.read_bytes())=="4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa"
print("PASS: decoded 6 Unicode source strings and 6 ASCII candidate strings")
print("SOURCE",old)
print("CANDIDATE",new)
print("ARRAY_COUNT 6 ARRAY_BYTES 72, PACKAGE_BYTES 103963014")
print("DIFFERENT_NATIVE_BYTES",diff,"OTHER_BYTES_IDENTICAL")
print("V130_UI_SHA_UNCHANGED, V127_RANKDATA_SHA_UNCHANGED")
print("NOT_INSTALLED, RUNTIME_VISUAL_PENDING")
