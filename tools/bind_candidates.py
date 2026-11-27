"""Audit historical localization proposals against an explicit plaintext export.

Produces selector bindings for human review; never modifies input or active overrides.
"""
from collections import defaultdict
from pathlib import Path
import argparse
import nzqq_tr as tr
from formats import ini

def candidates():
    groups=defaultdict(list)
    for row in tr.load(tr.ROOT/"overrides/localization-candidates.json"):
        groups[tuple(row[k] for k in ("file","section","key","source"))].append(row)
    return groups

def audit(root,manifest,groups):
    records=defaultdict(list)
    skipped={}
    for rel,info in manifest["files"].items():
        if info["format"]!="plain_ini":
            skipped[rel]=info["format"]
            continue
        data=tr.safe_path(root,rel).read_bytes()
        if tr.digest(data)!=info["sha256"]:
            raise ValueError("source changed: "+rel)
        text,_,_=ini.decode(data)
        for r in ini.records(text):
            key=(rel,r.section,r.key,r.source)
            if key in groups: records[key].append(r)
    proposed=[]; review=[]
    for key,rows in groups.items():
        rel,section,field,source=key
        hits=records[key]
        translations={row["english"] for row in rows}
        if rel in skipped: reason="unsupported_format"
        elif len(hits)!=1: reason="no_match" if not hits else "ambiguous_source"
        elif len(translations)!=1: reason="conflicting_translations"
        elif not ini.valid(source,next(iter(translations))): reason="format_review"
        else:
            proposed.append(dict(file=rel,section=section,key=field,source=source,occurrence=hits[0].occurrence,english=next(iter(translations)),evidence=sorted(set(x["evidence"] for x in rows))))
            continue
        review.append(dict(file=rel,section=section,key=field,source=source,reason=reason,match_count=len(hits),alternatives=sorted(translations)))
    return {"proposed_bindings":proposed,"unresolved":review}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--export-dir",type=Path,required=True)
    p.add_argument("--version",required=True)
    p.add_argument("--manifest",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    root=a.export_dir.resolve()
    if a.output.resolve().is_relative_to(root): p.error("output must be outside export")
    m=tr.load(a.manifest)
    if m["version"]!=a.version: p.error("version mismatch")
    if tr.check(root,m): p.error("source manifest mismatch")
    data=audit(root,m,candidates())
    tr.save(a.output,data)
    print("Proposed",len(data["proposed_bindings"]),"unresolved",len(data["unresolved"]))
if __name__=="__main__": main()
