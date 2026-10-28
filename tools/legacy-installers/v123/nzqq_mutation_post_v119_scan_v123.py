#!/usr/bin/env python3
# -*- coding:utf-8 -*-
"""v123 read-only inspect remaining Mutation strings, source anchors, and post-v119 hashes."""
from pathlib import Path
import hashlib,json,re
root=next(p for p in Path("D:/WeGame").iterdir() if p.name.endswith("(30)"))/"TGame"
files=["CookedPC/UI/TGUI_Movies_NewUI.upk","CookedPC/UI/TGUI_Movies_NewUI_Two.upk","CookedPC/TGameGfxUI.u","CookedPC/TGameGfxUI_New.u"]
terms=["英雄体图鉴","人类","Can Equip","Passive","Not Owned","Berserker","Hunter","Zealot","Talent Gear","Mutant Setup","Skill:","怪","暴怒者","捕猎者","狂热者"]
out={"version":123,"mode":"read-only","files":[],"modified_game_files":0}
for rel in files:
 p=root/rel
 if not p.exists():continue
 b=p.read_bytes()
 hits={}
 for term in terms:
  variants={}
  for enc in ("utf-8","utf-16le"):
   needle=term.encode(enc)
   pos=0;results=[]
   while len(results)<60:
    at=b.find(needle,pos)
    if at<0:break
    pre=b[max(0,at-130):at]
    post=b[at+len(needle):at+len(needle)+35]
    idpos=pre.rfind(b"labelID\x00")
    results.append({"offset":at,"label_id_distance":len(pre)-idpos if idpos>=0 else None,
                    "pre_hex":pre[-22:].hex(),"post_hex":post[:18].hex(),
                    "pre_ascii":repr(pre[-74:]),"post_ascii":repr(post[:35])})
    pos=at+len(needle)
   if results:variants[enc]=results
  if variants:hits[term]=variants
 entry={"file":rel,"size":len(b),"sha256":hashlib.sha256(b).hexdigest(),"hits":hits}
 out["files"].append(entry)
 print("PACKAGE",rel,"SHA",entry["sha256"],flush=True)
 for term in ["英雄体图鉴","人类","Can Equip","Passive","Not Owned","暴怒者","捕猎者","狂热者"]:
  variants=hits.get(term,{})
  for enc,rows in variants.items():
   print(" ",term.encode("unicode_escape").decode(),enc,"count",len(rows),
         "first",[(x["offset"],x["label_id_distance"]) for x in rows[:14]],flush=True)
   if term in ("英雄体图鉴","Can Equip"):
    for row in rows[:8]:print("  CTX",row["offset"],row["pre_ascii"],row["post_ascii"],flush=True)
path=Path(r"C:\Users\Admin\Downloads\NZQQ_v123_Mutation_Post_v119_SourceScan.json")
path.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print("REPORT",path,"NO GAME FILE MODIFICATIONS",flush=True)
