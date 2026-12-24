"""Translate the Quick (F3) menu: its mode rows, map column and map submenu.

The menu is the QuickGame movie. The game's script fills plain ActionScript variables with Chinese
names (SubModeArr, SubMaps, Three_level_Maps, Mode, Map) and calls UpdateQuickGameUI(), which hands
them to the menu. Clicking a row sends only its index numbers back to the game, so the names are
display only: a prefix on UpdateQuickGameUI swaps them for English before the original body runs.

A map name can carry a tag such as "(Normal)", so each value is split at "(" and both parts are
looked up. Names come from the same table as the New Room and Queue lists; the few menu-specific
labels are in overrides/quick-game-captions.json. The menu's 18px text is also set to 16px, so
that the New Room short labels fit its columns.
"""
import hashlib
import json
import struct
from pathlib import Path

import channel_list_gfx as cl
import create_room_gfx as cr
import gfx_writer as gfx
import upk_protected

PATHS = ("CookedPC/UI/TGUI_Movies_NewUI.upk",)
EXPORT = "QuickGame"
FUNCTION = "UpdateQuickGameUI"
BODY_LENGTH = 142
BODY_SHA256S = {"8d91a3fd8bfbdab8d24fa6f908508d30ece3081b84f73343798dc4a274370d30"}
CAPTIONS = Path(__file__).resolve().parents[1] / "overrides" / "quick-game-captions.json"

OLD_SIZE, NEW_SIZE = 18, 16
TEXT_FIELDS = 12
LISTS = ("SubModeArr", "SubMaps")
NESTED = "Three_level_Maps"
SCALARS = ("Mode", "Map")
PARTS, ROW = "nzTranslationParts", "nzTranslationRow"
OUTER, PART = "nzTranslationRowIndex", "nzTranslationPartIndex"
CALL_METHOD = cr.CALL_METHOD
push, branch = cr.push, cr.branch


def labels():
    captions = json.loads(CAPTIONS.read_text("utf-8"))
    table = cl.list_labels()
    table.update(captions["lists"])
    table.update(captions["suffixes"])
    return table


def variable(name):
    return push(name) + cr.GET_VARIABLE


def when(test, body):
    """Run body only if test leaves true."""
    return test + cr.NOT + branch(0x9D, len(body)) + body


def is_string(value):
    return value + cr.TYPE_OF + push("string") + cr.STRICT_EQUALS


def loop(index, array, body):
    """for (index = 0; index < array.length; index++) body"""
    body += push(index) + variable(index) + cr.INCREMENT + cr.SET_VARIABLE
    check = variable(index) + array + push("length") + cr.GET_MEMBER + cr.LESS + cr.NOT
    head = check + branch(0x9D, len(body) + 5) + body
    return push(index, 0) + cr.DEFINE_LOCAL + head + branch(0x99, -len(head) - 5)


def translate_value():
    """if VALUE is a string: split it at "(", look every part up, join it again."""
    split = push(PARTS, "(", 1, cr.VALUE) + cr.GET_VARIABLE + push("split") + CALL_METHOD + cr.DEFINE_LOCAL
    element = variable(PARTS) + variable(PART) + cr.GET_MEMBER
    found = push("nzTranslationFound", cr.TABLE) + cr.GET_VARIABLE + element + cr.GET_MEMBER + cr.DEFINE_LOCAL
    store = variable(PARTS) + variable(PART) + variable("nzTranslationFound") + cr.SET_MEMBER
    each = loop(PART, variable(PARTS), found + when(is_string(variable("nzTranslationFound")), store))
    join = push(cr.VALUE, "(", 1, PARTS) + cr.GET_VARIABLE + push("join") + CALL_METHOD + cr.SET_VARIABLE
    return when(is_string(variable(cr.VALUE)), split + each + join)


def translate_array(array):
    item = array + variable(cr.INDEX) + cr.GET_MEMBER
    get = push(cr.VALUE) + item + cr.DEFINE_LOCAL
    put = array + variable(cr.INDEX) + variable(cr.VALUE) + cr.SET_MEMBER
    return loop(cr.INDEX, array, get + translate_value() + put)


