"""Independent v138 dual-source QA: F4 Prep 5 entry config + Friends headings."""
from pathlib import Path
from hashlib import sha256
from cryptography.hazmat.primitives.ciphers import Cipher,algorithms,modes
import xml.etree.ElementTree as E
import zlib,struct
GAME=next(p for p in Path("D:/WeGame").iterdir() if p.name.endswith("(30)"))/"TGame"
R=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
sha=lambda x:sha256(x).hexdigest()
def decode_ui(data):
 assert data[:4]==bytes([244]*4)
 crypt=Cipher(algorithms.AES(b"TGAMEINIFILESKEY"),modes.ECB()).decryptor().update(data[4:])
 plain=zlib.decompress(crypt[4:])
 assert struct.unpack_from("<I",crypt)[0]==len(plain)
 return plain.decode("gb18030")
src=(GAME/"Config/DefaultUI.ini").read_bytes()
candidate=(R/"DefaultUI_v138_FIRST_FIVE_PREP_TABS_OFFLINE.ini").read_bytes()
assert sha(src)=="8cfe99cf6c07b9c9a6174672b07c61e2ccd56d84f758568bf20d2879eb76f8d8"
assert sha(candidate)=="919944ad07abdc623d72ae4bf9c70db5cf1c2774a9f2110ccd345ed61da2d0d7"
assert len(src)==len(candidate)==89844
a=decode_ui(src).splitlines();b=decode_ui(candidate).splitlines()
assert len(a)==len(b)==6786
different=[(i+1,x,y) for i,(x,y) in enumerate(zip(a,b)) if x!=y]
assert [i for i,_,_ in different]==[3204,3205,3206,3207,3208]
for (i,x,y),typ,zh,en in zip(different,(8,9,11,3,13),("猎场","塔防","钢铁战士","技能","变异"),("Hunt","Tower","Steel","Skill","Mut.")):
 assert "Type = "+str(typ) in x and "Type = "+str(typ) in y
 assert 'Name="'+zh+'"' in x and 'Name="'+en+'"' in y
 assert x.replace('Name="'+zh+'"','Name="'+en+'"')==y
assert a[3208]==b[3208] and 'Name="杀戮"' in b[3208]
assert 'Name="Gifts",SecondClassifyArray=((Type=0,Name="Received"),(Type=1,Name="Sent"))' in b[3199]
print("PASS_UI_CONFIG_FIVE_EXACT_RESEARCH_NAMES",len(different),"SIXTH_TYPE12_UNCHANGED","GIFTS_SOURCE_ALREADY_ENGLISH")
p=R/"FriendsPanel_v137_MEMBERS_AND_SETTINGS_OFFLINE_CANDIDATE.gfx"
q=R/"FriendsPanel_v138_SETTINGS_HEADER_FIT_OFFLINE_CANDIDATE.gfx"
old=p.read_bytes();new=q.read_bytes()
assert len(old)==len(new)==385448
assert sha(old)=="d59d3160156fd8046e98bed3e18ff804da3d6ec0988f81f42de16a116c9bfc40"
assert sha(new)=="1856d11b1c01cecc6b81fbbf3ebb215344f44df763f8577f28f7d5817a4b1db9"
o=list(E.parse(R/"FriendsPanel_v137_MEMBERS_AND_SETTINGS_OFFLINE_CANDIDATE.xml").getroot().iter())
n=list(E.parse(R/"FriendsPanel_v138_SETTINGS_HEADER_FIT_OFFLINE_CANDIDATE.xml").getroot().iter())
assert len(o)==len(n)==18081
edits=[]
for i,(x,y) in enumerate(zip(o,n)):
 assert x.tag==y.tag and (x.text or "").strip()==(y.text or "").strip()
 fields={key for key in x.attrib.keys()|y.attrib.keys() if x.attrib.get(key)!=y.attrib.get(key)}
 if fields:
  assert fields=={"initialText"} and x.get("type")=="DefineEditTextTag"
  assert x.get("characterID") in ("526","528")
  edits.append((x.get("characterID"),x.get("initialText"),y.get("initialText")))
assert len(edits)==2
assert ("526","Messages    ","Alerts      ") in edits
assert ("528","Friend Settings   ","Setup             ") in edits
print("PASS_FRIENDS_GFX_XML_ELEMENTS",len(o),"TWO_STATIC_HEADING_FIELDS_ONLY","EDITS",edits)
bundle=(R/"TGUI_Movies_NewUI_v138_FRIENDS_HEADER_FIT_OFFLINE_CANDIDATE.upk").read_bytes()
live=(GAME/"CookedPC/UI/TGUI_Movies_NewUI.upk").read_bytes()
assert len(bundle)==len(live)==203473453
assert sha(live)=="b4b615b0374d7048675d9767a2f6c24690fabd42208fff6030f2f5197f9b2120"
assert sha(bundle)=="c80c70a60f6db8bf3390ab01e61f758aa5f5897b63c4e77cd02494c2af133b96"
at=9858862
assert live[:at]==bundle[:at] and live[at+385448:]==bundle[at+385448:]
assert bundle[at:at+385448]==new
assert sha(bundle[1691492:1802550])=="b2dbe6a353e6040624b119a52657acbd54b1810bf266d1c227deb5caa6c4d198"
assert sha((GAME/"Config/DefaultRankData.ini").read_bytes())=="4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa"
print("PASS_FULL_UI_203473453_BYTES_ONLY_22_CHANGED_AT_FRIENDS_HEADINGS")
print("INSTALLED_GAME_V137_AND_CONFIG_UNMODIFIED")
