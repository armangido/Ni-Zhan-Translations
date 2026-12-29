"""Translate the New Room mode, sub-type and map lists at their AVM1 display setters."""
import hashlib
import json
import struct
from pathlib import Path

import gfx_writer as gfx
import ui_package
import upk_protected

PATH = "CookedPC/UI/CreateRoom.upk"
# The New Room dialog ships in three packages. The game's lobby preloads TGUI_Movies_NewUI
# (DefaultLobbyPreloadPackages.ini) and the old 1024x768 UI keeps its own copy, so a patch to
# CreateRoom.upk alone leaves the list the player sees in Chinese (owner test 2026-12-18).
PATHS = (PATH, "CookedPC/UI/TGUI_Movies_NewUI.upk", "CookedPC/UI/TGUI_Movies.upk")
# Names come from translations/v155/maps-modes.json, the one map/mode table. The dropdown
# boxes are ~6.5 em wide, so the table's short_labels give wider names a short label for these
# lists; the rest show in full. This file holds no translation text.
# Lookups are keyed by both the Chinese and the table English, because the INI names may
# arrive either way depending on whether an older INI translation is installed.
MODE_TABLE = Path(__file__).resolve().parents[1] / "translations" / "v155" / "maps-modes.json"


def _labels(kind):
    table = json.loads(MODE_TABLE.read_text("utf-8"))
    short = table["short_labels"][kind]
    labels = {}
    for source, english in table[kind].items():
        label = short.get(source, english)
        labels[source] = label
        if english != label:
            labels[english] = label
    return labels


def mode_labels():
    return _labels("modes")


def map_labels():
    return _labels("maps")


LABELS = mode_labels()
MAP_LABELS = map_labels()
SETTER = b"\x8e\x18\x00SetMatchTypeData\x00\x00\x00\x07\x2a\x00"
MAP_SETTER = b"\x8e\x12\x00SetMapData\x00\x00\x00\x07\x2a\x00"
BODY_LENGTH = 341
BODY_SHA256 = "33a4f4199009fe37df85c24af9e47cf57947023fe127fa7b6309a2c145cd7001"
# TGUI_Movies.upk holds the same setters with other constant-pool indexes (same disassembly).
BODY_SHA256S = {BODY_SHA256, "49013fb3c09cd634eb6a71e27635e7c5565674272ffc2a8025726ad9afaa645f"}
MAP_BODY_SHA256S = {"bac04bbb87ed9a7106acbdc77ae3b758aa097774861477ca8a294ea8c7fae7d5",
                    "fbc71bae7ed59995943089ca84ee41438faae74f114190b0953cc10f99738c48"}
# The sub-type list is a plain DefineFunction (v1). Contained modes such as the special and
# one-on-one rooms fill it with the Chinese MatchTypeName of each sub-mode, so it gets the
# same mode lookup (owner screenshot 2026-12-18).
SUB_SETTER = b"\x9b\x18\x00SetSubMatchTypeData\x00\x00\x00"
SUB_BODY_LENGTH = 36
SUB_BODY_SHA256S = {"5f2317ef3e179a18d9e8592f6c4a1f0cba546325693fc7a4033ee0439964a6fd",
                    "a0041581a355e72e1b5ebbdbee4b6b1a8d662c13d6beda4549af846db0c03226"}

GET_VARIABLE = b"\x1c"
SET_VARIABLE = b"\x1d"
DEFINE_LOCAL = b"\x3c"
GET_MEMBER = b"\x4e"
SET_MEMBER = b"\x4f"
LESS = b"\x48"
STRICT_EQUALS = b"\x66"
NOT = b"\x12"
INCREMENT = b"\x50"
CALL_METHOD = b"\x52"
INIT_OBJECT = b"\x43"
TYPE_OF = b"\x44"
INDEX = "nzTranslationIndex"
TABLE = "nzTranslationTable"
VALUE = "nzTranslationValue"
ARRAY = "MatchTypeArray"
MAP_ARRAY = "MapArray"
SUB_ARRAY = "SubTypeArray"
PAIRS_PER_PUSH = 200


def push(*values):
    data = b"".join(b"\x00" + v.encode("utf-8") + b"\x00" if isinstance(v, str)
                    else b"\x07" + struct.pack("<i", v) for v in values)
    return b"\x96" + struct.pack("<H", len(data)) + data


