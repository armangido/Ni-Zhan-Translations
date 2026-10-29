"""Independent read-only v134 full UPK audit: exact two GFX changes only."""
from pathlib import Path
from hashlib import sha256
import xml.etree.ElementTree as E
ROOT=next(p for p in Path("D:/WeGame").iterdir() if p.is_dir() and p.name.endswith("(30)"))/"TGame"
W=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
SRC=ROOT/"CookedPC/UI/TGUI_Movies_NewUI.upk"
STAGE=W/"TGUI_Movies_NewUI_v134_PREP_AND_FRIENDS_OFFLINE_CANDIDATE.upk"
SRC_SHA="69b1657dcf1e3db43608669b2555133826d675a9d417d12126b347ba3819dca5"
STAGE_SHA="05035133f963e3b35350033269da022555043ff4f437a5fd85d6db50b42af7d5"
SHA=lambda x:sha256(x).hexdigest()
a=SRC.read_bytes();b=STAGE.read_bytes()
assert len(a)==len(b)==203473453
assert SHA(a)==SRC_SHA and SHA(b)==STAGE_SHA
parts=[
 (2079164,889253,"896fe58f8b09950709c8cd067bbd186c0054f3414685a95e7ae5bb635e5fb272","6bc0bc2631a2d133f938bc524c9a9f523d47545dab21d0cc3698a8b836d799d8","Prep"),
 (9858862,385448,"b592a41b460e15bbb5b93f740ed12836ad3cef79f84b417c14d4325423042f35","1aa9cbf8a2bfab714ee62efcdd732963d383eca0e6c7abaae99d3f5a55cf1159","Friends")
]
pos=0
for at,length,oldsha,newsha,name in parts:
 assert a[pos:at]==b[pos:at],("Unexpected outside-part change",pos,at)
 old=a[at:at+length];new=b[at:at+length]
 assert SHA(old)==oldsha and SHA(new)==newsha
 assert old[:8]==new[:8]
 pos=at+length
 print("VERIFIED_REGION",name,at,length,"SHA",newsha,"DIFF_BYTES",sum(x!=y for x,y in zip(old,new)))
assert a[pos:]==b[pos:]
assert SHA(a[1691492:1691492+111058])==SHA(b[1691492:1691492+111058])=="b2dbe6a353e6040624b119a52657acbd54b1810bf266d1c227deb5caa6c4d198"
assert SHA((ROOT/"CookedPC/UTGame.u").read_bytes())=="9ec4dcdf75e45bb4efeb4f0838ae9ff7fa6c2bef6a0a3759d2780e7f0401cb5a"
assert SHA((ROOT/"Config/DefaultRankData.ini").read_bytes())=="4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa"
# Check the stage's prep chunk is exactly the independently FFDec-verified GFX.
assert b[2079164:2079164+889253]==(W/"v134_Prep_EXACT_SIZE_TRANSLATED.gfx").read_bytes()
assert b[9858862:9858862+385448]==(W/"FriendsPanel_v133_ROW_ACTION_AND_NICKNAME_OFFLINE.gfx").read_bytes()
print("INDEPENDENT_V134_BUNDLE_PASS")
print("V130_RANK_GFX_UNCHANGED; V127_RANK_NAMES_UNCHANGED")
print("FULL_UPK_STAGE_SHA",SHA(b),"GAME_UNMODIFIED")
