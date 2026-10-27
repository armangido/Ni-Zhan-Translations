#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v107 read-only audit for Mutation and Imprint UI screenshots.

No game files are written or altered. Searches possible UI movies for exact
visible terms; a source hit does NOT prove that movie is active at runtime.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path

TERMS = {
    "mutation": [
        "变异", "天赋装备", "异体设置", "孵化者", "黯液", "黯星",
        "镜影", "未持有", "天赋仅在变异狂潮模式下生效", "英雄体图鉴",
        "Can Equip1Passive", "Shot dan",
    ],
    "imprint": [
        "印记成长", "图鉴总览", "史诗馆藏", "武器染色", "印记光环",
        "玩法说明", "每日奖励", "今日印记经验", "连续登陆天数",
        "明日印记经验", "提升等级", "领取", "查看详情", "敬请期待",
        "收集进度", "生成染色", "装备栏", "光环容量",
        "全部光环", "光环属性汇总", "2024年",
    ],
}
FILES = [
    "TGUI_Movies.upk",
    "TGUI_Movies_NewUI.upk",
    "TGUI_Movies_NewUI_Two.upk",
    "TGUI_NewMovies.upk",
    "TGUI_Movies_NewUI_Mark.upk",
    "TGUI_Movies_NewUI_Dye.upk",
    "TGUI_Movies_NewUI_EpicSetSystem.upk",
    "TGUI_Movies_NewUI_Armor.upk",
]
def locate(data: bytes, value: str, enc: str, limit: int = 6):
    needle = value.encode(enc)
    offsets = []
    start = 0
    for i in range(limit + 1):
        offset = data.find(needle, start)
        if offset < 0: break
        offsets.append(offset)
        start = offset + len(needle)
    return {"encoding":enc,"offsets":offsets[:limit],
            "more_matches_possible":len(offsets)>limit} if offsets else None

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--game-dir",required=True,type=Path)
    a.add_argument("--output",type=Path,default=Path("NZQQ_UI_v107_Plan.json"))
    args=a.parse_args()
    root=args.game_dir/"CookedPC"/"UI"
    rows=[]
    for filename in FILES:
        path=root/filename
        row={"target_file":"CookedPC/UI/"+filename,"exists":path.is_file()}
        if not path.is_file():
            rows.append(row);continue
        data=path.read_bytes()
        row["size"]=len(data)
        row["domains"]={}
        for domain,terms in TERMS.items():
            found=[]
            for term in terms:
                locations=[hit for enc in ("utf-8","utf-16le")
                           if (hit:=locate(data,term,enc))]
                if locations: found.append({"source":term,"matches":locations})
            row["domains"][domain]=found
        print(filename,"mutation",len(row["domains"]["mutation"]),
              "imprint",len(row["domains"]["imprint"]),flush=True)
        rows.append(row)
    report={
        "schema_version":1,"version":107,"mode":"read-only",
        "source":"6 provided game screenshots, 2026-10-28",
        "scan_limit_per_term":6,
        "files":rows,
        "screenshot_only_labels_not_automatically_patchable":True,
        "changed_game_files":0,
    }
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",
                           encoding="utf-8")
    print("Report:",args.output)
    print("Changes to game files: 0")
if __name__=="__main__":
    main()
