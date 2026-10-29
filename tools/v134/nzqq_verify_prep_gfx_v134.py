"""Independent structural audit of v134 Prep GFX; no game writes."""
from pathlib import Path
import xml.etree.ElementTree as E
from hashlib import sha256
from collections import Counter
R=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
A=R/"PrepTabs_Resource.gfx"
B=R/"v134_Prep_EXACT_SIZE_TRANSLATED.gfx"
AX=R/"PrepTabs_Resource.xml"
BX=R/"v134_Prep_EXACT_SIZE_TRANSLATED.xml"
sha=lambda b:sha256(b).hexdigest()
a=A.read_bytes();b=B.read_bytes()
assert len(a)==len(b)==889253
assert sha(a)=="896fe58f8b09950709c8cd067bbd186c0054f3414685a95e7ae5bb635e5fb272"
assert sha(b)=="6bc0bc2631a2d133f938bc524c9a9f523d47545dab21d0cc3698a8b836d799d8"
assert a[:8]==b[:8] and a[:4]==b"GFX\x09"
def readroot(p):
 return E.parse(p).getroot()
orig=readroot(AX);cand=readroot(BX)
oa=list(orig.iter());nb=list(cand.iter())
assert len(oa)==len(nb)==55929
diff=[]
for i,(x,y) in enumerate(zip(oa,nb)):
 assert x.tag==y.tag,(i,x.tag,y.tag)
 assert (x.text or "").strip()==(y.text or "").strip(),(i,"text")
 different={k for k in x.attrib.keys()|y.attrib.keys() if x.attrib.get(k)!=y.attrib.get(k)}
 if different:
  assert different=={"actionBytes"},(i,x.tag,x.get("type"),different)
  assert x.get("type")=="DoActionTag",(i,x.get("type"))
  assert len(x.attrib["actionBytes"])==len(y.attrib["actionBytes"]),(i,"script length differs")
  diff.append((i,x,y))
assert len(diff)==1,len(diff)
i,x,y=diff[0]
oldaction=bytes.fromhex(x.attrib["actionBytes"])
newaction=bytes.fromhex(y.attrib["actionBytes"])
assert len(oldaction)==len(newaction)==20833
oldat=a.find(oldaction);newat=b.find(newaction)
assert oldat==newat and oldat>=0
assert a.count(oldaction)>=1 and b.count(newaction)==1
assert a[:oldat]==b[:oldat] and a[oldat+len(oldaction):]==b[oldat+len(oldaction):]
for zh,en in [("猎场","Hunt"),("塔防","Tower"),("钢铁战士","Steel"),("技能","Skill"),("变异","Mut."),("宠物觉醒","Pet Awk.")]:
 assert zh.encode("utf8") in newaction and en.encode("ascii") in newaction
assert b"UpdateMainMenuName" in newaction
assert b"MainMenuTypeArray" in newaction
changed=sum(q!=r for q,r in zip(a,b))
print("GFX_SOURCE_SHA",sha(a))
print("GFX_CANDIDATE_SHA",sha(b))
print("XML_NODES",len(oa),"ONLY_CHANGED_ACTION_NODES",len(diff))
print("SCRIPT_AT",oldat,"SCRIPT_BYTES",len(oldaction))
print("BINARY_CHANGED_BYTES",changed,"STRUCTURE_IDENTICAL_OTHER_BYTES")
print("EXACT_6_TRANSLATION_GUARDS_PRESENT")
print("GAME_FILES_NOT_MODIFIED; NO_VISUAL_QA")
