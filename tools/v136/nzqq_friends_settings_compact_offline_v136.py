"""v136 OFFLINE-ONLY: exact site translation of Friends Settings UI.

Patch only validated literal caption bytes within sprite 530 settings controls,
three static heading EditText tags, and sprite 952 FriendSetData InitRadioButtons.
Preserve every clip action size, binary file length, privacy behavior and save
callbacks. Fixed UTF-8 byte length via right-padding ASCII spaces.
"""
from pathlib import Path
import hashlib,xml.etree.ElementTree as ET
from collections import Counter
if not __debug__:raise RuntimeError("Refuse Python -O")
R=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
SRC=R/"FriendsPanel_v133_ROW_ACTION_AND_NICKNAME_OFFLINE.gfx"
XML=R/"FriendsPanel_v133_ROW_ACTION_AND_NICKNAME_OFFLINE.xml"
OUT=R/"FriendsPanel_v136_SETTINGS_AND_ROW_OFFLINE_CANDIDATE.gfx"
BASE_SHA="1aa9cbf8a2bfab714ee62efcdd732963d383eca0e6c7abaae99d3f5a55cf1159"
TRANSLATIONS=[
 ("好友系统设置","Friend Settings",1),
 ("信息接收","Messages",1),
 ("身份验证","Requests",1),
 ("禁止陌生人邀请","Block invites",1),
 ("接收陌生人发送的密语信息","Receive stranger DMs",1),
 ("接收其他好友的上线提示信息提醒","Friend online alerts",1),
 ("接收战队成员的上线提示信息提醒","Teammate online alerts",1),
 ("能通过QQ号码找到我","Find me by QQ",1),
 ("允许好友追踪自己的位置","Allow friend tracking",1),
 ("不允许任何人加我为好友","No friend requests",2),
 ("加我为好友需要进行身份验证","Verify friend requests",2),
 ("Anyone can add me as a friend ","Anyone may add me",2)
]
assert len({old for old,_,_ in TRANSLATIONS})==len(TRANSLATIONS)
sha=lambda b:hashlib.sha256(b).hexdigest()
original=SRC.read_bytes()
assert len(original)==385448 and sha(original)==BASE_SHA
xml=ET.parse(XML).getroot()
parents={child:parent for parent in xml.iter() for child in parent}
edit_fields={"好友系统设置":"528","信息接收":"526","身份验证":"527"}
found=[]
for e in xml.iter("item"):
 typ=e.get("type","")
 if typ=="DefineEditTextTag" and e.get("initialText") in edit_fields:
  old=e.get("initialText")
  assert e.get("characterID")==edit_fields[old]
  token=old.encode("utf8")
  positions=[i for i in range(len(original)) if original.startswith(token,i)]
  # '身份验证' is also a suffix of two longer radio labels.  The
  # independent static EditText tag 527 is in the headings block at 61703.
  if old=="身份验证":
   positions=[i for i in positions if 61500<=i<61900]
   assert positions==[61703],positions
  assert len(positions)==1,(old,positions)
  found.append((old,positions[0],"static_edit"))
 elif typ=="CLIPACTIONRECORD" and e.get("actionBytes"):
  ab=bytes.fromhex(e.get("actionBytes"))
  # Static heading fragments may occur inside longer checkbox/radio captions.
  # Only the full control-specific caption literals are handled here.
  maybe=[t for t,_,_ in TRANSLATIONS if t not in edit_fields and t.encode("utf8") in ab]
  if not maybe:continue
  owner=e
  while owner is not None and owner.get("type")!="DefineSpriteTag":owner=parents.get(owner)
  assert owner is not None and owner.get("spriteId")=="530",(maybe,owner.attrib if owner is not None else None)
  at=original.find(ab)
  assert at>=0 and original.count(ab)==1,maybe
  for t in maybe:
   data=t.encode("utf8")
   assert ab.count(data)==1
   found.append((t,at+ab.index(data),"clip_530"))
 elif typ=="DoInitActionTag" and e.get("spriteId")=="952":
  ab=bytes.fromhex(e.get("actionBytes",""))
  at=original.find(ab)
  assert at>=0 and original.count(ab)==1
  for term in ("不允许任何人加我为好友","加我为好友需要进行身份验证","Anyone can add me as a friend "):
   data=term.encode("utf8")
   assert ab.count(data)==1,(term,ab.count(data))
   found.append((term,at+ab.index(data),"FriendSetData_952"))
expected={term:count for term,_,count in TRANSLATIONS}
seen=Counter(x[0] for x in found)
assert seen==expected,(seen,expected)
assert len({pos for _,pos,_ in found})==len(found)
changed=bytearray(original)
for term,english,expected_n in TRANSLATIONS:
 payload=term.encode("utf8")
 new=english.encode("ascii")
 assert len(new)<=len(payload),(term,english,len(new),len(payload))
 replacement=new.ljust(len(payload),b" ")
 for term2,pos,kind in found:
  if term2!=term:continue
  assert original[pos:pos+len(payload)]==payload
  changed[pos:pos+len(payload)]=replacement
  print("PATCH",repr(english),"KIND",kind,"OFFSET",pos,"BYTES",len(payload),"PADDING",len(payload)-len(new))
result=bytes(changed)
assert len(result)==len(original)
assert result[:8]==original[:8]
boundaries=[(at,at+len(name.encode("utf8"))) for name,at,_ in found]
diff=[i for i,(a,b) in enumerate(zip(original,result)) if a!=b]
assert diff and all(any(a<=i<b for a,b in boundaries) for i in diff)
if OUT.exists():assert OUT.read_bytes()==result,"Refuse overwrite of unexpected local candidate"
else:OUT.write_bytes(result)
print("STAGED_GFX",OUT)
print("V136_SHA256",sha(result),"ORIGINAL_SHA256",sha(original))
print("TOTAL_PATCHED_LITERALS",len(found),"CHANGED_BYTES",len(diff),"SIZE",len(result))
print("NO_GAME_FILE_MODIFIED; SCREEN_FIT_STILL_UNTESTED")
