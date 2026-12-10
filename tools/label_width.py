"""Audit v155 translations with a deterministic, font-independent width estimate."""
import argparse
import json
from dataclasses import dataclass
import re
import unicodedata
from pathlib import Path

import nzqq_tr as tr
import ui_install as ui
from formats import ini

HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U000323af]")
SENTENCE_PUNCTUATION = re.compile(r"[。，！？：；!?;:]")
NARROW = frozenset(" il.,'!|")


def width_units(text):
    """Return hundredths of an em. Format tokens have no intrinsic width."""
    units = 0
    for char in ini.TOKEN.sub("", text):
        if unicodedata.combining(char):
            continue
        if unicodedata.east_asian_width(char) in ("W", "F"):
            units += 100
        elif char in NARROW or char.isspace():
            units += 28
        elif char.isupper() or char.isdecimal():
            units += 62
        else:
            units += 52
    return units


def is_label(source, explicit=()):
    if source.strip() in explicit:
        return True
    return (0 < len(HAN.findall(source)) <= 8
            and not SENTENCE_PUNCTUATION.search(source)
            and not ini.TOKEN.search(source)
            and "\n" not in source and "\r" not in source)


@dataclass(frozen=True)
class Label:
    surface: str
    source: str
    english: str
    used_in: tuple

    @property
    def over_budget(self):
        return width_units(self.english) * 100 > width_units(self.source) * 110

    def report_row(self):
        return dict(surface=self.surface, source=self.source, english=self.english,
                    source_em=width_units(self.source) / 100,
                    english_em=width_units(self.english) / 100,
                    budget_em=width_units(self.source) * 110 / 10000,
                    used_in=list(self.used_in))


def catalog_labels(explicit):
    """Use the same glossary and binding data as the player F4 stage."""
    for path in sorted((tr.ROOT / "glossary").glob("*.json")):
        for source, english in tr.load(path).items():
            if is_label(source, explicit) and ini.valid(source, english):
                yield Label("f4", source, english, (path.relative_to(tr.ROOT).as_posix(),))
    for row in tr.load(tr.ROOT / "overrides/bindings.json"):
        source, english = row["source"], row["english"]
        if is_label(source, explicit) and ini.valid(source, english):
            location = "{file}:[{section}].{key}#{occurrence}".format(**row)
            yield Label("f4", source, english, (location,))


def gfx_labels(rows, explicit):
    """Group repeated occurrences of a caption by source and current English."""
    grouped = {}
    tables = (("ui-short.json", ui.short_overrides()),
              ("ui-labelid.json", ui.labelid_overrides()),
              ("ui-gfx.json", ui.gfx_overrides()))
    for row in rows:
        source = row["source"]
        if is_label(source, explicit):
            location = f"{row['package']}:{row['movie']}"
            english = row["english"]
            # The existing manifest report strips surrounding whitespace.
            for _, table in tables:
                if source in table and table[source].strip() == english:
                    english = table[source]
                    break
            grouped.setdefault((source, english), set()).add(location)
    for source in sorted(explicit):
        for filename, table in tables:
            if source in table:
                grouped.setdefault((source, table[source]), set()).add("overrides/" + filename)
    for (source, english), locations in sorted(grouped.items()):
        yield Label("gfx", source, english, tuple(sorted(locations)))


def allowances():
    return tr.load(tr.ROOT / "overrides/label-width-allow.json")


def is_allowed(label, allowed):
    entry = allowed.get(label.source)
    return bool(entry and entry["reason"].strip() and entry["english"] == label.english)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-dir", type=Path, required=True,
                        help="read-only v155 TGame directory with original packages")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--check", action="store_true",
                        help="return failure if any unapproved overflow remains")
    parser.add_argument("--update-existing", action="store_true",
                        help="refresh an existing debt report; refuse new unapproved pairs or locations")
    args = parser.parse_args()
    manifest, rows = ui.build_manifest(args.game_dir.resolve(), "v155")
    pinned = tr.load(ui.manifest_path("v155"))["files"]
    identity = lambda files: {k: (v["sha256"], v["size"]) for k, v in files.items()}
    if identity(manifest["files"]) != identity(pinned):
        parser.error("UI scan does not match the v155 package manifest")
    explicit = ui.short_overrides().keys() | ui.labelid_overrides().keys()
    labels = [*gfx_labels(rows, explicit), *catalog_labels(explicit)]
    allowed = allowances()
    overflow = [label for label in labels if label.over_budget and not is_allowed(label, allowed)]
    rows = [label.report_row() for label in overflow]
    if args.update_existing:
        previous = tr.load(args.output)
        known = {(r["surface"], r["source"], r["english"], location)
                 for r in previous["remaining_overflow"] for location in r["used_in"]}
        added = [r for r in rows if any(
            (r["surface"], r["source"], r["english"], location) not in known
            for location in r["used_in"])]
        if added:
            parser.error(f"{len(added)} new unapproved overflows; shorten or add exact justified allowances: {added[:10]}")
        row_key = lambda row: (row["surface"], row["source"], row["english"], tuple(row["used_in"]))
        order = {row_key(row): index for index, row in enumerate(previous["remaining_overflow"])}
        rows.sort(key=lambda row: order.get(row_key(row), len(order)))
        previous["remaining_overflow"] = rows
        previous["allow_listed"] = [label.report_row() | {"reason": allowed[label.source]["reason"]}
                                    for label in labels if label.over_budget and is_allowed(label, allowed)]
        previous["summary"].update(labels_checked_after=len(labels),
                                   remaining_over_budget=len(rows),
                                   allow_listed=len(previous["allow_listed"]))
        previous["generation"] = "tools/label_width.py --update-existing; includes GFX-only overrides"
        # Preserve the established one-record-per-line review format and key order.
        chunks = []
        for key, value in previous.items():
            if isinstance(value, list):
                body = ",\n".join("    " + json.dumps(row, ensure_ascii=False,
                                                      separators=(",", ":")) for row in value)
                chunks.append("  " + json.dumps(key) + ": [\n" + body + "\n  ]")
            else:
                body = json.dumps(value, ensure_ascii=False, indent=2).replace("\n", "\n  ")
                chunks.append("  " + json.dumps(key) + ": " + body)
        args.output.write_text("{\n" + ",\n".join(chunks) + "\n}\n", encoding="utf-8")
    else:
        tr.save(args.output, {"labels_checked": len(labels), "over_budget": rows})
    print(f"{len(labels)} labels checked, {len(overflow)} over budget")
    return int(args.check and bool(overflow))


if __name__ == "__main__":
    raise SystemExit(main())
