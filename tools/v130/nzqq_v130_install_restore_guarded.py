"""Ni Zhan v130 guarded local installer/restorer. ONLY the exact 203MB NewUI UPK.
Requires closed game and launcher. Backups stored outside the game directory.
No changes to v122 skill or v127 rank catalog, other packages, or earlier backups.
"""
import argparse, csv, hashlib, io, json, os, shutil, subprocess, sys, time
from pathlib import Path

if not __debug__:
    raise RuntimeError("Refusing optimized Python (-O): safety assertions required")
HOME=Path(r"C:\Users\Admin\Downloads")
INSPECTION=HOME/"NZQQ_v130_Rank_Inspection"
BACKUP_DIR=HOME/"NZQQ_v130_Backups"
BACKUP=BACKUP_DIR/"TGUI_Movies_NewUI_pre_v130.upk"
MANIFEST=BACKUP_DIR/"v130_install_manifest.json"
CANDIDATE=INSPECTION/"TGUI_Movies_NewUI_v130_OFFLINE_CANDIDATE.upk"
EXPECTED_BYTES=203473453
SOURCE_SHA="d595c4e43cb4737bf380d861ea397813c638f4e1c348616f2439fd5ce618f347"
NEW_SHA="6e47ff68253e54c3758619f7c2e7167f9b53acf03a7392dce09002720a457159"
GFX_AT=1691492
GFX_LENGTH=111058
ORIGINAL_GFX_SHA="8b246ea41e82793e116b05a8dc83c33db844ebf70ddaf7cf547b58134980ab40"
NEW_GFX_SHA="b2dbe6a353e6040624b119a52657acbd54b1810bf266d1c227deb5caa6c4d198"
BLOCK_PROCESS_PREFIXES=("tgame", "wegame", "tgp", "nzgame", "nzqq", "crossproxy", "tencentwegame")
CHUNK=4*1024*1024

def sha_file(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(CHUNK),b""):
            h.update(chunk)
    return h.hexdigest()

def check(path,expected):
    assert path.is_file(),f"Missing {path}"
    assert path.stat().st_size==EXPECTED_BYTES, f"Unexpected size: {path}"
    found=sha_file(path)
    assert found==expected, f"SHA mismatch: {path}; expected={expected}, got={found}"
    return found

def closed():
    p=subprocess.run(["tasklist.exe","/FO","CSV","/NH"],capture_output=True,
                     text=True,errors="replace",check=True)
    matches=[]
    for row in csv.reader(io.StringIO(p.stdout)):
        if len(row)<2:
            continue
        name=row[0].lower().removesuffix(".exe")
        if any(name.startswith(prefix) for prefix in BLOCK_PROCESS_PREFIXES):
            matches.append((row[0],row[1]))
    assert not matches, f"Game or WeGame still open: {matches}"
    return True

def game_target():
    root=Path("D:/WeGame")
    matches=[p/"TGame" for p in root.iterdir() if p.is_dir() and p.name.endswith("(30)") and (p/"TGame/CookedPC/UI/TGUI_Movies_NewUI.upk").is_file()]
    assert len(matches)==1,f"Game root ambiguous; {len(matches)} matches"
    return matches[0]/"CookedPC/UI/TGUI_Movies_NewUI.upk"

def copy_exclusive(source,dest):
    assert not dest.exists(),f"Refusing overwrite of {dest}"
    with source.open("rb") as reader, dest.open("xb") as writer:
        shutil.copyfileobj(reader,writer,CHUNK)
        writer.flush()
        os.fsync(writer.fileno())
    shutil.copystat(source,dest)

def atomic_backup(target):
    BACKUP_DIR.mkdir(exist_ok=True)
    if BACKUP.exists():
        check(BACKUP,SOURCE_SHA)
        print("EXISTING_BACKUP_VERIFIED",str(BACKUP))
        return
    tmp=BACKUP_DIR/"TGUI_Movies_NewUI_pre_v130.partial"
    assert not tmp.exists(),f"Leftover backup temp requires manual check: {tmp}"
    try:
        copy_exclusive(target,tmp)
        check(tmp,SOURCE_SHA)
        os.replace(tmp,BACKUP)
    finally:
        if tmp.exists():
            tmp.unlink()
    check(BACKUP,SOURCE_SHA)
    print("NEW_BACKUP_VERIFIED",str(BACKUP))

