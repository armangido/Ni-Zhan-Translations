"""Translate the mode, sub-type and map dropdowns of the in-room settings (MultiPlayerRoom movie).

Inside a room the game's script fills the room's own combo boxes, not the New Room dialog's:

    SetMatchTypeData()  cbMatchType.dataProvider = MatchTypeArray   (Contest mode list)
    SetSubTypeData()    cbSubType.dataProvider   = SubTypeArray
    SetMapData()        cbMap.dataProvider       = MapArray
    SetMatchType(name)  cbMatchType.label = name                    (the closed box)
    SetSubType(name), SetMap(name), AddMatchType(name), AddSubMatchType(name), AddMap(name)

The names are the Chinese MatchTypeName / MapName that script looks things up by, and the movie
sends the choice back by selectedIndex only, so the lists get the same display-side lookup as the
New Room dialog (create_room_gfx.py): an array setter shows a translated copy of its array, and a
one-name setter swaps its argument for the English label before the original body runs.
Labels: translations/v155/maps-modes.json short labels, the same names the New Room lists show.

The tab left of the 1/2 pages is labelled the same way: SetSkillModeData(_Obj) puts _Obj.BtnLabel on
it, and TGameGfxUI.u sends 天赋 there for Zombie Hunt rooms. "Talent" is one letter longer than that
script constant holds (the 技能 one is replaced in the script itself), so the movie swaps it.
"""
import hashlib
import struct

import channel_list_gfx as cl
import create_room_gfx as cr
import gfx_writer as gfx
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


def member_prefix(labels, obj="_Obj", field="BtnLabel"):
    """if (obj.field === source) obj.field = english; for each label."""
    push = cr.push
    target = push(obj) + cr.GET_VARIABLE
    out = b""
    for source, english in labels.items():
        replace = target + push(field, english) + cr.SET_MEMBER
        out += (target + push(field) + cr.GET_MEMBER + push(source) + cr.STRICT_EQUALS + cr.NOT
                + cr.branch(0x9D, len(replace)) + replace)
    return out


TALENT_TAB = {"天赋": "Talent"}
# The tab's four state text fields are 43 px wide, sized for two Chinese characters; "Talent" needs
# more, so each grows 5 px on both sides (still inside the 66 px tab) and stays centred.
TAB_RECT = [-40, 820, -40, 374]     # twips
TAB_GROW = 100
TAB_TEXTS = ("天赋\0".encode(), b"Talents\0")   # before and after the glossary pass
TAB_FIELDS = 4


def widen_talent_tab(movie, fields=TAB_FIELDS):
    at = gfx._rect_end(movie, 8) + 4
    out, found = bytearray(movie[:at]), 0
    for code, hdr, start, end, long_form in gfx.split_tags(movie, at, len(movie)):
        payload = movie[start:end]
        if code == 37 and payload.endswith(TAB_TEXTS) and gfx.read_rect(payload, 2)[0] == TAB_RECT:
            rect = [TAB_RECT[0] - TAB_GROW, TAB_RECT[1] + TAB_GROW] + TAB_RECT[2:]
            payload = payload[:2] + gfx.rect_bytes(rect) + payload[gfx.read_rect(payload, 2)[1]:]
            out += gfx.tag_bytes(code, payload, long_form)
            found += 1
        else:
            out += movie[hdr:end]
    if found != fields:
        raise ValueError("expected %d v155 talent tab text fields, found %d" % (fields, found))
    struct.pack_into("<I", out, 4, len(out))
    return bytes(out)


def labels(kind):
    out = cr.mode_labels() if kind == "modes" else dict(cr.map_labels())
    if kind == "maps":
        out.update(cl.captions()["lists"])
    return out


# name -> (DefineFunction opcode, array name or None for the argument, label kind, length, sha256s)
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
    "SetSkillModeData": (0x9B, None, "talent", 2320,
                        {"1d290f0286fe6e19e3c25fee82c0e4bcabceff16f830c1c6f557e2e7dcf912c8"}),
}


def prefix_for(name):
    _opcode, array, kind, _length, _hashes = SETTERS[name]
    if kind == "talent":
        return member_prefix(TALENT_TAB)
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


def patch_package(raw, setters=None):
    candidates = list(cl.movies(raw, EXPORT))
    if len(candidates) != 1:
        raise ValueError("expected one v155 room settings movie")
    export, payload, length, start, count = candidates[0]
    updated = widen_talent_tab(patch_movie(payload[start:start + count], setters))
    value = struct.pack("<iii", len(updated) + 4, 0, len(updated))
    data = payload[:length] + value + updated + payload[start + count:]
    output = upk_protected.rebuild(raw, {export: data})
    recovered = list(cl.movies(output, EXPORT))
    if len(recovered) != 1 or recovered[0][1] != data:
        raise ValueError("room settings movie failed package read-back")
    return output
