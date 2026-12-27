"""Translate the names the other Prep tabs read from struct fields of Config/DefaultUI.ini.

Only a quoted value of a listed field, inside its listed section, that matches a listed source exactly is
changed (overrides/prep-tabs.json)."""
import json
import re
from pathlib import Path

TABLE = Path(__file__).resolve().parents[2] / "overrides" / "prep-tabs.json"
HEADER = re.compile(r"^\s*\[([^\]=]+)\]\s*$")
VALUE = re.compile(r'(?<![\w.])(\w+)(\s*=\s*\(?\s*)"([^"\r\n]*)"')


def table():
    return json.loads(TABLE.read_text("utf-8"))


def replace(rel, text, data=None):
    """-> (new text, number of values changed)."""
    data = table() if data is None else data
    if rel != data["file"]:
        return text, 0
    lines = text.splitlines(keepends=True)
    fields, changed = None, 0

    def english(match):
        nonlocal changed
        new = fields.get(match[1], {}).get(match[3])
        if new is None:
            return match[0]
        changed += 1
        return match[1] + match[2] + '"' + new + '"'

    for i, line in enumerate(lines):
        header = HEADER.match(line)
        if header:
            fields = data["fields"].get(header[1])
        elif fields and not line.lstrip().startswith(";"):
            lines[i] = VALUE.sub(english, line)
    return "".join(lines), changed
