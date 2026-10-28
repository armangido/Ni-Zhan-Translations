"""Verify both v132 Friends clones against exact FFDec XML and modified AVM1 code."""
from pathlib import Path
import hashlib, xml.etree.ElementTree as ET, collections
R=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
old=(R/"FriendsPanel_Resource.gfx").read_bytes()
new=(R/"FriendsPanel_v132_COMPACT_AND_HEADER_WIDTH_OFFLINE_CANDIDATE.gfx").read_bytes()
sha=lambda x:hashlib.sha256(x).hexdigest()
assert len(old)==len(new)==385448
assert sha(old)=="1c05f4a5493e97826007050d2e1767ad36d6d2ad618f316c70c30080e2b11177"
assert sha(new)=="b592a41b460e15bbb5b93f740ed12836ad3cef79f84b417c14d4325423042f35"
assert old[:8]==new[:8]
a=list(ET.parse(R/"FriendsPanel_Resource.xml").getroot().iter())
b=list(ET.parse(R/"FriendsPanel_v132_COMPACT_AND_HEADER_WIDTH_OFFLINE_CANDIDATE.xml").getroot().iter())
assert len(a)==len(b)==18081
diff=[]
for i,(x,y) in enumerate(zip(a,b)):
    assert x.tag==y.tag and (x.text or "").strip()==(y.text or "").strip()
    keys={k for k in x.attrib.keys()|y.attrib.keys() if x.attrib.get(k)!=y.attrib.get(k)}
    if keys:
        assert keys=={"actionBytes"} and x.get("type") in ("DoActionTag","DoInitActionTag","CLIPACTIONRECORD")
        assert len(x.get("actionBytes"))==len(y.get("actionBytes"))
        diff.append(x.get("type"))
assert collections.Counter(diff)=={"DoActionTag":1,"DoInitActionTag":1,"CLIPACTIONRECORD":9}
changed=sum(x!=y for x,y in zip(old,new))
assert changed==103,changed
s=(R/"FriendsPanel_v132_Header_Scripts/scripts/frame_1/DoAction.as").read_text(encoding="utf8")
assert "PlayedFriend.StateHeader._width != 26" in s
assert "PlayedFriend.StateHeader.setSize(26,23)" in s
assert "PlayedFriend.StateHeader._x = 195" in s
assert "PlayedFriend.InteractionHeader.setSize(80,23)" in s
print("PASS: XML_NODES",len(a),"CHANGED_ACTION_RECORDS",len(diff),"DIFFERING_BINARY_BYTES",changed)
print("CANDIDATE_SHA",sha(new),"BYTE_LENGTH",len(new))
print("MARK_BOUNDS_195..221 STATUS_221.5..301.5; VISUAL_FIT_NOT_PROVEN")
