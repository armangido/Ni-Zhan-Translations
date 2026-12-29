"""Exact whole-value replacements for localization lines the simple INI reader refuses.

A few in-match lines cannot go through formats.ini: their quoting is broken in the game's own file
(a value that opens with " and closes with a full-width ” or not at all), or they look like a struct
or array to the reader because they start with "(" or "[" (task status tags, chat horn tags).
Engine.cht's screenshot notice holds "\\\\" folder separators that the English drops, which the reader
refuses to write.
overrides/raw-ini-lines.json lists each one by file, section and key with the exact raw value as it
stands after "=" (surrounding spaces excluded) and the full English raw value that replaces it.

A line is changed only when file, section, key and the raw value all match exactly, so a game update
that rewrites the line leaves it alone. The English must be printable ASCII on one line.
"""
import re

SECTION = re.compile(r"^\s*\[([^\]]+)\]\s*(?:[;#].*)?$")
ENTRY = re.compile(r"^([ \t]*[A-Za-z_][\w.\[\]()+-]*[ \t]*=[ \t]*)(.*?)([ \t]*)$")


def valid(english):
    return bool(english) and all(0x20 <= ord(ch) < 0x7F for ch in english)


def entries(rel, data):
    """data: the loaded overrides/raw-ini-lines.json -> list of entries for one file."""
    return (data or {}).get("files", {}).get(rel, [])


def replace(text, items):
    """-> (new text, number of lines changed)."""
    if not items:
        return text, 0
    want = {}
    for it in items:
        if not valid(it["english"]):
            raise ValueError("raw-ini-lines: English must be printable ASCII: %r" % it["english"])
        want[(it["section"], it["key"])] = (it["source"], it["english"])
    lines = text.splitlines(keepends=True)
    section, changed = "", 0
    for i, line in enumerate(lines):
        body = line.rstrip("\r\n")
        m = SECTION.fullmatch(body)
        if m:
            section = m.group(1)
            continue
        m = ENTRY.fullmatch(body)
        if not m:
            continue
        prefix, val, suffix = m.groups()
        key = prefix.split("=", 1)[0].strip()
        hit = want.get((section, key))
        if hit and val == hit[0]:
            lines[i] = prefix + hit[1] + suffix + line[len(body):]
            changed += 1
    return "".join(lines), changed
