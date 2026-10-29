"""v137 offline-only Members button fit: remove leading label padding.

Patch ONLY bottom 'Members' button constructor sprite 730/CLIPACTIONRECORD.
Preserve separate popup heading PlayedFriend.PanelName_txt, Friends button,
all events, binary size and v136 settings captions.
"""
from pathlib import Path
import hashlib,xml.etree.ElementTree as ET
if not __debug__:raise RuntimeError("Refusing optimized Python")
R=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
SRC=R/"FriendsPanel_v136_SETTINGS_AND_ROW_OFFLINE_CANDIDATE.gfx"
XML=R/"FriendsPanel_v136_SETTINGS_AND_ROW_OFFLINE_CANDIDATE.xml"
OUT=R/"FriendsPanel_v137_MEMBERS_AND_SETTINGS_OFFLINE_CANDIDATE.gfx"
SHA="10447ce43060f05fe57b10ba38fa953801a4f8f80e4e8ecf1dd06548069f1d59"
sha=lambda b:hashlib.sha256(b).hexdigest()
b=SRC.read_bytes()
assert len(b)==385448 and sha(b)==SHA
root=ET.parse(XML).getroot()
old=b"  Members   "
new=b"Members     "
assert len(old)==len(new)==12
hits=[i for i in range(len(b)) if b.startswith(old,i)]
assert hits==[100353,141754],hits
clip=[x for x in root.iter("item") if x.get("type")=="CLIPACTIONRECORD" and x.get("actionBytes") and old in bytes.fromhex(x.get("actionBytes"))]
assert len(clip)==1
action=bytes.fromhex(clip[0].get("actionBytes"))
assert len(action)==446
start=b.find(action)
assert start>=0 and b.count(action)==1
at=start+action.index(old)
assert at==141754,at
# The other padded string is a separate popup title assignment, not this button.
assert b[100353:100365]==old
modified=bytearray(b)
modified[at:at+len(old)]=new
output=bytes(modified)
assert len(output)==len(b)
assert output[100353:100365]==old
assert output[at:at+len(new)]==new
assert output[:at]==b[:at] and output[at+len(new):]==b[at+len(old):]
assert output.count(b"  Friends   ")==b.count(b"  Friends   ")
if OUT.exists():assert OUT.read_bytes()==output,"Refuse overwrite of unexpected candidate"
else:OUT.write_bytes(output)
changed=[i for i,(x,y) in enumerate(zip(b,output)) if x!=y]
print("CLIP_LABEL_SOURCE",old,"NEW",new)
print("GFX_OFFSET",at,"CHANGED_BYTES",len(changed),"AT",changed)
print("GFX_SHA",sha(output),"SIZE",len(output))
print("ORIGINAL_POPUP_HEADING_AND_FRIENDS_BUTTON_UNMODIFIED")
print("OFFLINE_ONLY_NO_GAME_WRITES")
