#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""v116 read-only post-v108 Imprint label source probe.

Searches three installed UI packages by byte offset and shows source hashes.
Does not modify installed files or export proprietary source packages.

Usage:
 python nzqq_imprint_readonly_scan_v116.py --game-dir "D:\WeGame\逆战(30)\TGame"
"""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path

DEFAULT_GAME=Path(r"D:\WeGame\逆战(30)\TGame")
FILES=("TGUI_Movies_NewUI_Mark.upk",
       "TGUI_Movies_NewUI_Dye.upk",
       "TGUI_Movies_NewUI_EpicSetSystem.upk")
TERMS=(
 "敬请期待","每日奖励（灰度版）","每日奖励","灰度测试版本",
 "续会有更多年份加入","玩法说明","How to F","How It Works",
 "Imprint XP","Imprint Aura","Imprint","Collection","Epic Gallery",
 "Weapon Dye","Aura","Claim","View Details"
)

def occurrences(data:bytes,token:bytes,limit:int=40)->list[int]:
 out=[];pos=0
 while len(out)<limit:
  pos=data.find(token,pos)
  if pos<0:break
  out.append(pos);pos+=len(token)
 return out

def scan(game_dir:Path)->dict:
 root=game_dir/"CookedPC"/"UI"
 if not root.is_dir():raise ValueError(f"Cannot find client UI packages: {root}")
 report={"schema_version":1,"version":116,"scan_mode":"read-only",
         "files":[],"game_files_modified":0}
 for name in FILES:
  path=root/name
  if not path.is_file():
   report["files"].append({"name":name,"missing":True})
   continue
  data=path.read_bytes()
  term_hits={}
  for term in TERMS:
   variants={}
   for enc in ("utf-8","utf-16le"):
    hit=occurrences(data,term.encode(enc))
    if hit:variants[enc]=hit
   if variants:term_hits[term]=variants
  entry={"name":name,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),
         "hits":term_hits}
  report["files"].append(entry)
  print(f"{name}: {len(term_hits)} matched terms; SHA256={entry['sha256'][:18]}…",flush=True)
 return report

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--game-dir",type=Path,default=DEFAULT_GAME)
 p.add_argument("--output",type=Path,
                default=Path(__file__).resolve().parent/"NZQQ_v116_Imprint_SourceOffsets.json")
 args=p.parse_args()
 report=scan(args.game_dir)
 args.output.parent.mkdir(parents=True,exist_ok=True)
 args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
 print(f"REPORT {args.output}")
 print("Game files modified: 0")

if __name__=="__main__":main()
