"""Translate the mode, sub-type and map dropdowns of the in-room settings (MultiPlayerRoom movie).

Inside a room the game's script fills the room's own combo boxes, not the New Room dialog's:

    SetMatchTypeData()  cbMatchType.dataProvider = MatchTypeArray   (Contest mode list)
    SetSubTypeData()    cbSubType.dataProvider   = SubTypeArray
    SetMapData()        cbMap.dataProvider       = MapArray
    SetMatchType(name)  cbMatchType.label = name                    (the closed box)
    SetSubType(name), SetMap(name), AddMatchType(name), AddSubMatchType(name), AddMap(name)

The names are the Chinese MatchTypeName / MapName that script looks things up by, and the movie
sends the choice back by selectedIndex only, so the lists get the same display-side lookup as the
New Room dialog (create_room_gfx.py): an array setter translates its array in place, and a
one-name setter swaps its argument for the English label before the original body runs.
Labels: translations/v155/maps-modes.json short labels, the same names the New Room lists show.
"""
import hashlib
import struct

import channel_list_gfx as cl
import create_room_gfx as cr
import gfx_writer
import upk_protected

PATHS = ("CookedPC/UI/TGUI_Movies_NewUI.upk",)
EXPORT = "MultiPlayerRoom"
STORE_REGISTER = b"\x87\x01\x00"


def register(n):
    return b"\x96" + struct.pack("<H", 2) + b"\x04" + bytes([n])


def argument_prefix(labels, reg=1):
    """var T = {...}; var v = T[rN]; if (typeof v == "string") rN = v;"""
    pairs = [value for item in labels.items() for value in item]
    push = cr.push
    table = push(cr.TABLE)
    for i in range(0, len(pairs), cr.PAIRS_PER_PUSH * 2):
        table += push(*pairs[i:i + cr.PAIRS_PER_PUSH * 2])
    table += push(len(labels)) + cr.INIT_OBJECT + cr.DEFINE_LOCAL
    lookup = push(cr.VALUE, cr.TABLE) + cr.GET_VARIABLE + register(reg) + cr.GET_MEMBER + cr.DEFINE_LOCAL
    value = push(cr.VALUE) + cr.GET_VARIABLE
    replace = value + STORE_REGISTER + bytes([reg]) + b"\x17"
    test = value + cr.TYPE_OF + push("string") + cr.STRICT_EQUALS + cr.NOT + cr.branch(0x9D, len(replace))
    return table + lookup + test + replace


def labels(kind):
    out = cr.mode_labels() if kind == "modes" else dict(cr.map_labels())
    if kind == "maps":
        out.update(cl.captions()["lists"])
    return out


# name -> (DefineFunction opcode, array name or None for the r1 argument, label kind, length, sha256s)
SETTERS = {
    "SetMatchTypeData": (0x9B, "MatchTypeArray", "modes", 61,
                        {"a44ec9bf30904f92757661ceaf926e94c39d138bff8ca086c38ff90bb4df267e"}),
    "SetSubTypeData": (0x9B, "SubTypeArray", "modes", 61,
                      {"af4f086ce3751bdb0e29ffce929175a8b13a732718753aec97d7255bf6859f73"}),
    "SetMapData": (0x8E, "MapArray", "maps", 110,
                  {"36108dd5396383ff4ec69a1db20af40cb6cf3143158a937d806949c40948e07f"}),
    "SetMatchType": (0x8E, None, "modes", 16,
                    {"c5d478d6a523cec5fd01c05e8422bc22201df693733339e95fa4e299617a9df2"}),
    "SetSubType": (0x8E, None, "modes", 16,
                  {"1423d53761077d5a521482645d52b231b391d5ab46851acd1b23c00c29e6629e"}),
    "SetMap": (0x8E, None, "maps", 16,
              {"2ce6fa6c5345f910f3a48bef8cc854b1e6d00bb500c5d0a652310786e3486225"}),
    "AddMatchType": (0x8E, None, "modes", 41,
                    {"d59194f5d624968eab166ad9df70233b81788855faf5dbb0adb7890c789c07a8"}),
    "AddSubMatchType": (0x8E, None, "modes", 41,
                       {"4448c882370701ae3cc781093d25e898fea20ebd5c38820cbd592263dc89959f"}),
    "AddMap": (0x8E, None, "maps", 41,
              {"36bf79c048740c228794f2134169b2d033d301051e3b4fc67013e1b76ea00bd1"}),
}


