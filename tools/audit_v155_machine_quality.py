#!/usr/bin/env python3
"""Identify semantic-risk signals in mechanically valid v155 machine drafts.

These signals do NOT establish translation correctness or replace visual QA.
Outputs are mapping-only issues and aggregate metadata, no game assets.
"""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path
import re

import nzqq_tr as tr


def signals(candidates):
    valid=[r for r in candidates["entries"]
           if r["status"]=="machine_preview_structurally_valid"]
    outputs=defaultdict(list)
    for row in valid:
        english=row["english"]
        normalized=re.sub(r"\s+"," ",english.casefold()).strip()
        outputs[normalized].append(row)
    collisions={target:rows for target,rows in outputs.items()
                if len({r["source"] for r in rows})>1}
    flagged=defaultdict(set)
    for rows in collisions.values():
        for row in rows:
            flagged[row["source"]].add("identical_english_for_distinct_chinese")
    for row in valid:
        src,eng=row["source"],row["english"]
        if len(src)>60 and len(eng)<max(15,len(src)//2):
            flagged[src].add("possible_omitted_content")
        if len(src)<20 and len(eng)>max(120,len(src)*12):
            flagged[src].add("possible_hallucination")
        if re.search(r"[▁]",eng):
            flagged[src].add("tokenizer_marker")
    alerts=[]
    for row in valid:
        src=row["source"]
        if src not in flagged:continue
        alerts.append({
            "source":src,"english":row["english"],
            "priority":row["priority"],
            "occurrences":row["occurrences"],
            "signals":sorted(flagged[src])
        })
    alerts.sort(key=lambda row:(row["priority"],-row["occurrences"],row["source"]))
    summary={
        "schema":1,
        "version":"v155",
        "machine_validated_entries":len(valid),
        "machine_candidates_needing_additional_semantic_review":len(flagged),
        "collision_groups":len(collisions),
        "signal_counts":dict(Counter(sig for row in alerts for sig in row["signals"])),
        "notice":"Signals are diagnostic only. All machine-generated entries remain unreviewed regardless of this result."
    }
    return summary,alerts


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--candidates",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--mapping-issues",type=Path,required=True)
    a=p.parse_args()
    if a.report.exists() or a.mapping_issues.exists():
        p.error("outputs must be new files")
    src=tr.load(a.candidates)
    summary,alerts=signals(src)
    summary["machine_candidate_sha256"]=tr.filehash(a.candidates)
    tr.save(a.report,summary)
    tr.save(a.mapping_issues,{"schema":1,"entries":alerts})
    print(json.dumps(summary))
    return 0


if __name__=="__main__":
    main()