def branch(opcode, distance):
    return struct.pack("<BHh", opcode, 2, distance)


def setter_prefix(array=ARRAY, labels=None):
    """var t = {source: label, ...}; for each i: if t[A[i]] is a string, A[i] = it.

    A is changed in place.  Do not translate a copy made with A.slice(): in the game that left the in-room lists
    showing the renderers' placeholder "textField" for every entry (owner screenshots 2026-12-29)."""
    labels = LABELS if labels is None else labels
    pairs = [value for item in labels.items() for value in item]
    table = push(TABLE)
    for i in range(0, len(pairs), PAIRS_PER_PUSH * 2):
        table += push(*pairs[i:i + PAIRS_PER_PUSH * 2])
    table += push(len(labels)) + INIT_OBJECT + DEFINE_LOCAL + push(INDEX, 0) + DEFINE_LOCAL
    index = push(INDEX) + GET_VARIABLE
    items = push(array) + GET_VARIABLE
    check = index + items + push("length") + GET_MEMBER + LESS + NOT
    lookup = push(VALUE, TABLE) + GET_VARIABLE + items + index + GET_MEMBER + GET_MEMBER + DEFINE_LOCAL
    value = push(VALUE) + GET_VARIABLE
    replace = items + index + value + SET_MEMBER
    test = value + TYPE_OF + push("string") + STRICT_EQUALS + NOT + branch(0x9D, len(replace))
    advance = push(INDEX) + index + INCREMENT + SET_VARIABLE
    body = lookup + test + replace + advance
    # Exit into the original setter, whose relative branch offsets stay intact.
    loop = check + branch(0x9D, len(body) + 5) + body
    return table + loop + branch(0x99, -len(loop) - 5)


def movies(raw):
    for export in upk_protected.parse(raw).exports:
        if export["name"] != "CreateRoom":
            continue
        offset, size = export["offset"], export["size"]
        payload = raw[offset:offset + size]
        for length, start, count in ui_package.find_movies(payload):
            yield export["index"], payload, length, start, count


def setter_tag(movie):
    if movie[:3] != b"GFX" or movie[3] < 7:
        raise ValueError("unsupported Create Room movie")
    # v155 keeps the setter in a top-level DoAction tag.
    hits = [(hdr, start, end, long_form) for code, hdr, start, end, long_form
            in gfx.split_tags(movie, gfx._rect_end(movie, 8) + 4, len(movie))
            if code == 12 and SETTER in movie[start:end]]
    if len(hits) != 1:
        raise ValueError("expected one v155 Create Room setter tag")
    return hits[0]


def extend_setter(payload, prefix, setter=SETTER, hashes=None, body_length=None):
    hashes = BODY_SHA256S if hashes is None else hashes
    body_length = BODY_LENGTH if body_length is None else body_length
    if payload.count(setter) != 1:
        raise ValueError("ambiguous v155 Create Room setter")
    size = payload.index(setter) + len(setter)
    start = size + 2
    end = start + body_length
    length = struct.unpack_from("<H", payload, size)[0]
    if length != body_length or hashlib.sha256(payload[start:end]).hexdigest() not in hashes:
        raise ValueError("unexpected v155 Create Room setter bytecode")
    if length + len(prefix) > 0xFFFF:
        raise ValueError("Create Room setter prefix too large")
    return payload[:size] + struct.pack("<H", length + len(prefix)) + prefix + payload[start:]


def top_level_functions(code):
    """Offsets of top-level DefineFunction and DefineFunction2 actions; refuses top-level branches, which a longer
    function body would break."""
    p, found = 0, []
    while p < len(code):
        op = code[p]
        if op < 0x80:
            p += 1
            continue
        end = p + 3 + struct.unpack_from("<H", code, p + 1)[0]
        if op in (0x8E, 0x9B):
            found.append(p)
            end += struct.unpack_from("<H", code, end - 2)[0]
        elif op in (0x99, 0x9D, 0x94, 0x8F):
            raise ValueError("unexpected top-level branch in Create Room actions")
        p = end
    if p != len(code):
        raise ValueError("Create Room actions do not parse")
    return found

