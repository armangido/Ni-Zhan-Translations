#!/usr/bin/env python3
"""Read-only, metadata-only inventory of binary UI header prefixes."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import nzqq_tr as tr


def audit(root,manifest):
    counts=Counter();sizes=Counter();missing=0
    files=[(rel,info) for rel,info in manifest['files'].items() if info.get('format')=='binary_ui']
    for rel,info in files:
        path=tr.safe_path(root,rel)
        if not path.is_file():
            missing+=1
            continue
        sizes['matching' if path.stat().st_size==info['size'] else 'mismatched']+=1
        with path.open('rb') as stream:
            counts[stream.read(4).hex()]+=1
    return {'schema':1,'scope':'v155 binary UI resource header prefixes; read only',
            'resource_count':len(files),'missing':missing,'size_matches':sizes['matching'],
            'size_mismatches':sizes['mismatched'],'prefix_bytes':4,'prefix_counts':dict(sorted(counts.items())),
            'hashes_verified':False,'content_extracted':False,'game_files_modified':0}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--game-dir',required=True,type=Path)
    p.add_argument('--manifest',required=True,type=Path)
    p.add_argument('--output',required=True,type=Path)
    args=p.parse_args()
    if args.output.exists(): p.error('output must be a new file')
    root=args.game_dir.resolve();out=args.output.resolve()
    if out.is_relative_to(root) or root.is_relative_to(out): p.error('output must be separate from input')
    report=audit(root,tr.load(args.manifest));report['manifest_sha256']=tr.filehash(args.manifest)
    tr.save(out,report);print(json.dumps(report,sort_keys=True))
    return 1 if report['missing'] or report['size_mismatches'] else 0

if __name__=='__main__': sys.exit(main())
