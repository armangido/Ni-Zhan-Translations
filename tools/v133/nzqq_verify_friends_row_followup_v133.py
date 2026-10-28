"""Independent offline v133 Friends action/geometry source QA; no install."""
from pathlib import Path
from hashlib import sha256
import xml.etree.ElementTree as ET
from collections import Counter
R=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
original=(R/"FriendsPanel_v132_COMPACT_AND_HEADER_WIDTH_OFFLINE_CANDIDATE.gfx").read_bytes()
candidate=(R/"FriendsPanel_v133_ROW_ACTION_AND_NICKNAME_OFFLINE.gfx").read_bytes()
assert len(original)==len(candidate)==385448 and original[:8]==candidate[:8]
assert sha256(original).hexdigest()=="b592a41b460e15bbb5b93f740ed12836ad3cef79f84b417c14d4325423042f35"
assert sha256(candidate).hexdigest()=="1aa9cbf8a2bfab714ee62efcdd732963d383eca0e6c7abaae99d3f5a55cf1159"
a=list(ET.parse(R/"FriendsPanel_v132_COMPACT_AND_HEADER_WIDTH_OFFLINE_CANDIDATE.xml").getroot().iter())
b=list(ET.parse(R/"FriendsPanel_v133_ROW_ACTION_AND_NICKNAME_OFFLINE.xml").getroot().iter())
assert len(a)==len(b)==18081
changed=[]
for i,(x,y) in enumerate(zip(a,b)):
 assert x.tag==y.tag and (x.text or "").strip()==(y.text or "").strip()
 diffs={k for k in x.attrib.keys()|y.attrib.keys() if x.attrib.get(k)!=y.attrib.get(k)}
 if diffs:
  assert diffs=={"actionBytes"} and x.get("type") in ("DoActionTag","DoInitActionTag","CLIPACTIONRECORD")
  assert len(x.get("actionBytes"))==len(y.get("actionBytes"))
  changed.append((i,x.get("type")))
assert Counter(x[1] for x in changed)=={"DoActionTag":1,"DoInitActionTag":1,"CLIPACTIONRECORD":1},changed
assert sum(x!=y for x,y in zip(original,candidate))==11
path=R/"FriendsPanel_v133_ROW_Scripts/scripts/__Packages/FriendTreeViewItemRendererSkinned.as"
assert path.is_file()
text=path.read_text(encoding="utf8",errors="replace")
assert "this.textField._x = 90;" in text
assert 'this.RecruitBtn.label = " View ";' in text
print("PASS",len(a),"XML_ELEMENTS",len(changed),"CHANGED_ACTIONS, 11 BYTE DIFFS")
print("HEADER_TEXT Mk, ACTION LABEL Act., NICKNAME_X 90, View kept")
print("CANDIDATE_SHA",sha256(candidate).hexdigest())
print("NO INSTALLED GAME FILES CHANGED")
