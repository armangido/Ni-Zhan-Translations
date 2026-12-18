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


def replace(rel, text):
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
# Mode help (\d+Type) and the default room name each mode fills in (\d+DefaultName). These
# keys start with a digit, so the generic INI reader skips them.
HELP_KEY = r"\d+Type|\d+DefaultName|ContainedType[12]"
HELP_ENTRY = re.compile(rf"[ \t]*({HELP_KEY})[ \t]*=[ \t]*(.+?)[ \t]*")


def help_spans(text):
    """Yield numeric mode-ID help and default room-name values with formatting whitespace excluded."""
    section = ""
    for index, line in enumerate(text.splitlines()):
        header = ini.SECTION.fullmatch(line)
        if header:
            section = header[1]
        elif section == HELP_SECTION:
            entry = HELP_ENTRY.fullmatch(line)
            if entry:
                yield index, entry[1], entry.start(2), entry.end(2), entry[2]



def help_translations():
    path = Path(__file__).resolve().parents[2] / "overrides/create-room-help.json"
    table = json.loads(path.read_text(encoding="utf-8"))
    if any(not re.fullmatch(HELP_KEY, key) or not re.fullmatch(r"[0-9a-f]{64}", row["source_sha256"])
           for key, row in table.items()):
        raise ValueError("invalid Create Room help translation")
    return table
