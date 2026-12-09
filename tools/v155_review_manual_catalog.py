#!/usr/bin/env python3
"""Validate and publish individually reviewed v155 Chinese/English UI text pairs.

Every source must be an exact Chinese string from the original 19,757 queue;
all runtime placeholders, numeral order, markup and INI format are checked.
This does not write or decrypt a game file and never accepts machine drafts.
"""
import argparse
from collections import Counter
from pathlib import Path
import json
import re

import nzqq_tr as tr
from formats import ini,catalog

# In addition to marked tokens, these UI substitution names appear bare in
# original text. Preserve them verbatim, including repeated occurrences.
EXTRA_DYNAMIC = re.compile(
    r"(?<![A-Za-z0-9_])(?:value[0-9]+|Param[0-9]+|NickName|ItemName|"
    r"PropName|ComName|WeaponName|GPValue|TimeCount|MessageNumber|Errorcode|SurveyName|Num)"
    r"(?![A-Za-z0-9_])"
)


def review(original,manual,known):
    queue={r["source"]:r for r in original["entries"]}
    if len(queue)!=len(original["entries"]):
        raise ValueError("original queue has duplicate Chinese sources")
    reviewed={}
    provenance=[]
    skipped=Counter()
    errors=[]
    for source,english in manual.items():
        if not ini.HAN.search(source):
            errors.append((source,"source_not_chinese"))
        elif source not in queue:
            skipped["not_in_original_queue"]+=1
        elif source in known:
            skipped["already_in_glossary"]+=1
        elif not isinstance(english,str) or not english.strip() or ini.HAN.search(english):
            errors.append((source,"invalid_target_language"))
        elif sorted(EXTRA_DYNAMIC.findall(source))!=sorted(EXTRA_DYNAMIC.findall(english)):
            errors.append((source,"runtime_dynamic_identifiers"))
        elif reason:=catalog.assess(source,english):
            errors.append((source,reason))
        elif not ini.valid(source,english):
            errors.append((source,"ini_syntax"))
        else:
            r=queue[source]
            reviewed[source]=english
            provenance.append({"source":source,"english":english,
                               "priority":r["priority"],
                               "source_occurrences_in_v155":r["occurrences"],
                               "method":"manual_exact_phrase"})
    return reviewed,sorted(provenance,key=lambda r:r["source"]),skipped,errors


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--draft",type=Path,required=True)
    p.add_argument("--reviewed-pairs",type=Path,required=True)
    p.add_argument("--output-glossary",type=Path,required=True)
    p.add_argument("--output-provenance",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--dry-run",action="store_true")
    args=p.parse_args()
    if not args.dry_run and any(x.exists() for x in (
            args.output_glossary,args.output_provenance,args.report)):
        p.error("outputs must be new files")
    original=tr.load(args.draft)
    if len(original["entries"])!=19757:
        raise ValueError("unexpected original source queue")
    manual=tr.load(args.reviewed_pairs)
    known,_=tr.dictionary()
    reviewed,provenance,skipped,errors=review(original,manual,known)
    report={"schema":1,"version":"v155","review_method":"manually_curated_exact_source",
            "input_source_sha256":tr.filehash(args.draft),
            "manual_pairs_sha256":tr.filehash(args.reviewed_pairs),
            "manual_entries":len(manual),
            "accepted_new_sources":len(reviewed),
            "accepted_occurrences":sum(row["source_occurrences_in_v155"] for row in provenance),
            "by_priority":dict(Counter(row["priority"] for row in provenance)),
            "skipped":dict(skipped),
            "rejected":len(errors),
            "game_files_modified":0}
    print(json.dumps(report,ensure_ascii=False),flush=True)
    if errors:
        for source,reason in errors[:80]:
            print(json.dumps({"rejected_source":source,"reason":reason},ensure_ascii=False),flush=True)
        raise ValueError(f"{len(errors)} reviewed entries failed validation")
    if args.dry_run:
        return
    tr.save(args.output_glossary,reviewed)
    tr.save(args.output_provenance,provenance)
    tr.save(args.report,report)


if __name__=="__main__":
    main()
