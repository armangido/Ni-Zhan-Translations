#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NZQQ v108 — experimental, source-guarded UI text patch for the audited client.

THIS IS NOT THE COMPLETE TRANSLATION. It patches fixed-byte-length static text
seen in the v103–v107 audits. Dynamic Skills-card names, texture lettering,
missing bindings, and true Flash layout changes remain unpatched.

Requires Python 3.10+, no pip dependencies. Close TGame.exe before --apply or
--restore. Default mode (--scan) only validates and never writes game files.

  py -3.12 nzqq_apply_reviewed_ui_v108.py --scan
  py -3.12 nzqq_apply_reviewed_ui_v108.py --apply
  py -3.12 nzqq_apply_reviewed_ui_v108.py --restore

Backups (about 450 MB) are saved beside the script unless --backup-dir is set.
No proprietary UPK or GFX data is included in this source.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

VERSION = 108
FOLDER = Path("CookedPC") / "UI"
DEFAULT_GAME_DIR = Path(r"D:\WeGame\逆战(30)\TGame")
HELP_OLD = "Skills on this page are available only in PvE and Versus modes. Equipped skills cannot exceed your total skill slots."
HELP_NEW = "PvE / Versus only. Stay within your skill-slot limit."

# (source byte offset, original exact text, compact English text, guard type)
# Guards: label = nearby Scaleform labelID with a null terminator;
# field = standalone embedded UTF-8 text followed by null or colon;
# html = text enclosed by <b> and </b>; stars = warning surrounded by '*'.
PACKAGES = {
    "TGUI_Movies.upk": {
        "size": 110372279,
        "sha256": "fddcf7417fe3555bc34420053848aaf794354c5d3ce9559309ced3f8c5907c1c",
        "edits": [
            (1545363, "全军衔等级图", "Military Ranks", "field"),
            (2066203, HELP_OLD, HELP_NEW, "html"),
        ],
    },
    "TGUI_Movies_NewUI.upk": {
        "size": 203473453,
        "sha256": "6216d41723994f2409781e203ac904b6ad34a3ea71b193a1106e7f3a0e059c1d",
        "edits": [
            (1732206, "全军衔等级图", "Military Ranks", "field"),
            (2329383, HELP_OLD, HELP_NEW, "html"),
            (2658093, "天赋装备", "Talent Gear", "label"),
            (2658317, "异体设置", "Mutant Setup", "label"),
            (2635939, "天赋仅在变异狂潮模式下生效", "Mutation Frenzy talents only.", "stars"),
            (37399568, "角色信息", "Char. Info", "field"),
            (37399743, "ROLEINRORMATION", "ROLEINFORMATION", "html"),
            (37168383, "竞技模式战绩统计", "Competitive Stats", "field"),
            (37168870, "近战武器杀敌", "Melee Kills", "field"),
            (37169016, "误杀次数", "Teamkills", "field"),
            (37169086, "断线率", "DC Rate", "field"),
            (37169153, "模式统计", "Mode Stats", "field"),
            (37173503, "铁甲护卫", "Iron Guard", "field"),
            (37284023, "天梯赛战绩", "Ranked Stats", "field"),
            (37284457, "新排位赛", "New Ranked", "field"),
            (37396164, "印记值", "Imprint", "html"),
            (37431216, "经典射击", "Classic", "field"),
            (37431448, "僵尸射击", "Zombie PvE", "field"),
            (37431676, "通用", "All", "field"),
            (37432491, "不显示战队名", "Hide Clan Name", "label"),
            (37433527, "显示战绩隐私信息", "Show Match Privacy", "label"),
            (37434032, "设置名片", "Profile Card", "label"),
            (37434488, "军衔总览", "Rank Chart", "label"),
        ],
    },
    "TGUI_Movies_NewUI_Two.upk": {
        "size": 105570169,
        "sha256": "8343420b48f440f78f04e90b4ce286de8e834da9b4a122ab7d81a44b92306846",
        "edits": [
            (1055618, HELP_OLD, HELP_NEW, "html"),
            (1412481, "天赋装备", "Talent Gear", "label"),
            (1412705, "异体设置", "Mutant Setup", "label"),
            (1390327, "天赋仅在变异狂潮模式下生效", "Mutation Frenzy talents only.", "stars"),
            (7025898, "不显示战队名", "Hide Clan Name", "label"),
            (7035518, "设置名片", "Profile Card", "label"),
            (7036017, "军衔总览", "Rank Chart", "label"),
        ],
    },
    "TGUI_Movies_NewUI_Mark.upk": {
        "size": 30351504,
        "sha256": "d28286d4d10f16b2b0106737968fb7e22b56f61363ec7e025372863f2ef1a431",
        "edits": [
            (469735, "玩法说明", "How to Play", "field"),
            (469841, "印记成长", "Imprint XP", "label"),
            (470189, "图鉴总览", "Collection", "label"),
            (470538, "史诗馆藏", "Epic Gallery", "label"),
            (470887, "武器染色", "Weapon Dye", "label"),
            (471236, "印记光环", "Imprint Aura", "label"),
            (634080, "每日奖励", "Daily Bonus", "field"),
            (634248, "今日印记经验", "Today's Imprint XP", "field"),
            (634325, "连续登陆天数", "Login Streak Days", "field"),
            (634401, "明日印记经验", "Tomorrow's XP", "field"),
            (633504, "领取", "Claim", "label"),
            (636768, "领取", "Claim", "label"),
            (765221, "提升等级", "Level Up", "label"),
            (534707, "查看详情", "View Details", "label"),
            (890063, "查看详情", "View Details", "label"),
            (527656, "收集进度", "Progress", "field"),
            (1041690, "生成染色", "Create Dye", "label"),
            (384001, "装备栏", "Slots", "field"),
            (391068, "光环容量", "Aura Slots", "field"),
            (384082, "全部光环", "All Auras", "field"),
            (392575, "光环属性汇总", "Aura Summary", "field"),
            (885341, "2024年", "2024", "field"),
        ],
    },
}
MANIFEST = "nzqq_v108_backup_manifest.json"
BLOCK_SIZE = 4 * 1024 * 1024

