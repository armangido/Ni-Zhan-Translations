#!/usr/bin/env python3
"""Reassemble offline translation checkpoints into all v155 source candidates.

Does not require the external translation model after its segment cache has
been generated. Output is an unreviewed draft, not a release glossary.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

import nzqq_tr as tr
import v155_offline_draft as mt


def reassemble(queue,checkpoint,model_package=None,model_name="Argos Chinese-English 1.9 CTranslate2"):
    cache={}
    with checkpoint.open(encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            row=json.loads(line)
            key=row["source"]
            if key in cache and cache[key]!=row["target"]:
                raise ValueError("inconsistent translation cache")
            cache[key]=row["target"]
    result=[]
    stats=Counter()
    required=set()
    for entry in queue["entries"]:
        source=entry["source"]
        parts=mt.split_source(source)
        for kind,segment in parts:
            if kind=="translate":
                required.add(segment)
        english=mt.compose(parts,cache)
        status=mt.validate(source,english)
        stats[status]+=1
        result.append({
            "source":source,"english":english,
            "validation":status,
            "original_status":entry["classification"],
            "priority":entry["priority"],
            "occurrences":entry["occurrences"]
        })
    missing=required-set(cache)
    if missing:
        raise ValueError(f"incomplete machine cache: {len(missing)} segments")
    return {
        "schema":1,"source_version":"v155",
        "method":"offline_nmt_draft_unreviewed",
        "model":model_name,
        "model_input_sha256":tr.filehash(model_package) if model_package else None,
        "queue_sha256":None,
        "translated_segments":len(required),
        "generated_entries":len(result),
        "counts":dict(stats),
        "entries":result
    }


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--queue",required=True,type=Path)
    p.add_argument("--checkpoint",required=True,type=Path)
    p.add_argument("--model-package",type=Path)
    p.add_argument("--model-name",default="Argos Chinese-English 1.9 CTranslate2")
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    if args.output.exists():
        p.error("output must be a new file")
    queue=tr.load(args.queue)
    result=reassemble(queue,args.checkpoint,args.model_package,args.model_name)
    result["queue_sha256"]=tr.filehash(args.queue)
    tr.save(args.output,result)
    print(json.dumps({"translated_segments":result["translated_segments"],
                      "generated_entries":result["generated_entries"],
                      "validation_counts":result["counts"]}))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
