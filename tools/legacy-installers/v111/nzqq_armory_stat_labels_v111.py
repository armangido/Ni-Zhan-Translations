#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v111 EXPERIMENTAL: reversible two-letter Armory stat-label Unicode patch.

This is a candidate patch for two matching UnrealScript tooltip label tables,
not yet verified to affect the active game's hover panel.

Python 3.10+. No dependencies. Default --scan mode never writes to the game.
Close TGame.exe before --apply or --restore.

  python nzqq_armory_stat_labels_v111.py --scan
  python nzqq_armory_stat_labels_v111.py --apply
  python nzqq_armory_stat_labels_v111.py --restore

Use only on the exact audited 2026-10-28 package version. The script preserves
binary lengths, verifies hashes, stages a complete backup before modifying,
and refuses to patch unknown or third-party-modified files.

The original Chinese source uses two UTF-16 code units: only two-character
English abbreviations will safely fit without a serialized bytecode rewrite.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

VERSION=111
RELATIVE=Path("CookedPC")/"TGameGfxUI.u"
GAME=Path(r"D:\WeGame\逆战(30)\TGame")
SIZE=15396332
ORIGINAL_SHA="aa5e1f157dfefd33e07981abee9695061bebe5025963b898ff21c884f61bbcfd"
MANIFEST="NZQQ_v111_Armory_Stat_Backups.json"

# The two tightly grouped, source-verified property-label constructor blocks:
# (source file offset, Chinese source, two-letter abbreviation, property).
# Neither the other isolated Chinese phrases nor any weapon names are edited.
CANDIDATES=[
    (3784721,"威力","PW","PowerLabel"),
    (3784801,"攻速","FR","SpeedLabel"),
    (3784849,"精准","AC","AccuracyLabel"),
    (3784875,"便携","MB","WeightLabel"),
    (3784905,"稳定","ST","SteadyLabel"),
    (3784929,"载弹","AM","AmmorLabel"),
    (4190215,"威力","PW","PowerLabel"),
    (4190289,"攻速","FR","SpeedLabel"),
    (4190335,"精准","AC","AccuracyLabel"),
    (4190363,"便携","MB","WeightLabel"),
    (4190394,"稳定","ST","SteadyLabel"),
    (4190418,"载弹","AM","AmmorLabel"),
]
GLOSSARY={"PW":"Power","FR":"Fire Rate","AC":"Accuracy",
          "MB":"Mobility","ST":"Stability","AM":"Ammo"}

def digest(b:bytes|bytearray)->str:
    return hashlib.sha256(b).hexdigest()

