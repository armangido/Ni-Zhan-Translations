"""Translate the bracketed chat channel tags in Config/DefaultUI.ini.

    [UTGame.TGOnlineChatManager]
    .ChatTypes=[...]
    .ChatTypeInfoArray=(Channel=..., ..., ChannelName="[...]", ...)

Only the tag itself changes, and only for tags listed in overrides/chat-tags.json.
"""
import json
import re
from pathlib import Path

FILE = "Config/DefaultUI.ini"
SECTION = "UTGame.TGOnlineChatManager"
TABLE = Path(__file__).resolve().parents[2] / "overrides" / "chat-tags.json"
LINE = re.compile(r'^(\.ChatTypes=|\.ChatTypeInfoArray=\(.*?\bChannelName=")(\[[^\]\r\n"]+\])')
HEADER = re.compile(r"^\s*\[([^\]=]+)\]\s*$")


def tags():
    return json.loads(TABLE.read_text("utf-8"))["tags"]


def replace(rel, text, table=None):
    """-> (new text, number of tags changed)."""
    if rel != FILE:
        return text, 0
    table = tags() if table is None else table
    lines = text.splitlines(keepends=True)
    section, changed = "", 0
    for i, line in enumerate(lines):
        header = HEADER.match(line)
        if header:
            section = header[1]
            continue
        found = LINE.match(line) if section == SECTION else None
        if found and found[2] in table:
            lines[i] = line[:found.start(2)] + table[found[2]] + line[found.end(2):]
            changed += 1
    return "".join(lines), changed
