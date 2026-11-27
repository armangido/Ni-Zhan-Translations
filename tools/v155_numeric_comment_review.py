#!/usr/bin/env python3
"""Promote exact numeric-parameter comments using a curated Chinese-to-English lexicon.

Only a source that is "number ; [//] exact known Chinese comment" qualifies.
The numeric value and all delimiter whitespace remain byte-for-byte unchanged.
No machine model translations are used in the resulting active glossary.
This works on mapping-only drafts and never modifies protected game assets.
"""
import argparse
from collections import Counter
from pathlib import Path
import json
import re

from formats import ini,catalog
import nzqq_tr as tr

PREFIX = re.compile(r"^([+-]?[0-9]+(?:\.[0-9]+)?)([ \t]*;[ \t]*(?://)?[ \t]*)([^\r\n]+)$")


def make(source,lexicon,glossary):
    match=PREFIX.fullmatch(source)
    if not match:
        return None
    number,separator,label=match.groups()
    trailing=label[len(label.rstrip()):]
    term=label.strip()
    if not term or not ini.HAN.search(term):
        return None
    # Exact glossary matches can be reused, but never guesses based on substrings.
    if term in lexicon:
        english=lexicon[term]
        method="curated_parameter_comment"
    elif term in glossary:
        english=glossary[term]
        method="existing_exact_parameter_comment"
    else:
        return None
    if ini.HAN.search(english) or not english.strip():
        return None
    target=number+separator+english+trailing
    if not ini.valid(source,target) or catalog.assess(source,target) is not None:
        return None
    return target,term,method


def build(rows,lexicon,glossary,reuse_existing=True):
    found={}
    provenance=[]
    counts=Counter()
    for row in rows:
        source=row["source"]
        if source in glossary or row["priority"]!="gameplay_config":
            continue
        new=make(source,lexicon,glossary if reuse_existing else {})
        if not new:
            continue
        english,term,method=new
        if source in found:
            raise ValueError("duplicate Chinese source in review queue")
        found[source]=english
        provenance.append({
            "source":source,"english":english,"method":method,
            "exact_comment_source":term,"source_occurrences_in_v155":row["occurrences"]
        })
        counts[method]+=1
    return found,sorted(provenance,key=lambda r:r["source"]),counts


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--draft",type=Path,required=True)
    p.add_argument("--terminology",type=Path,required=True)
    p.add_argument("--output-glossary",type=Path,required=True)
    p.add_argument("--output-provenance",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--dry-run",action="store_true")
    p.add_argument("--curated-only",action="store_true",
                   help="Use only the explicitly curated comment lexicon")
    args=p.parse_args()
    if not args.dry_run and any(f.exists() for f in (
            args.output_glossary,args.output_provenance,args.report)):
        p.error("output files must not exist already")
    data=tr.load(args.draft)
    if data.get("scope")!="v155 machine-draft candidates only" or len(data["entries"])!=19757:
        raise ValueError("unexpected source version or original review count")
    lexicon=tr.load(args.terminology)
    if not lexicon or any(not ini.HAN.search(k) or ini.HAN.search(v)
            or not isinstance(v,str) or not v.strip() for k,v in lexicon.items()):
        raise ValueError("curated source terminology must contain Chinese keys and nonempty English")
    glossary,_=tr.dictionary()
    records,provenance,methods=build(data["entries"],lexicon,glossary,
                                     reuse_existing=not args.curated_only)
    counts=Counter(row["exact_comment_source"] for row in provenance)
    summary={
        "schema":1,"version":"v155","method":"source_exact_curated_numeric_comment",
        "original_draft_sha256":tr.filehash(args.draft),
        "terminology_sha256":tr.filehash(args.terminology),
        "terms_in_lexicon":len(lexicon),
        "new_exact_source_mappings":len(records),
        "total_source_occurrences":sum(r["source_occurrences_in_v155"] for r in provenance),
        "by_method":dict(methods),
        "distinct_comment_labels_used":len(counts),
        "top_comment_counts":dict(counts.most_common(20)),
        "game_files_changed":0,
        "curated_only":args.curated_only,
    }
    print(json.dumps(summary,ensure_ascii=False),flush=True)
    if args.dry_run:
        return
    tr.save(args.output_glossary,records)
    tr.save(args.output_provenance,provenance)
    tr.save(args.report,summary)


if __name__=="__main__":
    main()