def file_digest(path:Path)->str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(4*1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()

def assert_safe_root(root:Path,backups:Path):
    if not root.is_dir():
        raise ValueError("Game directory not found: "+str(root))
    if backups==root or root in backups.parents:
        raise ValueError("Backup must be outside the game directory")

def prepare(data:bytes, expected_sha:str|None=None)->tuple[bytearray,str]:
    if len(data)!=SIZE:
        raise ValueError("Unexpected TGameGfxUI.u file length")
    if expected_sha is None:
        expected_sha=ORIGINAL_SHA
    original=digest(data)
    if original!=expected_sha:
        raise ValueError("TGameGfxUI.u original SHA-256 mismatch: "+original)
    out=bytearray(data)
    for offset,chinese,short,property_name in CANDIDATES:
        before=chinese.encode("utf-16le")
        after=short.encode("utf-16le")
        if len(before)!=4 or len(after)!=4:
            raise AssertionError("Candidate labels must be exactly two UTF-16 code units")
        if data[offset:offset+4]!=before:
            raise ValueError(f"Offset {offset} differs for {property_name}")
        # These tables contain Power and Accuracy ActionScript property-name
        # references. Only patch when both expected groups are intact.
        out[offset:offset+4]=after
    if len(out)!=len(data):
        raise AssertionError("Binary length changed")
    return out,digest(out)

def validate_context(data:bytes):
    for a,b in ((3784721,3784929),(4190215,4190418)):
        if b"Power" not in data[a-24:a] or b"Accuracy" not in data[a+85:b]:
            raise ValueError("Missing weapon property constructor anchors")
    if len(CANDIDATES)!=12:
        raise ValueError("Unexpected edit count")

def read_manifest(backup:Path):
    p=backup/MANIFEST
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

def atomic_write(p:Path,data:bytes|bytearray):
    p.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix=".nzqq_v111_",suffix=".tmp",dir=p.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(name,p)
    finally:
        if os.path.exists(name):os.unlink(name)

def save_manifest(backups:Path,content:dict):
    atomic_write(backups/MANIFEST,(json.dumps(content,indent=2)+"\n").encode("utf-8"))

def running():
    if os.name!="nt":raise OSError("Windows required for process check")
    try:
        r=subprocess.run(["tasklist","/FI","IMAGENAME eq TGame.exe","/FO","CSV","/NH"],
                         text=True,encoding="utf-8",errors="replace",capture_output=True,
                         timeout=20,check=True)
    except (OSError,subprocess.CalledProcessError,subprocess.TimeoutExpired) as e:
        raise RuntimeError("Unable to verify that TGame.exe is stopped") from e
    return any(row and row[0].lower()=="tgame.exe"
               for row in csv.reader(r.stdout.splitlines()))

def stopped():
    if running():
        raise RuntimeError("Close TGame.exe before installing/restoring")

def scan(root:Path,backups:Path)->bool:
    path=root/RELATIVE
    if not path.is_file():
        print("[BLOCKED] Missing",path)
        return False
    manifest=read_manifest(backups)
    now=file_digest(path)
    if manifest and manifest.get("game_dir")==str(root) and now==manifest.get("patched_sha256"):
        print("[INSTALLED] v111 source patch matches recorded hash")
        return True
    try:
        blob=path.read_bytes()
        validate_context(blob)
        out,patched_sha=prepare(blob)
    except (ValueError,OSError) as e:
        print("[BLOCKED]",e)
        return False
    print("[READY] 12 guarded edits across 2 candidate source tables")
    print("Original SHA256:",digest(blob))
    print("Expected patched SHA256:",patched_sha)
    print("English compact label guide:",", ".join(f"{k}={v}" for k,v in GLOSSARY.items()))
    print("No files changed.")
    return True

def apply(root:Path,backups:Path):
    stopped()
    assert_safe_root(root,backups)
    old=read_manifest(backups)
    if old:
        if old.get("game_dir")!=str(root):
            raise ValueError("Existing manifest belongs to another game directory")
        if old.get("state")=="installed" and old.get("patched_sha256")==file_digest(root/RELATIVE):
            print("Already installed; nothing changed")
            return
        if old.get("state")!="restored":
            raise ValueError("Unresolved old install; restore before reapplying")
    source=root/RELATIVE
    blob=source.read_bytes()
    validate_context(blob)
    patched,patched_sha=prepare(blob)
    backups.mkdir(parents=True,exist_ok=True)
    backup=backups/"TGameGfxUI.u.v111.original"
    if backup.exists():
        if file_digest(backup)!=ORIGINAL_SHA:
            raise RuntimeError("Existing backup does not match source, refusing to write")
    else:
        atomic_write(backup,blob)
    if file_digest(backup)!=ORIGINAL_SHA:
        raise RuntimeError("Backup verification failed")
    manifest={"version":VERSION,"state":"prepared","game_dir":str(root),
              "target":RELATIVE.as_posix(),"backup":str(backup),
              "original_sha256":ORIGINAL_SHA,"patched_sha256":patched_sha,
              "edits":len(CANDIDATES),"label_style":"two-letter abbreviations"}
    save_manifest(backups,manifest)
    manifest["state"]="installing"
    save_manifest(backups,manifest)
    if file_digest(source)!=ORIGINAL_SHA:
        raise RuntimeError("Source changed after backup; install aborted")
    atomic_write(source,patched)
    if file_digest(source)!=patched_sha:
        raise RuntimeError("Post-write SHA mismatch. Use --restore")
    manifest["state"]="installed"
    save_manifest(backups,manifest)
    print("[INSTALLED] Experimental v111 candidate. Test a hovered weapon.")
    print("If the game has problems or labels do not change, close TGame and --restore.")

def restore(root:Path,backups:Path):
    stopped()
    manifest=read_manifest(backups)
    if not manifest or manifest.get("version")!=VERSION or manifest.get("game_dir")!=str(root):
        raise ValueError("No matching v111 backup manifest found")
    path=root/RELATIVE
    backup=Path(manifest["backup"])
    if not backup.is_file() or file_digest(backup)!=manifest["original_sha256"]:
        raise ValueError("Cannot verify original backup")
    current=file_digest(path)
    if current not in (manifest["original_sha256"],manifest["patched_sha256"]):
        raise ValueError("Unknown game changes; refusing to overwrite")
    if current!=manifest["original_sha256"]:
        atomic_write(path,backup.read_bytes())
    if file_digest(path)!=manifest["original_sha256"]:
        raise RuntimeError("Restore hash mismatch")
    manifest["state"]="restored"
    save_manifest(backups,manifest)
    print("[RESTORED] Original TGameGfxUI.u verified; backup retained")

def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--game-dir",type=Path,default=GAME)
    a=p.add_mutually_exclusive_group()
    a.add_argument("--scan",action="store_true")
    a.add_argument("--apply",action="store_true")
    a.add_argument("--restore",action="store_true")
    p.add_argument("--backup-dir",type=Path,default=Path(__file__).resolve().parent/"NZQQ_v111_Backups")
    args=p.parse_args()
    root=args.game_dir.resolve()
    backups=args.backup_dir.resolve()
    try:
        assert_safe_root(root,backups)
        if args.apply:apply(root,backups)
        elif args.restore:restore(root,backups)
        elif not scan(root,backups):sys.exit(2)
    except (OSError,RuntimeError,ValueError) as e:
        print("ERROR",e,file=sys.stderr)
        sys.exit(1)

if __name__=="__main__":
    main()
