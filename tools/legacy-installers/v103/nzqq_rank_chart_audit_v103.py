#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v103 read-only rank-chart source audit. Never writes to client files.

Example:
  py -3.12 nzqq_rank_chart_audit_v103.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --output rank-plan.json

The embedded UI_TGAchievement strings are historic .tga source *filenames*,
not evidence that replacing the filename translates rendered lettering.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

VERSION = 103
TITLE = "全军衔等级图"
TITLE_EN = "Military Ranks"
TITLE_SOURCES = {
    "TGUI_Movies.upk": {"offset": 1545363, "size": 110372279},
    "TGUI_Movies_NewUI.upk": {"offset": 1732206, "size": 203473453},
}
ARTWORK = {
    "黑铁大元帅": "Black Iron Grand Marshal",
    "钢铁大元帅": "Steel Grand Marshal",
    "青铜大元帅": "Bronze Grand Marshal",
    "白银大元帅": "Silver Grand Marshal",
    "黄金大元帅": "Gold Grand Marshal",
    "白金大元帅": "Platinum Grand Marshal",
    "钻石大元帅": "Diamond Grand Marshal",
    "至尊大元帅": "Supreme Grand Marshal",
    "巅峰大元帅": "Pinnacle Grand Marshal",
    "三军大统帅": "Armed Forces Grand Marshal",
}

def locate(data: bytes, needle: bytes, limit: int = 8) -> tuple[list[int], bool]:
    out = []
    offset = 0
    while True:
        offset = data.find(needle, offset)
        if offset < 0:
            return out, False
        if len(out) >= limit:
            return out, True
        out.append(offset)
        offset += len(needle)

def inspect_title(ui: Path, name: str, expected: dict) -> dict:
    path = ui / name
    row = {"target_file": "CookedPC/UI/" + name, "exists": path.is_file()}
    if not path.is_file():
        return row
    data = path.read_bytes()
    original = TITLE.encode("utf-8")
    # Preserve the string's byte length; this is a *candidate*, not an edit.
    proposed = TITLE_EN.encode("ascii").ljust(len(original), b" ")
    offsets, more = locate(data, original)
    row.update(
        size=len(data),
        expected_size=expected["size"],
        expected_offset=expected["offset"],
        offsets=offsets,
        more_matches=more,
        match_at_expected_offset=expected["offset"] in offsets,
        original=TITLE,
        translation=TITLE_EN,
        original_hex=original.hex(),
        proposed_hex=proposed.hex(),
        length_preserving=len(original)==len(proposed),
        source_verified=(
            len(data)==expected["size"]
            and offsets==[expected["offset"]]
            and not more
        ),
        in_game_translation_verified=False,
        caution="Do not apply while TGame is running; movie activation is not yet proved."
    )
    if row["match_at_expected_offset"]:
        o=expected["offset"]
        row["context_before_hex"]=data[max(0,o-16):o].hex()
        row["context_after_hex"]=data[o+len(original):o+len(original)+24].hex()
    return row

def inspect_artwork(ui: Path) -> dict:
    path = ui / "UI_TGAchievement.upk"
    row = {"target_file":"CookedPC/UI/UI_TGAchievement.upk","exists":path.is_file()}
    if not path.is_file():
        return row
    data=path.read_bytes()
    entries=[]
    for source,english in ARTWORK.items():
        needle=(source+".tga").encode("utf-16le")
        offsets,more=locate(data,needle)
        entries.append({
            "source":source, "translation":english, "encoding":"utf-16le",
            "tga_filename_offsets":offsets, "more_matches":more,
            "interpretation":"asset authoring-path metadata; not an editable UI text label"
        })
    row.update(size=len(data), entries=entries, source_verified=all(
        e["tga_filename_offsets"] and not e["more_matches"] for e in entries
    ), safe_raw_text_operations=0)
    return row

def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-dir",required=True,type=Path,help="Path to TGame")
    parser.add_argument("--output",type=Path,default=Path("NZQQ_Rank_v103_Plan.json"))
    args=parser.parse_args()
    ui=args.game_dir / "CookedPC" / "UI"
    report={
        "schema_version":1,
        "version":VERSION,
        "mode":"read-only",
        "source":"visible rank chart in live game (2026-10-28)",
        "titles":[inspect_title(ui,name,expected) for name,expected in TITLE_SOURCES.items()],
        "artwork":inspect_artwork(ui),
        "known_ui_issues":[
            "Undefined tab label displayed literally: undefined",
            "Truncated tab: New recruit, no",
            "Repeated Chinese placeholder-like tier tabs require UI context",
            "Rank names appear embedded in graphic cards; filename edits will not translate them"
        ],
        "changed_game_files":0,
    }
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Read-only report:",args.output)
    for t in report["titles"]:
        print(t["target_file"],"verified_source",t.get("source_verified",False),"offsets",t.get("offsets"))
    art=report["artwork"]
    print("Artwork filename matches:",sum(bool(e["tga_filename_offsets"]) for e in art.get("entries",[])),"/",len(ARTWORK))
    print("Changed game files: 0")

if __name__=="__main__":
    main()
