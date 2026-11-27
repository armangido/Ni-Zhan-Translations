"""Hash-verified changes and recovery for authorized plaintext export trees."""
from pathlib import Path
import os
import tempfile

def atomic_replace(path,data):
    mode=path.stat().st_mode
    fd,tmp=tempfile.mkstemp(prefix="."+path.name+".",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(tmp,mode)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def apply(root,manifest,backup,tr):
    if not manifest["files"] or any(v["format"]!="plain_ini" for v in manifest["files"].values()):
        raise ValueError("apply is limited to verified plaintext-only export trees")
    if backup.resolve().is_relative_to(root.resolve()) or root.resolve().is_relative_to(backup.resolve()):
        raise ValueError("backup must be separate from export tree")
    if backup.exists() and any(backup.iterdir()):
        raise ValueError("backup directory must be empty")
    n=tr.stage(root,manifest,backup/"staged")
    if not n: raise ValueError("no eligible translation changes")
    staged=tr.load(backup/"staged/staged-manifest.json")["files"]
    for rel,entry in staged.items():
        src=tr.safe_path(root,rel)
        raw=src.read_bytes()
        if tr.digest(raw)!=entry["source_sha256"]:
            raise ValueError("source changed before backup: "+rel)
        dst=tr.safe_path(backup/"original",rel)
        dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_bytes(raw)
        if tr.filehash(dst)!=entry["source_sha256"]:
            raise ValueError("backup hash mismatch: "+rel)
    journal={"schema":1,"version":manifest["version"],"files":staged}
    tr.save(backup/"restore-manifest.json",journal)
    # All inputs and backups are validated before the first replacement.
    preflight(root,backup,journal,tr,require_original=True)
    changed=[]
    try:
        for rel,entry in staged.items():
            src=tr.safe_path(root,rel)
            data=tr.safe_path(backup/"staged",rel).read_bytes()
            if tr.filehash(src)!=entry["source_sha256"] or tr.digest(data)!=entry["staged_sha256"]:
                raise ValueError("input changed during transaction: "+rel)
            atomic_replace(src,data)
            changed.append(rel)
            if tr.filehash(src)!=entry["staged_sha256"]:
                raise ValueError("written hash mismatch: "+rel)
    except Exception:
        for rel in reversed(changed):
            atomic_replace(tr.safe_path(root,rel),tr.safe_path(backup/"original",rel).read_bytes())
        raise
    return len(changed)

def preflight(root,backup,journal,tr,require_original=False):
    states={}
    for rel,entry in journal["files"].items():
        original=tr.safe_path(backup/"original",rel)
        staged=tr.safe_path(backup/"staged",rel)
        src=tr.safe_path(root,rel)
        if tr.filehash(original)!=entry["source_sha256"] or tr.filehash(staged)!=entry["staged_sha256"]:
            raise ValueError("invalid backup: "+rel)
        current=tr.filehash(src)
        if current==entry["source_sha256"]:
            states[rel]="original"
        elif current==entry["staged_sha256"] and not require_original:
            states[rel]="translated"
        else:
            raise ValueError("unexpected source hash: "+rel)
    return states

def restore(root,backup,version,tr):
    journal=tr.load(backup/"restore-manifest.json")
    if journal["version"]!=version: raise ValueError("restore version mismatch")
    states=preflight(root,backup,journal,tr)
    count=0
    for rel,state in states.items():
        if state=="original": continue
        src=tr.safe_path(root,rel)
        expected=journal["files"][rel]
        original=tr.safe_path(backup/"original",rel).read_bytes()
        if tr.filehash(src)!=expected["staged_sha256"] or tr.digest(original)!=expected["source_sha256"]:
            raise ValueError("restore input changed: "+rel)
        atomic_replace(src,original)
        if tr.filehash(src)!=expected["source_sha256"]:
            raise ValueError("restore hash mismatch: "+rel)
        count+=1
    return count
