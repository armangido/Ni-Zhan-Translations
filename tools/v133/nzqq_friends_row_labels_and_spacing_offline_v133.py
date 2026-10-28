"""v133 OFFLINE ONLY: residual Friends row localization/fit in v132 active GFX.
Three targeted edits, exact binary size, no installation or executable changes.
"""
from pathlib import Path
import hashlib,struct,xml.etree.ElementTree as E
if not __debug__:raise RuntimeError("Refusing Python -O")
ROOT=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
INPUT=ROOT/"FriendsPanel_v132_COMPACT_AND_HEADER_WIDTH_OFFLINE_CANDIDATE.gfx"
XML=ROOT/"FriendsPanel_v132_COMPACT_AND_HEADER_WIDTH_OFFLINE_CANDIDATE.xml"
OUTPUT=ROOT/"FriendsPanel_v133_ROW_ACTION_AND_NICKNAME_OFFLINE.gfx"
SHA="b592a41b460e15bbb5b93f740ed12836ad3cef79f84b417c14d4325423042f35"
source=INPUT.read_bytes()
assert len(source)==385448 and hashlib.sha256(source).hexdigest()==SHA
r=E.parse(XML).getroot()
getbytes=lambda n:bytes.fromhex(n.get("actionBytes",""))
# The exact MoreBtn UI label (NOT explanatory right-click field or root header).
more=[x for x in r.iter("item") if x.get("type")=="CLIPACTIONRECORD" and
      b"\xe6\x93\x8d\xe4\xbd\x9c" in getbytes(x) and len(getbytes(x))==484]
assert len(more)==1
assert source.find(getbytes(more[0]))==85413
# Row renderer DoInitAction; change only level-present nickname field x=69 to 90.
rows=[x for x in r.iter("item") if x.get("type")=="DoInitActionTag" and x.get("spriteId")=="943"]
assert len(rows)==1 and len(getbytes(rows[0]))==15240
assert source.find(getbytes(rows[0]))==320473
assert getbytes(rows[0])[10585:10590]==bytes.fromhex("07 45 00 00 00")
# Existing short Mark header label is padded, causing visual 'M' clipping.
roots=[x for x in r.iter("item") if x.get("type")=="DoActionTag" and len(getbytes(x))==43158]
assert len(roots)==1 and source.find(getbytes(roots[0]))==97483
assert getbytes(roots[0]).count(b" Mk.  ")==1
result=bytearray(source)
action_token="操作".encode("utf8")
assert result[85547:85553]==action_token
result[85547:85553]=b"Act.  "
assert result[331058:331063]==bytes.fromhex("07 45 00 00 00")
result[331058:331063]=bytes.fromhex("07 5a 00 00 00")
mark=100668
assert result[mark:mark+6]==b" Mk.  "
result[mark:mark+6]=b"Mk    "
out=bytes(result)
assert len(out)==len(source) and out[:8]==source[:8]
diff=[i for i,(x,y) in enumerate(zip(source,out)) if x!=y]
assert diff and all(i in list(range(85547,85553))+list(range(100668,100674))+[331059] for i in diff),diff
assert len(diff)<=13
if OUTPUT.exists():assert OUTPUT.read_bytes()==out,"Offline candidate differs; refuse overwrite"
else:OUTPUT.write_bytes(out)
print("CANDIDATE_SHA",hashlib.sha256(out).hexdigest())
print("CHANGED_BYTES",len(diff),"OFFSETS",diff)
print("ROW_NAME_X",69,"TO",90)
print("MOREBTN_LABEL","Act.")
print("MARK_HEADER", "Mk", "width remains 26px, rendering untested")
print("NO_INSTALLED_FILES_MODIFIED")
