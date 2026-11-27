#!/usr/bin/env python3
"""Re-audit acceptance of all 19,757 v155 Chinese source strings.

Counts only exact accepted glossary translations that pass format/number QA.
Unreviewed machine drafts are never accepted, even when they are well formed.
Does not require the private F4 export or touch a client install.
"""
import argparse
from collections import Counter
from pathlib import Path
import json

from formats import ini,catalog
import nzqq_tr as tr


def summarize(data,glossary):
    rows=data["entries"]
    if len(rows)!=19757 or len({r["source"] for r in rows})!=len(rows):
        raise ValueError("expected original 19,757-entry unique-source queue")
    by_source=Counter()
    by_occurrences=Counter()
    priority=Counter()
    priority_occ=Counter()
    classifications={"accepted":set(),"strict_format_review":set(),"not_accepted":set()}
    for r in rows:
        src=r["source"]
        english=glossary.get(src)
        if english is None:
            state="not_accepted"
        elif ini.valid(src,english) and catalog.assess(src,english) is None:
            state="accepted"
        else:
            state="strict_format_review"
        by_source[state]+=1
        by_occurrences[state]+=r["occurrences"]
        priority[(r["priority"],state)]+=1
        priority_occ[(r["priority"],state)]+=r["occurrences"]
        classifications[state].add(src)
    return {
        "schema":1,"version":"v155","scope":"original 19,757 distinct source strings",
        "exact_source_count":len(rows),
        "active_glossary_total_keys":len(glossary),
        "unique_sources_by_acceptance":dict(by_source),
        "occurrences_by_acceptance":dict(by_occurrences),
        "by_priority":{
            pr:{
                state:{"unique_sources":priority[(pr,state)],
                       "occurrences":priority_occ[(pr,state)]}
                for state in ("accepted","strict_format_review","not_accepted")
            }
            for pr in sorted({r["priority"] for r in rows})
        },
        "manual_review_remaining":by_source["strict_format_review"]+by_source["not_accepted"],
        "machine_drafts_never_counted_as_accepted":True,
        "client_files_modified":0,
    }


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--draft",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    if args.output.exists():
        p.error("report must be a new file")
    data=tr.load(args.draft)
    if data.get("scope")!="v155 machine-draft candidates only":
        raise ValueError("not the original queue")
    glossary,_=tr.dictionary()
    summary=summarize(data,glossary)
    summary["source_queue_sha256"]=tr.filehash(args.draft)
    tr.save(args.output,summary)
    print(json.dumps(summary,ensure_ascii=False))


if __name__=="__main__":
    main()
