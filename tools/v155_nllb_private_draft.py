#!/usr/bin/env python3
"""Offline private NLLB Chinese->English cross-check for v155 source segments.

Model: NLLB-200-distilled-600M, CTranslate2 INT8. Weights are CC-BY-NC-4.0,
not included in the repository; consult the upstream license before use.
Translation results are *unreviewed comparison drafts*, not approved mappings.
"""
import argparse
import json
from pathlib import Path
import sys
import time

import nzqq_tr as tr
import v155_offline_draft as original


def segments(queue):
    ordered=[]
    seen=set()
    for row in queue["entries"]:
        for kind,chunk in original.split_source(row["source"]):
            if kind=="translate" and chunk not in seen:
                seen.add(chunk)
                ordered.append(chunk)
    return sorted(ordered,key=lambda s:(len(s),s))


def translate(args):
    q=tr.load(args.queue)
    chunks=segments(q)
    done={}
    if args.checkpoint.is_file():
        with args.checkpoint.open(encoding="utf-8") as stream:
            for line in stream:
                if not line.strip():continue
                row=json.loads(line)
                if row["source"] in done and done[row["source"]]!=row["target"]:
                    raise ValueError("inconsistent checkpoint")
                done[row["source"]]=row["target"]
    todo=[x for x in chunks if x not in done]
    print(json.dumps({"unique_segments":len(chunks),"cached":len(done),
                      "pending_segments":len(todo)}),flush=True)
    if not todo:
        return
    try:
        import ctranslate2,sentencepiece
    except ImportError as exc:
        raise RuntimeError("optional local CTranslate2/SentencePiece dependencies are missing") from exc
    path=args.model
    sp=sentencepiece.SentencePieceProcessor(model_file=str(path/"sentencepiece.bpe.model"))
    engine=ctranslate2.Translator(str(path),device="cpu",compute_type="int8",
                                  inter_threads=args.parallel,intra_threads=args.threads)
    args.checkpoint.parent.mkdir(parents=True,exist_ok=True)
    start=time.monotonic()
    with args.checkpoint.open("a",encoding="utf-8") as out:
        for idx in range(0,len(todo),args.batch_size):
            src=todo[idx:idx+args.batch_size]
            tokens=[["zho_Hans"]+sp.encode(s,out_type=str)+["</s>"] for s in src]
            target_prefix=[["eng_Latn"] for _ in src]
            hypotheses=engine.translate_batch(tokens,target_prefix=target_prefix,beam_size=args.beam,
                                               max_decoding_length=256,max_batch_size=args.batch_size,
                                               batch_type="examples")
            if len(hypotheses)!=len(src):
                raise ValueError("NLLB translation batch did not match input count")
            for s,row in zip(src,hypotheses):
                hypothesis=row.hypotheses[0]
                untagged=[x for x in hypothesis if x not in {"eng_Latn","</s>","<s>","zho_Hans"}]
                target=original.clean_model_text(sp.decode(untagged))
                out.write(json.dumps({"source":s,"target":target},ensure_ascii=False)+"\n")
            out.flush()
            if idx==0 or (idx//args.batch_size+1)%12==0 or idx+args.batch_size>=len(todo):
                print(json.dumps({"segments_done":min(idx+args.batch_size,len(todo)),
                                  "total":len(todo),"elapsed_seconds":round(time.monotonic()-start,1)}),
                      flush=True)
    print(json.dumps({"checkpoint":str(args.checkpoint),"ready_for_reassembly":True}),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--queue",required=True,type=Path)
    p.add_argument("--model",required=True,type=Path)
    p.add_argument("--checkpoint",required=True,type=Path)
    p.add_argument("--batch-size",type=int,default=24)
    p.add_argument("--parallel",type=int,default=4)
    p.add_argument("--threads",type=int,default=3)
    p.add_argument("--beam",type=int,default=2)
    translate(p.parse_args())


if __name__=="__main__":
    main()
