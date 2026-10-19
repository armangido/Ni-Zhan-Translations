#!/usr/bin/env python3
"""Read-only v93 NZQQ Clan source scanner. Python 3.12, standard library only.

Use: py -3.12 nzqq_clan_source_scan_v93.py --game-dir "D:\\WeGame\\逆战(30)\\TGame"
The tool never modifies game files. Outputs annotated offsets, file SHA-256,
encoding, and byte context. Protected F4 INIs and packed/compressed movie
strings require separate inspection. An isolated text match is not proof of
which movie owns the UI label.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import mmap
from pathlib import Path

VERSION = 93
MAX_SIZE = 300 * 1024 * 1024
MAX_HITS_PER_PHRASE = 160
# Translate only phrases seen on the user's Clan window (or tightly related
# Clan window phrases). Generic fragments are deliberately nonpatchable.
TRANSLATIONS = {
    "战队成员": "Members",
    "战队排行": "Rankings",
    "战队事件": "Events",
    "查看仓库": "Storage",
    "战队名片": "Clan Card",
    "资金一览": "Funds",
    "在线人数/总人数": "Online/Total",
    "查看自己": "View Self",
    "个人声望": "Reputation",
    "队员昵称": "Nickname",
    "职务": "Role",
    "最近一次在线": "Last Online",
    "成员分组": "Group",
    "上一页": "Prev",
    "下一页": "Next",
    "扩建战队": "Expand Clan",
    "退出战队": "Leave Clan",
    "声望攻略": "Rep. Guide",
    "青铜级": "Bronze",
    "现任队长": "Leader",
    "今日积分": "Today Pts",
    "战队捐献": "Donate",
    "修改": "Edit",
    "贫瘠之地": "Barren Land",
    "战队": "Clan",
    "战队公告": "Clan Notice",
}
# A strong anchor establishes that a byte region likely belongs to the Clan
# movie, instead of another screen sharing generic labels such as '修改'.
ANCHORS = {
    "战队成员", "战队排行", "战队事件", "查看仓库", "战队名片",
    "资金一览", "扩建战队", "退出战队", "声望攻略", "战队捐献",
    "在线人数/总人数", "队员昵称", "最近一次在线",
}
GENERIC = {"战队", "修改", "上一页", "下一页", "职务", "查看自己"}
# These might be clipped visual display strings, not full binary strings.
ASCII_DIAGNOSTICS = ["Clan announcement", "Reputation Li", "49Players", "0~49Players"]
ENCODINGS = ("utf-8", "gbk", "utf-16le")
EXTENSIONS = {".upk", ".gfx", ".swf", ".cht", ".int", ".ini"}


def iter_targets(root: Path, all_ui: bool = False):
    known = [
        "CookedPC/UI/Input.upk",
        "CookedPC/UI/TGUI_Movies.upk",
        "CookedPC/UI/TGUI_Movies_NewUI.upk",
        "CookedPC/UI/TGUI_Movies_NewUI_Two.upk",
        "CookedPC/UI/TGUI_Movies_NewUI_Armor.upk",
        "CookedPC/UI/TGUI_NewMovies.upk",
    ]
    seen = set()
    for name in known:
        p = root.joinpath(*name.split("/"))
        if p.is_file():
            seen.add(p.resolve())
            yield p
    for folder in (root / "Localization", root / "CookedPC" / "UI"):
        if not folder.is_dir():
            continue
        for p in sorted(folder.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in EXTENSIONS:
                continue
            if not all_ui and folder.name == "UI" and p.suffix.lower() in {".upk", ".gfx", ".swf"}:
                continue
            if p.resolve() not in seen:
                seen.add(p.resolve())
                yield p


def digest(path: Path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for part in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(part)
    return h.hexdigest()


def find_bytes(data, needle: bytes, cap: int):
    offset = 0
    found = []
    while len(found) <= cap:
        pos = data.find(needle, offset)
        if pos < 0:
            return found, False
        found.append(pos)
        offset = pos + len(needle)
    return found[:cap], True


def scan_path(root: Path, path: Path):
    relative = path.relative_to(root).as_posix()
    size = path.stat().st_size
    row = {"target_file": relative, "size": size}
    if size > MAX_SIZE or size < 1:
        row.update({"status": "skipped_size"})
        return row
    with path.open("rb") as f:
        if f.read(4) == b"\xf4" * 4:
            row.update({"status": "encrypted_f4_unscanned"})
            return row
        f.seek(0)
        with mmap.mmap(f.fileno(), length=0, access=mmap.ACCESS_READ) as mm:
            hits = []
            overflow = False
            diagnostic_overflow = False
            for source in sorted(TRANSLATIONS, key=lambda t: (-len(t), t)):
                for encoding in ENCODINGS:
                    needle = source.encode(encoding)
                    locs, truncated = find_bytes(mm, needle, MAX_HITS_PER_PHRASE)
                    if source in GENERIC:
                        diagnostic_overflow |= truncated
                    else:
                        overflow |= truncated
                    for offset in locs:
                        # Context avoids dumping unrelated application data.
                        left, right = mm[max(0, offset - 8):offset], mm[offset + len(needle):offset + len(needle) + 8]
                        hits.append({"source": source, "translation": TRANSLATIONS[source],
                                     "encoding": encoding, "offset": offset, "length": len(needle),
                                     "before_hex": bytes(left).hex(), "after_hex": bytes(right).hex(),
                                     "strong_anchor": source in ANCHORS,
                                     "generic": source in GENERIC})
            for source in ASCII_DIAGNOSTICS:
                locs, truncated = find_bytes(mm, source.encode("ascii"), 50)
                diagnostic_overflow |= truncated
                for offset in locs:
                    hits.append({"source": source, "encoding": "ascii", "offset": offset,
                                 "length": len(source), "diagnostic_only": True,
                                 "surrounding_ascii": bytes(mm[max(0, offset - 48):offset + 90]).decode("ascii", errors="replace")})
            if hits:
                row.update({"status": "hits", "sha256": digest(path),
                            "matches_truncated": overflow,
                            "generic_or_ascii_diagnostics_truncated": diagnostic_overflow,
                            "hits": sorted(hits, key=lambda x: (x["offset"], -x["length"], x.get("encoding", "")))})
            else:
                row.update({"status": "no_matches"})
    return row


def run(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--game-dir", required=True, type=Path)
    p.add_argument("--output", type=Path, default=Path("NZQQ_Clan_Source_Scan_v93.json"))
    p.add_argument("--all-ui", action="store_true", help="include all nested UI UPK/GFX files (slower)")
    args = p.parse_args(argv)
    root = args.game_dir.expanduser().resolve()
    if not root.is_dir():
        p.error("game directory not found: " + str(root))
    files, counts = [], {"checked": 0, "hit_files": 0, "f4_unscanned": 0, "skipped": 0}
    for path in iter_targets(root, args.all_ui):
        try:
            row = scan_path(root, path)
        except (OSError, ValueError) as error:
            row = {"target_file": path.relative_to(root).as_posix(), "status": "error", "error": str(error)}
        counts["checked"] += 1
        state = row["status"]
        if state == "hits":
            files.append(row)
            counts["hit_files"] += 1
            anchors = len({h["source"] for h in row["hits"] if h.get("strong_anchor") and h["encoding"] == "utf-8"})
            print("FOUND", row["target_file"], "hits", len(row["hits"]), "unique UTF8 anchors", anchors)
        elif state == "encrypted_f4_unscanned":
            counts["f4_unscanned"] += 1
        elif state in {"error", "skipped_size"}:
            counts["skipped"] += 1
            files.append(row)
    report = {"schema_version": 1, "version": VERSION, "tool": "nzqq_clan_source_scan_v93",
              "root": str(root), "read_only": True, "game_files_modified": False,
              "counts": counts, "files": files,
              "limits": ["F4 configuration ciphertext not decrypted", "UPK/GFX embedded compressed strings not extracted",
                         "Raw matches may also appear inside unrelated movies; the patcher demands Clan-specific clusters",
                         "Screen clipping does not prove the full English source text is broken"]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("CLAN SOURCE v93", counts, "REPORT", args.output.resolve())
    print("No game files changed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
