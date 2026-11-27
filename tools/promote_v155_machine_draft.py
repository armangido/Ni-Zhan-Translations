#!/usr/bin/env python3
"""Partition offline v155 machine drafts into safe-preview mappings and review.

The structurally valid subset is preview-only, NOT verified translation
accuracy. Do not install game assets based on this audit without visual QA.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

from formats import ini,catalog
import nzqq_tr as tr

IDENTIFIERS=re.compile(r"(?<![A-Za-z0-9])(?:[A-Z]{2,}[A-Za-z0-9_+-]*|[A-Za-z]+[0-9][A-Za-z0-9_.-]*)(?![A-Za-z0-9])")
SPECIAL_PATH=re.compile(r"(?i)(?:[A-Z]:\\|[/\\](?:documents|tgame|localization|config|binaries)[/\\]|(?:\.ini|\.upk|\.dll|\.exe)\b)")
SPELL_NUM={"zero":"0","one":"1","two":"2","three":"3","four":"4","five":"5","six":"6","seven":"7","eight":"8","nine":"9","ten":"10",
           "eleven":"11","twelve":"12","thirteen":"13","fourteen":"14","fifteen":"15","sixteen":"16","seventeen":"17","eighteen":"18","nineteen":"19","twenty":"20"}


def repair_safe_formatting(source,english):
    if not english or not isinstance(english,str):
        return english
    target=english
    # Preserve exactly the source's outer whitespace even if the NMT model
    # trimmed it, without guessing any interior syntax.
    lead=source[:len(source)-len(source.lstrip())]
    tail=source[len(source.rstrip()):]
    target=lead+target.strip()+tail
    if source and source[-1] not in ".。！？!" and target.endswith("."):
        # These single-label punctuations are common model artifacts.
        if len(source)<=14 and len(target.split())<=9:
            target=target[:-1]+tail if not tail else target
    srcnum=ini.NUMBER.findall(source)
    tgtnum=ini.NUMBER.findall(target)
    if len(srcnum)==1 and not tgtnum:
        for word,value in SPELL_NUM.items():
            if value==srcnum[0] and re.search(r"\b"+word+r"\b",target,flags=re.I):
                target=re.sub(r"\b"+word+r"\b",value,target,count=1,flags=re.I)
                break
    # Remove thousands-grouping commas only when they encode an existing
    # identical source integer; never invent or change a number.
    if srcnum and ini.NUMBER.findall(target)!=srcnum:
        for match in list(re.finditer(r"\b[1-9]\d{0,2}(?:,\d{3})+\b",target))[::-1]:
            compact=match.group(0).replace(",","")
            if compact in srcnum:
                target=target[:match.start()]+compact+target[match.end():]
    return target


def extra_risk(source,target):
    if not target:
        return "empty"
    if SPECIAL_PATH.search(source):
        return "literal_path_needs_review"
    source_ids=IDENTIFIERS.findall(source)
    target_lc=target.lower()
    for token in source_ids:
        if token.lower() not in target_lc:
            return "changed_identifier"
    if len(source)>75 and len(target)<max(10,len(source)//3):
        return "possible_omission"
    if len(source)<12 and len(target)>min(100,9*len(source)):
        return "possible_hallucination"
    if re.search(r"[A-Za-z]\S*[。！？]",target):
        return "unexpected_chinese_punctuation"
    return None


def audit(queue,source):
    existing,_=tr.dictionary()
    src_rows={r["source"]:r for r in queue["entries"]}
    mt_rows={r["source"]:r for r in source["entries"]}
    if len(src_rows)!=len(queue["entries"]) or len(mt_rows)!=len(source["entries"]):
        raise ValueError("duplicate source keys")
    if set(src_rows)!=set(mt_rows):
        raise ValueError("machine draft does not exactly match the source queue")
    approved={}
    review=[]
    details=[]
    reasons=Counter()
    for raw in queue["entries"]:
        src=raw["source"]
        row=mt_rows[src]
        draft=row["english"]
        candidate=repair_safe_formatting(src,draft)
        if src in existing:
            if ini.valid(src,existing[src]) and catalog.assess(src,existing[src]) is None:
                status="existing_glossary_accepted"
            else:
                status="existing_glossary_review"
        elif candidate is None:
            status="no_candidate"
        elif ini.HAN.search(candidate):
            status="contains_chinese"
        elif not re.search(r"[A-Za-z]",candidate):
            status="no_english_text"
        else:
            reason=catalog.assess(src,candidate)
            if reason is not None:
                status="content_"+reason
            elif not ini.valid(src,candidate):
                status="ini_serialization"
            elif risk:=extra_risk(src,candidate):
                status=risk
            else:
                status="machine_preview_structurally_valid"
                approved[src]=candidate
        reasons[status]+=1
        row_out={
            "source":src,
            "english":candidate,
            "status":status,
            "priority":raw["priority"],
            "occurrences":raw["occurrences"]
        }
        details.append(row_out)
        if status not in ("machine_preview_structurally_valid","existing_glossary_accepted"):
            if src in existing:
                row_out["existing_english"]=existing[src]
            review.append(row_out)
    return approved,review,details,reasons


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--queue",type=Path,required=True)
    p.add_argument("--machine-draft",type=Path,required=True)
    p.add_argument("--preview-glossary",type=Path,required=True)
    p.add_argument("--full-candidate-list",type=Path,required=True)
    p.add_argument("--review-list",type=Path,required=True)
    p.add_argument("--metadata",type=Path,required=True)
    args=p.parse_args()
    if any(p.exists() for p in [args.preview_glossary,args.full_candidate_list,args.review_list,args.metadata]):
        p.error("all outputs must be new files")
    queue=tr.load(args.queue)
    source=tr.load(args.machine_draft)
    if source["queue_sha256"]!=tr.filehash(args.queue):
        raise ValueError("machine candidate queue fingerprint mismatch")
    approved,review,full,counts=audit(queue,source)
    tr.save(args.preview_glossary,approved)
    tr.save(args.full_candidate_list,{"schema":1,"scope":"v155 machine-draft candidates only",
        "review_notice":"NOT HUMAN REVIEWED; DO NOT DEPLOY",
        "model":source["model"],"model_sha256":source["model_input_sha256"],
        "queue_sha256":source["queue_sha256"],
        "entries":full})
    tr.save(args.review_list,{"schema":1,
        "notice":"Failed strict validation or needs human semantic review",
        "entries":review})
    report={"schema":1,"version":"v155",
        "model":source["model"],"model_sha256":source["model_input_sha256"],
        "queue_sha256":source["queue_sha256"],
        "machine_candidate_count":len(full),
        "preview_strict_count":len(approved),
        "previously_reviewed_count":counts["existing_glossary_accepted"],
        "held_for_review":len(review),
        "statuses":dict(counts),
        "by_priority":dict(Counter(row["priority"] for row in full)),
        "preview_source_occurrences":sum(row["occurrences"] for row in full if row["status"]=="machine_preview_structurally_valid"),
        "scope":"source-to-English machine-generated drafts, not human semantic review",
        "private_preview_only":True}
    tr.save(args.metadata,report)
    print(json.dumps(report,ensure_ascii=False))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
