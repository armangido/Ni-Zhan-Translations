#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v113: run ALL CURRENTLY INSTALLABLE untranslated UI fixes in one batch.

Combines v108 static UI and v112 shorter Skills item names in ONE preflight and
ONE install session. The already-installed v111 Armory patch is left untouched.
No game launch/login is attempted.

--scan:     read-only check, safe while game is open
--apply:    game MUST be closed; preflight both, then install both
--restore:  game MUST be closed; restore v112 and then v108
--status:   report manifests, source status and TGame process

Requires Python 3.10+ and existing v108/v112 scripts. Those installers still
enforce their own exact SHA-256 source and backup/recovery guards. This runner
NEVER writes or deletes source game files itself, and avoids duplicate installs.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_GAME = Path(r"D:\WeGame\逆战(30)\TGame")
HERE = Path(__file__).resolve().parent
PATCHES = [
    ("v108", "nzqq_apply_reviewed_ui_v108.py",
     "NZQQ_v108_Backups", "nzqq_v108_backup_manifest.json"),
    ("v112", "nzqq_skills_short_names_v112.py",
     "NZQQ_v112_Backups", "nzqq_v112_skills_name_backup_manifest.json"),
]

def locate_script(number: str, filename: str) -> Path:
    choices = (
        HERE / filename,
        HERE.parent / number / filename,
        HERE.parent / "tools" / "legacy-installers" / number / filename,
    )
    for path in choices:
        if path.is_file():
            return path.resolve()
    raise RuntimeError(f"Missing {filename}. Place the v108 and v112 Python files beside this runner, "
                       "or run from the repository's tools/legacy-installers/v113 folder.")

def inputs():
    results = {}
    for number, filename, back, manifest in PATCHES:
        script = locate_script(number, filename)
        backup_dir = script.parent / back
        results[number] = {
            "script": script,
            "backup_dir": backup_dir,
            "manifest": backup_dir / manifest,
        }
    return results

def manifest(path: Path) -> dict | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"Cannot read previous backup state: {path}") from exc

def is_running() -> bool:
    if os.name != "nt":
        raise RuntimeError("Windows process checking required for batch apply/restore")
    try:
        proc = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq TGame.exe", "/FO", "CSV", "/NH"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            encoding="utf-8", errors="replace", timeout=20, check=True,
        )
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError("Unable to establish whether TGame.exe is running") from exc
    return any(row and row[0].strip().lower() == "tgame.exe"
               for row in csv.reader(proc.stdout.splitlines()))

def must_be_closed():
    if is_running():
        raise RuntimeError("TGame.exe is running. Exit Ni Zhan completely and retry; "
                           "no game files were changed by this batch.")

def call_patch(entry: dict, game: Path, action: str) -> int:
    cmd = [
        sys.executable, str(entry["script"]), f"--{action}",
        "--game-dir", str(game), "--backup-dir", str(entry["backup_dir"]),
    ]
    print("\n>>>", entry["script"].name, "--" + action, flush=True)
    return subprocess.run(cmd, check=False).returncode

def require_success(entry: dict, game: Path, action: str):
    code = call_patch(entry, game, action)
    if code != 0:
        raise RuntimeError(f"{entry['script'].name} --{action} failed (exit code {code})")

def ensure_no_active_install(entries: dict):
    for number, entry in entries.items():
        old = manifest(entry["manifest"])
        if old and old.get("state") != "restored":
            raise RuntimeError(
                f"{number} backup manifest is already in state {old.get('state')!r}. "
                "Do not stack another install over it; inspect status first.")

def ensure_free_space(game: Path, entries: dict):
    # Conservative preflight for v108's four full UPK backups and temporary game
    # file writes, plus v112's 1.3 MB config catalog.
    for place, minimum, label in (
        (game, 400_000_000, "game drive"),
        (entries["v108"]["backup_dir"].parent, 650_000_000, "backup drive"),
    ):
        if shutil.disk_usage(place).free < minimum:
            raise RuntimeError(f"Low disk space on {label} ({place}). "
                               "Free disk space before installing.")

def run_scan(game: Path, entries: dict):
    print("READ-ONLY batch preflight: v108 + v112. v111 remains untouched.", flush=True)
    for number in ("v108", "v112"):
        require_success(entries[number], game, "scan")
    print("\nBoth scans passed. No files modified by this batch.", flush=True)

def run_apply(game: Path, entries: dict):
    must_be_closed()
    ensure_no_active_install(entries)
    ensure_free_space(game, entries)
    # Both SHA-checked installers MUST be ready before either modifies the game.
    run_scan(game, entries)
    completed: list[str] = []
    try:
        for number in ("v108", "v112"):
            # Check again between stages in case someone relaunched the game.
            must_be_closed()
            completed.append(number)  # includes any partial install attempt
            require_success(entries[number], game, "apply")
            current = manifest(entries[number]["manifest"])
            if not current or current.get("state") != "installed":
                raise RuntimeError(f"{number} did not leave a verified 'installed' manifest")
        print("\nSUCCESS: v108 and v112 installed. v111 left untouched.", flush=True)
        print("Launch Ni Zhan ONCE to inspect Skills, Character Info, Mutation, Imprint and Armory.", flush=True)
        print("The six Chinese Skills tabs / artwork and layout are NOT fixed by this batch.", flush=True)
    except Exception:
        print("\nINSTALLATION FAILED. Attempting guarded rollback of this batch.", flush=True)
        failures = []
        for number in reversed(completed):
            entry = entries[number]
            if not entry["manifest"].is_file():
                continue  # failed before creating a backup
            try:
                must_be_closed()
                require_success(entry, game, "restore")
            except Exception as rollback_exc:
                failures.append((number, str(rollback_exc)))
        if failures:
            print("CAUTION: manual restore may still be required:", failures, file=sys.stderr)
        raise

def run_restore(game: Path, entries: dict):
    must_be_closed()
    for number in ("v112", "v108"):
        entry = entries[number]
        if not entry["manifest"].is_file():
            print(f"[SKIP] {number}: no manifest exists", flush=True)
            continue
        require_success(entry, game, "restore")
    print("Batch restore finished. Existing v111 patch was not touched.", flush=True)

def status(game: Path, entries: dict):
    print("Game root:", game)
    print("Game process running:", is_running())
    for number, item in entries.items():
        obj = manifest(item["manifest"])
        print(f"{number}: {obj.get('state') if obj else 'no backup manifest'} "
              f"— {item['script']}")

def main():
    if sys.version_info < (3, 10):
        raise SystemExit("Python 3.10+ required")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-dir", type=Path, default=DEFAULT_GAME)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--scan", action="store_true", help="Read-only preflight (default)")
    actions.add_argument("--apply", action="store_true", help="Apply both after closing game")
    actions.add_argument("--restore", action="store_true", help="Restore v112 then v108")
    actions.add_argument("--status", action="store_true", help="Print installed status")
    args = parser.parse_args()
    try:
        game = args.game_dir.resolve()
        if not game.is_dir():
            raise RuntimeError(f"Game folder not found: {game}")
        entries = inputs()
        if args.apply:
            run_apply(game, entries)
        elif args.restore:
            run_restore(game, entries)
        elif args.status:
            status(game, entries)
        else:
            run_scan(game, entries)
    except (RuntimeError, OSError, ValueError) as exc:
        print("\nBATCH ERROR:", exc, file=sys.stderr)
        raise SystemExit(1) from exc

if __name__ == "__main__":
    main()
