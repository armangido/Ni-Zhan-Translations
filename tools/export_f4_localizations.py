#!/usr/bin/env python3
"""Read-only bulk F4 export into a separate private directory.

Wrap the byte-exact preserved NZQQ F4 decoder; never edit an input file.
Run on a game copy and use a private, Git-ignored destination for plaintext.
"""
import argparse
from collections import Counter
import hashlib
import json
import re
from pathlib import Path
import sys
import zlib

import nzqq_decrypt_f4_ini as f4
from formats import ini

SUFFIXES={".ini", ".cht", ".int", ".loc"}
FOLDERS=("Config", "Localization")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def export(source, output, reference=None):
    src=source.resolve()
    dst=output.resolve()
    if not src.is_dir():
        raise ValueError("source must be a directory")
    if src.is_relative_to(dst) or dst.is_relative_to(src):
        raise ValueError("output must be outside the source tree")
    if dst.exists() and any(dst.iterdir()):
        raise ValueError("output directory must be empty")
    manifest=None
    if reference is not None:
        manifest=json.loads(reference.read_text(encoding="utf-8"))["files"]
    audit=[]
    failures=[]
    counts=Counter()
    candidates=sorted(
        file for folder in FOLDERS for file in (src/folder).rglob("*")
        if file.is_file() and not file.is_symlink() and file.suffix.lower() in SUFFIXES
    )
    if not candidates:
        raise ValueError("no candidate localization/configuration files")
    for file in candidates:
        rel=file.relative_to(src).as_posix()
        data=file.read_bytes()
        if manifest is not None:
            known=manifest.get(rel)
            if known is None or known["sha256"]!=sha(data) or known["size"]!=len(data):
                raise ValueError("input does not match version manifest: "+rel)
        if not data.startswith(f4.MAGIC):
            counts["skipped_non_f4"]+=1
            continue
        try:
            raw=f4.decode_f4(data)
        except (ValueError, RuntimeError, zlib.error) as exc:
            failures.append({
                "path":rel, "source_sha256":sha(data),
                "source_bytes":len(data),
                "error_type":type(exc).__name__, "reason":str(exc)
            })
            counts["invalid_f4_payload"]+=1
            continue
        # A successful F4 decode does not imply that the inner data is simple INI.
        try:
            text,enc,bom=ini.decode(raw)
            plaintext_status="plain_ini" if re.search(r"(?m)^[ \t]*\[[^]\r\n]+\]",text) else "unknown_text"
        except (UnicodeError,ValueError):
            plaintext_status="unknown"
        target=dst/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(raw)
        if target.read_bytes()!=raw:
            raise RuntimeError("export verification failed: "+rel)
        audit.append({
            "path":rel, "source_sha256":sha(data), "export_sha256":sha(raw),
            "source_bytes":len(data), "export_bytes":len(raw),
            "classification":plaintext_status
        })
        counts[plaintext_status]+=1
    if not audit:
        raise ValueError("no F4 inputs exported")
    (dst/"f4-export-audit.json").write_text(
        json.dumps({"source_root":str(src),"files":audit,"failures":failures,"counts":dict(counts)},indent=2)+"\n",
        encoding="utf-8"
    )
    print(json.dumps({"inputs":len(candidates),"exported":len(audit),"counts":dict(counts),
                       "export_bytes":sum(r["export_bytes"] for r in audit),
                      "failed":len(failures)}))
    return 0


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--reference-manifest",type=Path)
    args=p.parse_args()
    try:
        return export(args.source,args.output,args.reference_manifest)
    except Exception as exc:
        print(f"F4 export stopped: {exc}",file=sys.stderr)
        return 1


if __name__=="__main__":
    raise SystemExit(main())
