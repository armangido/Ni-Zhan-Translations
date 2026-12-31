"""Show the mode, map and status columns of the lobby's Custom Room list in English (RoomList movie).

The game's script fills plain arrays on the movie (``style``, ``map``, ``status``, one entry per room) and calls
reSetRoomList(), which builds the rows from them.  The row renderer only writes these three into text boxes (the
status colour comes from ``statusValue``, and joining a room goes by its index), and the names stay Chinese in config
because script looks modes and maps up by them.  So, as for the Queue tab and the New Room lists, the function gets a
prefix that swaps the names in place and then runs unchanged.

Labels: mode and map names come from translations/v155/maps-modes.json (the New Room short labels, the columns are
narrow); status words from overrides/room-list-captions.json.
"""
import json
from pathlib import Path

import channel_list_gfx as cl
import create_room_gfx as cr

PATHS = ("CookedPC/UI/TGUI_Movies_NewUI.upk",)
EXPORT = "RoomList"
FUNCTION = "reSetRoomList"
# The movie has a second, 28-byte reSetRoomList on its root that only forwards; this name picks the list's own script.
MARKER = "ShowRoomDetailTip"
BODY_LENGTH = 1210
BODY_SHA256S = {"8d6bed0ad21e73f9bba0082d56401f7d851a50526adf5a09ace72c503ec65434"}
CAPTIONS = Path(__file__).resolve().parents[1] / "overrides" / "room-list-captions.json"

ROWS = "nzTranslationRows"
THIS = b"\x96\x02\x00\x04\x01"    # push register 1


def columns():
    """array name on the movie -> lookup table for it."""
    status = json.loads(CAPTIONS.read_text("utf-8"))["status"]
    return (("style", cr.mode_labels()), ("map", cr.map_labels()), ("status", status))


def column_prefix(array, labels):
    """var A = this._parent._parent[array]; var T = {...}; for each i: if T[A[i]] is a string, A[i] = T[A[i]]."""
    start = (cr.push(ROWS) + THIS + cr.push("_parent") + cr.GET_MEMBER + cr.push("_parent") + cr.GET_MEMBER
             + cr.push(array) + cr.GET_MEMBER + cr.DEFINE_LOCAL)
    return start + cr.setter_prefix(ROWS, labels)


def prefix():
    return b"".join(column_prefix(array, labels) for array, labels in columns())


def patch_movie(movie):
    path = cl.action_tag(movie, (FUNCTION, MARKER))
    code = movie[path[-1][2]:path[-1][3]]
    code = cl.prefix_function(code, FUNCTION, 0x8E, BODY_LENGTH, BODY_SHA256S, prefix())
    cr.top_level_functions(code)
    return cl.replace_actions(movie, path, code)


def patch_package(raw):
    return cl.rewrite_movie(raw, EXPORT, patch_movie)
