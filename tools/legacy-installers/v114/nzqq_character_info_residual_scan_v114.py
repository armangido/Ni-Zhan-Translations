#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read-only trace for Character Info PvP/PvE remaining untranslated labels."""
from pathlib import Path
import json
ROOT=next(p for p in Path("D:/WeGame").iterdir() if p.name.endswith("(30)"))/"TGame"/"CookedPC"
names=["UI/TGUI_Movies_NewUI.upk","UI/TGUI_Movies_NewUI_Two.upk",
       "UI/TGUI_Movies.upk","UI/TGUI_NewMovies.upk",
       "TGameGfxUI.u","TGameGfxUI_New.u"]
targets=["成就","显示天梯赛等级","胜率","纷争","大统帅","黑铁大元帅",
         "Weeping Castle","Show Ranked Level","Hide Clan Name",
         "Show Match Privacy","PvE Clears","Level","Classic","Zombie PvE"]
report=[]
for name in names:
 p=ROOT/name
 if not p.exists():continue
 b=p.read_bytes()
 hits=[]
 for s in targets:
  for enc in ("utf-8","utf-16le"):
   needle=s.encode(enc)
   pos=0; offsets=[]
   while len(offsets)<30:
    k=b.find(needle,pos)
    if k<0:break
    prefix=b[max(0,k-100):k]
    suffix=b[k+len(needle):k+len(needle)+20]
    offsets.append({"offset":k,"before_hex":prefix[-25:].hex(),
                    "after_hex":suffix[:12].hex(),
                    "has_labelID_before":b"labelID\x00" in prefix})
    pos=k+len(needle)
   if offsets:hits.append({"term":s,"encoding":enc,"matches":offsets})
 report.append({"file":name,"size":len(b),"hits":hits})
 print(name, "matches",len(hits), flush=True)
 for h in hits:
  if h["term"] in targets[:6]:
   print(" ",h["term"],h["encoding"],len(h["matches"]), [(q["offset"],q["has_labelID_before"]) for q in h["matches"][:7]], flush=True)
out=Path(r"C:\Users\Admin\Downloads\NZQQ_v114_CharacterInfo_Residual_SourceScan.json")
out.write_text(json.dumps({"version":114,"mode":"read-only","game_files_modified":0,"files":report},ensure_ascii=False,indent=2),encoding="utf-8")
print("REPORT",out,flush=True)
