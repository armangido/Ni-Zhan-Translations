#!/usr/bin/env python3
"""Second-pass offline machine drafts preserving numeric and ASCII identifiers.

Handles strict formatting failures without reordering source numbers/tokens.
Every output remains an unreviewed machine draft; private queue only.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
import time

import nzqq_tr as tr
from formats import ini,catalog
import v155_offline_draft as mt
import promote_v155_machine_draft as review

PROTECTED=re.compile(
    r"(?<![A-Za-z0-9])(?:\d+(?:\.\d+)?|[A-Z]{2,}[A-Za-z0-9_+-]*|[A-Za-z]+[0-9][A-Za-z0-9_.-]*)(?![A-Za-z0-9])"
)

def protect_more(source):
    pieces=[]
    for kind,part in mt.split_source(source):
        if kind!="translate":
            pieces.append((kind,part))
            continue
        last=0
        for match in PROTECTED.finditer(part):
            if match.start()>last:
                text=part[last:match.start()]
                pieces.append(("translate" if ini.HAN.search(text) else "literal",text))
            pieces.append(("literal",match.group(0)))
            last=match.end()
        if last<len(part):
            text=part[last:]
            pieces.append(("translate" if ini.HAN.search(text) else "literal",text))
    assert "".join(x for _,x in pieces)==source
    return pieces

def compose(parts,cache):
    out=[]
    previous_kind=""
    for kind,source_part in parts:
        if kind=="translate":
            value=cache.get(source_part)
            if value is None:return None
            converted=mt.clean_model_text(value)
            if not converted:return None
            lead=source_part[:len(source_part)-len(source_part.lstrip())]
            tail=source_part[len(source_part.rstrip()):]
            value=lead+converted+tail
        else:
            value=source_part
        if out and value:
            last=out[-1]
            if last:
                if previous_kind=="translate" and kind=="literal" and value[0].isdigit() and last[-1].isalpha():
                    out.append(" ")
                elif previous_kind=="literal" and kind=="translate" and last[-1].isdigit() and value[0].isalpha():
                    out.append(" ")
                elif previous_kind=="literal" and kind=="translate" and last[-1] in "%％" and value[0].isalpha():
                    out.append(" ")
        out.append(value)
        previous_kind=kind
    return "".join(out)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--queue",type=Path,required=True)
    p.add_argument("--original-draft",type=Path,required=True)
    p.add_argument("--model",type=Path,required=True)
    p.add_argument("--checkpoint",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--batch-size",type=int,default=56)
    args=p.parse_args()
    if args.output.exists():
        p.error("output must be new")
    q=tr.load(args.queue)
    base=tr.load(args.original_draft)
    if base["queue_sha256"]!=tr.filehash(args.queue):
        raise ValueError("input source review fingerprint mismatch")
    existing,review_list,details,statuses=review.audit(q,base)
    fixable={
        r["source"] for r in review_list
        if r["status"] in ("content_numbers","changed_identifier",
                           "content_control_characters","content_format_tokens","ini_serialization")
    }
    parts={s:protect_more(s) for s in fixable}
    required={segment for row in parts.values() for kind,segment in row if kind=="translate"}
    translated={}
    if args.checkpoint.exists():
        with args.checkpoint.open(encoding="utf-8") as file:
            for line in file:
                if not line.strip():continue
                row=json.loads(line)
                translated[row["source"]]=row["target"]
    todo=sorted((s for s in required if s not in translated),key=lambda x:(len(x),x))
    print(json.dumps({"fixable_entries":len(fixable),"unique_translatable_fragments":len(required),
                      "pending_fragments":len(todo)}),flush=True)
    if todo:
        import ctranslate2,sentencepiece
        root=args.model
        tokenizer=sentencepiece.SentencePieceProcessor(model_file=str(root/"sentencepiece.model"))
        translator=ctranslate2.Translator(str(root/"model"),device="cpu",
                                          inter_threads=4,intra_threads=3,compute_type="int8")
        args.checkpoint.parent.mkdir(parents=True,exist_ok=True)
        started=time.monotonic()
        with args.checkpoint.open("a",encoding="utf-8") as file:
            for i in range(0,len(todo),args.batch_size):
                batch=todo[i:i+args.batch_size]
                tok=[tokenizer.encode(s,out_type=str) for s in batch]
                results=translator.translate_batch(tok,beam_size=2,max_decoding_length=250,
                                                   max_batch_size=args.batch_size,batch_type="examples")
                if len(results)!=len(batch):raise RuntimeError("translation batch output count mismatch")
                for src,result in zip(batch,results):
                    target=mt.clean_model_text(tokenizer.decode(result.hypotheses[0]))
                    translated[src]=target
                    file.write(json.dumps({"source":src,"target":target},ensure_ascii=False)+"\n")
                file.flush()
                if i==0 or (i//args.batch_size+1)%10==0 or i+args.batch_size>=len(todo):
                    print(json.dumps({"fragments_done":min(i+args.batch_size,len(todo)),
                                      "total":len(todo),"seconds":round(time.monotonic()-started,1)}),
                          flush=True)
    bysource={r["source"]:r for r in base["entries"]}
    replacements={}
    passed=Counter()
    for src,segs in parts.items():
        fallback=compose(segs,translated)
        if fallback is None:continue
        fallback=review.repair_safe_formatting(src,fallback)
        if fallback!=bysource[src]["english"] and ini.valid(src,fallback) and catalog.assess(src,fallback) is None and review.extra_risk(src,fallback) is None:
            replacements[src]=fallback
            passed["strict_recovered"]+=1
        else:
            passed["still_requires_review"]+=1
    result=dict(base)
    result["entries"]=[]
    for original in base["entries"]:
        row=dict(original)
        if row["source"] in replacements:
            row["english"]=replacements[row["source"]]
            row["validation"]="structurally_valid_machine_draft"
            row["fallback"]="source_order_numeric_and_identifier_preservation"
        result["entries"].append(row)
    result["counts"]=dict(Counter(r["validation"] for r in result["entries"]))
    result["fallback_details"]={"fixable_sources":len(fixable),
                                "recovered_strict":len(replacements),
                                "remaining_fixable":len(fixable)-len(replacements)}
    tr.save(args.output,result)
    print(json.dumps(result["fallback_details"]),flush=True)


if __name__=="__main__":
    main()
