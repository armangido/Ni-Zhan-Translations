"""Show the mode and map line of the match results screen (EndGameScoreBoard) in English.

The line ("塔防战  Hero  联盟大厦") is not text in the movie: the game's script builds it and hands it to
SetOwnerInfo(ObjOwner), which runs ModeInfoText.text = ObjOwner.ModeInfo. The names stay Chinese in
config because script looks modes and maps up by them, so, as for the New Room and Queue lists, the
function gets a short prefix that swaps the names inside that one string and then runs unchanged.
The names are replaced wherever they stand, longest first, so any separator the script uses is kept.

Labels: mode and map names come from translations/v155/maps-modes.json.
"""
import hashlib
import struct

import create_room_gfx as cr
import gfx_writer as gfx
import ui_package
import upk_protected

PATHS = ("CookedPC/UI/TGUI_Movies_NewUI.upk", "CookedPC/UI/TGUI_Movies_NewUI_Two.upk",
         "CookedPC/UI/TGUI_Movies.upk")
EXPORT = "EndGameScoreBoard"
# DefineFunction2 SetOwnerInfo(ObjOwner), ObjOwner in register 1; the two bytes after this are the body size.
NEW_UI = b"\x8e\x1e\x00SetOwnerInfo\x00\x01\x00\x08\x2a\x00\x01ObjOwner\x00"
OLD_UI = b"\x8e\x1e\x00SetOwnerInfo\x00\x01\x00\x07\x2a\x00\x01ObjOwner\x00"
# (header, body length, body SHA-256) read from the v155 files: the new lobby's two copies, then the old UI's.
FUNCTIONS = ((NEW_UI, 1970, "94bff79fb510b341e05a262032b5f42e921c57abd9043058e7f7bce314cb0723"),
             (OLD_UI, 1869, "55ee88df1e08f0477ce2df936ddcf961e5cc420e8f4b470a566a52b9779d7eb3"))

PAIRS, TEXT, AT = "nzTranslationPairs", "nzTranslationText", "nzTranslationIndex"
ADD, INIT_ARRAY = b"\x47", b"\x42"
OBJECT = b"\x96\x02\x00\x04\x01"    # push register 1
ARRAY_CHUNK = 200


def names():
    """(Chinese, English) of every mode and map, longest Chinese first so a name inside another is not cut."""
    labels = dict(cr.mode_labels())
    labels.update(cr.map_labels())
    return sorted(((k, v) for k, v in labels.items() if gfx.gfx_has_han(k)), key=lambda kv: (-len(kv[0]), kv[0]))


def prefix(pairs=None):
    """var s = ObjOwner.ModeInfo; for each name: s = s.split(zh).join(en); ObjOwner.ModeInfo = s."""
    pairs = names() if pairs is None else pairs
    flat = [value for pair in pairs for value in pair]
    # ActionInitArray takes the first element from the top of the stack, so push them last to first.
    code = cr.push(PAIRS)
    backwards = flat[::-1]
    for i in range(0, len(backwards), ARRAY_CHUNK):
        code += cr.push(*backwards[i:i + ARRAY_CHUNK])
    code += cr.push(len(flat)) + INIT_ARRAY + cr.DEFINE_LOCAL
    code += cr.push(TEXT) + OBJECT + cr.push("ModeInfo") + cr.GET_MEMBER + cr.DEFINE_LOCAL
    code += cr.push(AT, 0) + cr.DEFINE_LOCAL
    get = lambda name: cr.push(name) + cr.GET_VARIABLE
    english = get(PAIRS) + get(AT) + cr.push(1) + ADD + cr.GET_MEMBER
    chinese = get(PAIRS) + get(AT) + cr.GET_MEMBER
    swap = (cr.push(TEXT) + english + cr.push(1) + chinese + cr.push(1) + get(TEXT) + cr.push("split")
            + cr.CALL_METHOD + cr.push("join") + cr.CALL_METHOD + cr.SET_VARIABLE)
    body = swap + cr.push(AT) + get(AT) + cr.push(2) + ADD + cr.SET_VARIABLE
    check = get(AT) + get(PAIRS) + cr.push("length") + cr.GET_MEMBER + cr.LESS + cr.NOT
    loop = check + cr.branch(0x9D, len(body) + 5) + body
    return code + loop + cr.branch(0x99, -len(loop) - 5) + OBJECT + cr.push("ModeInfo") + get(TEXT) + cr.SET_MEMBER


def patch_actions(code):
    found = [f for f in FUNCTIONS if code.count(f[0]) == 1]
    if len(found) != 1:
        raise ValueError("expected one v155 SetOwnerInfo function")
    header, length, sha = found[0]
    return cr.extend_setter(code, prefix(), header, {sha}, length)


def patch_package(raw):
    pkg = upk_protected.parse(raw)
    replacements = {}
    for export in pkg.exports:
        if export["name"] != EXPORT or not export["size"]:
            continue
        payload = bytes(raw[export["offset"]:export["offset"] + export["size"]])
        movies = list(ui_package.find_movies(payload))
        if len(movies) != 1:
            raise ValueError("expected one %s movie" % EXPORT)
        length, start, count = movies[0]
        movie = payload[start:start + count]
        if movie[:3] != b"GFX":
            raise ValueError("unsupported %s movie" % EXPORT)
        tags = gfx.split_tags(movie, gfx._rect_end(movie, 8) + 4, len(movie))
        hits = [(hdr, at, end, long_form) for code, hdr, at, end, long_form in tags
                if code == 12 and any(movie[at:end].count(f[0]) for f in FUNCTIONS)]
        if len(hits) != 1:
            raise ValueError("expected one v155 results screen script")
        hdr, at, end, long_form = hits[0]
        actions = patch_actions(movie[at:end])
        new = movie[:hdr] + gfx.tag_bytes(12, actions, long_form) + movie[end:]
        new = new[:4] + struct.pack("<I", len(new)) + new[8:]
        replacements[export["index"]] = (payload[:length] + struct.pack("<iii", len(new) + 4, 0, len(new)) + new
                                         + payload[start + count:])
    if len(replacements) != 1:
        raise ValueError("expected one %s export" % EXPORT)
    return upk_protected.rebuild(raw, replacements)
