#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read-only map of item tooltip control anchors to embedded GFX movies."""
from __future__ import annotations
import argparse,json,mmap,re,struct
from pathlib import Path
GFX=b"GFX\x09"
NAME=re.compile(rb"(?<![A-Za-z0-9_.-])([A-Za-z0-9_][A-Za-z0-9_.-]{0,79}\.swf)",re.I)
FILES=("TGUI_Movies_NewUI.upk","TGUI_Movies.upk","Library_New.upk","Library.upk",
       "TGUI_Movies_NewUI_Armor.upk")
ANCHORS=[
 b"__Packages.general.basecontrols.ItemTip_Library",
 b"__Packages.Library_Panel.PropItemTip_Library",
 b"__Packages.Library_Panel.PropCompareTip_Library",
 b"ShowItemTip_ProgressBar",
 b"weaponProperity",
 b"ItemTip_WeaponName",
 b"WeaponMaxProgressValue",
 b"PropItemTip_Library",
]
def gfx_movies(mm):
 out=[];p=0
 while True:
  i=mm.find(GFX,p)
  if i<0:break
  p=i+4
  if i+8>len(mm):continue
  size=struct.unpack_from("<I",mm,i+4)[0]
  if not (32<=size<=24*1024*1024 and i+size<=len(mm)):continue
  prefix=mm[max(0,i-768):i]
  names=NAME.findall(prefix)
  out.append({"offset":i,"end":i+size,"bytes":size,
              "name":names[-1].decode("ascii","replace") if names else None})
  p=i+size
 return out
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument("--game-dir",required=True,type=Path)
 ap.add_argument("--output",type=Path,default=Path("NZQQ_v110_TooltipMovieMap.json"))
 a=ap.parse_args()
 data={"version":110,"mode":"read-only","scope":"Armory shared ItemTip/Compare tooltip controls",
       "packages":[],"modified_game_files":0}
 for filename in FILES:
  path=a.game_dir/"CookedPC"/"UI"/filename
  row={"file":filename,"exists":path.exists(),"movies":[],"anchors":[]}
  if path.exists():
   with path.open("rb") as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
    movies=gfx_movies(mm)
    row["gfx_resource_count"]=len(movies)
    for anchor in ANCHORS:
     pos=0
     for _ in range(35):
      at=mm.find(anchor,pos)
      if at<0:break
      movie=next((m for m in movies if m["offset"]<=at<m["end"]),None)
      hit={"anchor":anchor.decode("ascii"),"byte_offset":at,
           "gfx_movie":movie["name"] if movie else None,
           "movie_start":movie["offset"] if movie else None,
           "movie_end":movie["end"] if movie else None}
      row["anchors"].append(hit)
      if movie and movie not in row["movies"]:row["movies"].append(movie)
      pos=at+len(anchor)
   print(filename,"GFX",row["gfx_resource_count"],"anchors",len(row["anchors"]),flush=True)
   for m in row["movies"]:
    count=len([x for x in row["anchors"] if x["movie_start"]==m["offset"]])
    print("  candidate",m["name"],"bytes",m["bytes"],"offset",m["offset"],"anchors",count,flush=True)
   orphan=[x["anchor"] for x in row["anchors"] if x["gfx_movie"] is None]
   if orphan:print("  unassigned",len(orphan),flush=True)
  data["packages"].append(row)
 a.output.parent.mkdir(parents=True,exist_ok=True)
 a.output.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
 print("OUTPUT",a.output,flush=True)
if __name__=="__main__":main()