def prefix_for(name):
    _opcode, array, kind, _length, _hashes = SETTERS[name]
    return cr.setter_prefix(array, labels(kind)) if array else argument_prefix(labels(kind))


def body_hash(code, name):
    opcode, _array, _kind, length, _hashes = SETTERS[name]
    size_at, start = cl.function_header(code, name, opcode)
    if struct.unpack_from("<H", code, size_at)[0] != length:
        raise ValueError("unexpected %s length" % name)
    return hashlib.sha256(code[start:start + length]).hexdigest()


def patch_actions(code, setters=None):
    setters = SETTERS if setters is None else setters
    for name, (opcode, _array, _kind, length, hashes) in setters.items():
        size_at, start = cl.function_header(code, name, opcode)
        if struct.unpack_from("<H", code, size_at)[0] != length or \
                hashlib.sha256(code[start:start + length]).hexdigest() not in hashes:
            raise ValueError("unexpected v155 room settings %s bytecode" % name)
        prefix = prefix_for(name)
        if length + len(prefix) > 0xFFFF:
            raise ValueError("room settings prefix too large")
        code = code[:size_at] + struct.pack("<H", length + len(prefix)) + prefix + code[start:]
    cr.top_level_functions(code)
    return code


def patch_movie(movie, setters=None):
    names = SETTERS if setters is None else setters
    path = cl.action_tag(movie, names)
    return cl.replace_actions(movie, path, patch_actions(movie[path[-1][2]:path[-1][3]], setters))


# The Headshots Only tip (the box over "Headshots On") is one centred text with two words drawn again on top of
# it, black on orange boxes placed where the Chinese words sat.  The English leaves lines 2 and 4 of the text
# empty, and here each box and its word move to the middle of one of them.
TIP_BODY = "In Room Settings, duels can turn on\r\rWith it on, the only damage is from\r"
# word -> (line of the text, box width px, word field width px)
TIP_WORDS = {"Headshots Only": (1, 156, 200), "headshots": (3, 104, 130)}


def _start(movie):
    return gfx_writer._rect_end(movie, 8) + 4


def _field(payload):
    """DefineEditText payload -> (character id, rect in twips, initial text or None)."""
    rect, at = gfx_writer.read_rect(payload, 2)
    text = None
    if payload[at] & 0x80 and payload.endswith(b"\0"):
        text = payload[payload.rfind(b"\0", 0, -1) + 1:-1].decode("utf-8", "replace")
    return struct.unpack_from("<H", payload)[0], rect, text


def _read_matrix(data):
    """MATRIX -> (scale or None, translation), in 16.16 and twips.  Rotation is not expected here."""
    bits, pos = int.from_bytes(data, "big"), [len(data) * 8]

    def take(n, signed=True):
        pos[0] -= n
        value = (bits >> pos[0]) & ((1 << n) - 1)
        return value - (1 << n) if signed and n and value >> (n - 1) else value

    scale = None
    if take(1, False):
        n = take(5, False)
        scale = (take(n), take(n))
    if take(1, False):
        raise ValueError("rotated placement in the room tip")
    n = take(5, False)
    return scale, (take(n), take(n))


