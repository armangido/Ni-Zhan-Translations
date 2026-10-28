#!/usr/bin/env python3
# -*- coding:utf-8 -*-
"""Read only v118 speed label provenance: inspect installed v111 and its backup."""
from pathlib import Path
import json,hashlib,re
root=next(p for p in Path("D:/WeGame").iterdir() if p.name.endswith("(30)"))/"TGame"/"CookedPC"
game=root/"TGameGfxUI.u"
backup=Path(r"C:\Users\Admin\Downloads\NZQQ_v111_Backups\TGameGfxUI.u.v111.original")
labels=["射速","射R","攻速","FR","PW","AC","MB","ST","AM","威力","精准","便携","稳定","载弹"]
results={}
for p in (game,backup):
 if not p.exists():
  print("MISSING",p,flush=True);continue
 data=p.read_bytes();info={"file":str(p),"size":len(data),"sha256":hashlib.sha256(data).hexdigest(),"hits":{}}
 for term in labels:
  if len(term)!=2:continue
  raw=term.encode("utf-16le")
  starts=[];pos=0
  while len(starts)<80:
   k=data.find(raw,pos)
   if k<0:break
   starts.append(k);pos=k+len(raw)
  if starts:
   info["hits"][term]={"count":len(starts),"offsets":starts}
 print(p.name,"SHA",info["sha256"],"matchsummary",[(n,v["count"],v["offsets"][:15]) for n,v in info["hits"].items()],flush=True)
 for term in ["射R","射速","攻速","FR"]:
  for pos in info["hits"].get(term,{}).get("offsets",[])[:18]:
   seg=data[max(0,pos-25):pos+70]
   chars=[m.group().decode("ascii","replace") for m in re.finditer(rb'[\x20-\x7e]{3,}',seg)]
   print(" CONTEXT",term,pos,"HEX",data[pos-12:pos+12].hex(" "),"ASCII",chars,flush=True)
 results[p.name]=info
if backup.exists():
 old=backup.read_bytes();new=game.read_bytes()
 if len(old)==len(new):
  edits=[(i,old[i],new[i]) for i in range(len(old)) if old[i]!=new[i]]
  print("TOTAL BYTE DIFFERENCES",len(edits),flush=True)
  print("EDIT OFFSETS",[(n,old[n:n+4].hex(),new[n:n+4].hex()) for n in sorted({i-(i%2) for i,a,b in edits})[:45]],flush=True)
out=Path(r"C:\Users\Admin\Downloads\NZQQ_v118_ArmorySpeed_ReadOnly.json")
out.write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf8")
print("REPORT",out,flush=True)
