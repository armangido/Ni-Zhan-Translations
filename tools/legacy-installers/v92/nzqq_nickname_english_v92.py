#!/usr/bin/env python3
"""NZQQ x64 v92: source-guarded Set Nickname dialog English text patch.

Python 3.12, standard library only. Supports --scan, --apply, --restore.
Exact source size/SHA-256 + UTF-8 byte offsets come from the user's v91
read-only scan of the installed NZQQ client (19 October 2026).

All changes are in-place SAME-BYTE-LENGTH replacements: the UPK header,
exports, movie offsets, other bytes, and total package size are preserved.
Does not modify server-side nickname validation, login, or Clan mechanics.
No full-UPK backup required. --restore reverses bytes only when the resulting
file matches the pre-translation SHA-256. Stop TGame before applying/restoring.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path

SCHEMA = 1
VERSION = 92
CHUNK = 2 * 1024 * 1024

# These are exactly the three verified user-installed files; never guess a new
# client build's offsets or patch after a SHA-256 mismatch.
TARGETS = {
    "CookedPC/UI/Input.upk": {
        "size": 127291,
        "sha256": "09f030874ae9973a7a2ba5a20eef643b5da916246b314d686ef52272cae930b3",
        "slots": [(26397, "输入昵称")],
    },
    "CookedPC/UI/TGUI_Movies.upk": {
        "size": 110372279,
        "sha256": "ebd534eae10857059f1a9e6434d37c848bed2069fb0650ede0052d22c9bde24e",
        "slots": [
            (5601332, "输入昵称"),
            (9024552, "输入昵称"),
            (5603006, "确认昵称"),
            (5601565, "8个汉字或16个英文字母"),
            (5601596, "不可使用特殊符号"),
        ],
    },
    "CookedPC/UI/TGUI_Movies_NewUI.upk": {
        "size": 203473453,
        "sha256": "92446616b6c5b07188f6cdc54e067cef0be1dd93954ad8b52fc52f3fabd62da8",
        "slots": [
            (7103863, "输入昵称"),
            (7313890, "输入昵称"),
            (11516661, "输入昵称"),
            (7105343, "确认昵称"),
            (7315595, "确认昵称"),
            (7104078, "8个汉字或16个英文字母"),
            (7314105, "8个汉字或16个英文字母"),
            (7104109, "不可使用特殊符号"),
            (7314136, "不可使用特殊符号"),
        ],
    },
}

# Byte lengths MUST remain unchanged. Compact text + right padding is used
# only for clearly delimited source strings. For a single space-delimited UI
# phrase, combine both Chinese fields into one short sentence with padding at
# the far right, instead of leaving an artificial 8-space gap in the middle.
SHORT = {
    "输入昵称": "Set Nickname",             # 12 original bytes, 12 English
    "确认昵称": "Confirm Name",            # 12 original bytes, 12 English
    "8个汉字或16个英文字母": "8 Chinese / 16 letters", # 30 original bytes
    "不可使用特殊符号": "No special symbols",     # 24 original bytes
}
MERGED = "8 Chinese / 16 letters. No special symbols."
RULE1 = "8个汉字或16个英文字母".encode("utf-8")
RULE2 = "不可使用特殊符号".encode("utf-8")


@dataclass(frozen=True)
class Change:
    offset: int
    before: bytes
    after: bytes
    label: str

    def __post_init__(self):
        if len(self.before) != len(self.after):
            raise ValueError(f"byte length changed for {self.label!r}")


def pad(text: str, n: int) -> bytes:
    out = text.encode("utf-8")
    if len(out) > n:
        raise ValueError(f"replacement does not fit {n}-byte slot: {text}")
    return out + b" " * (n - len(out))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fp:
        for chunk in iter(lambda: fp.read(CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()


def original_changes(spec: dict, sep: bytes = b"\x00") -> list[Change]:
    slots = sorted(spec["slots"])
    taken: set[int] = set()
    changes: list[Change] = []
    byoffset = {offset: source for offset, source in slots}
    for offset, source in slots:
        if offset in taken:
            continue
        if source == "8个汉字或16个英文字母":
            nextoffset = offset + len(RULE1) + 1
            if byoffset.get(nextoffset) != "不可使用特殊符号":
                raise ValueError("rule text pair was not found at the expected adjacent positions")
            taken.add(nextoffset)
            if sep == b" ":
                original = RULE1 + b" " + RULE2
                changes.append(Change(offset, original, pad(MERGED, len(original)),
                                      "nickname_rules_combined"))
                continue
        # For NUL/newline-separated fields, preserve their delimiter exactly.
        before = source.encode("utf-8")
        changes.append(Change(offset, before, pad(SHORT[source], len(before)), source))
    changes.sort(key=lambda x: x.offset)
    end = 0
    for op in changes:
        if op.offset < end or op.offset + len(op.before) > spec["size"]:
            raise ValueError("overlapping/out-of-range source offsets")
        end = op.offset + len(op.before)
    return changes


def layouts(spec: dict) -> list[tuple[str, list[Change]]]:
    if not any(source == "8个汉字或16个英文字母" for _, source in spec["slots"]):
        return [("simple", original_changes(spec))]
    # We cannot assume the 1-byte gap is NUL: v91 scanned substrings only.
    # Both tested layouts preserve total file length and all structural offsets.
    return [("separate", original_changes(spec, b"\x00")),
            ("combined", original_changes(spec, b" "))]


def matches(path: Path, changes: list[Change], attr: str) -> bool:
    with path.open("rb") as fp:
        for op in changes:
            fp.seek(op.offset)
            if fp.read(len(op.before)) != getattr(op, attr):
                return False
    return True


def virtual_sha(path: Path, changes: list[Change], *, from_attr: str, to_attr: str) -> str | None:
    """Hash a virtual restored/replaced file without writing or copying it."""
    h = hashlib.sha256()
    pos = 0
    with path.open("rb") as fp:
        for op in changes:
            if op.offset < pos:
                raise ValueError("overlapping changes")
            left = op.offset - pos
            while left:
                buf = fp.read(min(CHUNK, left))
                if not buf:
                    return None
                h.update(buf)
                left -= len(buf)
            buf = fp.read(len(op.before))
            if buf != getattr(op, from_attr):
                return None
            h.update(getattr(op, to_attr))
            pos = op.offset + len(op.before)
        for buf in iter(lambda: fp.read(CHUNK), b""):
            h.update(buf)
    return h.hexdigest()


def determine(path: Path, spec: dict) -> tuple[str, list[Change], str, str]:
    if not path.is_file():
        raise ValueError(f"missing package: {path}")
    if path.stat().st_size != spec["size"]:
        raise ValueError(f"package size differs: {path.name}: {path.stat().st_size} instead of {spec['size']}")
    current = sha256_file(path)
    if current == spec["sha256"]:
        # Check delimiter byte(s) in the original file. If a literal space,
        # replace the two substrings as one to avoid a large visible gap.
        sep = b"\x00"
        gaps = []
        with path.open("rb") as fp:
            for offset, source in spec["slots"]:
                if source == "8个汉字或16个英文字母":
                    fp.seek(offset + len(RULE1))
                    gaps.append(fp.read(1))
        if gaps:
            if any(x not in (b"\x00", b" ", b"\n") for x in gaps):
                raise ValueError(f"unexpected rule separator {gaps!r}; refusing unverified edits")
            if len(set(gaps)) != 1:
                raise ValueError(f"inconsistent rule separators {gaps!r}; refusing unverified edits")
            sep = gaps[0]
        layout = "combined" if sep == b" " else "separate"
        changes = original_changes(spec, sep)
        if not matches(path, changes, "before"):
            raise ValueError("source bytes differ from expected text at verified offsets")
        return "original", changes, current, layout
    # Previously patched: a reverse virtual checksum must EXACTLY reproduce
    # the v91 SHA-256. No reliance on a potentially missing sidecar file.
    for name, candidate in layouts(spec):
        if matches(path, candidate, "after") and virtual_sha(
                path, candidate, from_attr="after", to_attr="before") == spec["sha256"]:
            return "patched", candidate, current, name
    raise ValueError(f"SHA mismatch/unknown changes in {path.name} ({current}); do not force offsets")


def edit_file(path: Path, changes: list[Change], *, undo: bool) -> None:
    original_attr, replacement_attr = ("after", "before") if undo else ("before", "after")
    # Use in-place writes to avoid another 200 MiB copy on a low-space disk.
    # Every region is pre-validated; failures trigger rollback of changes
    # already written in this file. Restore only while TGame is closed.
    completed = []
    with path.open("r+b", buffering=0) as fp:
        try:
            for op in changes:
                before = getattr(op, original_attr)
                after = getattr(op, replacement_attr)
                fp.seek(op.offset)
                if fp.read(len(before)) != before:
                    raise ValueError(f"file changed during edit at {op.offset}")
                fp.seek(op.offset)
                fp.write(after)
                completed.append((op.offset, before))
            fp.flush()
            os.fsync(fp.fileno())
        except BaseException:
            for offset, before in reversed(completed):
                fp.seek(offset)
                fp.write(before)
            fp.flush()
            os.fsync(fp.fileno())
            raise


def inspect_all(root: Path):
    output = []
    errors = []
    for rel, spec in TARGETS.items():
        path = root.joinpath(*rel.split("/"))
        try:
            status, changes, digest, layout = determine(path, spec)
            output.append((rel, path, spec, status, changes, digest, layout))
            print(f"[{status.upper():8}] {rel}: {len(changes)} changes ({layout}), SHA256={digest[:16]}")
        except (OSError, ValueError) as err:
            errors.append(f"{rel}: {err}")
            print(f"[BLOCKED ] {rel}: {err}", file=sys.stderr)
    return output, errors


def run(argv=None, *, specs=None) -> int:
    global TARGETS
    if specs is not None:
        TARGETS = specs  # fixtures for offline test only
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--game-dir", required=True, type=Path)
    actions = ap.add_mutually_exclusive_group()
    actions.add_argument("--scan", action="store_true", help="read-only status (default)")
    actions.add_argument("--apply", action="store_true", help="translate verified files in place")
    actions.add_argument("--restore", action="store_true", help="revert the exact verified v92 bytes")
    ap.add_argument("--report", type=Path, default=Path("NZQQ_Nickname_v92_Report.json"))
    args = ap.parse_args(argv)
    root = args.game_dir.resolve()
    if not root.is_dir():
        ap.error(f"game directory does not exist: {root}")
    action = "restore" if args.restore else "apply" if args.apply else "scan"
    print(f"NZQQ NICKNAME ENGLISH v92, action={action}, root={root}")
    items, errors = inspect_all(root)
    if errors:
        print("BLOCKED: no game files were changed; resolve all source mismatches first.")
        return 2
    modified = 0
    if action != "scan":
        completed = []
        try:
            for rel, path, spec, status, changes, digest, layout in items:
                if (action == "apply" and status == "patched") or (action == "restore" and status == "original"):
                    print(f"[SKIP] {rel}: already {status}")
                    continue
                before_state = status
                edit_file(path, changes, undo=(action == "restore"))
                # Include this file in transaction rollback if subsequent
                # post-write verification fails.
                completed.append((path, changes, before_state))
                expected = (spec["sha256"] if action == "restore" else virtual_sha(
                    path, changes, from_attr="after", to_attr="before"))
                if action == "restore":
                    verified = sha256_file(path) == expected
                else:
                    verified = expected == spec["sha256"] and matches(path, changes, "after")
                if not verified:
                    raise ValueError(f"post-write verification failed: {rel}")
                modified += 1
                print(f"[OK] {rel}: {action} complete; {len(changes)} guarded byte replacements")
        except (OSError, ValueError, KeyboardInterrupt) as err:
            print(f"ERROR: {err}; attempting transaction rollback", file=sys.stderr)
            for path, changes, before_state in reversed(completed):
                try:
                    edit_file(path, changes, undo=(before_state == "original"))
                    print(f"[ROLLED BACK] {path.name}")
                except Exception as e:
                    print(f"[ROLLBACK FAILED] {path}: {e}", file=sys.stderr)
            return 3
    final, final_errors = inspect_all(root)
    report = {
        "version": VERSION,
        "action": action,
        "root": str(root),
        "status": "ok" if not final_errors else "verification_failed",
        "game_files_modified": modified > 0,
        "changed_file_count": modified,
        "note": "In-place same-length UI text only; no server logic changed. Use --restore to reverse.",
        "files": [{"target_file": rel, "status": state, "sha256": dig,
                   "original_sha256": spec["sha256"], "layout": layout,
                   "replacements": [{"offset": c.offset,
                                     "from": c.before.decode("utf-8", "replace"),
                                     "to": c.after.decode("utf-8", "replace")}
                                    for c in changes]}
                  for rel, path, spec, state, changes, dig, layout in final],
        "errors": final_errors,
    }
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("REPORT", args.report.resolve())
    print("For a different client build, do not force this patch; provide a new read-only scan.")
    return 0 if not final_errors else 4


if __name__ == "__main__":
    raise SystemExit(run())
