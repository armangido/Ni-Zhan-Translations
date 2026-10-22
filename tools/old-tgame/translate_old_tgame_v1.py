#!/usr/bin/env python3
"""Source-only English translation staging for the old Ni Zhan TGame Win32 client.

Requires Python 3.12 standard library only. This does NOT decrypt/re-encrypt F3
containers. It accepts verified plaintext/decrypted inputs and writes English
plaintext to a separate output tree. Originals are never changed.

Usage:
  py -3.12 tools/old-tgame/translate_old_tgame_v1.py --source-dir decoded --output-dir english
  py -3.12 tools/old-tgame/translate_old_tgame_v1.py --source-dir decoded --scan
  py -3.12 tools/old-tgame/translate_old_tgame_v1.py --source-dir decoded --game-dir TGame --scan
"""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import hashlib
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
MAP_FILE = ROOT / "translations" / "old_tgame_32bit" / "v1.json"
CHINESE = re.compile(r"[\u3400-\u9fff]")
TOKENS = re.compile(r"\{[^{}\r\n]+\}|\$[A-Za-z0-9_]+\$|%[A-Za-z0-9_]+%|%(?:\d+\$)?[-+#0-9.]*[diuoxXfFeEgGcs]|</?[^>\r\n]+>|\\[nr]")
F3 = b"\xF3" * 4


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def decode_source(data: bytes, name: str) -> tuple[str, str]:
    if data.startswith(F3):
        raise ValueError(
            f"{name}: F3 encrypted; supply a separately decoded plaintext copy. "
            "This tool refuses to guess the old build's encryption."
        )
    for codec in ("utf-8-sig", "gb18030"):
        try:
            value = data.decode(codec)
            if value.encode(codec) == data:
                return value, codec
        except UnicodeError:
            pass
    raise ValueError(f"{name}: unable to losslessly decode source")


def translate_value(value: str, key: str, buttons: dict, values: dict) -> str | None:
    if key == "ButtonsNameArray" and "." in value:
        prefix, old = value.rsplit(".", 1)
        new = buttons.get(old)
        if new is not None:
            return prefix + "." + new
    return values.get(value)


def translate_text(text: str, mapping: dict, file_name: str) -> tuple[str, list[dict]]:
    buttons = mapping["button_suffixes"]
    values = mapping["exact_localization_values"]
    changes: list[dict] = []
    lines = []
    section = ""
    for line_number, original in enumerate(text.splitlines(keepends=True), 1):
        line = original.rstrip("\r\n")
        end = original[len(line):]
        stripped = line.lstrip()
        if stripped.startswith("[") and stripped.endswith("]"):
            section = stripped
        if not stripped or stripped.startswith((";", "#", "//")) or "=" not in line:
            lines.append(original)
            continue
        left, delimiter, right = line.partition("=")
        key = left.strip().lstrip(".")
        if not key or key.startswith((";", "#")):
            lines.append(original)
            continue

        pre = right[:len(right) - len(right.lstrip())]
        stripped_right = right.strip()
        quoted = stripped_right.startswith('"')
        if quoted:
            # Protect quoted values even if a source line contains an inline comment.
            end_quote = stripped_right.rfind('"')
            if end_quote <= 0:
                lines.append(original)
                continue
            raw_value = stripped_right[1:end_quote]
            tail = stripped_right[end_quote + 1:]
            replacement = translate_value(raw_value, key, buttons, values)
            if replacement is None:
                lines.append(original)
                continue
            new_right = pre + '"' + replacement + '"' + tail + right[len(right.rstrip()):]
        else:
            # Only complete, unquoted values are translated. Never rewrite IDs,
            # numerical values, key names, or arbitrary substrings.
            raw_value = stripped_right
            replacement = translate_value(raw_value, key, buttons, values)
            if replacement is None:
                lines.append(original)
                continue
            new_right = pre + replacement + right[len(right.rstrip()):]

        if Counter(TOKENS.findall(raw_value)) != Counter(TOKENS.findall(replacement)):
            raise ValueError(
                f"{file_name}:{line_number}: placeholder or markup mismatch: "
                f"{raw_value!r} -> {replacement!r}"
            )
        if not CHINESE.search(raw_value):
            lines.append(original)
            continue
        lines.append(left + delimiter + new_right + end)
        changes.append({
            "file": file_name, "line": line_number, "section": section,
            "key": key, "before": raw_value, "after": replacement
        })
    return "".join(lines), changes


def source_path(source_dir: Path, target: str) -> Path:
    path = source_dir / target
    if path.is_file():
        return path
    # Allow individual exported snapshots such as TGMatchUI.cht.decoded.txt
    fallback = source_dir / (Path(target).name + ".decoded.txt")
    if fallback.is_file():
        return fallback
    raise FileNotFoundError(f"Missing decoded source: {target}")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-dir", type=Path, required=True,
                   help="Root of already decrypted Config/ and Localization/ files")
    p.add_argument("--output-dir", type=Path,
                   help="Separate destination for translated PLAINTEXT, not live client")
    p.add_argument("--game-dir", type=Path,
                   help="Optional actual TGame directory: verify original encrypted hashes")
    p.add_argument("--scan", action="store_true", help="Read-only analysis; no files written")
    p.add_argument("--allow-missing", action="store_true",
                   help="Skip unavailable source files (for a smaller source selection)")
    a = p.parse_args()
    if not a.scan and a.output_dir is None:
        p.error("choose --scan or provide --output-dir")
    if a.output_dir and a.source_dir.resolve() == a.output_dir.resolve():
        p.error("source and output directories must differ")
    if a.game_dir and a.output_dir:
        try:
            if a.output_dir.resolve().is_relative_to(a.game_dir.resolve()):
                p.error("output directory must not be inside the live game")
        except AttributeError:
            pass

    mapping = json.loads(MAP_FILE.read_text(encoding="utf-8"))
    changes = []
    written = []
    for target in mapping["files"]:
        if a.game_dir:
            actual = a.game_dir / target
            if not actual.is_file():
                raise FileNotFoundError(f"Missing original game file: {actual}")
            got = sha256(actual.read_bytes())
            want = mapping["original_files_sha256"][target]
            if got != want:
                raise ValueError(f"{actual}: unexpected SHA256 {got}; expected {want}")
        try:
            src = source_path(a.source_dir, target)
        except FileNotFoundError:
            if a.allow_missing:
                print(f"SKIP {target} (missing decoded source)")
                continue
            raise
        raw = src.read_bytes()
        source, codec = decode_source(raw, target)
        result, occurrences = translate_text(source, mapping, target)
        print(f"{target}: {len(occurrences)} English substitutions; {codec}")
        if result == source:
            continue
        restored = result.encode(codec)
        if restored.decode(codec) != result:
            raise ValueError(f"{target}: encoding round-trip failed")
        changes.extend(occurrences)
        if not a.scan:
            path = a.output_dir / target
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists():
                raise FileExistsError(f"Refusing to overwrite output: {path}")
            with path.open("xb") as handle:
                handle.write(restored)
            written.append(str(path))

    print(f"Total translated occurrences: {len(changes)}")
    if not a.scan:
        report = a.output_dir / "old_tgame_v1_report.json"
        if report.exists():
            raise FileExistsError(f"Refusing to overwrite report: {report}")
        report.write_text(json.dumps({
            "version": mapping["version"], "translations": len(changes),
            "files": written, "edits": changes,
            "warning": "Plaintext staging only. Not installable into F3 encrypted game."
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("Report:", report)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, FileNotFoundError, FileExistsError, UnicodeError) as exc:
        print("ERROR:", exc, file=sys.stderr)
        sys.exit(1)
