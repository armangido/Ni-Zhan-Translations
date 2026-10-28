#!/usr/bin/env python3
"""v131 guarded closed-game installer and restore for rebirth rank names ONLY.

This tool is NOT run by import. Requires explicit --install and game closed.
Only TGame/Config/DefaultRankData.ini can be changed. Keeps independent
NZQQ_v131_Backups; never alters earlier backups, v130 GFX or rank values 1-100.
"""
from __future__ import annotations
import argparse,csv,hashlib,io,json,os,shutil,subprocess,time
from pathlib import Path
from nzqq_v131_rebirth_names_offline_stage import (
    SOURCE_SHA,SOURCE_SIZE,digest,patch,source_path,unpack_f4,RECORD
)
if not __debug__:
    raise RuntimeError("Refusing optimized Python: assertion checks required")

HOME=Path(r"C:\Users\Admin\Downloads")
WORK=HOME/"NZQQ_v131_Rebirth_Inspection"
BACKUPS=HOME/"NZQQ_v131_Backups"
BACKUP=BACKUPS/"DefaultRankData_pre_v131.ini"
MANIFEST=BACKUPS/"v131_rebirth_name_install_manifest.json"
CANDIDATE=WORK/"DefaultRankData_v131_OFFLINE_CANDIDATE.ini"
NEW_SHA="1b01d39ba1e86e2bfca1ef0fab9d8c5d1715c06cd1568c2a16881f7e8ad846cc"
NEW_SIZE=3188
OLD_V127=HOME/"NZQQ_v127_Backups"/"nzqq_v127_rank_catalog_manifest.json"
PROCESS_PREFIXES=("tgame","wegame","tgp","nzgame","nzqq","crossproxy","tencentwegame")
V130_UI_SHA="6e47ff68253e54c3758619f7c2e7167f9b53acf03a7392dce09002720a457159"

def file_sha(path:Path)->str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()

def assert_file(path:Path,size:int,sha:str):
    assert path.is_file(),f"File not found: {path}"
    assert path.stat().st_size==size, f"File length mismatch: {path}"
    assert file_sha(path)==sha,f"SHA mismatch: {path}"

def game_closed():
    r=subprocess.run(["tasklist.exe","/FO","CSV","/NH"],capture_output=True,
                     text=True,errors="replace",check=True,timeout=20)
    bad=[]
    for row in csv.reader(io.StringIO(r.stdout)):
        if len(row)<2:
            continue
        exe=row[0].lower().removesuffix(".exe")
        if any(exe.startswith(p) for p in PROCESS_PREFIXES):
            bad.append((row[0],row[1]))
    assert not bad,f"Game/WeGame running: {bad}"
    return True

def v127_manifest():
    d=json.loads(OLD_V127.read_text(encoding="utf8"))
    assert d.get("version")==127 and d.get("state")=="installed"
    assert d.get("patched_sha256")==SOURCE_SHA
    return d

def current_v130():
    ui=source_path().parent.parent/"CookedPC/UI/TGUI_Movies_NewUI.upk"
    assert ui.is_file()
    assert file_sha(ui)==V130_UI_SHA,"The installed v130 UI package has changed"
    return ui

def preflight(target):
    v127_manifest()
    current_v130()
    assert_file(target,SOURCE_SIZE,SOURCE_SHA)
    assert_file(CANDIDATE,NEW_SIZE,NEW_SHA)
    verified,meta=patch(target.read_bytes())
    assert verified==CANDIDATE.read_bytes(),"Candidate and F4 builder differ"
    assert shutil.disk_usage(target.parent).free>NEW_SIZE+30_000_000
    assert shutil.disk_usage(HOME).free>SOURCE_SIZE+30_000_000
    if BACKUP.exists():
        assert_file(BACKUP,SOURCE_SIZE,SOURCE_SHA)
    print("PREFLIGHT_PASS v127 preserved, v130 UI untouched, source/candidate exact")
    print("SOURCE",SOURCE_SHA,"CANDIDATE",NEW_SHA,"GROUPS",meta["unique_rebirth_names"])
    return verified