def sha256(data: bytes | bytearray) -> str:
    return hashlib.sha256(data).hexdigest()

def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(BLOCK_SIZE), b""):
            h.update(block)
    return h.hexdigest()

def fixed_bytes(source: str, replacement: str) -> tuple[bytes, bytes]:
    old = source.encode("utf-8")
    new = replacement.encode("ascii")
    if len(new) > len(old):
        raise ValueError(f"Replacement too long: {source!r} -> {replacement!r}")
    return old, new.ljust(len(old), b" ")

def build_patched(path: Path, spec: dict) -> tuple[str, str, bytearray]:
    raw = path.read_bytes()
    if len(raw) != spec["size"]:
        raise ValueError(f"{path.name}: size differs from verified installed client")
    old_hash = sha256(raw)
    if old_hash != spec["sha256"]:
        raise ValueError(f"{path.name}: source SHA-256 mismatch ({old_hash}); "
                         "not safe to apply to an unknown version")
    out = bytearray(raw)
    spans = []
    for offset, old_text, new_text, guard in spec["edits"]:
        old, new = fixed_bytes(old_text, new_text)
        end = offset + len(old)
        if raw[offset:end] != old:
            raise ValueError(f"{path.name}:{offset} unexpected source text {old_text!r}")
        before = raw[max(0, offset - 90):offset]
        after = raw[end:end + 8]
        if guard == "label" and not (b"labelID\x00" in before and after.startswith(b"\x00")):
            raise ValueError(f"{path.name}:{offset} expected labelID field missing")
        if guard == "field" and not (after.startswith((b"\x00", b":", "：".encode("utf-8")))):
            raise ValueError(f"{path.name}:{offset} not an isolated field")
        if guard == "html" and not (
            before.endswith(b"<b>") and after.startswith(b"</b>")):
            raise ValueError(f"{path.name}:{offset} expected HTML-bold field missing")
        if guard == "stars" and not (before.endswith(b"*") and after.startswith(b"*")):
            raise ValueError(f"{path.name}:{offset} expected starred warning missing")
        if any(offset < b and end > a for a, b in spans):
            raise ValueError(f"{path.name}:{offset} overlapping patches")
        spans.append((offset, end))
        out[offset:end] = new
    if len(out) != len(raw):
        raise AssertionError("Changed UPK length")
    return old_hash, sha256(out), out

