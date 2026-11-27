#!/usr/bin/env python3
"""Create an exact-source, deduplicated review queue from private v155 exports.

Only reads source audits and writes a new private JSON document. It never
modifies the installed client, plaintext exports or translation glossary.
"""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path

import nzqq_tr as tr


def classify(file):
    if file.startswith("Localization/CHT/"):
        return "localization"
    if file.startswith("Config/DefaultUI"):
        return "ui_config"
    if file.startswith("Config/DefaultItemLibrary"):
        return "item_catalog"
    return "gameplay_config"


def build(simple,structured):
    merged={}
    occ=Counter()
    by_group=Counter()
    for row in simple["rows"]:
        if row["state"]=="covered":
            continue
        s=row["source"]
        entry=merged.setdefault(s,{"source":s,"occurrences":0,"classification":"missing",
                                   "contexts":[],"source_kinds":[]})
        if row["state"]=="review":
            entry["classification"]="review"
            entry["suggested_english"]=row["english"]
        entry["occurrences"]+=1
        c=classify(row["file"])
        occ[(s,c)]+=1
        by_group[c]+=1
        if "simple_ini" not in entry["source_kinds"]:
            entry["source_kinds"].append("simple_ini")
        context={"file":row["file"],"section":row["section"],"key":row["key"],
                 "occurrence":row["occurrence"],"kind":"simple_ini"}
        if len(entry["contexts"])<4 and context not in entry["contexts"]:
            entry["contexts"].append(context)
    for row in structured["entries"]:
        if row["state"] not in ("missing","needs_review"):
            continue
        s=row["source"]
        entry=merged.setdefault(s,{"source":s,"occurrences":0,"classification":"missing",
                                   "contexts":[],"source_kinds":[]})
        if row["state"]=="needs_review":
            entry["classification"]="review"
        entry["occurrences"]+=1
        c=classify(row["file"])
        occ[(s,c)]+=1
        by_group[c]+=1
        if row["kind"] not in entry["source_kinds"]:
            entry["source_kinds"].append(row["kind"])
        context={"file":row["file"],"section":row["section"],"key":row["outer_key"],
                 "attribute":row["field"],"line":row["line"],"kind":row["kind"]}
        if len(entry["contexts"])<4 and context not in entry["contexts"]:
            entry["contexts"].append(context)
    priority_order=("localization","ui_config","item_catalog","gameplay_config")
    for r in merged.values():
        r["priority"]=next((g for g in priority_order if occ[(r["source"],g)]), "gameplay_config")
        r["source_kinds"].sort()
    entries=sorted(merged.values(),key=lambda r:(
        priority_order.index(r["priority"]),-r["occurrences"],r["source"]))
    return {"schema":1,"counts":{
        "unique_pending":len(entries),
        "pending_occurrences":sum(r["occurrences"] for r in entries),
        "by_group":dict(by_group),
        "by_priority":dict(Counter(r["priority"] for r in entries)),
        "by_review_status":dict(Counter(r["classification"] for r in entries))
    },"entries":entries}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--simple",type=Path,required=True)
    p.add_argument("--structured",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--ui-output",type=Path)
    args=p.parse_args()
    if args.output.exists() or args.output.resolve() in (args.simple.resolve(),args.structured.resolve()):
        p.error("output must be a new file")
    result=build(tr.load(args.simple),tr.load(args.structured))
    tr.save(args.output,result)
    if args.ui_output:
        if args.ui_output.exists() or args.ui_output.resolve()==args.output.resolve():
            p.error("UI output must be separate and new")
        ui=[row for row in result["entries"] if row["priority"] in ("localization","ui_config")]
        tr.save(args.ui_output,{"schema":1,"queue":"ui","entries":ui,
                               "unique_pending":len(ui)})
    print(json.dumps(result["counts"]))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
