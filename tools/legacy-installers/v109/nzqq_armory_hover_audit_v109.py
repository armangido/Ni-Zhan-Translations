#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v109: READ-ONLY Armory weapon-hover stat label source audit.

Checks selected installed UI movies for six Chinese captions seen on the hover
panel. This does not patch, decrypt, or alter the game. A substring occurrence
inside a description is not proof that it draws a tooltip label.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

LABELS = ("威力", "射速", "精准", "便携", "稳定", "载弹")
FILES = (
    "TGUI_Movies.upk",
    "TGUI_Movies_NewUI.upk",
    "TGUI_Movies_NewUI_Two.upk",
    "TGUI_Movies_NewUI_Armor.upk",
    "TGUI_NewMovies.upk",
    "TGUI_NoFontMovies.upk",
    "TG_Shop_Movies.upk",
    "TG_Shop.upk",
    "TGUI_Movies_NewUI_LegendWeapon.upk",
)

def hits(data: bytes, needle: bytes, limit: int = 60):
    found = []
    start = 0
    while len(found) < limit:
        off = data.find(needle, start)
        if off < 0:
            break
        pre = data[max(0, off - 1):off]
        post = data[off + len(needle):off + len(needle) + 1]
        # A null-boundary candidate is still just a candidate; the active
        # movie, text field and runtime binding require separate verification.
        boundary = pre == b"\x00" and post == b"\x00"
        found.append({"offset": off, "null_delimited": boundary})
        start = off + len(needle)
    return found

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--game-dir", type=Path, required=True)
    p.add_argument("--output", type=Path, default=Path("NZQQ_v109_armory_hover_audit.json"))
    a = p.parse_args()
    ui = a.game_dir / "CookedPC" / "UI"
    result = {"version": 109, "mode": "read-only", "scope": "Armory hover tooltip",
              "source_terms": dict(zip(LABELS, ("Power", "Fire Rate", "Accuracy",
                                               "Mobility", "Stability", "Ammo"))),
              "files": [], "changed_game_files": 0}
    for filename in FILES:
        path = ui / filename
        entry = {"path": "CookedPC/UI/" + filename, "exists": path.is_file()}
        if path.is_file():
            data = path.read_bytes()
            entry["size"] = len(data)
            entry["matches"] = {
                label: {enc: offsets for enc in ("utf-8", "utf-16le")
                        if (offsets := hits(data, label.encode(enc)))}
                for label in LABELS
            }
            entry["standalone_null_delimited"] = sum(
                h["null_delimited"] for variants in entry["matches"].values()
                for matches in variants.values() for h in matches)
        result["files"].append(entry)
        print(filename, "null-delimited candidates", entry.get("standalone_null_delimited", "missing"),
              flush=True)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("REPORT", a.output)
    print("GAME FILES CHANGED: 0")

if __name__ == "__main__":
    main()
