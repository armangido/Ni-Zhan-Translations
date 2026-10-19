#!/usr/bin/env python3
"""Read-only source locator for the NZQQ nickname setup dialog. Python 3.12.

Looks for Chinese UI text in selected local game UI/config files using common
encodings. Does not decrypt F4 settings or unpack UPK/GFX/Scaleform archives;
zero matches do NOT prove a string is absent. Never writes to the game tree.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

TEXTS = [
    "输入昵称",
    "确认昵称",
    "8个汉字或16个英文字母",
    "不可使用特殊符号",
]
ENCODINGS = ["utf-8", "gbk", "utf-16le", "utf-16be"]
EXTS = {".ini", ".cht", ".int", ".upk", ".u", ".gfx", ".swf", ".txt"}
MAX_BYTES = 256 * 1024 * 1024
MAX_FILES = 3000


def candidates(game: Path):
    # Small text directories first, and then specifically UI-oriented packages.
    for folder in [game / "Localization", game / "Config", game / "CookedPC" / "UI"]:
        if not folder.is_dir():
            continue
        for path in folder.rglob("*"):
            if path.is_file() and path.suffix.lower() in EXTS:
                yield path
    # Include binaries only if the user explicitly opts in at a later phase.


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--game-dir", type=Path, required=True)
    p.add_argument("--output", type=Path, default=Path("NZQQ_Nickname_Source_Scan_v91.json"))
    args = p.parse_args()
    root = args.game_dir.expanduser().resolve()
    if not root.is_dir():
        p.error(f"Game directory not found: {root}")
    hits, checked, skipped, encrypted = [], 0, 0, 0
    for path in candidates(root):
        if checked >= MAX_FILES:
            skipped += 1
            continue
        try:
            size = path.stat().st_size
            if size > MAX_BYTES:
                skipped += 1
                continue
            data = path.read_bytes()
            checked += 1
            if data[:4] == b"\xf4\xf4\xf4\xf4":
                encrypted += 1
                continue
            matches = []
            for text in TEXTS:
                for enc in ENCODINGS:
                    needle = text.encode(enc)
                    start = 0
                    for _ in range(10):
                        offset = data.find(needle, start)
                        if offset < 0:
                            break
                        matches.append({"source": text, "encoding": enc, "byte_offset": offset, "bytes": len(needle)})
                        start = offset + len(needle)
            if matches:
                hits.append({"file": str(path.relative_to(root)),
                             "file_bytes": size,
                             "sha256": hashlib.sha256(data).hexdigest(),
                             "matches": matches})
        except (OSError, ValueError):
            skipped += 1
    out = {"schema_version": 1, "tool": "nzqq_nickname_source_scan_v91",
           "scan_read_only": True, "game_files_modified": False,
           "checked_files": checked, "skipped_files": skipped,
           "encrypted_f4_unscanned": encrypted, "hits": hits,
           "limitations": ["F4-encrypted config files are not decrypted",
                           "Compressed GFX/SWF content inside UPKs is not extracted",
                           "No match does not prove the text is absent",
                           "No client changes are made"]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[NICKNAME v91] checked={checked}, F4-unscanned={encrypted}, hits={len(hits)}")
    for hit in hits:
        print("FOUND", hit["file"], hit["matches"][:3])
    print("REPORT", args.output.resolve())
    print("Game files unchanged")


if __name__ == "__main__":
    main()
