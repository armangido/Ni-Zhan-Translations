#!/usr/bin/env python3
"""Reproducible metadata-only v155 F4 extraction/translation summary.

Reads private/ignored exports and stages. Writes only hashes, paths, counts,
and non-content classification labels into a tracked JSON report.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

import nzqq_tr as tr


def summarize(private,staged,source_manifest,packed=None,reviewed_dir=None):
    tg=tr.load(private/"TGame/f4-export-audit.json")
    eng=tr.load(private/"Engine/f4-export-audit.json")
    src=tr.load(source_manifest)
    ref={k:v for k,v in src["files"].items() if v["format"]=="f4_container"}
    observed={x["path"] for x in tg["files"]+tg["failures"]}
    if observed!=set(ref):
        raise ValueError("not all source F4 files are accounted for")
    for item in tg["files"]+tg["failures"]:
        expected=ref[item["path"]]
        if expected["sha256"]!=item["source_sha256"] or expected["size"]!=item["source_bytes"]:
            raise ValueError("source hash mismatch: "+item["path"])
    for part,data in (("TGame",tg),("Engine",eng)):
        m=tr.load(private/(part+"-manifest.json"))
        exports={x["path"]:x for x in data["files"]}
        if set(m["files"])!=set(exports):
            raise ValueError("export manifest mismatch for "+part)
        for rel,item in m["files"].items():
            if item["sha256"]!=exports[rel]["export_sha256"]:
                raise ValueError("export hash mismatch: "+rel)
    analyzed=reviewed_dir if reviewed_dir is not None else private
    tgroup=tr.load(analyzed/"TGame-extracted.json")
    egroup=tr.load(analyzed/"Engine-extracted.json")
    st=tr.load(analyzed/("TGame-structured-candidates.json" if reviewed_dir is not None else "TGame-structured-candidates-reviewed.json"))
    queue=tr.load(private/"TGame-review-queue.json")
    current_queue=tr.load(analyzed/"TGame-review-queue.json")
    bind=tr.load(private/"TGame-historical-candidate-bindings.json")
    stg={}
    for part in ("TGame","Engine"):
        m=tr.load(staged/part/"staged-manifest.json")["files"]
        exp={x["path"]:x for x in (tg if part=="TGame" else eng)["files"]}
        for rel,item in m.items():
            if item["source_sha256"]!=exp[rel]["export_sha256"] or tr.filehash(staged/part/rel)!=item["staged_sha256"]:
                raise ValueError("staged integrity mismatch: "+part+"/"+rel)
        stg[part]={"files":len(m),"replacement_occurrences":sum(x["changes"] for x in m.values())}
    provenance=tr.load(tr.ROOT/"reports/v155-new-mapping-provenance.json")
    composed=[]
    for label in ("reports/v155-composed-provenance.json","reports/v155-composed-levels-provenance.json"):
        path=tr.ROOT/label
        if path.exists():
            composed.extend(tr.load(path))
    if len({r["source"] for r in composed})!=len(composed):
        raise ValueError("duplicate compositional source")
    if reviewed_dir is not None and (current_queue["counts"]["unique_pending"]>queue["counts"]["unique_pending"]):
        raise ValueError("reviewed backlog cannot exceed original")
    report={
        "schema":1,"version":"v155",
        "source":"NiZhan155Version/逆战 (Linux backup, read-only)",
        "input_manifest_sha256":tr.filehash(source_manifest),
        "original_decoder_sha256":tr.filehash(tr.ROOT/"tools/nzqq_decrypt_f4_ini.py"),
        "exporter_sha256":tr.filehash(tr.ROOT/"tools/export_f4_localizations.py"),
        "f4":{},
        "simple_ini":{},
        "structured_candidate_inventory":{},
        "review_queue":queue["counts"],
        "review_queue_after_accepted_mappings":current_queue["counts"],
        "resolved_original_queue_keys":queue["counts"]["unique_pending"]-current_queue["counts"]["unique_pending"],
        "historical_context_candidates":{
            "proposed":len(bind["proposed_bindings"]),
            "unresolved":len(bind["unresolved"]),
            "approval":"Not automatically activated; historical QA pending"
        },
        "new_exact_source_mappings":{
            "count":len(provenance),
            "by_method":dict(Counter(x["method"] for x in provenance))
        },
        "compositional_mappings":{
            "count":len(composed),
            "by_method":dict(Counter(x["method"] for x in composed))
        },
        "private_staging":stg,
        "scope_limits":[
            "F4 files that fail decoder integrity checks are excluded.",
            "Two decrypted TGame files fail strict plaintext classification.",
            "Compound quoted Chinese fields are candidate-only; no structured-value writer.",
            "428 binary UI resources in the original inventory were not decoded or patched.",
            "No game installation or original F4 source files were modified.",
            "No in-game visual QA or release tag."
        ]
    }
    engine_manifest={"schema":1,"version":"v155","source_root":"Engine",
                     "files":{x["path"]:{"sha256":x["source_sha256"],"size":x["source_bytes"],
                                       "format":"f4_container"} for x in eng["files"]+eng["failures"]}}
    for part,data,group in (("TGame",tg,tgroup),("Engine",eng,egroup)):
        report["f4"][part]={
            "input_count":len(data["files"])+len(data["failures"])+data["counts"].get("skipped_non_f4",0),
            "exported":len(data["files"]),
            "decoded_plain_ini":data["counts"].get("plain_ini",0),
            "decoded_unrecognized":len(data["files"])-data["counts"].get("plain_ini",0),
            "integrity_failures":len(data["failures"]),
            "failed_inputs":[{"path":x["path"],"sha256":x["source_sha256"],"size":x["source_bytes"],
                              "error_type":x["error_type"]} for x in data["failures"]],
            "unrecognized_files":[x["path"] for x in data["files"] if x["classification"]!="plain_ini"],
            "exported_bytes":sum(x["export_bytes"] for x in data["files"])
        }
        report["simple_ini"][part]={
            "parsed_rows":len(group["rows"]),
            "distinct_source_strings":len({r["source"] for r in group["rows"]}),
            "status":group["counts"],
            "unparsed_chinese_bearing_lines":len(group["unparsed_lines"])
        }
    report["structured_candidate_inventory"]={
        "occurrences":len(st["entries"]),
        "distinct_source_strings":len({r["source"] for r in st["entries"]}),
        "counts":st["counts"],
        "source_only":True
    }
    if packed is not None:
        report["codec_sha256"]=tr.filehash(tr.ROOT/"tools/nzqq_f4_codec.py")
        report["private_packer_sha256"]=tr.filehash(tr.ROOT/"tools/pack_private_f4.py")
        report["private_repacked"]={}
        for part in ("TGame","Engine"):
            packed_manifest=tr.load(packed/part/"private-f4-manifest.json")
            files=packed_manifest["files"]
            staged_manifest=tr.load(staged/part/"staged-manifest.json")["files"]
            export_rows={x["path"]:x for x in (tg if part=="TGame" else eng)["files"]}
            if packed_manifest["status"]!="PRIVATE_STAGING_ONLY_NOT_INSTALLED" or set(files)!=set(staged_manifest):
                raise ValueError("private packed F4 differs from reviewed staging: "+part)
            if packed_manifest.get("original_roundtrips_verified")!=len(export_rows):
                raise ValueError("original F4 roundtrip audit incomplete: "+part)
            for rel,item in files.items():
                stage_item=staged_manifest[rel]
                source_info=src["files"] if part=="TGame" else engine_manifest["files"]
                if (item["original_f4_sha256"]!=source_info[rel]["sha256"]
                        or item["original_plaintext_sha256"]!=stage_item["source_sha256"]
                        or item["reviewed_plaintext_sha256"]!=stage_item["staged_sha256"]
                        or item["reviewed_replacements"]!=stage_item["changes"]
                        or tr.filehash(packed/part/rel)!=item["private_f4_sha256"]):
                    raise ValueError("private F4 manifest integrity mismatch: "+part+"/"+rel)
            report["private_repacked"][part]={
                "files":len(files),
                "reviewed_replacements":sum(x["reviewed_replacements"] for x in files.values()),
                "private_f4_bytes":sum(x["private_f4_bytes"] for x in files.values()),
                "byte_exact_original_roundtrips":packed_manifest["original_roundtrips_verified"],
                "status":"PRIVATE_STAGING_ONLY_NOT_INSTALLED"
            }
    return report,engine_manifest


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private",required=True,type=Path)
    p.add_argument("--staged",required=True,type=Path)
    p.add_argument("--packed",type=Path)
    p.add_argument("--reviewed-dir",type=Path)
    p.add_argument("--source-manifest",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--engine-manifest",required=True,type=Path)
    args=p.parse_args()
    summary,eng=summarize(args.private,args.staged,args.source_manifest,args.packed,args.reviewed_dir)
    tr.save(args.output,summary)
    tr.save(args.engine_manifest,eng)
    print(json.dumps({
        "input_f4":{k:v["input_count"] for k,v in summary["f4"].items()},
        "exported_f4":{k:v["exported"] for k,v in summary["f4"].items()},
        "unique_pending":summary["review_queue"]["unique_pending"],
        "remaining_after_review":summary["review_queue_after_accepted_mappings"]["unique_pending"],
        "staged":summary["private_staging"],
        "private_repacked":summary.get("private_repacked",{})
    }))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
