"""Independent read-only v136 Friends Settings GFX structural and behavior check."""
from pathlib import Path
import xml.etree.ElementTree as E
from collections import Counter
from hashlib import sha256
R=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
A=R/"FriendsPanel_v133_ROW_ACTION_AND_NICKNAME_OFFLINE.gfx"
B=R/"FriendsPanel_v136_SETTINGS_AND_ROW_OFFLINE_CANDIDATE.gfx"
AX=R/"FriendsPanel_v133_ROW_ACTION_AND_NICKNAME_OFFLINE.xml"
BX=R/"FriendsPanel_v136_SETTINGS_AND_ROW_OFFLINE_CANDIDATE.xml"
sha=lambda b:sha256(b).hexdigest()
a=A.read_bytes();b=B.read_bytes()
assert len(a)==len(b)==385448
assert sha(a)=="1aa9cbf8a2bfab714ee62efcdd732963d383eca0e6c7abaae99d3f5a55cf1159"
assert sha(b)=="10447ce43060f05fe57b10ba38fa953801a4f8f80e4e8ecf1dd06548069f1d59"
assert a[:8]==b[:8] and a[:4]==b"GFX\x09"
oa=list(E.parse(AX).getroot().iter())
nb=list(E.parse(BX).getroot().iter())
assert len(oa)==len(nb)==18081
changed=[]
for i,(x,y) in enumerate(zip(oa,nb)):
 assert x.tag==y.tag and (x.text or "").strip()==(y.text or "").strip()
 fields={k for k in x.attrib.keys()|y.attrib.keys() if x.attrib.get(k)!=y.attrib.get(k)}
 if fields:
  kind=x.get("type")
  assert fields==({"initialText"} if kind=="DefineEditTextTag" else {"actionBytes"}),(i,kind,fields)
  assert kind in ("DefineEditTextTag","CLIPACTIONRECORD","DoInitActionTag")
  if "actionBytes" in fields:
   assert len(x.get("actionBytes",""))==len(y.get("actionBytes",""))
  changed.append((i,kind))
types=Counter(kind for _,kind in changed)
assert types==Counter({"DefineEditTextTag":3,"CLIPACTIONRECORD":9,"DoInitActionTag":1}),types
diff=[i for i,(x,y) in enumerate(zip(a,b)) if x!=y]
assert len(diff)==414,len(diff)
s=R/"FriendsPanel_v136_Scripts/scripts/__Packages/FriendSetData.as"
assert s.is_file(),"FFDec export of FriendSetData class missing"
src=s.read_text(encoding="utf8",errors="replace")
for marker in ('this.RadioBox_RefuseAddFriend.label = "No friend requests','this.RadioBox_AllowAddFriendByAnyone.label = "Anyone may add me','this.RadioBox_AllowAddFriendNeedIdentity.label = "Verify friend requests'):
 assert marker in src,marker
for marker in ("OnRecieveMessageFromStrangerChanged","OnIdentitySettingChanged","ConfirmSetDataPanel","GeneralPlayerList:SavePrivateSettings"):
 assert marker in src
script_root=R/"FriendsPanel_v136_Scripts/scripts/DefineSprite_530_setDataPanel/frame_1"
assert script_root.exists()
print("PASS XML_NODES",len(oa),"DIFFERENCES",dict(types))
print("PASS IN_PLACE_BYTE_CHANGES",len(diff),"GFX_BYTES",len(b))
print("PASS RUNTIME_RADIO_LABELS_AND_ORIGINAL_PRIVACY_CALLBACKS")
print("CANDIDATE_SHA",sha(b))
print("NO_INSTALLED_FILE_CHANGED; IN_GAME_FIT_PENDING")
