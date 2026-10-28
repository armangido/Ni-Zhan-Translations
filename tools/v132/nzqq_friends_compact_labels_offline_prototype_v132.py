"""v132 local-only AVM1 caption prototype for GeneralPlayerList Friends.
NEVER writes TGame, does not alter button click actions, data models or event IDs.
Works only with exact pinned v130 GFX resource and FFDec XML matching its source.
"""
from pathlib import Path
from hashlib import sha256
import xml.etree.ElementTree as ET
from collections import defaultdict

if not __debug__:
    raise RuntimeError("Python -O disables assertions; refuse execution")
P=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
ORIG=P/"FriendsPanel_Resource.gfx"
XML=P/"FriendsPanel_Resource.xml"
OUT=P/"FriendsPanel_v132_COMPACT_LABELS_OFFLINE_CANDIDATE.gfx"
SHA="1c05f4a5493e97826007050d2e1767ad36d6d2ad618f316c70c30080e2b11177"
source=ORIG.read_bytes()
assert len(source)==385448 and sha256(source).hexdigest()==SHA
root=ET.parse(XML).getroot()
parent={c:p for p in root.iter() for c in p}
def context(e):
    parent_place=None
    owner=None
    p=parent.get(e)
    while p is not None:
        if p.get("type","").startswith("PlaceObject") and parent_place is None:parent_place=p
        if p.get("type")=="DefineSpriteTag" and owner is None:owner=p
        p=parent.get(p)
    return (owner.get("spriteId") if owner is not None else None,parent_place.get("depth") if parent_place is not None else None)
def avm1(e):return bytes.fromhex(e.get("actionBytes",""))
def edit_text(blob,replacements):
    result=blob
    for old,new in replacements:
        old=old.encode("utf8");new=new.encode("utf8")
        assert len(old)==len(new),(old,new)
        assert result.count(old)==1,("Source not unique",old,result.count(old))
        result=result.replace(old,new)
    assert len(result)==len(blob)
    return result

changes=[]
# Localized, render-compact labels. Spacing only pads to original byte lengths.
clip_targets={
("750","52"):[(" Add Friend ","  Friend +  ")],
("750","56"):[(" Add group  ","  Group +   ")],
("750","64"):[("附近玩家","   Nearby   ")],
("750","60"):[("设置","Setup ")],
("866","17"):[("Player Name ","    Name    ")],
("866","29"):[("默契"," Bond ")],
("866","35"):[("默契"," Bond ")],
("866","41"):[("默契"," Bond ")],
("866","47"):[(" Rank "," Lv.  ")],
}
targets_found=set()
for e in root.iter("item"):
    if e.get("type")!="CLIPACTIONRECORD":continue
    context_id=context(e)
    if context_id not in clip_targets:continue
    targets_found.add(context_id)
    old=avm1(e)
    new=edit_text(old,clip_targets[context_id])
    changes.append(("CLIP",context_id,old,new))
assert targets_found==set(clip_targets),(targets_found,set(clip_targets))

# Runtime Friends panel labels; changes only exact whole strings in
# the 43,158-byte root frame-1 DoAction, not related movie functions.
root_actions=[e for e in root.iter("item") if e.get("type")=="DoActionTag" and len(avm1(e))==43158]
assert len(root_actions)==1
e=root_actions[0]
old=avm1(e)
new=edit_text(old,[(" Rank "," Lv.  "),(" Mark "," Mk.  "),
                   ("Status "," State "),("默契"," Bond "),("操作","Action")])
changes.append(("ROOT",(None,"frame_1"),old,new))

# Friend row renderer, and only this one class, has Review button label.
init_actions=[e for e in root.iter("item") if e.get("type")=="DoInitActionTag" and e.get("spriteId")=="943"]
assert len(init_actions)==1
old=avm1(init_actions[0])
new=edit_text(old,[("Review"," View ")])
changes.append(("INIT",("943",None),old,new))

# Deduplicate three identical default 'Bond' header clip records:
# all three actual matching regions are replaced simultaneously.
distinct={}
for kind,key,old,new in changes:
    if old in distinct:
        prev_new,old_keys=distinct[old]
        assert prev_new==new
        old_keys.append(key)
    else:
        distinct[old]=(new,[key])

result=bytes(source)
edit_bounds=[]
for orig,(modified,keys) in sorted(distinct.items(),key=lambda e:-len(e[0])):
    positions=[]
    start=0
    while True:
        at=result.find(orig,start)
        if at<0:break
        positions.append(at);start=at+len(orig)
    assert len(positions)==len(keys),(len(positions),len(keys),keys)
    assert all(result[at:at+len(orig)]==orig for at in positions)
    for at in positions:edit_bounds.append((at,at+len(orig),keys))
    result=result.replace(orig,modified)
assert len(result)==len(source)==385448
assert source[:4]==result[:4] and source[:8]==result[:8]
assert result!=source
changed=[i for i,(a,b) in enumerate(zip(source,result)) if a!=b]
assert changed and all(any(a<=i<b for a,b,_ in edit_bounds) for i in changed)
assert all(a>=8 and b<=len(source) for a,b,_ in edit_bounds)
assert len(changed)<220,("Too many changed bytes",len(changed))
if OUT.exists():
    assert OUT.read_bytes()==result,"Refusing overwrite of modified candidate"
else:
    OUT.write_bytes(result)
print("SOURCE",SHA,"bytes",len(source))
print("OFFLINE_CANDIDATE_SHA",sha256(result).hexdigest(),"bytes",len(result))
print("CHANGED_BINARY_BYTES",len(changed),"ACTION_RECORDS_SELECTED",len(changes),"UNIQUE_PAYLOADS",len(distinct))
for start,end,keys in sorted(edit_bounds):
    print("PATCH_REGION",start,end-start,keys)
print("NO_GAME_FILES_TOUCHED; REST_OF_GFX_BYTE_IDENTICAL; NOT_INSTALLED")
