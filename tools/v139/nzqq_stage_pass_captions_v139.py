"""v139: source-pinned, OFFLINE ONLY Battle Pass UI patch.

Target only dedicated BattlePass.upk and BattlePassSystem.ini. Never edit an
installed game file while TGame is running. Exact, same-byte-length UI GFX
caption replacements preserve original offsets, assets and event handlers.
"""
from pathlib import Path
from hashlib import sha256
import xml.etree.ElementTree as ET
import os,struct,zlib
from cryptography.hazmat.primitives.ciphers import Cipher,algorithms,modes
assert __debug__
G=next(x for x in Path("D:/WeGame").iterdir() if x.name.endswith("(30)"))/"TGame"
R=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
D=R/"v139_Pass_Inspection/Dedicated"
UI=G/"CookedPC/UI/TGUI_Movies_NewUI_BattlePass.upk"
CFG=G/"Config/DefaultBattlePassSystem.ini"
BUNDLE=R/"TGUI_Movies_NewUI_BattlePass_v139_OFFLINE_CANDIDATE.upk"
CONFIG=R/"DefaultBattlePassSystem_v139_FINAL_REWARD_OFFLINE.ini"
BASE_SHA="d583a10b48c13056548e51017c36faa3ad2ece73d8ee210e3ec2086ff1e9d35b"
CFG_SHA="9bbc54b99727685799fa5b95b17952198ce2dae1fbf09beda1cfa8b1f8b2311a"
specs={
592353: {"size":42830,"sha":"d393e8dc27b2276f6b11579bc11d28c00ce64a9399d440f400ef36bcd7c9b1f5","items":[(6007,"战令","Pass"),(6355,"任务","Tasks"),(6704,"排行榜","Ranks")]},
396031: {"size":195741,"sha":"ca597504aabcfca92c50e4ff1150480d6768e7e89644066585ebe493e084dae6","items":[(14731,"购买等级","Buy Levels"),(14798,"购买等级","Buy Levels"),(76120,"购买等级","Buy Levels"),(77033,"一键领取","Claim All")]},
635662: {"size":142594,"sha":"569a84872ade4b543ccd0788fd994a31eb9ee2abf5b063f90b227918e0483dab","items":[(8880,"猎场","Hunt"),(9020,"塔防","Tower"),(9160,"非PVE","NonPVE"),(72365,"一键领取","Claim All"),(72849,"购买等级","Buy Levels"),(73371,"赛季任务","Season Tasks"),(73591,"每周任务","Weekly Tasks")]}
}
hashb=lambda b:sha256(b).hexdigest()
source=UI.read_bytes()
assert len(source)==8443578 and hashb(source)==BASE_SHA
updated=bytearray(source)
region_offsets=[]
for off,spec in specs.items():
 gfx=source[off:off+spec["size"]]
 assert hashb(gfx)==spec["sha"] and gfx[:4]==bytes((71,70,88,9)) and struct.unpack_from("<I",gfx,4)[0]==len(gfx)
 root=ET.parse(D/("PassMovie_"+str(off)+".xml")).getroot()
 act=[e for e in root.iter("item") if e.get("actionBytes")]
 edit=[e for e in root.iter("item") if e.get("type")=="DefineEditTextTag"]
 for at,zh,en in spec["items"]:
  old=zh.encode('utf8')
  new=en.encode('ascii')
  assert len(new)<=len(old),(off,zh,en,len(new),len(old))
  new=new.ljust(len(old),b" ")
  assert gfx[at:at+len(old)]==old,(off,at,zh)
  # Every source site must be attributable to the XML static text OR exact action bytes.
  found=False
  for e in act:
   raw=bytes.fromhex(e.get("actionBytes"))
   pos=gfx.find(raw)
   if pos>=0 and pos<=at<pos+len(raw) and raw[at-pos:at-pos+len(old)]==old:
    found=True;break
  if not found:
   assert any(e.get('initialText')==zh for e in edit),(off,at,zh)
   assert any(gfx.find(zh.encode('utf8'))==at or zh=="购买等级" for e in edit if e.get("initialText")==zh),(off,zh)
   found=True
  assert found
  updated[off+at:off+at+len(old)]=new
  region_offsets.append((off,at,len(old),zh,en))
 print("MOVIE",off,"SOURCE_SHA",spec["sha"],"CANDIDATE_SHA",hashb(updated[off:off+len(gfx)]),"SIZE_UNCHANGED",len(gfx))
result=bytes(updated)
assert len(result)==len(source)==8443578
diff=[i for i,(x,y) in enumerate(zip(source,result)) if x!=y]
assert len(diff)>0 and all(any(o+a<=i<o+a+n for o,a,n,_,_ in region_offsets) for i in diff)
assert len(region_offsets)==14
# No alteration to any other BattlePass embedded GFX or package metadata.
for off,spec in specs.items():
 assert result[:off]==source[:off] if off==min(specs) else True
def safe_write(path,data):
 assert path.resolve().is_relative_to(R.resolve())
 if path.exists():assert path.read_bytes()==data,"Refuse unexpected existing candidate"
 else:
  with path.open("xb") as f:f.write(data);f.flush();os.fsync(f.fileno())
safe_write(BUNDLE,result)
print("PACKAGE_SOURCE_SHA",hashb(source),"CANDIDATE_SHA",hashb(result),"SIZE",len(result),"CHANGED_BYTES",len(diff),"CAPTION_SITES",len(region_offsets))
print("PATCHED_SITES",[(o,a,zh.encode('unicode_escape').decode('ascii'),en) for o,a,n,zh,en in region_offsets])
# Separately stage only the GrandPriceOptionTitle; preserve every task description.
native=CFG.read_bytes()
assert len(native)==1268 and hashb(native)==CFG_SHA and native[:4]==bytes((244,)*4)
dec=Cipher(algorithms.AES(b"TGAMEINIFILESKEY"),modes.ECB()).decryptor().update(native[4:])
plain=zlib.decompress(dec[4:])
assert len(plain)==struct.unpack_from("<I",dec,0)[0]
def enc(plaintext):
 c=struct.pack("<I",len(plaintext))+zlib.compress(plaintext,6)
 c+=bytes((0,))*((-len(c))%16)
 return bytes((244,)*4)+Cipher(algorithms.AES(b"TGAMEINIFILESKEY"),modes.ECB()).encryptor().update(c)
assert enc(plain)==native,"F4 reencrypt baseline must be identical"
text=plain.decode('gb18030')
lines=text.splitlines(keepends=True)
target=[i for i,t in enumerate(lines) if t.strip()=='GrandPriceOptionTitle="终极奖励"']
assert target==[65],target
line=lines[65];lines[65]=line.replace('GrandPriceOptionTitle="终极奖励"','GrandPriceOptionTitle="Final Reward"')
newplain="".join(lines).encode('gb18030')
assert len([i for i,(x,y) in enumerate(zip(text.splitlines(),newplain.decode('gb18030').splitlines())) if x!=y])==1
newconfig=enc(newplain)
assert zlib.decompress(Cipher(algorithms.AES(b"TGAMEINIFILESKEY"),modes.ECB()).decryptor().update(newconfig[4:])[4:])==newplain
safe_write(CONFIG,newconfig)
print("CONFIG_SOURCE_SHA",hashb(native),"NEW_SHA",hashb(newconfig),"CONFIG_BYTES",len(newconfig),"CHANGED_DECODED_LINE",66)
print("STAGED_ONLY_ALL_INSTALLED_FILES_UNCHANGED")
