"""Translate the mode tabs and map names on the Profile window's stats pages (roleInformation movie).

The game's script hands these names to the movie at run time, so they are not text in the movie:

    SetModeInfo()        PVEMode_Btn_<i>.label = ModeNameArray[i]      PvE mode tabs
    UpdateMapBtnState()  PVE_Data.PVEMap_txt.text = the shown map      map name under the tabs
    ProcessBPShow()      PVE_Data.PVEMap_txt.text = BPTitleString
    InitPVZModeButton(), ChangeButtonArray()  button.label = PVZModeArray[i].PVZModeName
    UpdateADDataUIWithIndex()  PVZMap_txt.text = CurrentADData.MapName   map name of the five zombie panels

The names stay Chinese in the game's data. As for the other run-time lists (create_room_gfx.py), only
what is shown is swapped, through the table in translations/v155/maps-modes.json: the tab setters
translate before they run, the map name setters translate the field after they have filled it.
"""
import hashlib
import json
import struct

import channel_list_gfx as cl
import create_room_gfx as cr
import upk_protected

EXPORT = "roleInformation"
# The old 1024x768 UI draws the same window with tabs under half as wide.
OLD_UI = "CookedPC/UI/TGUI_Movies.upk"
PATHS = (OLD_UI, "CookedPC/UI/TGUI_Movies_NewUI.upk", "CookedPC/UI/TGUI_Movies_roleInformation.upk")
TAB_MAX = 15  # a longer mode name takes its short label on a tab (190 px)
MAP_MAX = 19  # and a longer map name in the map name box (200 px at a 20 px font)
# The season tab of the zombie page is not a mode in the table.
PVZ_EXTRA = {"赛季": "Season"}

# name -> (DefineFunction opcode, body length, accepted body sha256s)
PVE = {
    "SetModeInfo": (0x9B, 432, {"217145e766b2a98044e3aea6a3966b5c7de3c04c1610cc35bfb7dc7237398bec"}),
    "UpdateMapBtnState": (0x8E, 577, {"67d96d024537a2ac2c85e8e69304c2bae9874e97c69d22b02c4a0c082628864a"}),
    "ProcessBPShow": (0x9B, 152, {"86cf2426574a028e3d1f9a717df7d374237f81cb107349a818a26d520087b0b1"}),
}
# TGUI_Movies.upk holds the same two functions with other constant-pool indexes.
PVZ = {
    "InitPVZModeButton": (0x9B, None, {"9ddc2e9323157870412f299233f9ce5da8ee51e12d57af40f7a246c2dd6cb83e",
                                       "5a06fecbf9b142387beb1ed593327b619a241bf583f10c23df86dc717d664f38"}),
    "ChangeButtonArray": (0x9B, None, {"c1d9e0bdee667de57931e09f44bb748cd61146831e2311154f5079dbcc14c74a",
                                       "c8384db4613af0b7f4c0eefe36cf84385dec18aa1460bcb48f11eede63d0a268"}),
}
# The zombie panels' map name setters (all DefineFunction); two panels differ by movie copy.
ZOMBIE_MAP = "UpdateADDataUIWithIndex"
ZOMBIE_MAP_PANELS = 5
ZOMBIE_MAP_SPEC = (0x9B, None, {"f30ca4707f18b9adb68c1e10a0c8ac8e9ca34682293feb77d97c7e4f8c2278ca",
                                "5ff36f7b1b695a4bb6dac1179aa0401b4b9d1ff19e92a4dd7adf9baeae1b13a4",
                                "f775f54d692b354525dbbff9def029a3b311b1b309106b35e7b6585ba6cd4461",
                                "41e74a0e31221e534a3ac3652b79f79a7329b8cc8977e4ec8fe10e7c6f17e181",
                                "9827ae76678517b36e0490ed4c20e9b6187880be94ce0f3fcbc17f50c17ed7be",
                                "98487aef16f1cdc8c7562fb4f073e37348e553b0617594e9ed13dc65bc3cfa82",
                                "d2a7d9f5e9595099a42a59211b031097d16fb2cae5de295f28020ca19ba8b4c0"})


def _labels(kind, limit):
    """Full table names, short labels for the ones longer than limit; keyed by Chinese and by table English."""
    table = json.loads(cr.MODE_TABLE.read_text("utf-8"))
    labels = {}
    for source, english in table[kind].items():
        label = english if len(english) <= limit else table["short_labels"][kind].get(source, english)
        labels[source] = label
        if english != label:
            labels[english] = label
    return labels


def tab_labels(rel):
    return cr.mode_labels() if rel == OLD_UI else _labels("modes", TAB_MAX)


def map_labels(rel):
    return cr.map_labels() if rel == OLD_UI else _labels("maps", MAP_MAX)


def _table(labels):
    pairs = [value for item in labels.items() for value in item]
    table = cr.push(cr.TABLE)
    for i in range(0, len(pairs), cr.PAIRS_PER_PUSH * 2):
        table += cr.push(*pairs[i:i + cr.PAIRS_PER_PUSH * 2])
    return table + cr.push(len(labels)) + cr.INIT_OBJECT + cr.DEFINE_LOCAL


