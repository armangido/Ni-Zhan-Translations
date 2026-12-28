"""Translate the dropdown entries of the room search window (findRoomList movie).

The game's script fills the window's combo boxes through globals that these setters show:

    OnSetDrop_ModeNames()      cbMode.dataProvider        = Drop_ModeNames
    OnSetDrop_SubModeNames()   cbSubMode.dataProvider     = Drop_SubModeNames
    OnSetDrop_MapNames()       cbMap.dataProvider         = built from Drop_MapNames
    OnSetDrop_Target()         cbTarget.dataProvider      = Drop_Target
    OnSetDrop_TargetValue()    cbTargetValue.dataProvider = Drop_TargetValue

The choice goes back to the game by selectedIndex, so, as for the New Room dialog
(create_room_gfx.py), each setter works on a translated local copy of its array. The names script
looks things up by stay Chinese. Labels: translations/v155/maps-modes.json short labels, plus
overrides/find-room-captions.json.
"""
import json
from pathlib import Path

import channel_list_gfx as cl
import create_room_gfx as cr
import room_settings_gfx as rs
import upk_protected

PATHS = ("CookedPC/UI/TGUI_Movies_NewUI.upk",)
EXPORT = "findRoomList"
CAPTIONS = Path(__file__).resolve().parents[1] / "overrides" / "find-room-captions.json"


def labels(kind):
    out = {}
    if kind == "modes":
        out.update(cr.mode_labels())
    if kind == "maps":
        out.update(cr.map_labels())
    out.update(json.loads(CAPTIONS.read_text("utf-8"))["lists"])
    return out


# name -> (DefineFunction opcode, array global, label kind, body length, accepted body sha256s)
SETTERS = {
    "OnSetDrop_ModeNames": (0x8E, "Drop_ModeNames", "modes", 110,
                            {"e3f3aaa77dad5f39005821cc28c6fb1f467f0426f914a53a4176573dfc636309"}),
    "OnSetDrop_SubModeNames": (0x8E, "Drop_SubModeNames", "modes", 220,
                               {"e42e4aac2eacae53ca0cd3409e19a73ff3aef2eb1ff82181f6e6410b41679642"}),
    "OnSetDrop_MapNames": (0x8E, "Drop_MapNames", "maps", 125,
                           {"97c02ad303fdd7a238f32ae41d640a053fb189548e43b89bea75d7b4f955baa1"}),
    "OnSetDrop_Target": (0x8E, "Drop_Target", "other", 166,
                         {"21fa1b14cf9af1cd738270e3738f1faa71a66a9a68e9988b65f79c2200455953"}),
    "OnSetDrop_TargetValue": (0x8E, "Drop_TargetValue", "other", 166,
                              {"3736c0b96c41f193d9795587ae42db3360b9a2e5f855321e20bfb5881d49071e"}),
}


def prefix_for(name):
    _opcode, array, kind, _length, _hashes = SETTERS[name]
    return cr.setter_prefix(array, labels(kind))


def patch_movie(movie, setters=None):
    names = SETTERS if setters is None else setters
    path = cl.action_tag(movie, names)
    code = movie[path[-1][2]:path[-1][3]]
    for name, (opcode, _array, _kind, length, hashes) in names.items():
        code = cl.prefix_function(code, name, opcode, length, hashes, prefix_for(name))
    cr.top_level_functions(code)
    return cl.replace_actions(movie, path, code)


def patch_package(raw, setters=None):
    return cl.rewrite_movie(raw, EXPORT, lambda movie: patch_movie(movie, setters))
