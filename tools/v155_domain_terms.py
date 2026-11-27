#!/usr/bin/env python3
"""Conservative terminology corrections for *unreviewed* v155 machine drafts.

All replacements require an exact Chinese source-term match. The machine
draft remains NOT semantically approved or safe for live client deployment.
Original machine output is retained, and only mapping-only change records
are published. No game asset or production glossary is modified.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

from formats import ini,catalog
import nzqq_tr as tr


RULES=(
    ("天启",r"\bastronomical\b","Apocalypse"),
    ("碎片",r"\bdebris\b","fragments"),
    ("碎片",r"\bpieces\b","fragments"),
    ("碎片",r"\bpiece\b","fragment"),
    ("战队",r"\barmies\b","clans"),
    ("战队",r"\barmy\b","clan"),
    ("猎场",r"\bhunting fields?\b","Hunting Grounds"),
    ("伤害",r"\binjuries\b","damage"),
    ("伤害",r"\binjury\b","damage"),
    ("伤害",r"\bwounds\b","damage"),
    ("伤害",r"\bwound\b","damage"),
    ("角色",r"\brole(s)?\b","character"),
)
# Only source data contains the Chinese words above; code never overwrites
# a bilingual reviewed glossary or modifies in-game resources.
def adapt(source,english):
    changed=[]
    target=english
    if not isinstance(target,str):
        return target,changed
    for chinese,pattern,replacement in RULES:
        if chinese not in source:
            continue
        regex=re.compile(pattern,re.I)
        def repl(match):
            text=replacement
            if replacement=="character" and match.group(0).lower().endswith("s"):
                text="characters"
            if match.group(0).istitle():
                return text[0].upper()+text[1:]
            if match.group(0).isupper():
                return text.upper()
            return text
        updated,n=regex.subn(repl,target)
        if n:
            changed.append({"source_term":chinese,"matched_english":pattern,
                            "replacement":replacement,"count":n})
            target=updated
    if changed and "伤害" in source:
        target=re.sub(r"(?i)\ban damage\b","damage",target)
    if changed and (ini.HAN.search(target) or not ini.valid(source,target) or catalog.assess(source,target) is not None):
        return english,[]
    return target,changed


def apply(candidates,glossary):
    out=[]
    report=[]
    types=Counter()
    for row in candidates["entries"]:
        source=row["source"]
        if source in glossary or not row.get("english"):
            out.append(row)
            continue
        english,edits=adapt(source,row["english"])
        if not edits:
            out.append(row)
            continue
        result=dict(row)
        result["english"]=english
        result["domain_normalization_unreviewed"]=True
        out.append(result)
        report.append({
            "source":source,
            "previous_english":row["english"],
            "english":english,
            "method":"source_anchored_domain_machine_revision",
            "rules":edits,
            "semantic_status":"UNREVIEWED MACHINE DRAFT"
        })
        for item in edits:
            types[item["source_term"]]+=item["count"]
    stats={
        "schema":1,"version":"v155",
        "source_pairs_examined":len(candidates["entries"]),
        "machine_pairs_revised":len(report),
        "source_term_replacements":dict(types),
        "notice":"Terminology replacements improve consistency but do NOT establish semantic QA; still unreviewed machine translations."
    }
    return {**candidates,"entries":out},report,stats


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--draft",type=Path,required=True)
    p.add_argument("--modified-draft",type=Path,required=True)
    p.add_argument("--mapping-deltas",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    args=p.parse_args()
    if args.modified_draft.exists() or args.mapping_deltas.exists() or args.report.exists():
        p.error("outputs must be new files")
    glossary,_=tr.dictionary()
    candidates=tr.load(args.draft)
    modified,deltas,stats=apply(candidates,glossary)
    stats["original_draft_sha256"]=tr.filehash(args.draft)
    tr.save(args.modified_draft,modified)
    tr.save(args.mapping_deltas,{"schema":1,"entries":deltas})
    stats["modified_draft_sha256"]=tr.filehash(args.modified_draft)
    tr.save(args.report,stats)
    print(json.dumps(stats,ensure_ascii=False))


if __name__=="__main__":
    main()
