"""v139 independent read-only BattlePass GFX + Pass config candidate verifier."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from cryptography.hazmat.primitives.ciphers import Cipher,algorithms,modes
import xml.etree.ElementTree as ET
import struct,zlib
G=next(p for p in Path('D:/WeGame').iterdir() if p.name.endswith('(30)'))/'TGame'
R=Path(r'C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection')
D=R/'v139_Pass_Inspection/Dedicated'
sha=lambda b:sha256(b).hexdigest()
source=(G/'CookedPC/UI/TGUI_Movies_NewUI_BattlePass.upk').read_bytes()
new=(R/'TGUI_Movies_NewUI_BattlePass_v139_OFFLINE_CANDIDATE.upk').read_bytes()
assert len(source)==len(new)==8443578
assert sha(source)=='d583a10b48c13056548e51017c36faa3ad2ece73d8ee210e3ec2086ff1e9d35b'
assert sha(new)=='80812fb0bd2a6ee8766ed44e47b1d23413bdea3e70dad6fbe1489a78f01f10a7'
movies={592353:(42830,{'CLIPACTIONRECORD':3}),396031:(195741,{'CLIPACTIONRECORD':2,'DefineEditTextTag':2}),635662:(142594,{'CLIPACTIONRECORD':4,'DefineEditTextTag':3})}
positions=[]
for off,(size,expected) in movies.items():
 original=source[off:off+size];modified=new[off:off+size]
 assert len(original)==len(modified)==size
 assert original[:8]==modified[:8]
 assert struct.unpack_from('<I',original,4)[0]==size
 x=list(ET.parse(D/('PassMovie_'+str(off)+'.xml')).getroot().iter())
 y=list(ET.parse(D/('PassMovie_'+str(off)+'_v139.xml')).getroot().iter())
 assert len(x)==len(y),(off,len(x),len(y))
 changes=[]
 for n,(a,b) in enumerate(zip(x,y)):
  assert a.tag==b.tag and (a.text or "").strip()==(b.text or "").strip(),(off,n,a.tag,b.tag)
  fields={k for k in a.attrib.keys()|b.attrib.keys() if a.attrib.get(k)!=b.attrib.get(k)}
  if fields:
   kind=a.get('type')
   assert fields==({'initialText'} if kind=='DefineEditTextTag' else {'actionBytes'}),(off,kind,fields)
   if kind=='CLIPACTIONRECORD':
    assert len(a.get('actionBytes'))==len(b.get('actionBytes'))
    old=bytes.fromhex(a.get('actionBytes'));newbytes=bytes.fromhex(b.get('actionBytes'))
    assert len(old)==len(newbytes) and old[:15]==newbytes[:15]
   changes.append(kind)
 assert Counter(changes)==Counter(expected),(off,Counter(changes),expected)
 print('XML_PASS',off,'NODES',len(x),'EXPECTED_CHANGED_RECORDS',dict(Counter(changes)))
 loc=[i for i,(a,b) in enumerate(zip(original,modified)) if a!=b]
 positions.extend(off+i for i in loc)
 assert loc
 print('GFX_PASS',off,'BINARY_DIFFERING_BYTES',len(loc),'SHA',sha(modified))
assert positions and len(positions)==132,len(positions)
assert all(any(o<=p<o+size for o,(size,_) in movies.items())for p in positions)
assert all(source[i]==new[i] for i in range(0,34519))
print('UPK_PASS',len(source),'DIFF_BYTES',len(positions),'ONLY_3_OF_7_EMBEDDED_MOVIES','CANDIDATE_SHA',sha(new))
oldc=(G/'Config/DefaultBattlePassSystem.ini').read_bytes()
cand=(R/'DefaultBattlePassSystem_v139_FINAL_REWARD_OFFLINE.ini').read_bytes()
assert len(oldc)==len(cand)==1268
assert sha(oldc)=='9bbc54b99727685799fa5b95b17952198ce2dae1fbf09beda1cfa8b1f8b2311a'
assert sha(cand)=='a84541bfb7dff1c92961b412d120ee013e21d98f55a4b39ac3dc8ef15c59dfc1'
def decode(b):
 assert b[:4]==bytes((244,)*4)
 d=Cipher(algorithms.AES(b'TGAMEINIFILESKEY'),modes.ECB()).decryptor().update(b[4:])
 u=zlib.decompress(d[4:]);assert len(u)==struct.unpack_from('<I',d,0)[0]
 return u.decode('gb18030').splitlines()
a=decode(oldc);b=decode(cand)
assert len(a)==len(b)==87
changed=[(i+1,x,y) for i,(x,y) in enumerate(zip(a,b)) if x!=y]
assert changed==[(66,'GrandPriceOptionTitle="终极奖励"','GrandPriceOptionTitle="Final Reward"')]
print('CONFIG_PASS','ONE_LINE_ONLY','Final Reward','SHA',sha(cand))
assert sha((G/'CookedPC/UI/TGUI_Movies_NewUI.upk').read_bytes())=='c80c70a60f6db8bf3390ab01e61f758aa5f5897b63c4e77cd02494c2af133b96'
assert sha((G/'CookedPC/UTGame.u').read_bytes())=='313ad7e65ee871f177d74efb63de360775a4b049025fd26205d15b0dfb2535a1'
print('INSTALLED_V138_AND_CUSTOM_UTGAME_UNCHANGED_NO_GAME_WRITES')