def _matrix_bytes(scale, move):
    out = []

    def put(value, n):
        out.append(format(value & ((1 << n) - 1), "0%db" % n))

    def pair(values):
        n = max(v.bit_length() + 1 for v in values)
        put(n, 5)
        for v in values:
            put(v, n)

    put(1 if scale else 0, 1)
    if scale:
        pair(scale)
    put(0, 1)
    pair(move)
    bits = "".join(out)
    bits += "0" * (-len(bits) % 8)
    return int(bits, 2).to_bytes(len(bits) // 8, "big")


def _place(payload, scale, move):
    return payload[:5] + _matrix_bytes(scale, move)


def patch_tip(movie):
    """Move the orange words of the Headshots Only tip; a movie without that English text is returned as is."""
    if movie[:3] not in (b"GFX", b"FWS"):
        return movie
    tags = gfx_writer.split_tags(movie, _start(movie), len(movie))
    fields = {}
    for code, _hdr, start, end, _long in tags:
        if code == 37:
            cid, rect, text = _field(movie[start:end])
            fields[cid] = (rect, text)
    body = [c for c, (_r, text) in fields.items() if text == TIP_BODY]
    words = {word: [c for c, (_r, text) in fields.items() if text == word] for word in TIP_WORDS}
    if len(body) != 1 or any(len(found) != 1 for found in words.values()):
        return movie
    body, words = body[0], {word: found[0] for word, found in words.items()}

    sprites = {}       # header offset of the tip's sprite -> its new payload
    for code, hdr, start, end, _long in tags:
        if code != 39:
            continue
        sprite = movie[start:end]
        inner = gfx_writer.split_tags(sprite, 4, len(sprite))
        plain = {i: sprite[s:e] for i, (c, _h, s, e, _l) in enumerate(inner)
                 if c == 26 and sprite[s:s + 1] == b"\x06"}      # character and matrix only
        if body not in (struct.unpack_from("<H", p, 3)[0] for p in plain.values()):
            continue    # other sprites have rotated items, which are not read at all
        places = {i: (p, struct.unpack_from("<H", p, 3)[0]) + _read_matrix(p[5:])
                  for i, p in plain.items()}    # tag index -> (payload, character id, scale, translation)
        by_cid = {}
        for i, (_p, cid, _s, _m) in places.items():
            by_cid.setdefault(cid, []).append(i)
        if len(by_cid.get(body, ())) != 1 or any(len(by_cid.get(c, ())) != 1 for c in words.values()):
            continue
        boxes = [v for v in by_cid.values() if len(v) == 2 and all(places[i][2] for i in v)]
        if len(boxes) != 1:
            raise ValueError("unexpected layout of the v155 room tip")
        boxes = sorted(boxes[0], key=lambda i: places[i][3][0])
        rect, (body_x, body_y) = fields[body][0], places[by_cid[body][0]][3]
        centre = body_x + (rect[0] + rect[1]) // 2
        first = places[by_cid[words["Headshots Only"]][0]][3][1]
        pitch = first - body_y                        # the first word sat on the second line
        lift = first - places[boxes[0]][3][1]         # how far the box starts above its word
        new = {}
        for box, (word, (line, box_px, field_px)) in zip(boxes, TIP_WORDS.items()):
            text = by_cid[words[word]][0]
            y = body_y + pitch * line
            p, _cid, scale, _move = places[box]
            # the box shape is 11 px wide
            new[box] = _place(p, (box_px * 65536 // 11, scale[1]), (centre - box_px * 10, y - lift))
            r = fields[words[word]][0]
            half = field_px * 10
            new[text] = _place(places[text][0], None, (centre - half - r[0], y))
        out = bytearray(sprite[:4])
        for i, (c, h, s, e, long_form) in enumerate(inner):
            out += gfx_writer.tag_bytes(c, new[i], long_form) if i in new else sprite[h:e]
        sprites[hdr] = bytes(out)
    if not sprites:
        return movie

    widths = {words[word]: width for word, (_line, _box, width) in TIP_WORDS.items()}
    out = bytearray(movie[:_start(movie)])
    for code, hdr, start, end, long_form in tags:
        p = movie[start:end]
        if hdr in sprites:
            out += gfx_writer.tag_bytes(code, sprites[hdr], long_form)
        elif code == 37 and struct.unpack_from("<H", p)[0] in widths:
            rect, at = gfx_writer.read_rect(p, 2)
            rect[1] = rect[0] + widths[struct.unpack_from("<H", p)[0]] * 20
            out += gfx_writer.tag_bytes(code, p[:2] + gfx_writer.rect_bytes(rect) + p[at:], long_form)
        else:
            out += movie[hdr:end]
    struct.pack_into("<I", out, 4, len(out))
    return bytes(out)


def patch_package(raw, setters=None):
    candidates = list(cl.movies(raw, EXPORT))
    if len(candidates) != 1:
        raise ValueError("expected one v155 room settings movie")
    export, payload, length, start, count = candidates[0]
    updated = patch_tip(patch_movie(payload[start:start + count], setters))
    value = struct.pack("<iii", len(updated) + 4, 0, len(updated))
    data = payload[:length] + value + updated + payload[start + count:]
    output = upk_protected.rebuild(raw, {export: data})
    recovered = list(cl.movies(output, EXPORT))
    if len(recovered) != 1 or recovered[0][1] != data:
        raise ValueError("room settings movie failed package read-back")
    return output
