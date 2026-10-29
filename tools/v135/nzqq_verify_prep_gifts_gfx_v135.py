"""Independent read-only structural check of exact-sized v135 Prep+Gifts GFX."""
from pathlib import Path
from hashlib import sha256
import xml.etree.ElementTree as ET
from collections import Counter
R=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
ORIG=R/"PrepTabs_Resource.gfx"
NEW=R/"v135_Prep_WITH_GIFTS_EXACT_SIZE.gfx"
ORIGXML=R/"PrepTabs_Resource.xml"
NEWXML=R/"v135_Prep_WITH_GIFTS_EXACT_SIZE.xml"
sha=lambda b:sha256(b).hexdigest()
a=ORIG.read_bytes();b=NEW.read_bytes()
assert len(a)==len(b)==889253
assert sha(a)=="896fe58f8b09950709c8cd067bbd186c0054f3414685a95e7ae5bb635e5fb272"
assert sha(b)=="163681cdcb809cfb7778c570e013740e0b6cfb4bc84c69408228d49d1685f630"
assert a[:8]==b[:8] and a[:4]==b"GFX\x09"
first=list(ET.parse(ORIGXML).getroot().iter())
second=list(ET.parse(NEWXML).getroot().iter())
assert len(first)==len(second)==55929
changes=[]
for index,(x,y) in enumerate(zip(first,second)):
 assert x.tag==y.tag
 assert (x.text or "").strip()==(y.text or "").strip()
 keys={k for k in x.attrib.keys()|y.attrib.keys() if x.attrib.get(k)!=y.attrib.get(k)}
 if keys:
  assert keys=={"actionBytes"} and x.get("type")=="DoActionTag",(index,x.get("type"),keys)
  assert len(x.attrib["actionBytes"])==len(y.attrib["actionBytes"])
  changes.append((index,x,y))
assert len(changes)==1,len(changes)
idx,oldnode,newnode=changes[0]
old=bytes.fromhex(oldnode.get("actionBytes"))
new=bytes.fromhex(newnode.get("actionBytes"))
assert len(old)==len(new)==20833
p=a.find(old);q=b.find(new)
assert p==q==418672
assert a[:p]==b[:p] and a[p+len(old):]==b[q+len(new):]
for zh,en in [("猎场","Hunt"),("塔防","Tower"),("钢铁战士","Steel"),("技能","Skill"),("变异","Mut."),("宠物觉醒","Pet Awk."),("收到的礼物","Received"),("发送的礼物","Sent")]:
 assert zh.encode("utf8") in new,(zh,"missing Chinese match")
 assert en.encode("ascii") in new,(en,"missing English text")
script=(R/"v135_Prep_GIFTS_Scripts/scripts/DefineSprite_2157/frame_1/DoAction.as").read_text(encoding="utf8",errors="replace")
assert '_SubMenBtn.label = "Received";' in script
assert '_SubMenBtn.label = "Sent";' in script
assert '_CurMenu.label = "Pet Awk.";' in script
assert '_SubMenBtn.label = SubMenuNameArray[CurMainIndex][i];' in script
assert 'if(_root.AvatarRoom.SubType == SubMenuTypeArray[CurMainIndex][i])' in script
assert 'addEventListener("click",this,"changeTab")' in script or '"changeTab"' in script
print("PASS XML_NODES",len(first),"ACTION_RECORDS_CHANGED",len(changes),"ACTION_BYTES",len(old))
print("PASS EXACT_GFX_LEN",len(b),"GFX_SOURCE_SHA",sha(a),"V135_SHA",sha(b))
print("BINARY_CHANGED_BYTES",sum(x!=y for x,y in zip(a,b)))
print("PASS EIGHT_CONDITIONAL_CAPTIONS 6_PREP 2_GIFTS")
print("NO_GAME_CHANGES_NOT_VISUALLY_TESTED")
