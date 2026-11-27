#!/usr/bin/env python3
"""Read-only comparison of two OFFLINE machine drafts on v155 UI sources.

Outputs machine model agreement and formatting checks. Agreement between
machines does NOT imply semantic correctness or human review. Never deploy.
"""
import argparse
from collections import Counter
from difflib import SequenceMatcher
import json
from pathlib import Path
import re

from formats import ini,catalog
import nzqq_tr as tr


def assess(src,english):
    if not english or not isinstance(english,str):
        return "missing"
    if ini.HAN.search(english):
        return "chinese_residual"
    reason=catalog.assess(src,english)
    if reason:
        return "content_"+reason
    if not ini.valid(src,english):
        return "ini_format"
    return "strict_structure_only"


def norm(s):
    return re.sub(r"\s+"," ",s.lower().strip()).strip(".,!?;:")


def compare(original,alternative,glossary):
    first={r["source"]:r for r in original["entries"]}
    second={r["source"]:r for r in alternative["entries"]}
    if len(second)!=len(alternative["entries"]):
        raise ValueError("duplicate alternate Chinese sources")
    if not set(second).issubset(set(first)):
        raise ValueError("alternate draft contains source not in original queue")
    issues=[]
    counts=Counter()
    for src,row in second.items():
        a=first[src]["english"]
        b=row["english"]
        av,bv=assess(src,a),assess(src,b)
        sim=round(SequenceMatcher(None,norm(a or ""),norm(b or "")).ratio(),3)
        if src in glossary:
            group="reviewed_mapping_exists"
        elif av=="strict_structure_only" and bv=="strict_structure_only":
            group="both_structural_valid"
        elif av=="strict_structure_only":
            group="first_only_structural_valid"
        elif bv=="strict_structure_only":
            group="second_only_structural_valid"
        else:
            group="both_require_structural_review"
        counts[group]+=1
        counts["same_english_text" if norm(a or "")==norm(b or "") else "different_english_text"]+=1
        if sim>=0.85:
            counts["high_similarity"]+=1
        elif sim<=0.40:
            counts["low_similarity"]+=1
        else:
            counts["medium_similarity"]+=1
        issues.append({"source":src,"first_draft":a,"second_draft":b,"first_validity":av,
                       "second_validity":bv,"agreement_ratio":sim,"category":group})
    summary={"schema":1,"version":"v155","scope":"two independent NMT drafts for UI",
             "model_a":original["model"],"model_b":alternative["model"],
             "checked_source_strings":len(second),"stats":dict(counts),
             "notice":"No output has been human approved; model agreement is only an advisory indicator."}
    return summary,issues


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--arg",type=Path,required=True)
    p.add_argument("--alternate",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--private-comparison",type=Path,required=True)
    args=p.parse_args()
    if args.report.exists() or args.private_comparison.exists():
        p.error("outputs must be new files")
    glossary,_=tr.dictionary()
    original=tr.load(args.arg)
    second=tr.load(args.alternate)
    report,details=compare(original,second,glossary)
    report["first_model_mapping_sha256"]=tr.filehash(args.arg)
    report["second_model_mapping_sha256"]=tr.filehash(args.alternate)
    tr.save(args.report,report)
    tr.save(args.private_comparison,{"schema":1,"entries":details})
    print(json.dumps(report))


if __name__=="__main__":
    main()
