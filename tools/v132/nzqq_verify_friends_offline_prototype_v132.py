"""Independent read-only FFDec XML and AS2 parse/diff for local v132 Friends candidate."""
from pathlib import Path
import xml.etree.ElementTree as E
import hashlib
from collections import Counter

if not __debug__:raise RuntimeError("Do not run with -O")
ROOT=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
orig=(ROOT/"FriendsPanel_Resource.gfx").read_bytes()
new=(ROOT/"FriendsPanel_v132_COMPACT_LABELS_OFFLINE_CANDIDATE.gfx").read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert len(orig)==len(new)==385448 and orig[:8]==new[:8]
assert sha(orig)=="1c05f4a5493e97826007050d2e1767ad36d6d2ad618f316c70c30080e2b11177"
assert sha(new)=="274708d69e8239de80434d6e9b08066bdfb8bbec8c29835f483a48150f27d8d0"
old=E.parse(ROOT/"FriendsPanel_Resource.xml").getroot()
fresh=E.parse(ROOT/"FriendsPanel_v132_COMPACT_LABELS_OFFLINE_CANDIDATE.xml").getroot()
a=list(old.iter());b=list(fresh.iter())
assert len(a)==len(b)
changes=[]
for k,(x,y) in enumerate(zip(a,b)):
    assert x.tag==y.tag
    assert (x.text or "").strip()==(y.text or "").strip()
    diff={n for n in x.attrib.keys()|y.attrib.keys() if x.attrib.get(n)!=y.attrib.get(n)}
    if diff:
        assert diff=={"actionBytes"},(k,x.get("type"),diff)
        assert x.get("type") in ("DoActionTag","DoInitActionTag","CLIPACTIONRECORD")
        assert len(x.attrib["actionBytes"])==len(y.attrib["actionBytes"])
        changes.append((k,x.get("type")))
kind=Counter(t for _,t in changes)
assert kind=={"CLIPACTIONRECORD":9,"DoActionTag":1,"DoInitActionTag":1},kind
old_scripts=ROOT/"FriendsPanel_Resource_Scripts/scripts"
new_scripts=ROOT/"FriendsPanel_v132_Candidate_Scripts/scripts"
all_old={p.relative_to(old_scripts).as_posix():p for p in old_scripts.rglob("*.as")}
all_new={p.relative_to(new_scripts).as_posix():p for p in new_scripts.rglob("*.as")}
assert all_old.keys()==all_new.keys()
# Script byte diffs are only meaningful if an XML actionBytes tag changed.
# FFDec may vary inferred class variable declarations between export runs.
changed_script_names=[name for name in all_old if all_old[name].read_bytes()!=all_new[name].read_bytes()]
source_gfx=orig
new_gfx=new
changed_bytes=sum(a!=b for a,b in zip(orig,new))
assert changed_bytes==101,changed_bytes
assert len(changes)==11
c_root=(new_scripts/"frame_1/DoAction.as").read_text(encoding="utf8",errors="replace")
assert "PlayedFriend.StateHeader._x = 195;" in c_root, "Header alignment remains unpatched"
assert "Status" in c_root and "State" in c_root
assert 'PlayedFriend.RankHeader.label = " Lv.  ";' in c_root
assert 'PlayedFriend.StateHeader.label = " Mk.  ";' in c_root
print("XML_NODES",len(a),"CHANGED_XML_NODES",len(changes),"NODE_KINDS",dict(kind))
print("BINARY_BYTES_CHANGED",changed_bytes,"SIZE_DELTA",len(new)-len(orig))
print("ORIGINAL",sha(orig),"CANDIDATE",sha(new))
print("SCRIPTS_EXPORT_COUNT",len(all_old),"SCRIPTS_TEXT_CHANGED",len(changed_script_names))
print("CHANGED_SCRIPT_PATHS",changed_script_names[:25])
print("HEADER_X_OVERRIDE_195_STILL_PRESENT = true: ROOT_GEOMETRY_NOT_FIXED")
print("PASS: ONLY 11 AVM1 ACTION RECORD ATTRIBUTES DIFFER, NO GRAPHICS CHANGED")
