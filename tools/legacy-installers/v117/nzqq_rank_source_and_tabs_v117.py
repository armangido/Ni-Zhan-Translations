#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v117 read-only rank name inventory and tab placeholder scan."""
from pathlib import Path
from cryptography.hazmat.primitives.ciphers import Cipher,algorithms,modes
import json,zlib,re,hashlib
root=next(x for x in Path("D:/WeGame").iterdir() if x.name.endswith("(30)"))/"TGame"
p=root/"Config/DefaultRankData.ini"
blob=p.read_bytes()
d=Cipher(algorithms.AES(b"TGAMEINIFILESKEY"),modes.ECB()).decryptor()
text=zlib.decompress((d.update(blob[4:])+d.finalize())[4:]).decode("gbk")
ranks=[{"level":int(m.group(1)),"chinese":m.group(2)} for m in re.finditer(r'(?m)^\s*RankDatas\s*=\s*\(Level\s*=\s*(\d+),\s*RankName\s*=\s*"([^"]*)"',text)]
files=[root/"CookedPC/UI/TGUI_Movies_NewUI.upk",root/"CookedPC/UI/TGUI_Movies.upk",root/"CookedPC/TGameGfxUI.u"]
needles=["一级页标","二二三四","一二三四","New recruit, no","undefined","RANK RANK","新兵"]
matches=[]
for path in files:
 if not path.exists():continue
 data=path.read_bytes()
 hit={}
 for term in needles:
  e={}
  for enc in ("utf8","utf-16le","gbk"):
   needle=term.encode(enc)
   pos=0;arr=[]
   while len(arr)<15:
    i=data.find(needle,pos)
    if i<0:break
    arr.append(i);pos=i+len(needle)
   if arr:e[enc]=arr
  if e:hit[term]=e
 matches.append({"file":str(path.relative_to(root)),"matches":hit})
 print("FILE",path.name,[(k.encode("unicode_escape").decode(),v) for k,v in hit.items()],flush=True)
report={"version":117,"read_only":True,"modified_game_files":0,
"rank_source":"Config/DefaultRankData.ini","rank_sha256":hashlib.sha256(blob).hexdigest(),
"total_rank_records":len(ranks),"rank_levels_1_to_100":[x for x in ranks if 1<=x["level"]<=100],
"placeholder_scan":matches}
out=Path(r"C:\Users\Admin\Downloads\NZQQ_v117_RankSourceAndTabs.json")
out.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
print("RECORDS",len(ranks),"levels1-100",sum(1 for x in ranks if 1<=x["level"]<=100),"OUTPUT",out,flush=True)
for x in ranks:
 if 1<=x["level"]<=100:print(x["level"],x["chinese"].encode("unicode_escape").decode(),flush=True)
