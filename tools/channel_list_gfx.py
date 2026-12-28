"""Translate the lobby Queue tab's category buttons and its Mode, Sub-Mode and Map lists.

The Queue tab is the ChannelList movie. Its lists are not text in the movie: the game's script hands
ActionScript an array of objects (``_root.TempObjects[0]``) and these setters show them:

    SetData()         category buttons: textTitle.text = DataRoot[i].Title (4 buttons)
    SetModeData()     ModeList.dataProvider    = items; the renderer shows item.ItemText
    SetSubModeData()  SubModeList.dataProvider = items
    SetMapData()      MapList.dataProvider     = items

``ItemText`` and ``Title`` are display only in the movie (selection goes back to the game by index:
Index, ModeIndex, SubModeIndex, MapIndex), and the names stay Chinese in config because script looks
modes and maps up by them (see translations/v155/maps-modes.json). So, as for the New Room dialog
(create_room_gfx.py), each setter gets a short prefix that swaps the shown field for its English
label through one lookup table, then runs the original body unchanged.

Labels: mode and map names come from translations/v155/maps-modes.json (short labels where the
table has them, the same names the New Room lists show); the category titles and the few list
entries that are not maps or modes come from overrides/channel-list-captions.json.
"""
import hashlib
import json
import struct
from pathlib import Path

import create_room_gfx as cr
import gfx_writer as gfx
import ui_package
import upk_protected

# Only the new lobby (TGUI_Movies_NewUI) has this Queue tab; the old UI's ChannelList has no such setters.
PATHS = ("CookedPC/UI/TGUI_Movies_NewUI.upk",)
EXPORT = "ChannelList"
ROOT = Path(__file__).resolve().parents[1]
CAPTIONS = ROOT / "overrides" / "channel-list-captions.json"

ITEMS = "nzTranslationItems"
GET_VARIABLE, SET_VARIABLE, DEFINE_LOCAL = cr.GET_VARIABLE, cr.SET_VARIABLE, cr.DEFINE_LOCAL
GET_MEMBER, SET_MEMBER, LESS, NOT = cr.GET_MEMBER, cr.SET_MEMBER, cr.LESS, cr.NOT
STRICT_EQUALS, INCREMENT, INIT_OBJECT, TYPE_OF = cr.STRICT_EQUALS, cr.INCREMENT, cr.INIT_OBJECT, cr.TYPE_OF
push, branch = cr.push, cr.branch


def captions():
    return json.loads(CAPTIONS.read_text("utf-8"))


def list_labels():
    labels = dict(cr.mode_labels())
    labels.update(cr.map_labels())
    labels.update(captions()["lists"])
    return labels


def category_labels():
    return dict(captions()["categories"])


def item_prefix(field, labels, count=None):
    """var A = _root.TempObjects[0]; var T = {...};
    for (i = 0; i < (count or A.length); i++) if (typeof T[A[i][field]] == "string") A[i][field] = T[A[i][field]];"""
    items = push(ITEMS, "_root") + GET_VARIABLE + push("TempObjects") + GET_MEMBER + push(0) + GET_MEMBER + DEFINE_LOCAL
    pairs = [value for item in labels.items() for value in item]
    table = push(cr.TABLE)
    for i in range(0, len(pairs), cr.PAIRS_PER_PUSH * 2):
        table += push(*pairs[i:i + cr.PAIRS_PER_PUSH * 2])
    table += push(len(labels)) + INIT_OBJECT + DEFINE_LOCAL + push(cr.INDEX, 0) + DEFINE_LOCAL
    index = push(cr.INDEX) + GET_VARIABLE
    array = push(ITEMS) + GET_VARIABLE
    bound = push(count) if count is not None else array + push("length") + GET_MEMBER
    check = index + bound + LESS + NOT
    item = array + index + GET_MEMBER
    lookup = push(cr.VALUE, cr.TABLE) + GET_VARIABLE + item + push(field) + GET_MEMBER + GET_MEMBER + DEFINE_LOCAL
    value = push(cr.VALUE) + GET_VARIABLE
    replace = item + push(field) + value + SET_MEMBER
    test = value + TYPE_OF + push("string") + STRICT_EQUALS + NOT + branch(0x9D, len(replace))
    advance = push(cr.INDEX) + index + INCREMENT + SET_VARIABLE
    body = lookup + test + replace + advance
    loop = check + branch(0x9D, len(body) + 5) + body
    return items + table + loop + branch(0x99, -len(loop) - 5)


