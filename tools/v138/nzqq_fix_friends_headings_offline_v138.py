"""v138 offline-only Friends Setup static heading word-wrap fit.
Leave Mk, radio options, all event handlers and v137 Members intact.
"""
from pathlib import Path
from hashlib import sha256
import xml.etree.ElementTree as ET
assert __debug__
R=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
OLD=R/"FriendsPanel_v137_MEMBERS_AND_SETTINGS_OFFLINE_CANDIDATE.gfx"
XML=R/"FriendsPanel_v137_MEMBERS_AND_SETTINGS_OFFLINE_CANDIDATE.xml"
NEW=R/"FriendsPanel_v138_SETTINGS_HEADER_FIT_OFFLINE_CANDIDATE.gfx"
old=OLD.read_bytes()
sha=lambda b:sha256(b).hexdigest()
assert len(old)==385448
assert sha(old)=="d59d3160156fd8046e98bed3e18ff804da3d6ec0988f81f42de16a116c9bfc40"
xml=ET.parse(XML).getroot()
headers=[("526","Messages    ","Alerts"),("528","Friend Settings   ","Setup")]
out=bytearray(old)
ranges=[]
for cid,previous,display in headers:
 elements=[e for e in xml.iter("item") if e.get("type")=="DefineEditTextTag" and e.get("characterID")==cid]
 assert len(elements)==1
 e=elements[0]
 assert e.get("initialText")==previous,(cid,repr(e.get("initialText")))
 assert e.get("wordWrap")=="true" and e.get("multiline")=="true"
 source=previous.encode("utf8")
 target=display.encode("ascii").ljust(len(source),b" ")
 assert len(source)==len(target)
 occurrences=[i for i in range(len(old)) if old.startswith(source,i)]
 assert len(occurrences)==1,(cid,occurrences)
 pos=occurrences[0]
 out[pos:pos+len(source)]=target
 ranges.append((pos,pos+len(source),cid))
 print("HEADING",cid,"FROM",repr(previous),"TO",repr(display),"AT",pos,"BYTES",len(source))
new=bytes(out)
assert len(new)==len(old)==385448
diff=[i for i,(a,b) in enumerate(zip(old,new)) if a!=b]
assert diff and all(any(start<=i<end for start,end,_ in ranges) for i in diff)
for tok in (b"Members     ",b"Act.  ",b"Mk    "):
 assert old.count(tok)==new.count(tok)
if NEW.exists():assert NEW.read_bytes()==new,"Candidate changed unexpectedly"
else:NEW.write_bytes(new)
print("NEW_SHA",sha(new),"SIZE",len(new),"CHANGED_BYTES",len(diff))
print("NO_GAME_FILE_MODIFIED")