def game_running() -> bool:
    if os.name != "nt":
        raise OSError("Apply/restore is for Windows clients only")
    try:
        p = subprocess.run(["tasklist", "/FI", "IMAGENAME eq TGame.exe",
                            "/FO", "CSV", "/NH"], text=True, capture_output=True,
                           encoding="utf-8", errors="replace", timeout=20, check=True)
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError("Cannot verify TGame.exe is closed") from exc
    lines = [row for row in csv.reader(p.stdout.splitlines()) if row]
    return any(row[0].lower() == "tgame.exe" for row in lines)

def require_stopped():
    if game_running():
        raise RuntimeError("TGame.exe is still running. Exit the game completely first.")

def atomic_write(path: Path, data: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".nzqq_v108_", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def backup_path(backup_dir: Path, name: str) -> Path:
    return backup_dir / (name + ".v108.original")

def read_manifest(folder: Path) -> dict | None:
    path = folder / MANIFEST
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

def write_manifest(folder: Path, data: dict):
    atomic_write(folder / MANIFEST, (json.dumps(data, indent=2) + "\n").encode("utf-8"))

def scan(root: Path, backup_dir: Path) -> bool:
    print("NZQQ v108 — read-only source scan")
    report = read_manifest(backup_dir)
    success = True
    for name, spec in PACKAGES.items():
        path = root / FOLDER / name
        try:
            if report and report.get("game_dir") == str(root) and name in report.get("files", {}):
                entry = report["files"][name]
                current = file_sha256(path)
                if current == entry["patched_sha256"]:
                    print(f"[INSTALLED] {name}: {len(spec['edits'])} edits")
                    continue
            old_hash, new_hash, _ = build_patched(path, spec)
            print(f"[READY]     {name}: {len(spec['edits'])} guarded edits; original {old_hash[:12]}…")
        except (OSError, ValueError) as exc:
            print(f"[BLOCKED]   {name}: {exc}")
            success = False
    print("No game files changed.")
    return success

def apply(root: Path, backup_dir: Path):
    require_stopped()
    if backup_dir == root or root in backup_dir.parents:
        raise ValueError("Backup directory must be outside the game installation")
    existing = read_manifest(backup_dir)
    if existing:
        if existing.get("game_dir") != str(root):
            raise ValueError("The existing backup manifest belongs to another installation")
        if existing.get("state") == "installed" and all(
                (root / FOLDER / name).is_file()
                and file_sha256(root / FOLDER / name) == entry["patched_sha256"]
                for name, entry in existing.get("files", {}).items()):
            print("Already applied; no files changed.")
            return
        if existing.get("state") != "restored":
            raise ValueError("An earlier v108 manifest exists; restore it before reinstalling")
    if not scan(root, backup_dir):
        raise ValueError("Some source guards failed. Nothing was modified.")
    # Stage a complete, validated backup for *every* target before modifying any UPK.
    backup_dir.mkdir(parents=True, exist_ok=True)
    planned = {"version":VERSION, "game_dir":str(root), "state":"prepared", "files":{}}
    for name, spec in PACKAGES.items():
        path = root / FOLDER / name
        orig_sha, modified_sha, patched = build_patched(path, spec)
        bkp = backup_path(backup_dir, name)
        if bkp.exists():
            if file_sha256(bkp) != orig_sha:
                raise ValueError(f"Unexpected backup contents: {bkp}")
        else:
            atomic_write(bkp, path.read_bytes())
        if file_sha256(bkp) != orig_sha:
            raise ValueError(f"Backup SHA mismatch for {name}")
        planned["files"][name] = {"original_sha256":orig_sha, "patched_sha256":modified_sha,
                                 "edit_count":len(spec["edits"]), "backup":str(bkp)}
        del patched
        print("Backed up",name)
    write_manifest(backup_dir, planned)
    planned["state"] = "installing"
    write_manifest(backup_dir, planned)
    for name, spec in PACKAGES.items():
        path = root / FOLDER / name
        orig_sha, modified_sha, patched = build_patched(path, spec)
        if modified_sha != planned["files"][name]["patched_sha256"]:
            raise ValueError(f"Patch output hash unexpectedly changed: {name}")
        atomic_write(path, patched)
        del patched
        if file_sha256(path) != modified_sha:
            raise RuntimeError(f"Post-install hash mismatch: {name}; use --restore")
        print("Patched",name,"(",len(spec["edits"]),"static fields)")
    planned["state"] = "installed"
    write_manifest(backup_dir, planned)
    print("Source patch installed. Restart the game and visually check the UI.")
    print("NOTE: dynamic skill names, artwork and layout are NOT fixed by this script.")

def restore(root: Path, backup_dir: Path):
    require_stopped()
    manifest = read_manifest(backup_dir)
    if not manifest or manifest.get("version") != VERSION:
        raise ValueError(f"Missing v108 backup manifest: {backup_dir / MANIFEST}")
    if manifest.get("game_dir") != str(root):
        raise ValueError("Backup belongs to a different game root")
    for name, entry in manifest["files"].items():
        target = root / FOLDER / name
        backup = backup_path(backup_dir, name)
        if not backup.is_file() or file_sha256(backup) != entry["original_sha256"]:
            raise ValueError(f"Backup absent/invalid: {backup}")
        current = file_sha256(target)
        if current not in (entry["original_sha256"], entry["patched_sha256"]):
            raise ValueError(f"{name} has external changes; refusing to overwrite")
    for name, entry in manifest["files"].items():
        target = root / FOLDER / name
        if file_sha256(target) == entry["original_sha256"]:
            print("Already original:",name)
            continue
        backup = backup_path(backup_dir, name)
        atomic_write(target, backup.read_bytes())
        if file_sha256(target) != entry["original_sha256"]:
            raise RuntimeError(f"Restore SHA verification failed: {name}")
        print("Restored",name)
    manifest["state"] = "restored"
    write_manifest(backup_dir, manifest)
    print("All verified original packages restored. Backups retained.")

def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--game-dir",type=Path,default=DEFAULT_GAME_DIR)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--scan",action="store_true",help="Read-only preview (default)")
    action.add_argument("--apply",action="store_true",help="Back up and apply experimental text changes")
    action.add_argument("--restore",action="store_true",help="Restore all v108-modified UPKs from backups")
    parser.add_argument("--backup-dir",type=Path,
                        default=Path(__file__).resolve().parent / "NZQQ_v108_Backups")
    args = parser.parse_args()
    root=args.game_dir.resolve()
    back=args.backup_dir.resolve()
    try:
        if not root.is_dir():
            raise ValueError(f"Game directory not found: {root}")
        if args.apply:
            apply(root,back)
        elif args.restore:
            restore(root,back)
        elif not scan(root,back):
            sys.exit(2)
    except (OSError,ValueError,RuntimeError) as exc:
        print("ERROR:",exc,file=sys.stderr)
        sys.exit(1)

if __name__=="__main__":
    main()