# name -> (DefineFunction opcode, field, fixed count or None, body length, accepted body sha256s)
SETTERS = {
    "SetData": (0x9B, "Title", 4, 699, {"3df9a201a128de5d23c1536b419f8a4540ee6e284a337195aa1d4edfb644dbe9"}),
    "SetModeData": (0x8E, "ItemText", None, 168, {"949050e1996d1d759da9ba47cce7dab187ce30ce55342e3750b3b470fedec751"}),
    "SetSubModeData": (0x8E, "ItemText", None, 140,
                       {"dad859f1f88e5db3ea95be58a27bd262c7c4f7f5fee6c8bd1502a0af2c30cced"}),
    "SetMapData": (0x8E, "ItemText", None, 112, {"7fb1ea37a8f1d6484663fb5587da60a6f567309b1bc01b2769a815efd9c8dd20"}),
}


def function_header(code, name, opcode):
    """-> (offset of the code-size field, body start) of the one top-level function called name."""
    marker = name.encode() + b"\0"
    hits = []
    for at in cr.top_level_functions(code):
        if code[at] == opcode and code[at + 3:at + 3 + len(marker)] == marker:
            end = at + 3 + struct.unpack_from("<H", code, at + 1)[0]
            hits.append((end - 2, end))
    if len(hits) != 1:
        raise ValueError("expected one top-level %s in the Queue tab actions" % name)
    return hits[0]


def body_hash(code, name):
    opcode, _field, _count, length, _hashes = SETTERS[name]
    size_at, start = function_header(code, name, opcode)
    if struct.unpack_from("<H", code, size_at)[0] != length:
        raise ValueError("unexpected %s length" % name)
    return hashlib.sha256(code[start:start + length]).hexdigest()


def prefix_function(code, name, opcode, length, hashes, prefix):
    """code with prefix put in front of the body of the one top-level function called name."""
    size_at, start = function_header(code, name, opcode)
    if struct.unpack_from("<H", code, size_at)[0] != length or \
            hashlib.sha256(code[start:start + length]).hexdigest() not in hashes:
        raise ValueError("unexpected v155 %s bytecode" % name)
    if length + len(prefix) > 0xFFFF:
        raise ValueError("%s prefix too large" % name)
    return code[:size_at] + struct.pack("<H", length + len(prefix)) + prefix + code[start:]


# The Random Map picker of the Queue tab: SetRandomMapData(data) hands data.ModeName (the line over
# the cards) and data.MapData[i].MapName (the card names) to the picker panel. data is register 1.
PICKER = "SetRandomMapData"
PICKER_LENGTH = 22
PICKER_SHA256S = {"32ec582889311997d764e080499687613aba3e020dc4bb2ff91aae785d0e591f"}
PICKER_MAX = 24  # a longer map name takes its short label on the cards
DATA = "nzTranslationData"


def picker_labels():
    table = json.loads(cr.MODE_TABLE.read_text("utf-8"))
    labels = dict(cr.mode_labels())
    for source, english in table["maps"].items():
        label = english if len(english) <= PICKER_MAX else table["short_labels"]["maps"].get(source, english)
        labels[source] = label
    labels.update(captions()["picker"])
    return labels


def picker_prefix(labels):
    """var d = r1; var T = {...}; swap d.ModeName; then every d.MapData[i].MapName."""
    reg = b"\x96\x02\x00\x04\x01"
    data = push(DATA) + reg + DEFINE_LOCAL
    pairs = [value for item in labels.items() for value in item]
    table = push(cr.TABLE)
    for i in range(0, len(pairs), cr.PAIRS_PER_PUSH * 2):
        table += push(*pairs[i:i + cr.PAIRS_PER_PUSH * 2])
    table += push(len(labels)) + INIT_OBJECT + DEFINE_LOCAL

    def swap(target, field):
        lookup = push(cr.VALUE, cr.TABLE) + GET_VARIABLE + target + push(field) + GET_MEMBER + GET_MEMBER + DEFINE_LOCAL
        value = push(cr.VALUE) + GET_VARIABLE
        replace = target + push(field) + value + SET_MEMBER
        return lookup + value + TYPE_OF + push("string") + STRICT_EQUALS + NOT + branch(0x9D, len(replace)) + replace

    base = push(DATA) + GET_VARIABLE
    items = base + push("MapData") + GET_MEMBER
    index = push(cr.INDEX) + GET_VARIABLE
    start = push(cr.INDEX, 0) + DEFINE_LOCAL
    check = index + items + push("length") + GET_MEMBER + LESS + NOT
    body = swap(items + index + GET_MEMBER, "MapName") + push(cr.INDEX) + index + INCREMENT + SET_VARIABLE
    loop = check + branch(0x9D, len(body) + 5) + body
    return data + table + swap(base, "ModeName") + start + loop + branch(0x99, -len(loop) - 5)


