"""Translate the legacy Create Room mode list at its AVM1 display setter."""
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
# Mode names come from translations/v155/maps-modes.json, the one map/mode table. The dropdown
# box is ~6.5 em wide, so names wider than that get a short label here; the rest show in full.
# Cases are keyed by both the Chinese and the table English, because MatchTypeName may arrive
# either way depending on whether the INI translation is installed.
MODE_TABLE = Path(__file__).resolve().parents[1] / "translations" / "v155" / "maps-modes.json"
SHORT = {
    "123木头人": "123 Freeze",
    "新爆破": "New Defusal",
    "新猎魔乐园": "Demon Hunt+",
    "超级团队": "Large TDM",
    "疯狂团队战": "Crazy TDM",
    "无尽塔防": "Endless TD",
    "机甲团队战": "Mech TDM",
    "僵尸塔防": "Zombie TD",
    "新团竞": "New TDM",
    "欢乐水球": "Water Balloon",
    "异变猎场": "Mutated Hunt",
    "32人变异": "32P Mutation",
    "16人变异": "16P Mutation",
    "激斗塔防": "TD Duel",
    "无限重生": "Inf. Respawn",
    "猎场番外篇": "Hunt Bonus",
    "绿茵激斗": "Soccer",
    "团队战": "Team DM",
    "变异狂潮": "Mut. Frenzy",
    "特殊战": "Special Wpn",
    "铁甲护卫": "Escort",
    "钢铁战士": "Steel Warrior",
    "英雄对决": "Hero Duel",
    "机甲对战": "Mech Duel",
    "塔防战": "Tower Def.",
    "变异战": "Mutation",
}


def mode_labels():
    labels = {}
    for source, english in json.loads(MODE_TABLE.read_text("utf-8"))["modes"].items():
        label = SHORT.get(source, english)
        labels[source] = label
        if english != label:
            labels[english] = label
    return labels


LABELS = mode_labels()
SETTER = b"\x8e\x18\x00SetMatchTypeData\x00\x00\x00\x07\x2a\x00"
BODY_LENGTH = 341
BODY_SHA256 = "33a4f4199009fe37df85c24af9e47cf57947023fe127fa7b6309a2c145cd7001"
# TGUI_Movies.upk holds the same setter with other constant-pool indexes (same disassembly).
BODY_SHA256S = {BODY_SHA256, "49013fb3c09cd634eb6a71e27635e7c5565674272ffc2a8025726ad9afaa645f"}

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
INDEX = "nzTranslationIndex"
ARRAY = "MatchTypeArray"


def push(*values):
    data = b"".join(b"\x00" + v.encode("utf-8") + b"\x00" if isinstance(v, str)
                    else b"\x07" + struct.pack("<i", v) for v in values)
    return b"\x96" + struct.pack("<H", len(data)) + data


def branch(opcode, distance):
    return struct.pack("<BHh", opcode, 2, distance)


def setter_prefix():
    # var MatchTypeArray = MatchTypeArray.slice(); use the local copy below
    copy = (push(ARRAY, 0, ARRAY) + GET_VARIABLE + push("slice") + CALL_METHOD
            + DEFINE_LOCAL + push(INDEX, 0) + DEFINE_LOCAL)
    index = push(INDEX) + GET_VARIABLE
    array = push(ARRAY) + GET_VARIABLE
    item = array + index
    check = index + array + push("length") + GET_MEMBER + LESS + NOT

    cases = bytearray()
    for source, english in LABELS.items():
        replace = item + push(english) + SET_MEMBER
        cases += item + GET_MEMBER + push(source) + STRICT_EQUALS + NOT
        cases += branch(0x9D, len(replace)) + replace

    advance = push(INDEX) + index + INCREMENT + SET_VARIABLE
    body = cases + advance
    # Exit into the original setter, whose relative branch offsets stay intact.
    loop = check + branch(0x9D, len(body) + 5) + body
    return copy + loop + branch(0x99, -len(loop) - 5)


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


def extend_setter(payload, prefix):
    if payload.count(SETTER) != 1:
        raise ValueError("ambiguous v155 Create Room setter")
    size = payload.index(SETTER) + len(SETTER)
    start = size + 2
    end = start + BODY_LENGTH
    length = struct.unpack_from("<H", payload, size)[0]
    if length != BODY_LENGTH or hashlib.sha256(payload[start:end]).hexdigest() not in BODY_SHA256S:
        raise ValueError("unexpected v155 Create Room setter bytecode")
    return payload[:size] + struct.pack("<H", length + len(prefix)) + prefix + payload[start:]


def patch_package(raw):
    candidates = list(movies(raw))
    if len(candidates) != 1:
        raise ValueError("expected one v155 Create Room movie")
    export, payload, length, start, count = candidates[0]
    movie = payload[start:start + count]
    tag, body, end, long_form = setter_tag(movie)
    prefix = setter_prefix()
    replaced = extend_setter(movie[body:end], prefix)
    updated = movie[:tag] + gfx.tag_bytes(12, replaced, long_form) + movie[end:]
    updated = updated[:4] + struct.pack("<I", len(updated)) + updated[8:]
    value = struct.pack("<iii", len(updated) + 4, 0, len(updated))
    data = payload[:length] + value + updated + payload[start + count:]
    output = upk_protected.rebuild(raw, {export: data})
    recovered = list(movies(output))
    if len(recovered) != 1 or recovered[0][1] != data:
        raise ValueError("Create Room movie failed package read-back")
    return output
