#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""v104 read-only source audit for Skills and Character Information UI.

Checks installed UI source strings and records offsets without touching game files.
Run: py -3.12 nzqq_skills_character_audit_v104.py --game-dir "D:\WeGame\逆战(30)\TGame" --output "NZQQ_UI_v104_Plan.json"
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

FILES = (
    "TGUI_Movies.upk",
    "TGUI_Movies_NewUI.upk",
    "TGUI_Movies_NewUI_Two.upk",
    "TGUI_NewMovies.upk",
)
SKILLS = ("猎场","塔防","钢铁战士","技能","变异","宠物觉醒","背包","精英")
CHARACTER = (
    "角色信息","军衔总览","设置名片","成就","不显示战队名",
    "显示天梯赛等级","显示战绩隐私信息","准将一级","准将二级",
    "印记值","经典射击","僵尸射击","通用","天梯赛战绩",
    "新排位赛","竞技模式战绩统计","近战武器杀敌","误杀次数",
    "断线率","铁甲护卫","模式统计",
)
ENGLISH = (
    "ROLEINRORMATION",
    "Skills on this page are available only in PvE and Versus modes. Equipped skills cannot exceed your total skill slots.",
    "Slots:",
)
DYNAMIC_CARD_EXAMPLES = (
    "All Evils Return to Their Origin",
    "Ghost Princess",
    "Group Heal",
    "Transform into a Hero",
)
def scan(data: bytes, text: str, max_offsets: int = 12) -> dict:
    needle = text.encode("utf-8")
    offsets = []
    pos = 0
    while len(offsets) <= max_offsets:
        i = data.find(needle, pos)
        if i < 0:
            break
        offsets.append(i)
        pos = i + len(needle)
    return {
        "source": text,
        "encoding": "utf-8",
        "bytes": len(needle),
        "offsets": offsets[:max_offsets],
        "more_matches": len(offsets) > max_offsets,
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-dir", required=True, type=Path)
    parser.add_argument("--output", default=Path("NZQQ_UI_v104_Plan.json"), type=Path)
    args = parser.parse_args()
    ui = args.game_dir / "CookedPC" / "UI"
    rows = []
    for name in FILES:
        path = ui / name
        row = {"target_file":f"CookedPC/UI/{name}","exists":path.is_file()}
        if path.is_file():
            data = path.read_bytes()
            row["size"] = len(data)
            row["skills"] = [x for s in SKILLS if (x := scan(data, s))["offsets"]]
            row["character"] = [x for s in CHARACTER if (x := scan(data, s))["offsets"]]
            row["embedded_english"] = [x for s in ENGLISH if (x := scan(data, s))["offsets"]]
            row["card_names"] = [x for s in DYNAMIC_CARD_EXAMPLES if (x := scan(data, s))["offsets"]]
        rows.append(row)
    report = {
        "schema_version":1,
        "version":104,
        "mode":"read-only",
        "scope":"Skills and Character Information screenshots, 2026-10-28",
        "source_interpretation":"Offsets are source evidence, not verified live-movie selection or permission to patch",
        "files":rows,
        "known_ui_issues":[
            "Skills: dynamic catalog names overlap Slots/icons/neighbor cards",
            "Skills: Remove button and instruction text are clipped",
            "Skills: Chinese navigation tabs and loadout badge",
            "Character Info: untranslated labels and modes",
            "Character Info: ROLEINRORMATION typo in active candidate movie",
            "Character Info: tabs clipped and mixed English/Chinese labels"
        ],
        "changed_game_files":0
    }
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Read-only UI v104 report:",args.output)
    for row in rows:
        print(row["target_file"],"exists",row["exists"],
              "skill_terms",len(row.get("skills",[])),
              "character_terms",len(row.get("character",[])),
              "embedded_english",len(row.get("embedded_english",[])),
              "dynamic_names_in_this_package",len(row.get("card_names",[])))
    print("Game files modified: 0")

if __name__ == "__main__":
    main()
