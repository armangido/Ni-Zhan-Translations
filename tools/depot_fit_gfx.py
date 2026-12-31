"""Make the Depot's and the Store's item names fit their boxes (AvatarRoom, NewLibrary, AvatarEquipDetail and ShopRoom movies).

The English names are longer than the Chinese ones and were cut off.  The fields are found by their library
symbol and instance name (not by text: the game fills them at run time), and get a smaller font; the slot
name, the tooltip title and the Store card name also wrap, in a box tall enough for a second line:

  LabelSetName.textField                    item card name        18 -> 15
  ItemTip_Library.WeaponName                tooltip title         24 -> 18, two lines
  AvatarEquipDetailItemRenderer.ItemName    equipment slot name   16 -> 12, two lines
  LabelName.Name (ShopRoom)                 Store card name       18 -> 14, two lines

A field that does not have the size listed here is left alone."""
import struct

import channel_list_gfx as cl
import gfx_writer as gfx
import upk_protected

PATHS = ("CookedPC/UI/TGUI_Movies_NewUI.upk", "CookedPC/UI/TGUI_Movies_NewUI_Two.upk")
# movie -> [(symbol, instance, old size, new size, new height in pixels or None)]
FITS = {
    "AvatarRoom": [("LabelSetName", "textField", 18, 15, None)],
    "NewLibrary": [("ItemTip_Library", "WeaponName", 24, 18, 50)],
    "AvatarEquipDetail": [("AvatarEquipDetailItemRenderer", "ItemName", 16, 12, 34)],
    # Store cards (new UI): names like "Standard EXP Bonus Card" were cut at the game's size 18.
    # The longest ones ("Sacred King's Punishment - Glock") still ran past it at 14, so they wrap.
    "ShopRoom": [("LabelName", "Name", 18, 14, 34)],
}


def _children(movie, start, stop):
    """Named placements of one sprite -> {instance name: {character ids}}."""
    found = {}
    for code, _hdr, at, end, _long in gfx.split_tags(movie, start, stop):
        if code not in (26, 70):
            continue
        flags = movie[at]
        p = at + 1
        more = 0
        if code == 70:
            more = movie[p]
            p += 1
        p += 2                                                  # depth
        if code == 70 and more & 0x08:
            p = movie.index(b"\0", p) + 1
        if not flags & 0x02 or not flags & 0x20:                # needs a character and a name
            continue
        cid = struct.unpack_from("<H", movie, p)[0]
        p += 2
        if flags & 0x04:
            p = _skip_matrix(movie, p)
        if flags & 0x08:
            p = _skip_cxform(movie, p)
        if flags & 0x10:
            p += 2
        name = movie[p:movie.index(b"\0", p)].decode("utf-8", "replace")
        found.setdefault(name, set()).add(cid)
    return found


class _Bits:
    def __init__(self, data, at):
        self.data, self.bit = data, at * 8

    def take(self, n):
        value = 0
        for _ in range(n):
            value = value << 1 | (self.data[self.bit >> 3] >> (7 - (self.bit & 7)) & 1)
            self.bit += 1
        return value

    def end(self):
        return (self.bit + 7) // 8


def _skip_matrix(data, at):
    b = _Bits(data, at)
    for _ in range(2):                                          # scale, rotate
        if b.take(1):
            n = b.take(5)
            b.take(2 * n)
    n = b.take(5)
    b.take(2 * n)
    return b.end()


def _skip_cxform(data, at):
    b = _Bits(data, at)
    add, mult, n = b.take(1), b.take(1), b.take(4)
    b.take(4 * n * (add + mult))
    return b.end()


def symbols(movie, start):
    """-> {symbol name: {instance name: {character ids}}} for the movie's exported sprites."""
    names, sprites = {}, {}
    for code, _hdr, at, end, _long in gfx.split_tags(movie, start, len(movie)):
        if code == 56:
            count, p = struct.unpack_from("<H", movie, at)[0], at + 2
            for _ in range(count):
                cid = struct.unpack_from("<H", movie, p)[0]
                z = movie.index(b"\0", p + 2)
                names[movie[p + 2:z].decode("utf-8", "replace")] = cid
                p = z + 1
        elif code == 39:
            sprites[struct.unpack_from("<H", movie, at)[0]] = (at + 4, end)
    return {name: _children(movie, *sprites[cid]) for name, cid in names.items() if cid in sprites}


def fit_field(payload, old, new, height):
    """One DefineEditText -> the same field with the new font size (and box height), or None if it differs."""
    rect, at = gfx.read_rect(payload, 2)
    flags = int.from_bytes(payload[at:at + 2], "big")
    p = at + 2
    if flags & 0x0100:
        p += 2
    if flags & 0x0080:
        p = payload.index(b"\0", p) + 1
    if not flags & 0x0180 or struct.unpack_from("<H", payload, p)[0] != old * 20:
        return None
    out = bytearray(payload)
    struct.pack_into("<H", out, p, new * 20)
    tail = bytes(out[p:]).replace(b'size="%d"' % old, b'size="%d"' % new)
    out = bytes(out[:p]) + tail
    if height:
        out = out[:at] + struct.pack(">H", flags | 0x6000) + out[at + 2:]      # WordWrap, Multiline
        grow = height * 20 - (rect[3] - rect[2])
        if grow > 0:
            rect = [rect[0], rect[1], rect[2] - grow // 2, rect[3] + grow - grow // 2]
            out = out[:2] + gfx.rect_bytes(rect) + out[at:]
    return out


def fit_movie(movie, fits):
    """-> (movie with the listed fields made to fit, names of the fields changed)."""
    start = gfx._rect_end(movie, 8) + 4
    table = symbols(movie, start)
    wanted, done = {}, []
    for symbol, instance, old, new, height in fits:
        for cid in table.get(symbol, {}).get(instance, ()):
            wanted[cid] = (old, new, height, "%s.%s" % (symbol, instance))
    out = bytearray(movie[:start])
    for code, hdr, at, end, long_form in gfx.split_tags(movie, start, len(movie)):
        payload = movie[at:end]
        row = wanted.get(struct.unpack_from("<H", payload)[0]) if code == 37 else None
        changed = fit_field(payload, *row[:3]) if row else None
        if changed is None:
            out += movie[hdr:end]
        else:
            out += gfx.tag_bytes(code, changed, long_form)
            done.append(row[3])
    struct.pack_into("<I", out, 4, len(out))
    return bytes(out), done


def patch_package(raw, report=None):
    """Fit the listed fields of every movie of this package that has them."""
    changes = {}
    for name, fits in FITS.items():
        for export, payload, length, start, count in cl.movies(raw, name):
            movie = payload[start:start + count]
            if movie[:3] != b"GFX":
                continue
            updated, done = fit_movie(movie, fits)
            if not done:
                continue
            value = struct.pack("<iii", len(updated) + 4, 0, len(updated))
            changes[export] = payload[:length] + value + updated + payload[start + count:]
            if report is not None:
                report += ["%s: %s" % (name, item) for item in sorted(set(done))]
    return upk_protected.rebuild(raw, changes) if changes else raw
