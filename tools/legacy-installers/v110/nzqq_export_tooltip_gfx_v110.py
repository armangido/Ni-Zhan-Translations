#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v110: export only selected original GFX UI resources for LOCAL inspection.

Extracted binary movie resources belong to the installed game. Keep them only on
the authorized computer; do NOT commit or publish these assets.
This operation reads but never modifies the original game installation.
"""
from pathlib import Path
import argparse,json,hashlib,struct
TARGETS = (
 ("TGUI_Movies_NewUI.upk","NewLibrary.swf","NewLibrary_From_NewUI.gfx"),
 ("Library_New.upk","Library_Panel.swf","Library_Panel_From_Library_New.gfx"),
 ("Library_New.upk","NewLibrary.swf","NewLibrary_From_Library_New.gfx"),
)
def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument("--game-dir",type=Path,required=True)
 parser.add_argument("--report",type=Path,required=True)
 parser.add_argument("--output-dir",type=Path,required=True)
 a=parser.parse_args()
 root=a.game_dir.resolve()
 out=a.output_dir.resolve()
 if root==out or root in out.parents:raise ValueError("Output must be outside TGame")
 report=json.loads(a.report.read_text(encoding="utf-8"))
 by_file={r["file"]:r for r in report["packages"]}
 staged=[]
 for pkg,swf,dest in TARGETS:
  row=by_file[pkg]
  matches=[x for x in row["movies"] if x["name"]==swf]
  if len(matches)!=1:raise RuntimeError("Ambiguous resource "+pkg+"/"+swf)
  m=matches[0]
  p=root/"CookedPC"/"UI"/pkg
  with p.open("rb") as f:
   f.seek(m["offset"]);blob=f.read(m["bytes"])
  if len(blob)!=m["bytes"] or blob[:4]!=b"GFX\x09" or struct.unpack_from("<I",blob,4)[0]!=len(blob):
   raise RuntimeError("GFX size/header source guard failed for "+pkg+"/"+swf)
  if swf.rsplit(".",1)[0].encode("ascii") not in blob[:112]:
   raise RuntimeError("GFX embedded name does not match requested resource "+swf)
  staged.append((dest,blob,pkg,swf,m["offset"]))
 out.mkdir(parents=True,exist_ok=True)
 inventory=[]
 for dest,blob,pkg,swf,at in staged:
  target=out/dest
  digest=hashlib.sha256(blob).hexdigest()
  if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest()!=digest:
   raise RuntimeError("Refusing to overwrite different existing export: "+str(target))
  target.write_bytes(blob)
  inventory.append({"source_package":pkg,"movie":swf,"source_offset":at,
                   "export_file":dest,"bytes":len(blob),"sha256":digest})
  print("LOCAL EXPORT",target,"size",len(blob),flush=True)
 (out/"LOCAL_RESOURCE_INVENTORY.json").write_text(json.dumps(inventory,indent=2)+"\n",encoding="utf-8")
 print("Original TGame packages unchanged. Do NOT upload these resources to GitHub.")
if __name__=="__main__":main()
