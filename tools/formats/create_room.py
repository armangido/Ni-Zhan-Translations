"""v155 room captions backed by parallel numeric or enum arrays."""
import hashlib
import json
from pathlib import Path
import re

from . import ini

ENGINE = "Config/DefaultEngine.ini"
COMMON = "Config/DefaultCommonDataLibrary.ini"

DIFFICULTIES = {
    "简单": "Easy", "普通": "Normal", "困难": "Hard", "英雄": "Hero",
    "高级英雄": "Hero+", "炼狱": "Purgatory", "艳后的宝藏": "Queen Loot",
    "法老的宝藏": "Pharaoh Loot", "秘境": "Realm", "纷争": "Feud",
    "时光猎场": "Time Hunt", "永恒的宝藏": "Eternal",
    **{f"深渊难度{i}": f"Abyss {i}" for i in range(1, 11)},
    **{f"无尽深渊{i}": f"Endless {i}" for i in range(1, 21)},
}

CAPTIONS = {
    (ENGINE, "UTGame.TGOnlineLogic", "TGPlayerCountMappings", "PlayerCounts"):
        {f"{i}人": str(i) for i in (*range(2, 33, 2), 250)},
    # New Room spectator-count dropdown, same "N人" captions.
    (ENGINE, "UTGame.TGOnlineLogic", "TGObserverCountMappings", "PlayerCounts"):
        {f"{i}人": str(i) for i in range(2, 15, 2)},
    (ENGINE, "UTGame.TGOnlineLogic", "TGPVESubModeTypeMappings", "SubModeTypeNames"):
        DIFFICULTIES,
    (COMMON, "UTGame.TGOnlineLocalPlayerData", "TGMatchWorldMappings", "ModeTypeNameArray"):
        {"竞技模式": "PvP", "闯关模式": "PvE", "对抗模式": "Versus"},
}
# Further caption arrays live in data files, which hold their text: the Create Room lists in
# overrides/create-room-captions.json and the Depot tabs in overrides/depot-captions.json.
OVERRIDES = Path(__file__).resolve().parents[2] / "overrides"
CAPTION_FILE = OVERRIDES / "create-room-captions.json"
CAPTION_FILES = (CAPTION_FILE, OVERRIDES / "depot-captions.json")
for _file in CAPTION_FILES:
    for _row in json.loads(_file.read_text(encoding="utf-8")):
        _scope = (_row["file"], _row["section"], _row["key"], _row["field"])
        if _scope in CAPTIONS or not isinstance(_row["labels"], dict):
            raise ValueError("invalid caption row in " + _file.name)
        CAPTIONS[_scope] = dict(_row["labels"])

QUOTED = r'"[^"\\\r\n]*"'
LIST = rf"{QUOTED}(?:[ \t]*,[ \t]*{QUOTED})*"


def caption_lists(rel, text):
    """Yield the configured string spans and their translations, in order."""
    selectors = {(section, key): (field, mapping)
                 for (file, section, key, field), mapping in CAPTIONS.items()
                 if file == rel}
    if not selectors:
        return
    section = ""
    for index, line in enumerate(text.splitlines()):
        header = ini.SECTION.fullmatch(line)
        if header:
            section = header[1]
            continue
        entry = ini.ENTRY.fullmatch(line)
        if not entry or not entry[2].startswith("("):
            continue
        key = entry[1].split("=", 1)[0].strip()
        if (section, key) not in selectors:
            continue
        field, mapping = selectors[section, key]
        value = entry[2]
        matches = list(re.finditer(rf"[(,][ \t]*{field}[ \t]*=[ \t]*\([ \t]*({LIST})[ \t]*\)", value))
        if len(matches) != 1:
            continue
        found = matches[0]
        for item in re.finditer(QUOTED, found[1]):
            source = item[0][1:-1]
            target = mapping.get(source)
            start = entry.start(2) + found.start(1) + item.start() + 1
            yield index, key, field, start, start + len(source), source, target


# Score requirements for the Hero+ and Purgatory rooms, matched by their whole Chinese text.  The general check
# wants the same digits on both sides, and 40万 becomes 400,000, so these are admitted here.
SCORE_FILE = OVERRIDES / "room-score-tips.json"
SCORE_LINE = re.compile(r"([ \t]*[\w.\[\]]+[ \t]*=[ \t]*)(.*?)([ \t]*)")


def score_tips(rel, text):
    """-> (text, count): the Localization lines listed in room-score-tips.json, translated."""
    if not rel.startswith("Localization/CHT/"):
        return text, 0
    table = json.loads(SCORE_FILE.read_text(encoding="utf-8"))
    lines, count = text.splitlines(keepends=True), 0
    for i, line in enumerate(lines):
        body = line.rstrip("\r\n")
        found = SCORE_LINE.fullmatch(body)
        if found and found[2] in table:
            lines[i] = found[1] + table[found[2]] + found[3] + line[len(body):]
            count += 1
    return "".join(lines), count


def replace(rel, text):
    text, scored = score_tips(rel, text)
    text, count = captions(rel, text)
    return text, scored + count


def captions(rel, text):
    if rel == HELP_FILE:
        table = help_translations()
        edits = [(i, start, end, table[key]["english"])
                 for i, key, start, end, source in help_spans(text)
                 if key in table and table[key]["source_sha256"] == hashlib.sha256(source.encode()).hexdigest()
                 and ini.valid(source, table[key]["english"])]
    else:
        edits = [(i, start, end, target)
                 for i, _, _, start, end, source, target in caption_lists(rel, text)
                 if target is not None and ini.valid(source, target)]
    if not edits:
        return text, 0
    lines = text.splitlines(keepends=True)
    for i, start, end, target in reversed(edits):
        lines[i] = lines[i][:start] + target + lines[i][end:]
    return "".join(lines), len(edits)


HELP_FILE = "Localization/CHT/UTGameUI.cht"
HELP_SECTION = "TGMatchTypeIntructions"
# Mode help (\d+Type), the default room name each mode fills in (\d+DefaultName) and the PvP
# sub-type names the New Room dialog lists (\d+PVPSubModeName). These keys start with a digit,
# so the generic INI reader skips them.
HELP_KEYS = {
    HELP_SECTION: r"\d+Type|\d+DefaultName|ContainedType[12]",
    "TGRoomTips": r"\d+PVPSubModeName",
}
HELP_KEY = "|".join(HELP_KEYS.values())
HELP_ENTRIES = {section: re.compile(rf"[ \t]*({key})[ \t]*=[ \t]*(.+?)[ \t]*")
                for section, key in HELP_KEYS.items()}


def help_spans(text):
    """Yield numeric mode-ID help, default room-name and sub-type values with formatting whitespace excluded."""
    section = ""
    for index, line in enumerate(text.splitlines()):
        header = ini.SECTION.fullmatch(line)
        if header:
            section = header[1]
        elif section in HELP_ENTRIES:
            entry = HELP_ENTRIES[section].fullmatch(line)
            if entry:
                yield index, entry[1], entry.start(2), entry.end(2), entry[2]



def help_translations():
    path = Path(__file__).resolve().parents[2] / "overrides/create-room-help.json"
    table = json.loads(path.read_text(encoding="utf-8"))
    if any(not re.fullmatch(HELP_KEY, key) or not re.fullmatch(r"[0-9a-f]{64}", row["source_sha256"])
           for key, row in table.items()):
        raise ValueError("invalid Create Room help translation")
    return table
