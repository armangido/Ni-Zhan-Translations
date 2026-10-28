"""Independent, read-only v137 Members button exact-layout-change check."""
from pathlib import Path
from hashlib import sha256
import xml.etree.ElementTree as ET
from collections import Counter
R=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
A=R/"FriendsPanel_v136_SETTINGS_AND_ROW_OFFLINE_CANDIDATE.gfx"
B=R/"FriendsPanel_v137_MEMBERS_AND_SETTINGS_OFFLINE_CANDIDATE.gfx"
AX=R/"FriendsPanel_v136_SETTINGS_AND_ROW_OFFLINE_CANDIDATE.xml"
BX=R/"FriendsPanel_v137_MEMBERS_AND_SETTINGS_OFFLINE_CANDIDATE.xml"
sha=lambda b:sha256(b).hexdigest()
a=A.read_bytes();b=B.read_bytes()
assert len(a)==len(b)==385448
assert sha(a)=="10447ce43060f05fe57b10ba38fa953801a4f8f80e4e8ecf1dd06548069f1d59"
assert sha(b)=="d59d3160156fd8046e98bed3e18ff804da3d6ec0988f81f42de16a116c9bfc40"
assert a[:8]==b[:8] and a[:4]==bytes((71,70,88,9))
roots=[list(ET.parse(p).getroot().iter()) for p in (AX,BX)]
assert len(roots[0])==len(roots[1])==18081
changed=[]
for i,(x,y) in enumerate(zip(*roots)):
 assert x.tag==y.tag and (x.text or "").strip()==(y.text or "").strip()
 delta={k for k in x.attrib.keys()|y.attrib.keys() if x.attrib.get(k)!=y.attrib.get(k)}
 if delta:
  assert delta=={"actionBytes"} and x.get("type")=="CLIPACTIONRECORD",(i,x.get("type"),delta)
  old=bytes.fromhex(x.get("actionBytes"));new=bytes.fromhex(y.get("actionBytes"))
  assert len(old)==len(new)==446
  assert old.count(b"  Members   ")==1 and new.count(b"Members     ")==1
  assert a.find(old)==b.find(new)>0
  changed.append((i,old,new))
assert len(changed)==1,changed
diff=[i for i,(x,y) in enumerate(zip(a,b)) if x!=y]
assert diff==list(range(141754,141763)),diff
assert a[100353:100365]==b[100353:100365]==b"  Members   "
assert a.count(b"  Friends   ")==b.count(b"  Friends   ")
p=R/"FriendsPanel_v137_Scripts/scripts/frame_1/PlaceObject2_730_ButtonFriend02_14/CLIPACTIONRECORD on(construct).as"
assert p.is_file(),p
text=p.read_text(encoding="utf8",errors="replace")
assert 'labelID = "Members     ";' in text,text[:220]
assert 'this' in text or 'labelID' in text
print("PASS_XML_NODES",len(roots[0]),"ONLY_MODIFIED_CLIP_ACTION",changed[0][0])
print("PASS_GFX_SIZE",len(a),"DIFF_BYTES",len(diff),"AT",diff)
print("PASS_ORIGINAL_POPUP_MEMBERS_TITLE_AND_FRIENDS_BUTTON_UNCHANGED")
print("PASS_EXPORTED_AS2_BOTTOM_MEMBERS_BUTTON_LABEL")
print("CANDIDATE_SHA",sha(b))
print("NO_INSTALLED_GAME_CHANGES_NO_VISUAL_QA")
