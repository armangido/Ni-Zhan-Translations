#!/usr/bin/env python3
"""Audit Chinese text embedded in compound exported INI records.

This is a READ-ONLY candidate inventory, not a structured-value patcher.
Do not apply suggestions to actual game assets without a verified writer.
"""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
import re

from formats import ini, catalog
import nzqq_tr as tr

QUOTED_FIELD=re.compile(r'([A-Za-z_][A-Za-z_0-9]*)[ \t]*=[ \t]*"((?:\\.|[^"\\])*)"')
STRUCTURE=re.compile(r'^[ \t]*([.+-]?[A-Za-z_][A-Za-z_0-9.]*)[ \t]*=[ \t]*[\(\{]')
BRACKET=re.compile(r'^[ \t]*([.+-]?[A-Za-z_][A-Za-z_0-9.]*)[ \t]*=[ \t]*(\[[^]\r\n]*\])[ \t]*$')
SCALAR=re.compile(r'^[ \t]*([.+-]?[A-Za-z_][A-Za-z_0-9.]*)[ \t]*=[ \t]*(.*?)[ \t]*$')


def discover(line):
    """Yield (kind, outer key, attribute, value) without editing the line."""
    stripped=line.rstrip("\r\n")
    if stripped.lstrip().startswith((";","#")):
        return
    structured=STRUCTURE.match(stripped)
    if structured:
        key=structured.group(1)
        for field in QUOTED_FIELD.finditer(stripped):
            val=field.group(2)
            if ini.HAN.search(val):
                yield ("quoted_field",key,field.group(1),val)
        return
    bracket=BRACKET.fullmatch(stripped)
    if bracket and ini.HAN.search(bracket.group(2)):
        yield ("bracketed_scalar",bracket.group(1),"",bracket.group(2))
        return
    scalar=SCALAR.fullmatch(stripped)
    if scalar:
        key,content=scalar.groups()
        if ini.HAN.search(content) and ";" not in content and not re.search(r'[ \t]#',content):
            yield ("complex_scalar",key,"",content)


def audit(root, inventory):
    glossary,_=tr.dictionary()
    reviews={r["source"]:r["english"] for r in tr.load(tr.ROOT/"overrides/content-reviewed-numbers.json")}
    byfile=defaultdict(set)
    for row in inventory["unparsed_lines"]:
        byfile[row["file"]].add(row["line"])
    out=[]
    counts=Counter()
    for rel,unparsed in sorted(byfile.items()):
        path=tr.safe_path(root,rel)
        text,_,_=ini.decode(path.read_bytes())
        section=""
        for i,line in enumerate(text.splitlines(keepends=True),1):
            m=ini.SECTION.fullmatch(line.rstrip("\r\n"))
            if m:
                section=m.group(1)
            if i not in unparsed:
                continue
            rows=list(discover(line))
            if not rows:
                counts["non_candidate_lines"]+=1
                continue
            for ordinal,(kind,key,field,source) in enumerate(rows,1):
                counts[kind]+=1
                target=glossary.get(source)
                if target is None:
                    state="missing"
                else:
                    reason=catalog.assess(source,target)
                    if reason is None:
                        state="suggested"
                    elif reason=="numbers" and reviews.get(source)==target:
                        state="reviewed_numeric_suggestion"
                    else:
                        state="needs_review"
                counts["state_"+state]+=1
                out.append({
                    "file":rel,"line":i,"section":section,"outer_key":key,
                    "field":field,"ordinal":ordinal,"kind":kind,
                    "source":source,"state":state,
                })
    return {"schema":1,"entries":out,"counts":dict(counts)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--export-root",type=Path,required=True)
    p.add_argument("--extracted",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    if args.output.exists() or args.output.resolve().is_relative_to(args.export_root.resolve()):
        p.error("output must be new and outside plaintext export tree")
    inventory=tr.load(args.extracted)
    obj=audit(args.export_root.resolve(),inventory)
    tr.save(args.output,obj)
    unique={row["source"] for row in obj["entries"]}
    print(json.dumps({"entries":len(obj["entries"]),"unique_sources":len(unique),"counts":obj["counts"]}))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
