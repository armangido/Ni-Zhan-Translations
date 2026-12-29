"""Hash-verified changes and recovery for authorized plaintext export trees."""
from pathlib import Path
import os
import tempfile
from collections import Counter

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


# ---------------------------------------------------------------------------
# Real-client install / uninstall / history (hash-checked, rollback on failure)
# ---------------------------------------------------------------------------
import datetime

LOG_NAME="install-log.json"


def transact(root,items,tr):
    """Atomically replace files; roll every change back on any failure.

    items: list of (rel, expected_current_sha, new_bytes, expected_new_sha).
    The expected current hash is re-checked immediately before each write.
    """
    done=[]
    try:
        for rel,before,data,after in items:
            path=tr.safe_path(root,rel)
            if not path.is_file(): raise ValueError("target missing: "+rel)
            old=path.read_bytes()
            if tr.digest(old)!=before or tr.digest(data)!=after:
                raise ValueError("input changed during transaction: "+rel)
            atomic_replace(path,data)
            done.append((rel,old))
            if tr.filehash(path)!=after:
                raise ValueError("written hash mismatch: "+rel)
    except Exception:
        for rel,old in reversed(done):
            atomic_replace(tr.safe_path(root,rel),old)
        raise
    return len(done)


def _check_backup_root(root,backup_root):
    r,b=root.resolve(),backup_root.resolve()
    if b==r or b.is_relative_to(r) or r.is_relative_to(b):
        raise ValueError("backup root must be outside the game directory")


def _logs(backup_root,tr):
    out=[]
    if backup_root.is_dir():
        for p in sorted(backup_root.glob("*/"+LOG_NAME)):
            out.append((p.parent.name,p.parent,tr.load(p)))
    return out


def our_files(root,refs,backup_root,tr):
    """{rel: (current sha256, backed up original, remembered)} for the (rel, original sha256) pairs whose
    game file holds an earlier install of ours. remembered: a batch that uninstall still acts on lists it.

    Every batch counts, also one marked uninstalled: a file can keep our text while its batch says it was
    undone (TGameGfxUI.u on a player's PC, 2026-12-29), and the installers then skipped it for ever as
    a file they do not know."""
    logs=_logs(backup_root,tr)
    out={}
    for rel,original in refs:
        entries=[(d,log["files"][rel]) for _stamp,d,log in reversed(logs) if rel in log["files"]]
        path=tr.safe_path(root,rel)
        if not entries or not path.is_file(): continue
        current=tr.filehash(path)
        if current==original: continue
        for d,e in entries:
            if e["installed_sha256"]!=current or e["original_sha256"]!=original: continue
            saved=tr.safe_path(d/"original",rel)
            if saved.is_file() and tr.filehash(saved)==original:
                remembered=any(log.get("state") in ("installed","partial-uninstall") and rel in log["files"]
                               for _stamp,_d,log in logs)
                out[rel]=(current,saved,remembered)
                break
    return out


def plan_install(root,manifest,package,backup_root,tr):
    _check_backup_root(root,backup_root)
    pm=tr.load(package/"private-f4-manifest.json")
    if pm.get("version")!=manifest["version"]: raise ValueError("package version mismatch")
    if not pm["files"]: raise ValueError("package has no files")
    previous={}
    for stamp,d,log in _logs(backup_root,tr):
        if log.get("state") in ("installed","partial-uninstall"):
            for rel,e in log["files"].items():
                previous.setdefault(rel,[]).append((stamp,d,e))
    plan=[]
    for rel,info in sorted(pm["files"].items()):
        ref=manifest["files"].get(rel)
        if not ref or ref["format"]!="f4_container": raise ValueError("not an F4 file in manifest: "+rel)
        if info["original_f4_sha256"]!=ref["sha256"]: raise ValueError("package built from different original: "+rel)
        data=tr.safe_path(package,rel).read_bytes()
        if tr.digest(data)!=info["private_f4_sha256"]: raise ValueError("package file hash mismatch: "+rel)
        path=tr.safe_path(root,rel)
        if not path.is_file(): raise ValueError("target missing: "+rel)
        current=tr.filehash(path)
        backup=None
        if current==ref["sha256"]: state="original"
        elif current==info["private_f4_sha256"] and any(e["installed_sha256"]==current for _,_,e in previous.get(rel,[])):
            state="already-installed"
        elif any(e["installed_sha256"]==current for _,_,e in previous.get(rel,[])):
            state="ours-previous"
            backup=next((d/"original"/rel) for _,d,e in reversed(previous[rel]) if e["installed_sha256"]==current)
        else:
            raise ValueError("target is neither the original nor a previous install of ours: "+rel)
        plan.append({"rel":rel,"state":state,"data":data,"original_sha256":ref["sha256"],
                     "installed_sha256":info["private_f4_sha256"],"size":len(data),"backup":backup})
    return plan


def install(root,manifest,package,backup_root,tr,apply=False,now=None):
    plan=plan_install(root,manifest,package,backup_root,tr)
    return apply_plan(root,manifest["version"],plan,backup_root,tr,apply,now)


