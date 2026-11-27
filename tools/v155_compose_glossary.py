#!/usr/bin/env python3
"""Add conservative source-exact compositional localization mappings.

Only use a reviewed standalone base name already in the active glossary, plus
small, fixed semantics: item duration, card or item fragment. This creates
exact source-to-English records, never edits game assets. No machine drafts.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

from formats import ini,catalog
import nzqq_tr as tr


DURATION=re.compile(r"^(.+?)([（(])(\d{1,3})天([）)])$")
LEVEL=re.compile(r"^(.+?)(\d{1,2})级$")
HOUR=re.compile(r"^(.+?)([（(])(\d{1,2})小时([）)])$")
DURATION_BRACKETS={"（":"）","(":")"}
NON_ITEM_BASES={"返还","购买","领取","获得","消耗","增加","减少","奖励","兑换","发放","使用","收集","累计","获取"}
SUFFIXES={
    "换肤卡":" Skin Card",
    "碎片":" Fragment",
    "（永久）":" (Permanent)",
    "(永久)":" (Permanent)",
}


def candidates(source,glossary):
    result=[]
    match=DURATION.fullmatch(source)
    if match and match.group(4)==DURATION_BRACKETS[match.group(2)]:
        base,_,count,_=match.groups()
        if base in glossary and 1<=int(count)<=365:
            result.append(("exact_base_duration",glossary[base]+f" ({count} {'day' if int(count)==1 else 'days'})"))
    match=LEVEL.fullmatch(source)
    if match and match.group(1) in glossary and 1<=int(match.group(2))<=100:
        result.append(("exact_base_level",glossary[match.group(1)]+f" (Level {match.group(2)})"))
    match=HOUR.fullmatch(source)
    if match and match.group(4)==DURATION_BRACKETS[match.group(2)] and match.group(1) in glossary:
        n=int(match.group(3))
        if 1<=n<=72:
            result.append(("exact_base_hours",glossary[match.group(1)]+f" ({n} {'hour' if n==1 else 'hours'})"))
    for suffix,append in SUFFIXES.items():
        if source.endswith(suffix):
            base=source[:-len(suffix)]
            if len(base)>1 and base in glossary and base not in NON_ITEM_BASES:
                result.append(("exact_base_suffix",glossary[base]+append))
    return result


def compose(queue,glossary):
    accepted={}
    methods={}
    for row in queue["entries"]:
        source=row["source"]
        # Also accept the public, mapping-only original draft queue, whose
        # rows use original_status rather than classification.
        status=row.get("classification",row.get("original_status"))
        if source in glossary or status!="missing":
            continue
        options={out for _,out in candidates(source,glossary)}
        if len(options)!=1:
            continue
        target=options.pop()
        if not ini.valid(source,target) or catalog.assess(source,target) is not None:
            continue
        accepted[source]=target
        methods[source]=next(k for k,v in candidates(source,glossary) if v==target)
    return accepted,methods


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--queue",type=Path,required=True)
    p.add_argument("--output-glossary",type=Path,required=True)
    p.add_argument("--output-provenance",type=Path,required=True)
    p.add_argument("--dry-run",action="store_true")
    args=p.parse_args()
    if not args.dry_run and (args.output_glossary.exists() or args.output_provenance.exists()):
        p.error("outputs must be new to avoid overwriting")
    queue=tr.load(args.queue)
    glossary,_=tr.dictionary()
    accepted,methods=compose(queue,glossary)
    bysource={row["source"]:row for row in queue["entries"]}
    report=[
        {"source":s,"english":target,
         "method":methods[s],"source_occurrences_in_v155":bysource[s]["occurrences"]}
        for s,target in sorted(accepted.items())
    ]
    print(json.dumps({"reviewed_base_compositions":len(accepted),
                      "method_counts":dict(Counter(methods.values())),
                      "affected_occurrences":sum(x["source_occurrences_in_v155"] for x in report)},
                     ensure_ascii=False))
    if not args.dry_run:
        tr.save(args.output_glossary,accepted)
        tr.save(args.output_provenance,report)


if __name__=="__main__":
    main()
