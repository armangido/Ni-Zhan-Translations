#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read-only post-v108 Imprint UI text-field and remaining Chinese label scan."""
import hashlib,json
from pathlib import Path
root=next(x for x in Path("D:/WeGame").iterdir() if x.name.endswith("(30)"))/"TGame"/"CookedPC"/"UI"
packs=["TGUI_Movies_NewUI_Mark.upk","TGUI_Movies_NewUI_Dye.upk","TGUI_Movies_NewUI_EpicSetSystem.upk"]
search=[
 "敬请期待","How to Play","How to","Imprint XP","Collection","Epic Gallery","Weapon Dye","Imprint Aura",
 "Daily Bonus","Today's Imprint XP","Login Streak Days","Tomorrow's XP","Aura Summary",
 "Claim","Create Dye","Slots","All Auras","Aura Slots","Progress","View Details",
 "玩法说明","收集进度","武器染色","印记光环","日常任务","称号"
]
rows=[]
for file in packs:
 p=root/file
 if not p.exists():continue
 b=p.read_bytes()
 items=[]
 for val in search:
  off=0;found=[]
  token=val.encode("utf8")
  while len(found)<20:
   pos=b.find(token,off)
   if pos<0:break
   before=b[max(0,pos-100):pos];after=b[pos+len(token):pos+len(token)+100]
   found.append({"offset":pos,"labelID_marker":b"labelID\x00" in before,
                 "before_ascii":"".join(chr(x) if 32<=x<=126 else "." for x in before[-85:]),
                 "after_ascii":"".join(chr(x) if 32<=x<=126 else "." for x in after[:75]),
                 "before_hex":before[-14:].hex(),"after_hex":after[:14].hex()})
   off=pos+len(token)
  if found:items.append({"term":val,"count_limited":len(found),"matches":found})
 print(file,"matches:",[(i["term"],i["count_limited"]) for i in items],flush=True)
 rows.append({"file":file,"sha256":hashlib.sha256(b).hexdigest(),"size":len(b),"strings":items})
target=Path(r"C:\Users\Admin\Downloads\NZQQ_v116_Imprint_post_v108_source_scan.json")
target.write_text(json.dumps({"version":116,"mode":"read-only","game_files_changed":0,"files":rows},indent=2,ensure_ascii=False)+"\n",encoding="utf8")
print("REPORT:",target,flush=True)