def copy_exclusive(source:Path,dest:Path,sha:str,size:int):
    assert not dest.exists(),f"Unexpected existing file: {dest}"
    try:
        with source.open("rb") as src,dest.open("xb") as out:
            shutil.copyfileobj(src,out,1024*1024)
            out.flush();os.fsync(out.fileno())
        shutil.copystat(source,dest)
        assert_file(dest,size,sha)
    except BaseException:
        if dest.exists():dest.unlink()
        raise

def make_backup(target):
    BACKUPS.mkdir(exist_ok=True)
    if BACKUP.exists():
        assert_file(BACKUP,SOURCE_SIZE,SOURCE_SHA)
        print("EXISTING_BACKUP_OK")
        return
    temp=BACKUPS/"DefaultRankData_pre_v131.partial"
    copy_exclusive(target,temp,SOURCE_SHA,SOURCE_SIZE)
    os.replace(temp,BACKUP)
    assert_file(BACKUP,SOURCE_SIZE,SOURCE_SHA)
    print("V131_BACKUP_CREATED_VERIFIED",BACKUP)

def atomic_replace(source,target,sha,size):
    temp=target.with_name("DefaultRankData.ini.v131-incomplete")
    assert not temp.exists(),f"Stale temp requires manual review: {temp}"
    game_closed()
    copy_exclusive(source,temp,sha,size)
    try:
        game_closed()
        os.replace(temp,target)
        assert_file(target,size,sha)
    finally:
        if temp.exists():temp.unlink()

def manifest_write(state,target):
    BACKUPS.mkdir(exist_ok=True)
    record={
        "version":131,"state":state,"recorded_unix":time.time(),
        "target":str(target),"backup":str(BACKUP),
        "old_sha256":SOURCE_SHA,"new_sha256":NEW_SHA,
        "v127_levels_1_100_preserved":True,
        "v130_ui_sha256":V130_UI_SHA,
        "level_range":"101-200", "changed_fields":"RankDatas.RankName only",
        "other_installed_files_modified":False
    }
    tmp=BACKUPS/"v131_manifest.tmp"
    assert not tmp.exists(),"Stale manifest temp"
    with tmp.open("x",encoding="utf8") as f:
        json.dump(record,f,indent=2)
        f.flush();os.fsync(f.fileno())
    os.replace(tmp,MANIFEST)
    print("MANIFEST",state,MANIFEST)

def install(target):
    game_closed()
    preflight(target)
    game_closed()
    make_backup(target)
    game_closed()
    assert_file(target,SOURCE_SIZE,SOURCE_SHA)
    assert_file(BACKUP,SOURCE_SIZE,SOURCE_SHA)
    atomic_replace(CANDIDATE,target,NEW_SHA,NEW_SIZE)
    current_v130()
    assert_file(target,NEW_SIZE,NEW_SHA)
    manifest_write("installed_pre_live_QA",target)
    print("V131_INSTALLED_AND_SHA_VERIFIED",NEW_SHA)

def restore(target):
    game_closed()
    assert_file(BACKUP,SOURCE_SIZE,SOURCE_SHA)
    assert_file(target,NEW_SIZE,NEW_SHA)
    current_v130()
    atomic_replace(BACKUP,target,SOURCE_SHA,SOURCE_SIZE)
    assert_file(target,SOURCE_SIZE,SOURCE_SHA)
    manifest_write("restored",target)
    print("V131_ORIGINAL_V127_CATALOG_RESTORED",SOURCE_SHA)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    m=p.add_mutually_exclusive_group(required=True)
    m.add_argument("--preflight",action="store_true")
    m.add_argument("--install",action="store_true")
    m.add_argument("--restore",action="store_true")
    args=p.parse_args()
    target=source_path()
    print("TARGET",target)
    if args.preflight:preflight(target)
    elif args.install:install(target)
    else:restore(target)

if __name__=="__main__":
    main()