def patch_actions(code, setters=None):
    setters = SETTERS if setters is None else setters
    lists, categories = list_labels(), category_labels()
    for name, (opcode, field, count, length, hashes) in setters.items():
        size_at, start = function_header(code, name, opcode)
        if struct.unpack_from("<H", code, size_at)[0] != length or \
                hashlib.sha256(code[start:start + length]).hexdigest() not in hashes:
            raise ValueError("unexpected v155 Queue tab %s bytecode" % name)
        prefix = item_prefix(field, categories if field == "Title" else lists, count)
        if length + len(prefix) > 0xFFFF:
            raise ValueError("Queue tab prefix too large")
        code = code[:size_at] + struct.pack("<H", length + len(prefix)) + prefix + code[start:]
    cr.top_level_functions(code)
    return code


def _find(data, at, end, names, path=()):
    """Yield the path of (code, hdr, start, end, long_form) tags down to each DoAction holding all names."""
    for code, hdr, start, stop, long_form in gfx.split_tags(data, at, end):
        here = path + ((code, hdr, start, stop, long_form),)
        if code == 12 and all(n.encode() + b"\0" in data[start:stop] for n in names):
            yield here
        elif code == 39:
            yield from _find(data, start + 4, stop, names, here)


def _replace(data, path, payload):
    """Rebuild the tag at the end of path with a new payload, and every sprite above it."""
    code, hdr, start, stop, long_form = path[-1]
    new = gfx.tag_bytes(code, payload, long_form)
    if len(path) == 1:
        return data[:hdr] + new + data[stop:]
    pcode, phdr, pstart, pstop, plong = path[-2]
    parent = data[pstart:hdr] + new + data[stop:pstop]
    return _replace(data, path[:-1], parent)


def action_tag(movie, names=None):
    if movie[:3] != b"GFX" or movie[3] < 7:
        raise ValueError("unsupported %s movie" % EXPORT)
    hits = list(_find(movie, gfx._rect_end(movie, 8) + 4, len(movie), SETTERS if names is None else names))
    if len(hits) != 1:
        raise ValueError("expected one v155 action tag holding %s" % ", ".join(names or SETTERS))
    return hits[0]


def replace_actions(movie, path, code):
    """Movie with the DoAction at the end of path holding code instead (sprite and movie sizes fixed)."""
    updated = _replace(movie, path, code)
    return updated[:4] + struct.pack("<I", len(updated)) + updated[8:]


def patch_movie(movie, setters=None):
    path = action_tag(movie)
    _code, _hdr, start, stop, _long = path[-1]
    return replace_actions(movie, path, patch_actions(movie[start:stop], setters))


def movies(raw, name=EXPORT):
    for export in upk_protected.parse(raw).exports:
        if export["name"] != name:
            continue
        payload = raw[export["offset"]:export["offset"] + export["size"]]
        for length, start, count in ui_package.find_movies(payload):
            yield export["index"], payload, length, start, count


def patch_picker(movie):
    path = action_tag(movie, (PICKER,))
    code = movie[path[-1][2]:path[-1][3]]
    code = prefix_function(code, PICKER, 0x8E, PICKER_LENGTH, PICKER_SHA256S, picker_prefix(picker_labels()))
    return replace_actions(movie, path, code)


def patch_package(raw, setters=None):
    if setters is None:
        return rewrite_movie(raw, EXPORT, lambda movie: patch_picker(patch_movie(movie)))
    return rewrite_movie(raw, EXPORT, lambda movie: patch_movie(movie, setters))


def rewrite_movie(raw, name, change):
    """Package with the one movie of export name replaced by change(movie)."""
    candidates = list(movies(raw, name))
    if len(candidates) != 1:
        raise ValueError("expected one v155 %s movie" % name)
    export, payload, length, start, count = candidates[0]
    updated = change(payload[start:start + count])
    value = struct.pack("<iii", len(updated) + 4, 0, len(updated))
    data = payload[:length] + value + updated + payload[start + count:]
    output = upk_protected.rebuild(raw, {export: data})
    recovered = list(movies(output, name))
    if len(recovered) != 1 or recovered[0][1] != data:
        raise ValueError("%s movie failed package read-back" % name)
    return output
