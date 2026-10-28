#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v115 read-only Mutation panel scan; includes v108-patched source texts."""
from pathlib import Path
import json
root=next(p for p in Path("D:/WeGame").iterdir() if p.name.endswith("(30)"))/"TGame"/"CookedPC"
packages=[
 "UI/TGUI_Movies_NewUI.upk","UI/TGUI_Movies_NewUI_Two.upk",
 "UI/TGUI_Movies.upk","UI/TGUI_NewMovies.upk",
 "TGameGfxUI.u","TGameGfxUI_New.u"
]
terms=["人类","暴怒者","捕猎者","狂热者","嗜血玫瑰","憎恶屠夫",
       "英雄体图鉴","未持有","Talent Gear","Mutant Setup",
       "Can Equip1Passive","Skill:","Agile Mo","Fast Rel","Emerger",
       "Ammunit","Immunity","Not Owned","Coming"]
report=[]
for filename in packages:
 p=root/filename
 if not p.exists():continue
 blob=p.read_bytes()
 hits={}
 for term in terms:
  found={}
  for enc in ["utf-8","utf-16le"]:
   needle=term.encode(enc)
   start=0;positions=[]
   while len(positions)<12:
    at=blob.find(needle,start)
    if at<0:break
    positions.append(at);start=at+len(needle)
   if positions:found[enc]=positions
  if found:hits[term]=found
 report.append({"file":"CookedPC/"+filename,"size":len(blob),"terms":hits})
 print(filename,"FOUND",[(x.encode("unicode_escape").decode(),v) for x,v in hits.items() if x in ["人类","暴怒者","捕猎者","狂热者","英雄体图鉴","Can Equip1Passive","Talent Gear","Mutant Setup","Not Owned","Coming"]],flush=True)
dest=Path(r"C:\Users\Admin\Downloads\NZQQ_v115_Mutation_Post_v108_SourceScan.json")
dest.write_text(json.dumps({"schema_version":1,"version":115,"mode":"read-only","files":report,"game_files_changed":0},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("REPORT",dest,flush=True)