def _swap(target, field):
    """var v = T[target.field]; if (typeof v == "string") target.field = v;"""
    lookup = (cr.push(cr.VALUE, cr.TABLE) + cr.GET_VARIABLE + target + cr.push(field) + cr.GET_MEMBER + cr.GET_MEMBER
              + cr.DEFINE_LOCAL)
    value = cr.push(cr.VALUE) + cr.GET_VARIABLE
    replace = target + cr.push(field) + value + cr.SET_MEMBER
    test = value + cr.TYPE_OF + cr.push("string") + cr.STRICT_EQUALS + cr.NOT + cr.branch(0x9D, len(replace))
    return lookup + test + replace


PVE_BOX = cr.push("PVE_Data") + cr.GET_VARIABLE + cr.push("PVEMap_txt") + cr.GET_MEMBER
ZOMBIE_BOX = cr.push("PVZMap_txt") + cr.GET_VARIABLE


def map_suffix(labels, box=PVE_BOX):
    """Run after the original body: swap what it put in the map name box."""
    return _table(labels) + _swap(box, "text")


def pvz_prefix(labels):
    """for (i = 0; i < PVZModeArray.length; i++) swap PVZModeArray[i].PVZModeName."""
    index = cr.push(cr.INDEX) + cr.GET_VARIABLE
    array = cr.push("PVZModeArray") + cr.GET_VARIABLE
    start = _table(labels) + cr.push(cr.INDEX, 0) + cr.DEFINE_LOCAL
    check = index + array + cr.push("length") + cr.GET_MEMBER + cr.LESS + cr.NOT
    body = (_swap(array + index + cr.GET_MEMBER, "PVZModeName")
            + cr.push(cr.INDEX) + index + cr.INCREMENT + cr.SET_VARIABLE)
    loop = check + cr.branch(0x9D, len(body) + 5) + body
    return start + loop + cr.branch(0x99, -len(loop) - 5)


def _replace_body(code, name, spec, before=b"", after=b""):
    """code with bytes put around the body of the one top-level function called name."""
    opcode, length, hashes = spec
    size_at, start = cl.function_header(code, name, opcode)
    size = struct.unpack_from("<H", code, size_at)[0]
    body = code[start:start + size]
    if (length is not None and size != length) or hashlib.sha256(body).hexdigest() not in hashes:
        raise ValueError("unexpected v155 Profile %s bytecode" % name)
    body = before + body + after
    if len(body) > 0xFFFF:
        raise ValueError("Profile %s is too large" % name)
    return code[:size_at] + struct.pack("<H", len(body)) + code[size_at + 2:start] + body + code[start + size:]


def patch_pve(code, rel):
    code = _replace_body(code, "SetModeInfo", PVE["SetModeInfo"],
                         before=cr.setter_prefix("ModeNameArray", tab_labels(rel)))
    for name in ("UpdateMapBtnState", "ProcessBPShow"):
        code = _replace_body(code, name, PVE[name], after=map_suffix(map_labels(rel)))
    cr.top_level_functions(code)
    return code


def patch_pvz(code, rel):
    labels = dict(cr.map_labels())
    labels.update(tab_labels(rel))
    labels.update(PVZ_EXTRA)
    for name, spec in PVZ.items():
        code = _replace_body(code, name, spec, before=pvz_prefix(labels))
    cr.top_level_functions(code)
    return code


def patch_zombie_map(code, rel):
    code = _replace_body(code, ZOMBIE_MAP, ZOMBIE_MAP_SPEC, after=map_suffix(map_labels(rel), ZOMBIE_BOX))
    cr.top_level_functions(code)
    return code


def _zombie_panels(movie):
    """The action tags of the panels that fill the zombie pages' map name box."""
    paths = list(cl._find(movie, cl.gfx._rect_end(movie, 8) + 4, len(movie), (ZOMBIE_MAP, "PVZMap_txt")))
    if len(paths) != ZOMBIE_MAP_PANELS:
        raise ValueError("expected %d v155 zombie map panels, found %d" % (ZOMBIE_MAP_PANELS, len(paths)))
    return paths


def patch_movie(movie, rel):
    for names, patch in ((PVE, patch_pve), (PVZ, patch_pvz)):
        path = cl.action_tag(movie, names)
        movie = cl.replace_actions(movie, path, patch(movie[path[-1][2]:path[-1][3]], rel))
    for n in range(ZOMBIE_MAP_PANELS):
        path = _zombie_panels(movie)[n]     # offsets move with every panel rewritten
        movie = cl.replace_actions(movie, path, patch_zombie_map(movie[path[-1][2]:path[-1][3]], rel))
    return movie


def patch_package(raw, rel):
    candidates = list(cl.movies(raw, EXPORT))
    if len(candidates) != 1:
        raise ValueError("expected one v155 Profile movie")
    export, payload, length, start, count = candidates[0]
    updated = patch_movie(payload[start:start + count], rel)
    value = struct.pack("<iii", len(updated) + 4, 0, len(updated))
    data = payload[:length] + value + updated + payload[start + count:]
    output = upk_protected.rebuild(raw, {export: data})
    recovered = list(cl.movies(output, EXPORT))
    if len(recovered) != 1 or recovered[0][1] != data:
        raise ValueError("Profile movie failed package read-back")
    return output
