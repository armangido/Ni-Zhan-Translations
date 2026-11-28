#!/usr/bin/env python3
"""Re-encode verified plaintext translations into a *private* F4 staging tree.

Never writes game inputs. Repacked files are NOT installed or approved for
client use. The caller must choose a separate, empty output directory.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

import nzqq_f4_codec as f4
import nzqq_tr as tr
from formats import ini


def digest(data):
    return hashlib.sha256(data).hexdigest()


def durable_write(path,data):
    """Surface delayed writeback failures before reporting a completed package."""
    with path.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def verify_all_originals(source, export, source_manifest):
    ref=source_manifest["files"]
    audit=tr.load(export/"f4-export-audit.json")
    checked=0
    for item in audit["files"]:
        rel=item["path"]
        expected=ref.get(rel)
        original=tr.safe_path(source,rel).read_bytes()
        plain=tr.safe_path(export,rel).read_bytes()
        if (expected is None or expected["format"]!="f4_container"
                or expected["sha256"]!=digest(original)
                or expected["size"]!=len(original)
                or item["export_sha256"]!=digest(plain)
                or f4.decode(original)!=plain or f4.encode(plain)!=original):
            raise ValueError("original F4 roundtrip mismatch: "+rel)
        checked+=1
    return checked


def pack(source_root,export_root,staged_root,ref_file,output_root,verify_all=False):
    source=source_root.resolve()
    export=export_root.resolve()
    staged=staged_root.resolve()
    out=output_root.resolve()
    for protected in (source,export,staged):
        if out.is_relative_to(protected) or protected.is_relative_to(out):
            raise ValueError("output must be separate from all source trees")
    if out.exists() and any(out.iterdir()):
        raise ValueError("output directory must be empty")
    if not (source.is_dir() and export.is_dir() and staged.is_dir()):
        raise ValueError("source, export and staging directories must exist")
    reference=tr.load(ref_file)
    audit=tr.load(export/"f4-export-audit.json")
    exported={row["path"]:row for row in audit["files"]}
    stage_manifest=tr.load(staged/"staged-manifest.json")
    staged_files=stage_manifest["files"]
    structured_mode=stage_manifest.get("structured_mode")
    if structured_mode not in (None,"reviewed_mission_fields_v1","reviewed_mission_fields_v2","reviewed_ui_fields_v3","reviewed_ui_fields_v4","reviewed_ui_fields_v5","reviewed_ui_fields_v6","reviewed_ui_fields_v7","reviewed_ui_fields_v8","reviewed_ui_fields_v9","reviewed_ui_fields_v10","reviewed_ui_fields_v11","reviewed_ui_fields_v12","reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
        raise ValueError("unsupported structured staging mode")
    if not staged_files:
        raise ValueError("staged-manifest has no changed files")
    verified_all_count=verify_all_originals(source,export,reference) if verify_all else 0
    glossary,bindings=tr.dictionary()
    mission_mappings=tr.mission_field_mappings(glossary,structured_mode) if structured_mode else None
    rank_mappings=tr.rank_field_mappings(glossary) if structured_mode in ("reviewed_ui_fields_v3","reviewed_ui_fields_v4","reviewed_ui_fields_v5","reviewed_ui_fields_v6","reviewed_ui_fields_v7","reviewed_ui_fields_v8","reviewed_ui_fields_v9","reviewed_ui_fields_v10","reviewed_ui_fields_v11","reviewed_ui_fields_v12","reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37") else None
    skill_mappings=tr.skill_field_mappings(glossary,include_pet=structured_mode in ("reviewed_ui_fields_v6","reviewed_ui_fields_v7","reviewed_ui_fields_v8","reviewed_ui_fields_v9","reviewed_ui_fields_v10","reviewed_ui_fields_v11","reviewed_ui_fields_v12","reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"),extra=structured_mode in ("reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"),latest=structured_mode in ("reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37")) if structured_mode in ("reviewed_ui_fields_v4","reviewed_ui_fields_v5","reviewed_ui_fields_v6","reviewed_ui_fields_v7","reviewed_ui_fields_v8","reviewed_ui_fields_v9","reviewed_ui_fields_v10","reviewed_ui_fields_v11","reviewed_ui_fields_v12","reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37") else None
    talent_mappings=tr.talent_field_mappings(glossary,more=structured_mode in ("reviewed_ui_fields_v8","reviewed_ui_fields_v9","reviewed_ui_fields_v10","reviewed_ui_fields_v11","reviewed_ui_fields_v12","reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"),extra=structured_mode in ("reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37")) if structured_mode in ("reviewed_ui_fields_v7","reviewed_ui_fields_v8","reviewed_ui_fields_v9","reviewed_ui_fields_v10","reviewed_ui_fields_v11","reviewed_ui_fields_v12","reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37") else None
    trap_mappings=tr.trap_field_mappings(glossary,more=structured_mode in ("reviewed_ui_fields_v10","reviewed_ui_fields_v11","reviewed_ui_fields_v12","reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"),extra=structured_mode in ("reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37")) if structured_mode in ("reviewed_ui_fields_v9","reviewed_ui_fields_v10","reviewed_ui_fields_v11","reviewed_ui_fields_v12","reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37") else None
    trap_names=tr.trap_name_mappings(glossary,extra=structured_mode in ("reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37")) if structured_mode in ("reviewed_ui_fields_v10","reviewed_ui_fields_v11","reviewed_ui_fields_v12","reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37") else None
    season_mappings=tr.season_field_mappings(glossary,more=structured_mode in ("reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37")) if structured_mode in ("reviewed_ui_fields_v12","reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37") else None
    rouge_mappings=tr.rouge_field_mappings(glossary) if structured_mode in ("reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37") else None
    reward_mappings=tr.reward_field_mappings(glossary) if structured_mode in ("reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37") else None
    item_mappings=tr.item_field_mappings(glossary,more=structured_mode in ("reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"),context=structured_mode in ("reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"),extra=structured_mode in ("reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"),latest=structured_mode in ("reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"),next_batch=structured_mode in ("reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"),next_names=structured_mode in ("reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"),more_names=structured_mode in ("reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"),more_descriptions=structured_mode in ("reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"),latest_descriptions=structured_mode in ("reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"),extra_descriptions=structured_mode in ("reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"),final_descriptions=structured_mode in ("reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"),additional_descriptions=structured_mode in ("reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"),later_descriptions=structured_mode in ("reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"),next_descriptions=structured_mode in ("reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"),supplemental_descriptions=structured_mode in ("reviewed_ui_fields_v36","reviewed_ui_fields_v37"),further_descriptions=structured_mode=="reviewed_ui_fields_v37") if structured_mode in ("reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37") else None
    output={}
    payloads={}
    for rel,row in sorted(staged_files.items()):
        original=tr.safe_path(source,rel).read_bytes()
        plain=tr.safe_path(export,rel).read_bytes()
        translated=tr.safe_path(staged,rel).read_bytes()
        original_info=reference["files"].get(rel)
        exported_info=exported.get(rel)
        if not original_info or original_info["format"]!="f4_container" or not exported_info:
            raise ValueError("unsupported F4 source: "+rel)
        if original_info["sha256"]!=digest(original) or original_info["size"]!=len(original):
            raise ValueError("original changed: "+rel)
        if (exported_info["source_sha256"]!=digest(original)
                or exported_info["export_sha256"]!=digest(plain)
                or row["source_sha256"]!=digest(plain)
                or row["staged_sha256"]!=digest(translated)):
            raise ValueError("source/export/staging hash mismatch: "+rel)
        if f4.decode(original)!=plain or f4.encode(plain)!=original:
            raise ValueError("original F4 did not roundtrip exactly: "+rel)
        text,enc,bom=ini.decode(plain)
        expected,simple,structured=tr.staged_translation(rel,text,glossary,bindings,mission_mappings,rank_mappings,skill_mappings,structured_mode in ("reviewed_ui_fields_v6","reviewed_ui_fields_v7","reviewed_ui_fields_v8","reviewed_ui_fields_v9","reviewed_ui_fields_v10","reviewed_ui_fields_v11","reviewed_ui_fields_v12","reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"),talent_mappings,trap_mappings,trap_names,season_mappings,item_mappings,reward_mappings,rouge_mappings)
        n=simple+structured
        if structured_mode and (row.get("simple_changes")!=simple or
                                row.get("structured_changes")!=structured):
            raise ValueError("staged change category mismatch: "+rel)
        if n!=row["changes"] or translated!=bom+expected.encode(enc):
            raise ValueError("staged change not reproducible from glossary: "+rel)
        if n<=0:
            raise ValueError("no reviewed replacements in staged resource: "+rel)
        packed=f4.encode(translated)
        if f4.decode(packed)!=translated:
            raise ValueError("repacked F4 cannot be recovered: "+rel)
        payloads[rel]=packed
        output[rel]={
            "original_f4_sha256":digest(original),
            "original_plaintext_sha256":digest(plain),
            "reviewed_plaintext_sha256":digest(translated),
            "private_f4_sha256":digest(packed),
            "private_f4_bytes":len(packed),
            "reviewed_replacements":n
        }
        if structured_mode:
            output[rel].update(simple_replacements=simple,structured_replacements=structured)
    out.mkdir(parents=True,exist_ok=True)
    for rel,data in payloads.items():
        path=tr.safe_path(out,rel)
        path.parent.mkdir(parents=True,exist_ok=True)
        durable_write(path,data)
        if digest(path.read_bytes())!=output[rel]["private_f4_sha256"]:
            raise ValueError("private F4 output verification failed: "+rel)
    manifest={
        "schema":1,"version":reference["version"],
        "status":"PRIVATE_STAGING_ONLY_NOT_INSTALLED",
        "original_roundtrips_verified":verified_all_count,
        "files":output
    }
    if structured_mode:
        manifest["structured_mode"]=structured_mode
        manifest["structured_mapping_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch13.json")
        if structured_mode in ("reviewed_mission_fields_v2","reviewed_ui_fields_v3","reviewed_ui_fields_v4","reviewed_ui_fields_v5","reviewed_ui_fields_v6","reviewed_ui_fields_v7","reviewed_ui_fields_v8","reviewed_ui_fields_v9","reviewed_ui_fields_v10","reviewed_ui_fields_v11","reviewed_ui_fields_v12","reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch16_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch16.json")
        if structured_mode in ("reviewed_ui_fields_v3","reviewed_ui_fields_v4","reviewed_ui_fields_v5","reviewed_ui_fields_v6","reviewed_ui_fields_v7","reviewed_ui_fields_v8","reviewed_ui_fields_v9","reviewed_ui_fields_v10","reviewed_ui_fields_v11","reviewed_ui_fields_v12","reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch18_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch18.json")
        if structured_mode in ("reviewed_ui_fields_v4","reviewed_ui_fields_v5","reviewed_ui_fields_v6","reviewed_ui_fields_v7","reviewed_ui_fields_v8","reviewed_ui_fields_v9","reviewed_ui_fields_v10","reviewed_ui_fields_v11","reviewed_ui_fields_v12","reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch28_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch28.json")
        if structured_mode in ("reviewed_ui_fields_v5","reviewed_ui_fields_v6","reviewed_ui_fields_v7","reviewed_ui_fields_v8","reviewed_ui_fields_v9","reviewed_ui_fields_v10","reviewed_ui_fields_v11","reviewed_ui_fields_v12","reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch30_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch30.json")
        if structured_mode in ("reviewed_ui_fields_v6","reviewed_ui_fields_v7","reviewed_ui_fields_v8","reviewed_ui_fields_v9","reviewed_ui_fields_v10","reviewed_ui_fields_v11","reviewed_ui_fields_v12","reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch33_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch33.json")
        if structured_mode in ("reviewed_ui_fields_v7","reviewed_ui_fields_v8","reviewed_ui_fields_v9","reviewed_ui_fields_v10","reviewed_ui_fields_v11","reviewed_ui_fields_v12","reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch49_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch49.json")
        if structured_mode in ("reviewed_ui_fields_v8","reviewed_ui_fields_v9","reviewed_ui_fields_v10","reviewed_ui_fields_v11","reviewed_ui_fields_v12","reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch50_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch50.json")
        if structured_mode in ("reviewed_ui_fields_v9","reviewed_ui_fields_v10","reviewed_ui_fields_v11","reviewed_ui_fields_v12","reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch51_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch51.json")
        if structured_mode in ("reviewed_ui_fields_v10","reviewed_ui_fields_v11","reviewed_ui_fields_v12","reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch52_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch52_descriptions.json")
            manifest["structured_mapping_batch52_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch52_names.json")
        if structured_mode in ("reviewed_ui_fields_v11","reviewed_ui_fields_v12","reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch53_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch53.json")
        if structured_mode in ("reviewed_ui_fields_v12","reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch54_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch54.json")
        if structured_mode in ("reviewed_ui_fields_v13","reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch55_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch55.json")
        if structured_mode in ("reviewed_ui_fields_v14","reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch56_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch56.json")
        if structured_mode in ("reviewed_ui_fields_v15","reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch57_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch57_descriptions.json")
            manifest["structured_mapping_batch57_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch57_names.json")
        if structured_mode in ("reviewed_ui_fields_v16","reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch58_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch58.json")
        if structured_mode in ("reviewed_ui_fields_v17","reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch59_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch59.json")
        if structured_mode in ("reviewed_ui_fields_v18","reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch60_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch60.json")
        if structured_mode in ("reviewed_ui_fields_v19","reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch61_item_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch61_item_names.json")
            manifest["structured_mapping_batch61_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch61_item_descriptions.json")
        if structured_mode in ("reviewed_ui_fields_v20","reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch62_item_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch62_item_names.json")
        if structured_mode in ("reviewed_ui_fields_v21","reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch63_item_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch63_item_names.json")
            manifest["item_context_archive_sha256"]=tr.filehash(tr.ROOT/"archive/v154/item-name-glossary-v72.json")
        if structured_mode in ("reviewed_ui_fields_v22","reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch64_item_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch64_item_names.json")
            manifest["structured_mapping_batch64_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch64_item_descriptions.json")
        if structured_mode in ("reviewed_ui_fields_v23","reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch65_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch65_item_descriptions.json")
        if structured_mode in ("reviewed_ui_fields_v24","reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch66_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch66_item_descriptions.json")
        if structured_mode in ("reviewed_ui_fields_v25","reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch67_item_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch67_item_names.json")
        if structured_mode in ("reviewed_ui_fields_v26","reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch68_item_names_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch68_item_names.json")
        if structured_mode in ("reviewed_ui_fields_v27","reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch69_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch69_item_descriptions.json")
        if structured_mode in ("reviewed_ui_fields_v28","reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch70_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch70_item_descriptions.json")
        if structured_mode in ("reviewed_ui_fields_v29","reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch71_rank_rewards_sha256"]=tr.filehash(tr.ROOT/"glossary/v155-localization-reviewed-batch71.json")
        if structured_mode in ("reviewed_ui_fields_v30","reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch73_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch73_item_descriptions.json")
        if structured_mode in ("reviewed_ui_fields_v31","reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch74_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch74_item_descriptions.json")
        if structured_mode in ("reviewed_ui_fields_v32","reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch76_shield_help_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_rouge_manual_batch76.json")
        if structured_mode in ("reviewed_ui_fields_v33","reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch77_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch77_item_descriptions.json")
        if structured_mode in ("reviewed_ui_fields_v34","reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch78_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch78_item_descriptions.json")
        if structured_mode in ("reviewed_ui_fields_v35","reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch79_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch79_item_descriptions.json")
        if structured_mode in ("reviewed_ui_fields_v36","reviewed_ui_fields_v37"):
            manifest["structured_mapping_batch80_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch80_item_descriptions.json")
        if structured_mode=="reviewed_ui_fields_v37":
            manifest["structured_mapping_batch81_item_descriptions_sha256"]=tr.filehash(tr.ROOT/"overrides/v155_ui_manual_batch81_item_descriptions.json")
    manifest_path=out/"private-f4-manifest.json"
    manifest_bytes=(json.dumps(manifest,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode("utf-8")
    durable_write(manifest_path,manifest_bytes)
    if manifest_path.read_bytes()!=manifest_bytes:
        raise ValueError("private F4 manifest verification failed")
    print(json.dumps({
        "private_f4_files":len(output),
        "reviewed_replacement_occurrences":sum(v["reviewed_replacements"] for v in output.values()),
        "private_f4_bytes":sum(v["private_f4_bytes"] for v in output.values()),
        "verified_original_count":verified_all_count
    }))
    return output


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-root",type=Path,required=True)
    p.add_argument("--export-root",type=Path,required=True)
    p.add_argument("--staged-root",type=Path,required=True)
    p.add_argument("--reference-manifest",type=Path,required=True)
    p.add_argument("--output-root",type=Path,required=True)
    p.add_argument("--verify-all-originals",action="store_true")
    a=p.parse_args()
    pack(a.source_root,a.export_root,a.staged_root,a.reference_manifest,
         a.output_root,verify_all=a.verify_all_originals)
    return 0


if __name__=="__main__":
    raise SystemExit(main())