def apply_plan(root,version,plan,backup_root,tr,apply=False,now=None):
    """Back up originals, replace files transactionally, write the install log.

    plan items: rel, state, data, original_sha256, installed_sha256, size, backup.
    """
    todo=[p for p in plan if p["state"]!="already-installed"]
    if not apply or not todo:
        return {"applied":False,"stamp":None,"plan":[{k:p[k] for k in ("rel","state","original_sha256","installed_sha256","size")} for p in plan]}
    now=now or datetime.datetime.now(datetime.timezone.utc)
    stamp=now.strftime("%Y%m%dT%H%M%SZ")
    n=1
    while (backup_root/stamp).exists():
        n+=1; stamp=now.strftime("%Y%m%dT%H%M%SZ")+"-%d"%n
    dest=backup_root/stamp
    items=[]
    log={"schema":1,"version":version,"state":"pending","files":{}}
    for p in todo:
        rel=p["rel"]
        raw=(p["backup"] if p["backup"] else tr.safe_path(root,rel)).read_bytes()
        if tr.digest(raw)!=p["original_sha256"]:
            if p["backup"] is not None: raise ValueError("previous backup invalid: "+rel)
            raise ValueError("source changed before backup: "+rel)
        dst=tr.safe_path(dest/"original",rel)
        dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_bytes(raw)
        if tr.filehash(dst)!=p["original_sha256"]: raise ValueError("backup hash mismatch: "+rel)
        log["files"][rel]={"original_sha256":p["original_sha256"],"installed_sha256":p["installed_sha256"],"size":p["size"]}
        before=tr.digest(tr.safe_path(root,rel).read_bytes())
        items.append((rel,before,p["data"],p["installed_sha256"]))
    tr.save(dest/LOG_NAME,log)
    try:
        transact(root,items,tr)
    except Exception:
        log["state"]="rolled-back"; tr.save(dest/LOG_NAME,log)
        raise
    log["state"]="installed"; tr.save(dest/LOG_NAME,log)
    return {"applied":True,"stamp":stamp,"plan":[{k:p[k] for k in ("rel","state","original_sha256","installed_sha256","size")} for p in plan]}


def plan_uninstall(root,backup_root,tr,stamp=None):
    _check_backup_root(root,backup_root)
    logs=_logs(backup_root,tr)
    if stamp is None:
        cands=[x for x in logs if x[2].get("state") in ("installed","partial-uninstall")]
        if not cands: raise ValueError("no installed batch found")
        stamp=cands[-1][0]
    found=[x for x in logs if x[0]==stamp]
    if not found: raise ValueError("unknown install stamp: "+stamp)
    _,d,log=found[0]
    if log.get("state") not in ("installed","partial-uninstall"):
        raise ValueError("install %s is in state %s"%(stamp,log.get("state")))
    plan=[]
    for rel,e in sorted(log["files"].items()):
        path=tr.safe_path(root,rel)
        if not path.is_file(): state="refused-missing"
        else:
            cur=tr.filehash(path)
            state=("restore" if cur==e["installed_sha256"] else
                   "already-original" if cur==e["original_sha256"] else "refused-game-patched")
        original=tr.safe_path(d/"original",rel)
        if state=="restore" and (not original.is_file() or tr.filehash(original)!=e["original_sha256"]):
            raise ValueError("invalid backup: "+rel)
        plan.append({"rel":rel,"state":state,"original":original,"entry":e})
    return stamp,d,log,plan


def uninstall(root,backup_root,tr,stamp=None,apply=False):
    stamp,d,log,plan=plan_uninstall(root,backup_root,tr,stamp)
    report=[{"rel":p["rel"],"state":p["state"]} for p in plan]
    refused=[r for r in report if r["state"].startswith("refused")]
    todo=[p for p in plan if p["state"]=="restore"]
    if not apply:
        return {"applied":False,"stamp":stamp,"plan":report,"refused":refused}
    items=[(p["rel"],p["entry"]["installed_sha256"],p["original"].read_bytes(),p["entry"]["original_sha256"]) for p in todo]
    transact(root,items,tr)
    log["state"]="partial-uninstall" if refused else "uninstalled"
    tr.save(d/LOG_NAME,log)
    return {"applied":True,"stamp":stamp,"plan":report,"refused":refused}


def history(backup_root,tr,root=None):
    rows=[]
    for stamp,d,log in _logs(backup_root,tr):
        row={"stamp":stamp,"version":log.get("version"),"state":log.get("state"),"files":len(log["files"])}
        if root is not None and log.get("state") in ("installed","partial-uninstall"):
            cur={}
            for rel,e in log["files"].items():
                p=tr.safe_path(root,rel)
                h=tr.filehash(p) if p.is_file() else None
                cur[rel]="installed" if h==e["installed_sha256"] else "original" if h==e["original_sha256"] else "other"
            row["current"]=dict(Counter(cur.values()))
        rows.append(row)
    return rows