def write_manifest(state,target):
    record={
        "patch":"v130_rank_chart_six_tabs",
        "state":state,
        "recorded_unix_s":time.time(),
        "installed_target":str(target),
        "original_sha256":SOURCE_SHA,
        "candidate_sha256":NEW_SHA,
        "original_backup":str(BACKUP),
        "staged_source":str(CANDIDATE),
        "original_gfx_sha256":ORIGINAL_GFX_SHA,
        "candidate_gfx_sha256":NEW_GFX_SHA,
        "gfx_at":GFX_AT,"gfx_length":GFX_LENGTH,
        "other_files_touched":False,
    }
    temp=BACKUP_DIR/"v130_manifest.tmp"
    with temp.open("w",encoding="utf8") as f:
        json.dump(record,f,indent=2)
        f.flush();os.fsync(f.fileno())
    os.replace(temp,MANIFEST)
    print("MANIFEST",state,str(MANIFEST))

def ensure_candidate_and_diff(target):
    check(CANDIDATE,NEW_SHA)
    with target.open("rb") as src,CANDIDATE.open("rb") as new:
        left=src.read(GFX_AT)
        assert left==new.read(GFX_AT),"Unexpected pre-resource difference"
        old_gfx=src.read(GFX_LENGTH)
        new_gfx=new.read(GFX_LENGTH)
        assert hashlib.sha256(old_gfx).hexdigest()==ORIGINAL_GFX_SHA
        assert hashlib.sha256(new_gfx).hexdigest()==NEW_GFX_SHA
        assert src.read()==new.read(),"Unexpected changes outside GFX"
    print("CANDIDATE_DIFF_EXACTLY_BOUNDED_GFX_PASS",GFX_AT,GFX_LENGTH)

def swap_from(source,target,expected_sha):
    temp=target.with_name("TGUI_Movies_NewUI.upk.v130-incomplete")
    assert not temp.exists(),f"Unexpected temp exists {temp}"
    closed()
    try:
        copy_exclusive(source,temp)
        check(temp,expected_sha)
        closed()
        os.replace(temp,target)
        check(target,expected_sha)
    finally:
        if temp.exists():
            temp.unlink()

def preflight(target):
    closed()
    check(target,SOURCE_SHA)
    check(CANDIDATE,NEW_SHA)
    ensure_candidate_and_diff(target)
    if BACKUP.exists():
        check(BACKUP,SOURCE_SHA)
    assert shutil.disk_usage(target.parent).free>EXPECTED_BYTES+50_000_000
    assert shutil.disk_usage(BACKUP_DIR if BACKUP_DIR.exists() else HOME).free>EXPECTED_BYTES+50_000_000
    closed()
    print("PREFLIGHT_PASS_SOURCE",SOURCE_SHA)
    print("PREFLIGHT_PASS_CANDIDATE",NEW_SHA)
    print("BACKUP_EXISTS",BACKUP.exists())

def run_install(target):
    preflight(target)
    atomic_backup(target)
    closed()
    check(target,SOURCE_SHA)
    check(BACKUP,SOURCE_SHA)
    try:
        swap_from(CANDIDATE,target,NEW_SHA)
    except BaseException as exc:
        print("INSTALL_FAILED_ATTEMPTING_RESTORE",repr(exc))
        if target.exists() and sha_file(target)==NEW_SHA:
            # The replace worked; verification error surfaced afterward.
            print("PATCH_IS_INSTALLED_POST_ERROR")
            raise
        if target.exists() and sha_file(target)==SOURCE_SHA:
            print("ORIGINAL_UNCHANGED")
            raise
        # Any unknown state requires manual review; do not overwrite it.
        print("UNKNOWN_TARGET_STATE_MANUAL_REVIEW_REQUIRED")
        raise
    write_manifest("installed_pre_live_QA",target)
    print("V130_INSTALLED_VERIFIED",NEW_SHA)
    print("BACKUP_VERIFIED",SOURCE_SHA)
    print("GAME_NOT_STARTED_BY_INSTALLER")

def run_restore(target):
    closed()
    check(BACKUP,SOURCE_SHA)
    check(target,NEW_SHA)
    try:
        swap_from(BACKUP,target,SOURCE_SHA)
    except BaseException:
        print("RESTORE_UNVERIFIED_MANUAL_CHECK_REQUIRED")
        raise
    write_manifest("restored",target)
    print("V130_RESTORED_VERIFIED",SOURCE_SHA)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    modes=ap.add_mutually_exclusive_group(required=True)
    modes.add_argument("--preflight",action="store_true")
    modes.add_argument("--install",action="store_true")
    modes.add_argument("--restore",action="store_true")
    args=ap.parse_args()
    target=game_target()
    print("TARGET",target)
    if args.preflight: preflight(target)
    elif args.install:run_install(target)
    else:run_restore(target)

if __name__=="__main__":
    main()
