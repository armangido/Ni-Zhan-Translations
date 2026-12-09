#!/usr/bin/env python3
"""Generate resumable offline machine-translation drafts for an exact-source queue.

Requires optional third-party CTranslate2 + SentencePiece and a separately
obtained Chinese-to-English model. No network/API requests or client writes.
Drafts are *not human reviewed*. Keep the full queue outside Git; commit only
source-English candidate mappings with explicit machine-draft provenance.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
import time

import nzqq_tr as tr
from formats import catalog, ini

# Preserve runtime-resolved tokens and markup byte-for-byte. Only recognized
# HTML-like tags are protected; Chinese angle-bracket content remains translatable.
RESERVED=re.compile(
    r"(?i)</?(?:font|b|br|p|u|i|span|img|div)(?:\s[^<>]*)?\s*/?>"
    r"|\{[^{}\r\n]{1,100}\}"
    r"|\$[^$\r\n]{1,100}\$"
    r"|%[A-Za-z_][A-Za-z0-9_]*%"
    r"|%(?:\d+\$)?[-+#0-9.*]*(?:hh|ll|[hlLzjt])?[diuoxXfFeEgGaAcspn]"
    r"|\\(?:u[0-9A-Fa-f]{4}|[A-Za-z\\\"'])"
    r"|@@|%%|%|％"
)
SENTENCES=re.compile(r"[^。！？；;，,]+[。！？；;，,]?")
WORD=re.compile(r"[A-Za-z]")


def subdivide(text,limit=115):
    if len(text)<=limit:
        return [text]
    split=re.split(r"([。！？；;，,])",text)
    pieces=[split[i]+(split[i+1] if i+1<len(split) else "") for i in range(0,len(split),2)]
    if not pieces:
        return [text]
    out=[]
    acc=""
    for part in pieces:
        if len(acc)+len(part)>limit and acc:
            out.append(acc)
            acc=""
        if len(part)>limit:
            for i in range(0,len(part),limit):
                out.append(part[i:i+limit])
        else:
            acc+=part
    if acc:out.append(acc)
    if "".join(out)!=text:
        raise ValueError("sentence splitter lost source characters")
    return out


def split_source(source):
    segments=[]
    pos=0
    for match in RESERVED.finditer(source):
        if match.start()>pos:
            for sub in subdivide(source[pos:match.start()]):
                segments.append(("translate" if ini.HAN.search(sub) else "literal",sub))
        segments.append(("literal",match.group(0)))
        pos=match.end()
    if pos<len(source):
        for sub in subdivide(source[pos:]):
            segments.append(("translate" if ini.HAN.search(sub) else "literal",sub))
    if "".join(s for _,s in segments)!=source:
        raise ValueError("source split is not lossless")
    return segments


def clean_model_text(s):
    # Argos v1.9 output tokenizer sometimes leaves U+2581 whitespace markers.
    s=s.replace("\u2581"," ")
    s=re.sub(r"[ \t]+"," ",s)
    return s.strip()


def compose(parts,cache):
    out=[]
    last_kind=None
    for kind,content in parts:
        if kind=="translate":
            raw=cache.get(content)
            if raw is None:
                return None
            converted=clean_model_text(raw)
            if not converted: return None
            # Only insert between sentence splits, never between protected
            # runtime tokens or markup.
            if last_kind=="translate" and out:
                if out[-1] and out[-1][-1] not in (" ","(","[","{","/","-"):
                    out.append(" ")
            leading=content[:len(content)-len(content.lstrip())]
            trailing=content[len(content.rstrip()):]
            out.append(leading+converted+trailing)
        else:
            out.append(content)
        last_kind=kind
    s="".join(out)
    # Reapply original outer whitespace, but never change protected tokens.
    return s


def validate(source,english):
    if english is None or not english:
        return "no_translation"
    if ini.HAN.search(english):
        return "chinese_residual"
    if not WORD.search(english):
        return "no_english_letters"
    if len(english)<max(2,len(source)//10):
        return "suspiciously_short"
    reason=catalog.assess(source,english)
    if reason:
        return "catalog_"+reason
    if not ini.valid(source,english):
        return "ini_serialization"
    return "structurally_valid_machine_draft"


def run(args):
    queue=tr.load(args.queue)
    entries=queue["entries"]
    if len({x["source"] for x in entries})!=len(entries):
        raise ValueError("input review queue contains duplicate sources")
    if args.output.resolve() in (args.queue.resolve(),args.checkpoint.resolve()):
        raise ValueError("candidate output must be separate from source")
    parts={row["source"]:split_source(row["source"]) for row in entries}
    chunks=[]
    seen=set()
    for row in entries:
        for kind,segment in parts[row["source"]]:
            if kind=="translate" and segment not in seen:
                seen.add(segment)
                chunks.append(segment)
    length_count=Counter(len(x)//20 for x in chunks)
    print(json.dumps({"input_sources":len(entries),"unique_segments":len(chunks),
                      "total_segment_chars":sum(map(len,chunks)),
                      "max_segment_length":max(map(len,chunks)),
                      "long_segment_groups":sum(v for k,v in length_count.items() if k>4)}),flush=True)
    if args.dry_run:
        return 0
    try:
        import sentencepiece
        import ctranslate2
    except ImportError as exc:
        raise RuntimeError("Install optional CTranslate2 and SentencePiece first") from exc
    model_dir=args.model.resolve()
    tokenizer=sentencepiece.SentencePieceProcessor(model_file=str(model_dir/"sentencepiece.model"))
    engine=ctranslate2.Translator(str(model_dir/"model"),device="cpu",
                                  inter_threads=args.parallel,
                                  intra_threads=args.threads,compute_type="int8")
    cache={}
    cp=args.checkpoint
    if cp.is_file():
        with cp.open(encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    obj=json.loads(line)
                    src,dst=obj["source"],obj["target"]
                    if src in cache and cache[src]!=dst:
                        raise ValueError("checkpoint contains inconsistent segment translation")
                    cache[src]=dst
    remainder=[s for s in chunks if s not in cache]
    # Stable chunk lengths improve batch throughput while preserving identity.
    remainder.sort(key=lambda s:(len(s),s))
    print(json.dumps({"already_cached":len(cache),"remaining_segments":len(remainder)}),flush=True)
    cp.parent.mkdir(parents=True,exist_ok=True)
    started=time.monotonic()
    with cp.open("a",encoding="utf-8") as output:
        for i in range(0,len(remainder),args.batch_size):
            batch=remainder[i:i+args.batch_size]
            tokens=[tokenizer.encode(s,out_type=str) for s in batch]
            try:
                results=engine.translate_batch(tokens,beam_size=args.beam,
                    max_decoding_length=args.max_decoding_length,
                    max_batch_size=args.max_batch_size,batch_type="examples")
            except Exception:
                print("FAILED batch",i,repr(batch[:3]),file=sys.stderr,flush=True)
                raise
            if len(results)!=len(batch):
                raise RuntimeError("model output count mismatch")
            for src,result in zip(batch,results):
                target=clean_model_text(tokenizer.decode(result.hypotheses[0]))
                cache[src]=target
                output.write(json.dumps({"source":src,"target":target},ensure_ascii=False)+"\n")
            output.flush()
            if i==0 or (i//args.batch_size+1)%10==0 or i+args.batch_size>=len(remainder):
                print(json.dumps({"progress":min(i+args.batch_size,len(remainder)),
                                  "total":len(remainder),"elapsed_seconds":round(time.monotonic()-started,1)}),
                      flush=True)
    finished=[]
    counts=Counter()
    for row in entries:
        source=row["source"]
        candidate=compose(parts[source],cache)
        status=validate(source,candidate)
        counts[status]+=1
        finished.append({
            "source":source,
            "english":candidate,
            "validation":status,
            "original_status":row["classification"],
            "priority":row["priority"],
            "occurrences":row["occurrences"],
            "kinds":row["source_kinds"]
        })
    report={"schema":1,"source_version":"v155","method":"offline_nmt_draft_unreviewed",
            "model":"Argos Chinese-English 1.9 CTranslate2",
            "model_input_sha256":tr.filehash(args.model_package) if args.model_package else None,
            "queue_sha256":tr.filehash(args.queue),
            "generated_entries":len(finished),
            "counts":dict(counts),"entries":finished}
    tr.save(args.output,report)
    print(json.dumps({"saved":str(args.output),"entry_count":len(finished),
                      "status_counts":dict(counts)}),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--queue",required=True,type=Path)
    p.add_argument("--model",required=True,type=Path)
    p.add_argument("--model-package",type=Path)
    p.add_argument("--checkpoint",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--dry-run",action="store_true")
    p.add_argument("--batch-size",type=int,default=56)
    p.add_argument("--max-batch-size",type=int,default=56)
    p.add_argument("--parallel",type=int,default=4)
    p.add_argument("--threads",type=int,default=3)
    p.add_argument("--beam",type=int,default=2)
    p.add_argument("--max-decoding-length",type=int,default=260)
    run(p.parse_args())


if __name__=="__main__":
    main()