# The default room name arrives whole, with the Chinese map name as its last word (the last word of "400k+ Hero+ ...").  Script
# compares MapName with Chinese literals, so the name is translated where the dialog shows it.
NAME_UPDATE = b"\x9b\x21\x00UpdateModeTypeUI\x00\x01\x00_ItemObject\x00"
NAME_BODY_LENGTH = 921
NAME_BODY_SHA256S = {"b31c55c75996901a94b93ef4a1792481d1538dd591f856f1d92d55e6d32b8d6b",
                     "877fb760322e2d80dc4f6ec07beffeba3f6a7b88b51c7f37418317236f965452"}
DECREMENT = b"\x51"


def name_prefix(labels=None):
    """var p = _ItemObject.RoomName.split(" "); if the last word is a map name, put its English back in."""
    labels = MAP_LABELS if labels is None else labels
    name = push("_ItemObject") + GET_VARIABLE + push("RoomName") + GET_MEMBER
    words = push("nzWords")
    start = push("nzName") + name + DEFINE_LOCAL
    start += push("nzWords", " ", 1, "nzName") + GET_VARIABLE + push("split") + CALL_METHOD + DEFINE_LOCAL
    pairs = [value for item in labels.items() for value in item]
    table = push(TABLE)
    for i in range(0, len(pairs), PAIRS_PER_PUSH * 2):
        table += push(*pairs[i:i + PAIRS_PER_PUSH * 2])
    start += table + push(len(labels)) + INIT_OBJECT + DEFINE_LOCAL
    start += push(INDEX) + words + GET_VARIABLE + push("length") + GET_MEMBER + DECREMENT + DEFINE_LOCAL
    index = push(INDEX) + GET_VARIABLE
    start += (push(VALUE, TABLE) + GET_VARIABLE + words + GET_VARIABLE + index + GET_MEMBER + GET_MEMBER
              + DEFINE_LOCAL)
    value = push(VALUE) + GET_VARIABLE
    put = words + GET_VARIABLE + index + value + SET_MEMBER
    put += (push("_ItemObject") + GET_VARIABLE + push("RoomName", " ", 1, "nzWords") + GET_VARIABLE + push("join")
            + CALL_METHOD + SET_MEMBER)
    return start + value + TYPE_OF + push("string") + STRICT_EQUALS + NOT + branch(0x9D, len(put)) + put


SETTERS = ((SETTER, ARRAY, LABELS, BODY_SHA256S, BODY_LENGTH),
           (MAP_SETTER, MAP_ARRAY, MAP_LABELS, MAP_BODY_SHA256S, BODY_LENGTH),
           (SUB_SETTER, SUB_ARRAY, LABELS, SUB_BODY_SHA256S, SUB_BODY_LENGTH))


def patch_package(raw):
    candidates = list(movies(raw))
    if len(candidates) != 1:
        raise ValueError("expected one v155 Create Room movie")
    export, payload, length, start, count = candidates[0]
    movie = payload[start:start + count]
    tag, body, end, long_form = setter_tag(movie)
    replaced = movie[body:end]
    tops = top_level_functions(replaced)
    for setter, array, labels, hashes, size in SETTERS:
        if replaced.count(setter) != 1 or replaced.index(setter) not in tops:
            raise ValueError("expected one top-level v155 Create Room setter")
        replaced = extend_setter(replaced, setter_prefix(array, labels), setter, hashes, size)
        tops = top_level_functions(replaced)
    if replaced.count(NAME_UPDATE) != 1 or replaced.index(NAME_UPDATE) not in tops:
        raise ValueError("expected one top-level v155 Create Room name update")
    replaced = extend_setter(replaced, name_prefix(), NAME_UPDATE, NAME_BODY_SHA256S, NAME_BODY_LENGTH)
    top_level_functions(replaced)
    updated = movie[:tag] + gfx.tag_bytes(12, replaced, long_form) + movie[end:]
    updated = updated[:4] + struct.pack("<I", len(updated)) + updated[8:]
    value = struct.pack("<iii", len(updated) + 4, 0, len(updated))
    data = payload[:length] + value + updated + payload[start + count:]
    output = upk_protected.rebuild(raw, {export: data})
    recovered = list(movies(output))
    if len(recovered) != 1 or recovered[0][1] != data:
        raise ValueError("Create Room movie failed package read-back")
    return output