def prefix(table=None):
    table = labels() if table is None else table
    pairs = [value for item in table.items() for value in item]
    code = push(cr.TABLE)
    for i in range(0, len(pairs), cr.PAIRS_PER_PUSH * 2):
        code += push(*pairs[i:i + cr.PAIRS_PER_PUSH * 2])
    code += push(len(table)) + cr.INIT_OBJECT + cr.DEFINE_LOCAL
    for name in LISTS:
        code += translate_array(variable(name))
    row = push(ROW) + variable(NESTED) + variable(OUTER) + cr.GET_MEMBER + cr.DEFINE_LOCAL
    code += loop(OUTER, variable(NESTED), row + translate_array(variable(ROW)))
    for name in SCALARS:
        code += push(cr.VALUE) + variable(name) + cr.DEFINE_LOCAL + translate_value()
        code += push(name) + variable(cr.VALUE) + cr.SET_VARIABLE
    return code


def patch_actions(code, length=BODY_LENGTH, hashes=None):
    hashes = BODY_SHA256S if hashes is None else hashes
    size_at, start = cl.function_header(code, FUNCTION, 0x9B)
    if struct.unpack_from("<H", code, size_at)[0] != length or \
            hashlib.sha256(code[start:start + length]).hexdigest() not in hashes:
        raise ValueError("unexpected v155 Quick menu bytecode")
    added = prefix()
    if length + len(added) > 0xFFFF:
        raise ValueError("Quick menu prefix too large")
    code = code[:size_at] + struct.pack("<H", length + len(added)) + added + code[start:]
    cr.top_level_functions(code)
    return code


def shrink_text(movie):
    """Set the menu's 18px edit fields (tag height and HTML size) to 16px; same length, same offsets."""
    old, new = ('size="%d"' % OLD_SIZE).encode(), ('size="%d"' % NEW_SIZE).encode()
    out, count = bytearray(movie), 0
    for code, _hdr, start, stop, _long in gfx.split_tags(movie, gfx._rect_end(movie, 8) + 4, len(movie)):
        if code != 37 or old not in movie[start:stop]:
            continue
        _rect, at = gfx.read_rect(movie, start + 2)
        flags = struct.unpack_from(">H", movie, at)[0]
        at += 2
        if flags & 0x0100:                      # HasFont: a font id ...
            at += 2
        elif flags & 0x0080:                    # ... or HasFontClass: a name
            at = movie.index(b"\0", at) + 1
        if not flags & 0x0180 or struct.unpack_from("<H", movie, at)[0] != OLD_SIZE * 20:
            raise ValueError("unexpected Quick menu text field")
        struct.pack_into("<H", out, at, NEW_SIZE * 20)
        out[start:stop] = bytes(out[start:stop]).replace(old, new)
        count += 1
    return bytes(out), count


def shrink_movie(movie, fields=TEXT_FIELDS):
    movie, count = shrink_text(movie)
    if count != fields:
        raise ValueError("expected %d Quick menu text fields, found %d" % (fields, count))
    return movie


def patch_movie(movie, length=BODY_LENGTH, hashes=None):
    path = cl.action_tag(movie, [FUNCTION])
    _code, _hdr, start, stop, _long = path[-1]
    return cl.replace_actions(movie, path, patch_actions(movie[start:stop], length, hashes))


def movies(raw):
    return cl.movies(raw, EXPORT)


def _rewrite(raw, change):
    candidates = list(movies(raw))
    if len(candidates) != 1:
        raise ValueError("expected one v155 Quick menu movie")
    export, payload, length, start, count = candidates[0]
    updated = change(payload[start:start + count])
    value = struct.pack("<iii", len(updated) + 4, 0, len(updated))
    data = payload[:length] + value + updated + payload[start + count:]
    output = upk_protected.rebuild(raw, {export: data})
    recovered = list(movies(output))
    if len(recovered) != 1 or recovered[0][1] != data:
        raise ValueError("Quick menu movie failed package read-back")
    return output


def shrink_package(raw):
    """Run before the glossary pass, whose read-back expects its own English HTML unchanged."""
    return _rewrite(raw, shrink_movie)


def patch_package(raw):
    return _rewrite(raw, patch_movie)
