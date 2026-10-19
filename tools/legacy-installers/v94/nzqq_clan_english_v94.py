#!/usr/bin/env python3
"""NZQQ v94 conservative Clan-only UTF-8 patcher. Python 3.12, no installs.

Two-stage workflow:
  py -3.12 nzqq_clan_source_scan_v93.py --game-dir "D:\\WeGame\\逆战(30)\\TGame"
  py -3.12 nzqq_clan_english_v94.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --scan-report NZQQ_Clan_Source_Scan_v93.json --plan
  py -3.12 nzqq_clan_english_v94.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --scan-report NZQQ_Clan_Source_Scan_v93.json --apply

The installer patches ONLY UTF8 plain text within strongly anchored Clan
clusters, with exact package SHA256 preflight, fixed byte lengths, immediate
postverification and a small original-bytes rollback journal. Not all labels
in a screenshot are guaranteed to be raw UTF8 or located in the same movie.
In particular clipped English labels require an actual movie layout fix and
are deliberately excluded. This tool does not touch gameplay/server logic.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

from nzqq_clan_source_scan_v93 import TRANSLATIONS, ANCHORS, GENERIC

VERSION = 94
STRONG_DISTINCT_REQUIRED = 4
CLUSTER_GAP = 96 * 1024
CLUSTER_MAX_SPAN = 240 * 1024
MARGIN = 22 * 1024
CHUNK = 4 * 1024 * 1024


def sha256_path(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            hasher.update(b)
    return hasher.hexdigest()


def hex_source(hit: dict) -> bytes:
    return str(hit["source"]).encode("utf-8")


def clusters(hits: list[dict]):
    strong = sorted((h for h in hits if h.get("strong_anchor") and h.get("encoding") == "utf-8"), key=lambda h: h["offset"])
    groups = []
    group = []
    for h in strong:
        if group and (h["offset"] - group[-1]["offset"] > CLUSTER_GAP or h["offset"] - group[0]["offset"] > CLUSTER_MAX_SPAN):
            groups.append(group)
            group = []
        group.append(h)
    if group:
        groups.append(group)
    return [g for g in groups if len({h["source"] for h in g}) >= STRONG_DISTINCT_REQUIRED]


def build_ops(entry: dict):
    hits = entry.get("hits", [])
    groups = clusters(hits)
    scopes = [(max(0, g[0]["offset"] - MARGIN),
               min(entry["size"], g[-1]["offset"] + len(g[-1]["source"].encode("utf-8")) + MARGIN),
               sorted({h["source"] for h in g})) for g in groups]
    if entry.get("matches_truncated"):
        return [], scopes, ["scanner matches truncated: refusing the entire package"]
    eligible = []
    skipped = []
    for h in hits:
        if h.get("encoding") != "utf-8" or h.get("diagnostic_only"):
            continue
        source = h["source"]
        if source not in TRANSLATIONS:
            continue
        pos = int(h["offset"])
        if not any(start <= pos < end for start, end, _ in scopes):
            continue
        # '战队' appears inside many longer unrelated phrases. Never globally
        # replace an arbitrary substring with an English fragment.
        if source == "战队":
            skipped.append({"source": source, "offset": pos, "reason": "generic embedded fragment; unsafe"})
            continue
        before = hex_source(h)
        after = TRANSLATIONS[source].encode("utf-8")
        if len(after) > len(before):
            skipped.append({"source": source, "offset": pos, "reason": "English replacement exceeds original bytes"})
            continue
        if pos + len(before) > entry["size"]:
            continue
        op = {"offset": pos, "source": source, "translation": TRANSLATIONS[source],
              "before_hex": before.hex(), "after_hex": (after + b" " * (len(before) - len(after))).hex(),
              "length": len(before)}
        eligible.append(op)
    # Prefer longer matches, avoid a short term replacing a subsection of an
    # already selected string. This also protects neighboring Chinese text.
    chosen = []
    for op in sorted(eligible, key=lambda a: (-a["length"], a["offset"])):
        if any(op["offset"] < x["offset"] + x["length"] and x["offset"] < op["offset"] + op["length"] for x in chosen):
            skipped.append({"source": op["source"], "offset": op["offset"], "reason": "overlapping longer source"})
            continue
        chosen.append(op)
    return sorted(chosen, key=lambda x: x["offset"]), scopes, skipped


def load_plan(scan_report: Path, root: Path):
    scan = json.loads(scan_report.read_text(encoding="utf-8"))
    if scan.get("version") != 93 or scan.get("tool") != "nzqq_clan_source_scan_v93" or not scan.get("read_only"):
        raise ValueError("Not a v93 Clan source-scan report")
    if Path(scan["root"]).resolve() != root:
        raise ValueError("Scan report belongs to a different game directory")
    plans = []
    for file in scan.get("files", []):
        if file.get("status") != "hits":
            continue
        ops, scopes, skipped = build_ops(file)
        plans.append({"target_file": file["target_file"], "size": file["size"],
                      "source_sha256": file["sha256"], "operations": ops,
                      "anchored_clusters": [{"start": a, "end": b, "anchor_labels": labels} for a,b,labels in scopes],
                      "skipped": skipped})
    return plans


def safe_target(root: Path, rel: str) -> Path:
    if Path(rel).is_absolute() or ":" in rel or "\\" in rel or ".." in Path(rel).parts:
        raise ValueError("unsafe path from scan report: " + rel)
    p = (root / rel).resolve()
    p.relative_to(root)
    return p


def validate_original(root: Path, plan: dict):
    p = safe_target(root, plan["target_file"])
    if not p.is_file() or p.stat().st_size != plan["size"]:
        raise ValueError("missing/wrong-size file: " + str(p))
    if sha256_path(p) != plan["source_sha256"]:
        raise ValueError("package SHA256 differs since scan; run v93 again: " + str(p))
    with p.open("rb") as f:
        for op in plan["operations"]:
            f.seek(op["offset"])
            expected = bytes.fromhex(op["before_hex"])
            if f.read(len(expected)) != expected:
                raise ValueError("source string differs at offset " + str(op["offset"]))
    return p


def virtual_hash(path: Path, ops: list[dict], rollback: bool = False, mixed: bool = False):
    """SHA256 of a file as though all slots were restored to original bytes.

    If mixed=True, tolerate only completely original or completely patched
    individual slots and verify the remaining file contents as well.
    """
    hasher = hashlib.sha256()
    offset = 0
    with path.open("rb") as f:
        for op in ops:
            remaining = op["offset"] - offset
            if remaining < 0:
                raise ValueError("overlapping patch entries")
            while remaining:
                part = f.read(min(remaining, CHUNK))
                if not part:
                    raise ValueError("truncated package")
                hasher.update(part)
                remaining -= len(part)
            before, after = bytes.fromhex(op["before_hex"]), bytes.fromhex(op["after_hex"])
            actual = f.read(len(before))
            if mixed:
                if actual not in (before, after):
                    raise ValueError("unknown bytes inside Clan patch slot")
                hasher.update(before)
            elif rollback:
                if actual != after:
                    raise ValueError("patch bytes changed since installation")
                hasher.update(before)
            else:
                if actual != before:
                    raise ValueError("source bytes changed since scan")
                hasher.update(after)
            offset = op["offset"] + len(before)
        for part in iter(lambda: f.read(CHUNK), b""):
            hasher.update(part)
    return hasher.hexdigest()


def mutate(path: Path, ops: list[dict], restore: bool = False, mixed: bool = False):
    changed = []
    try:
        with path.open("r+b", buffering=0) as f:
            for op in ops:
                before = bytes.fromhex(op["before_hex"])
                after = bytes.fromhex(op["after_hex"])
                want, value = (after, before) if restore else (before, after)
                f.seek(op["offset"])
                actual = f.read(len(before))
                if restore and mixed and actual == before:
                    continue
                if actual != want:
                    raise ValueError("unrecognized byte region at " + str(op["offset"]))
                f.seek(op["offset"])
                f.write(value)
                changed.append((op["offset"], actual))
            f.flush()
            os.fsync(f.fileno())
    except BaseException:
        with path.open("r+b", buffering=0) as f:
            for pos, original in reversed(changed):
                f.seek(pos)
                f.write(original)
            f.flush()
            os.fsync(f.fileno())
        raise


def write_atomic(path: Path, obj: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".writing")
    with temp.open("w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    temp.replace(path)


def write_manifests(plan_output: Path, plans: list[dict]):
    """Export machine-readable per-target JSON manifests near the plan file.

    These are populated with offsets *only after* the user's v93 source scan.
    They are not evidence of in-game success until the user tests the result.
    """
    folder = plan_output.parent / "NZQQ_Clan_v94_Manifests"
    for item in plans:
        relative = Path(item["target_file"])
        dest = folder.joinpath(*relative.parts) / "v94.json"
        obj = {"schema_version": 1, "version": VERSION,
               "target_file": item["target_file"],
               "source_sha256": item["source_sha256"],
               "target_size": item["size"],
               "status": "candidate source-guarded byte edits; in-game unverified",
               "operations": [{"type": "gfx_fixed_utf8", **x} for x in item["operations"]],
               "anchored_clusters": item["anchored_clusters"],
               "skipped": item["skipped"]}
        write_atomic(dest, obj)


def recover(root: Path, receipt: Path):
    journal = json.loads(receipt.read_text(encoding="utf-8"))
    if journal.get("version") != VERSION or Path(journal.get("root", "")).resolve() != root:
        raise ValueError("Invalid or mismatched v94 recovery journal")
    jobs = [p for p in journal["files"] if p.get("operations")]
    for plan in jobs:
        path = safe_target(root, plan["target_file"])
        if not path.is_file() or path.stat().st_size != plan["size"]:
            raise ValueError("restore blocked, size mismatch: " + str(path))
        if virtual_hash(path, plan["operations"], mixed=True) != plan["source_sha256"]:
            raise ValueError("restore blocked, unknown modifications: " + str(path))
    for plan in jobs:
        path = safe_target(root, plan["target_file"])
        mutate(path, plan["operations"], restore=True, mixed=True)
        if sha256_path(path) != plan["source_sha256"]:
            raise ValueError("restore checksum failed: " + str(path))
        print("RESTORED", plan["target_file"])
    journal["status"] = "restored"
    write_atomic(receipt, journal)
    return 0


def run(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--game-dir", type=Path, required=True)
    p.add_argument("--scan-report", type=Path, default=Path("NZQQ_Clan_Source_Scan_v93.json"))
    p.add_argument("--plan-output", type=Path, default=Path("NZQQ_Clan_v94_Plan.json"))
    p.add_argument("--receipt", type=Path, default=Path("NZQQ_Clan_v94_Recovery.json"))
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--plan", action="store_true", help="read-only plan, default")
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--restore", action="store_true")
    args = p.parse_args(argv)
    root = args.game_dir.resolve()
    if not root.is_dir():
        p.error("game root does not exist")
    try:
        if args.restore:
            if not args.receipt.is_file():
                raise ValueError("recovery journal not found: " + str(args.receipt))
            return recover(root, args.receipt)
        plans = load_plan(args.scan_report, root)
        active = [pl for pl in plans if pl["operations"]]
        summary = {"version": VERSION, "root": str(root), "mode": "source_verified_planning",
                   "files_with_matches": len(plans), "files_with_qualifying_clan_clusters": len(active),
                   "proposed_operations": sum(len(pl["operations"]) for pl in active),
                   "notes": ["Only verified same-byte-length UTF-8 changes are proposed",
                             "Clipped English and dynamically generated labels are not fixed by this patch",
                             "If no four distinct anchors cluster together, no patch is attempted"],
                   "files": plans}
        write_atomic(args.plan_output, summary)
        write_manifests(args.plan_output, plans)
        print("CLAN v94 PLAN", "eligible files", len(active), "operations", summary["proposed_operations"])
        print("PLAN", args.plan_output.resolve())
        for plan in plans:
            print(" ", plan["target_file"], "clusters", len(plan["anchored_clusters"]), "planned", len(plan["operations"]))
        if not args.apply:
            return 0
        if not active:
            print("NO SAFE CLAN CLUSTERS FOUND: no game files modified. Upload the v93 scan report.")
            return 2
        if args.receipt.is_file():
            old = json.loads(args.receipt.read_text(encoding="utf-8"))
            if old.get("status") != "restored":
                raise ValueError("recovery journal already exists; inspect or --restore it first")
        paths = [(validate_original(root, pl), pl) for pl in active]
        receipt = {"version": VERSION, "root": str(root), "status": "prepared", "files": active,
                   "note": "Small original-bytes journal. Do not discard until installation is fully verified."}
        write_atomic(args.receipt, receipt)
        completed = []
        try:
            for path, pl in paths:
                expected_after = virtual_hash(path, pl["operations"])
                mutate(path, pl["operations"])
                completed.append((path, pl))
                if sha256_path(path) != expected_after:
                    raise ValueError("post-patch SHA mismatch: " + str(path))
                print("PATCHED", pl["target_file"], "operations", len(pl["operations"]))
        except BaseException:
            for path, pl in reversed(completed):
                try:
                    mutate(path, pl["operations"], restore=True)
                except Exception as err:
                    print("ROLLBACK ERROR", path, err, file=sys.stderr)
            receipt["status"] = "failed; use --restore for interrupted installs"
            write_atomic(args.receipt, receipt)
            raise
        receipt["status"] = "applied"
        write_atomic(args.receipt, receipt)
        print("APPLIED safely. Use --restore with this journal to revert:", args.receipt.resolve())
        return 0
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as error:
        print("BLOCKED:", error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(run())
