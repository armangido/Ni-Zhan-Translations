"""Guarded text-only editor for Scaleform GFX / SWF movies.

Changes ONLY text: DefineEditText initial text, AS1/AS2 constant-pool and
push strings, AVM2 (ABC) string constants.  Two opt-in layout helpers, both
driven by per-movie override files: a right-aligned label may grow to the
left (ui-field-width.json), a field may get a new box and alignment
(ui-field-box.json), and a static text listed by its glyphs becomes a
same-ID text field with English (ui-static-text.json).  Never touches shapes,
fonts or bitmaps.  Every length (tag, sprite, movie) is recomputed; anything that is
not understood raises ``Refused`` so the caller can skip the movie.

``translate(text) -> str | None`` decides what is replaced (exact match only).
"""
import re
import struct
import zlib

import gfx_readonly as gfx


class Refused(ValueError):
    pass


JUMPS = (0x99, 0x9D)            # ActionJump, ActionIf
UTF8_MIN_VERSION = 6


def _rect_end(data, start):
    return gfx._rect_end(data, start, len(data))


def split_tags(data, at, end):
    """List of (code, hdr_start, payload_start, payload_end, long_form) up to and incl. End tag."""
    out = []
    while at + 2 <= end:
        hdr = at
        rec = struct.unpack_from("<H", data, at)[0]
        at += 2
        code, ln = rec >> 6, rec & 63
        long_form = ln == 63
        if long_form:
            if at + 4 > end:
                raise Refused("truncated long tag")
            ln = struct.unpack_from("<I", data, at)[0]
            at += 4
        if at + ln > end:
            raise Refused("tag overruns container")
        out.append((code, hdr, at, at + ln, long_form))
        at += ln
        if code == 0:
            if at != end:
                raise Refused("bytes after End tag")
            return out
    raise Refused("missing End tag")


def tag_bytes(code, payload, long_form):
    if long_form or len(payload) >= 63:
        return struct.pack("<HI", (code << 6) | 63, len(payload)) + payload
    return struct.pack("<H", (code << 6) | len(payload)) + payload


class Edits:
    def __init__(self):
        self.done = []       # (kind, old, new)
        self.skipped = []    # (kind, old, reason)
        self.seen = []       # every decodable string met (for verification)
        self.resized = []    # (source text, old width px, new width px)
        self.symbol_fields = {}   # character id -> ui-symbol-text.json row


def _tr(translate, raw, kind, ed, utf8_ok=True):
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    ed.seen.append(text)
    if not gfx_has_han(text) and not any(k in text for k in getattr(translate, "latin", ())):
        return None
    if not utf8_ok:
        ed.skipped.append((kind, text, "movie version < 6 (code page text)"))
        return None
    new = translate(text)
    if new is None or new == text:
        return None
    if "\0" in new:
        raise Refused("translation contains NUL")
    ed.done.append((kind, text, new))
    return new.encode("utf-8")


HAN = re.compile("[\u3400-\u9fff\uf900-\ufaff]")


def gfx_has_han(text):
    return HAN.search(text) is not None


# --------------------------------------------------------------- DefineEditText
def read_rect(p, at):
    """SWF RECT at `at` -> ([xmin, xmax, ymin, ymax] in twips, end offset)."""
    nbits = p[at] >> 3
    size = (5 + 4 * nbits + 7) // 8
    bits = int.from_bytes(p[at:at + size], "big")
    vals = []
    for i in range(4):
        v = (bits >> (size * 8 - 5 - nbits * (i + 1))) & ((1 << nbits) - 1)
        vals.append(v - (1 << nbits) if nbits and v >> (nbits - 1) else v)
    return vals, at + size


def rect_bytes(vals):
    nbits = max(max(v.bit_length() + 1 for v in vals), 1)
    if nbits > 31:
        raise Refused("RECT value out of range")
    bits = nbits
    for v in vals:
        bits = (bits << nbits) | (v & ((1 << nbits) - 1))
    size = (5 + 4 * nbits + 7) // 8
    return (bits << (size * 8 - 5 - 4 * nbits)).to_bytes(size, "big")


def _widen(p, at_rect, rect_end, flags, layout_at, text, translate, ed):
    """Grow a right-aligned field to the left so a longer label fits; the right edge stays put."""
    widths = getattr(translate, "widths", None)
    row = (widths or {}).get(text.strip())
    if not row or not flags & 0x0020 or p[layout_at] != 1:   # right-aligned only
        return p
    measured, want = row
    vals, _ = read_rect(p, at_rect)
    old = vals[1] - vals[0]
    if abs(old - measured * 20) > 20 or want * 20 <= old:     # another layout of the movie: leave it
        return p
    vals[0] = vals[1] - int(round(want * 20))
    ed.resized.append((text.strip(), old / 20, want))
    return p[:at_rect] + rect_bytes(vals) + p[rect_end:]


ALIGN = {"left": 0, "right": 1, "center": 2}


def _box(p, rect_end, flags, layout_at, source, translate, ed):
    """Give one field a new box (movie pixels) and alignment (ui-field-box.json)."""
    row = (getattr(translate, "boxes", None) or {}).get(source.strip())
    if not row:
        return p
    vals, _ = read_rect(p, 2)
    old = vals[1] - vals[0]
    if abs(old - row["measured"] * 20) > 2:     # another field with the same placeholder
        return p
    out = bytearray(p)
    if "align" in row:
        if not flags & 0x0020:
            raise Refused("field without layout cannot be realigned")
        out[layout_at] = ALIGN[row["align"]]
    box = [int(round(v * 20)) for v in row["box"]]
    if not (box[0] < box[1] and box[2] < box[3]):
        raise Refused("empty field box")
    ed.resized.append((source.strip(), old / 20, (box[1] - box[0]) / 20))
    return bytes(out[:2]) + rect_bytes(box) + bytes(out[rect_end:])


def _wrap(p, rect_end, flags, height_at, source, translate, ed):
    """Turn a one-line name field into a taller, wrapped one with a smaller font (ui-field-wrap.json)."""
    row = (getattr(translate, "wraps", None) or {}).get(source.strip())
    if not row or height_at is None:
        return p
    vals, _ = read_rect(p, 2)
    old = vals[1] - vals[0]
    if abs(old - row["measured"] * 20) > 2:     # another field with the same placeholder
        return p
    grow = int(round(row["height"] * 20)) - (vals[3] - vals[2])
    vals[1] = vals[0] + int(round(row["width"] * 20))
    vals[2] -= grow // 2
    vals[3] += grow - grow // 2
    out = bytearray(p)
    struct.pack_into(">H", out, rect_end, flags | 0x6000)      # WordWrap, Multiline
    struct.pack_into("<H", out, height_at, row["font"] * 20)
    ed.resized.append((source.strip(), old / 20, row["width"]))
    return bytes(out[:2]) + rect_bytes(vals) + bytes(out[rect_end:])


def edit_text_payload(p, translate, ed, utf8_ok):
    end = len(p)
    rect_end = at = _rect_end(p, 2)
    flags = int.from_bytes(p[at:at + 2], "big")
    at += 2

    def cstr(a):
        e = p.find(b"\0", a)
        if e < 0:
            raise Refused("unterminated string")
        return e

    if flags & 0x0100:
        at += 2
    if flags & 0x0080:
        at = cstr(at) + 1
    height_at = None
    if flags & 0x0180:
        height_at = at
        at += 2
    if flags & 0x0400:
        at += 4
    if flags & 0x0200:
        at += 2
    layout_at = at
    if flags & 0x0020:
        at += 9
    e = cstr(at)                      # variable name
    at = e + 1
    if not flags & 0x8000:
        return p
    e = cstr(at)
    if e + 1 != end:
        raise Refused("trailing DefineEditText bytes")
    source = p[at:e]
    new = _tr(translate, source, "DefineEditText", ed, utf8_ok)
    out = p if new is None else p[:at] + new + b"\0"
    if new is not None:
        px = (getattr(translate, "fonts", None) or {}).get(source.decode("utf-8").strip())
        if px and height_at is not None and struct.unpack_from("<H", out, height_at)[0] > px * 20:
            out = out[:height_at] + struct.pack("<H", px * 20) + out[height_at + 2:]
        boxed = _box(out, rect_end, flags, layout_at, source.decode("utf-8"), translate, ed)
        if boxed is not out:
            return boxed
        out = _widen(out, 2, rect_end, flags, layout_at, source.decode("utf-8"), translate, ed)
        out = _wrap(out, rect_end, flags, height_at, source.decode("utf-8"), translate, ed)
    return out


# --------------------------------------------------------------- text inside a named button symbol
def _placed_id(code, p):
    """Character id placed by a PlaceObject2 (26) / PlaceObject3 (70) tag, else None."""
    f1, f2, at = p[0], 0, 1
    if code == 70:
        f2, at = p[1], 2
    if not f1 & 0x02:
        return None
    at += 2                                     # depth
    if code == 70 and (f2 & 0x08 or (f2 & 0x10 and f1 & 0x02)):
        at = p.index(b"\0", at) + 1             # class name
    return int.from_bytes(p[at:at + 2], "little")


def symbol_fields(data, at, end, specs):
    """specs: {exported symbol name: row}.  -> {text field id: row} for the fields placed by that symbol
    and by nothing else (a field another symbol also shows is left as it is)."""
    names, placed = {}, {}
    for code, _hdr, ps, pe, _long in split_tags(data, at, end):
        p = bytes(data[ps:pe])
        if code == 56:                          # ExportAssets
            q = 2
            for _ in range(int.from_bytes(p[:2], "little")):
                e = p.index(b"\0", q + 2)
                names[p[q + 2:e].decode("utf-8", "replace")] = int.from_bytes(p[q:q + 2], "little")
                q = e + 1
        elif code == 39:
            ids = placed.setdefault(int.from_bytes(p[:2], "little"), set())
            for c2, _h, s2, e2, _l in split_tags(p, 4, len(p)):
                if c2 in (26, 70):
                    ids.add(_placed_id(c2, p[s2:e2]))
    out = {}
    for name, row in specs.items():
        sid = names.get(name)
        for cid in placed.get(sid, ()):
            if not any(cid in ids for other, ids in placed.items() if other != sid):
                out[cid] = row
    return out


def reshape_field(p, row, ed):
    """Smaller font and a sideways shift for one text field whose width is the measured one."""
    vals, rect_end = read_rect(p, 2)
    if abs((vals[1] - vals[0]) - row["width"] * 20) > 20:
        return p
    flags = int.from_bytes(p[rect_end:rect_end + 2], "big")
    if not flags & 0x0180 or not flags & 0x0100:
        return p
    height_at = rect_end + 2 + 2 + ((p.index(b"\0", rect_end + 4) + 1 - (rect_end + 4)) if flags & 0x0080 else 0)
    if struct.unpack_from("<H", p, height_at)[0] != row["from_font"] * 20:
        return p
    shift = int(round(row["shift"] * 20))
    rect = rect_bytes([vals[0] + shift, vals[1] + shift, vals[2], vals[3]])
    rest = bytearray(p[rect_end:])
    struct.pack_into("<H", rest, height_at - rect_end, row["font"] * 20)
    ed.resized.append(("#%d" % int.from_bytes(p[:2], "little"), row["from_font"], row["font"]))
    return p[:2] + rect + bytes(rest)


# --------------------------------------------------------------- DefineText (static text)
class _Bits:
    def __init__(self, data, at):
        self.d, self.pos = data, at * 8

    def u(self, n):
        v = 0
        for _ in range(n):
            if self.pos >> 3 >= len(self.d):
                raise Refused("truncated bit field")
            v = (v << 1) | ((self.d[self.pos >> 3] >> (7 - (self.pos & 7))) & 1)
            self.pos += 1
        return v

    def s(self, n):
        v = self.u(n)
        return v - (1 << n) if n and v >> (n - 1) else v

    def end(self):
        return (self.pos + 7) >> 3


def static_text(p, tag):
    """DefineText/DefineText2 -> dict(id, rect twips, tx, ty, font, height, color, glyphs) or Refused."""
    cid = int.from_bytes(p[:2], "little")
    rect, at = read_rect(p, 2)
    b = _Bits(p, at)
    if b.u(1):
        raise Refused("scaled static text")
    if b.u(1):
        raise Refused("rotated static text")
    n = b.u(5)
    tx, ty = b.s(n), b.s(n)
    at = b.end()
    gbits, abits = p[at], p[at + 1]
    at += 2
    font = color = height = None
    glyphs = []
    while True:
        if at >= len(p):
            raise Refused("unterminated DefineText")
        flags = p[at]
        at += 1
        if flags == 0:
            break
        if flags & 0x08:
            font = int.from_bytes(p[at:at + 2], "little"); at += 2
        if flags & 0x04:
            k = 4 if tag == 33 else 3
            color = bytes(p[at:at + k]) + (b"\xff" if k == 3 else b""); at += k
        if flags & 0x01:
            at += 2
        if flags & 0x02:
            at += 2
        if flags & 0x08:
            height = int.from_bytes(p[at:at + 2], "little"); at += 2
        count = p[at]
        at += 1
        b = _Bits(p, at)
        for _ in range(count):
            glyphs.append(b.u(gbits))
            b.s(abits)
        at = b.end()
    if at != len(p):
        raise Refused("trailing DefineText bytes")
    return dict(id=cid, rect=rect, tx=tx, ty=ty, font=font, height=height, color=color, glyphs=glyphs)


def static_text_payload(p, tag, translate, ed):
    """Swap one static text (drawn glyphs, no characters) for a same-ID read-only text field with English.

    The field keeps the font, size and colour, and its right edge stays where the drawn text ended. An entry
    with "lines" is a paragraph instead: left-aligned, wrapping inside "width", tall enough for that many lines.
    Returns (tag code, payload)."""
    table = getattr(translate, "static", None)
    if not table:
        return tag, p
    try:
        st = static_text(p, tag)
    except (Refused, IndexError) as e:
        ed.skipped.append(("DefineText", "", "unparsed: %s" % e))
        return tag, p
    hit = table.get(" ".join(str(g) for g in st["glyphs"]))
    if not hit or st["font"] is None or st["height"] is None:
        return tag, p
    english = hit["english"].encode("utf-8")
    if b"\0" in english:
        raise Refused("translation contains NUL")
    x1, y0, y1 = st["rect"][1] + st["tx"], st["rect"][2] + st["ty"], st["rect"][3] + st["ty"]
    flags = 0x8D31  # HasText ReadOnly HasTextColor HasFont / HasLayout NoSelect UseOutlines
    if hit.get("lines"):
        # a paragraph: left-aligned and wrapping, starting where the drawn text started
        x0 = st["rect"][0] + st["tx"]
        x1 = x0 + int(round(hit["width"] * 20))
        rect = rect_bytes([x0 - 40, x1 + 40, y0 - 20, y0 + hit["lines"] * (st["height"] + 60) + 60])
        flags |= 0x6000  # WordWrap Multiline
        layout = bytes(7) + (40).to_bytes(2, "little")            # left-aligned, leading 2 px
    else:
        x0 = x1 - int(round(hit["width"] * 20))
        rect = rect_bytes([x0, x1 + 40, y0 - 20, y1 + 60])
        layout = bytes([1]) + bytes(6) + (40).to_bytes(2, "little")   # right-aligned, leading 2 px
        if hit.get("align") == "center":    # a heading centred over the drawn text stays centred
            middle = (st["rect"][0] + st["rect"][1]) // 2 + st["tx"]
            half = int(round(hit["width"] * 10))
            rect = rect_bytes([middle - half - 40, middle + half + 40, y0 - 20, y1 + 60])
            layout = bytes([2]) + bytes(6) + (40).to_bytes(2, "little")
    body = (st["id"].to_bytes(2, "little") + rect + flags.to_bytes(2, "big") + st["font"].to_bytes(2, "little")
            + st["height"].to_bytes(2, "little") + (st["color"] or b"\xff\xff\xff\xff") + layout + b"\0"
            + english + b"\0")
    ed.done.append(("DefineText", hit["source"], hit["english"]))
    ed.seen.append(hit["english"])
    return 37, body


# --------------------------------------------------------------- AS1/AS2
def _split_actions(p, skip):
    at, end, acts = skip, len(p), []
    while at < end:
        code = p[at]
        if code == 0:
            return acts, p[at + 1:]
        if code < 0x80:
            acts.append((code, None)); at += 1
            continue
        if at + 3 > end:
            raise Refused("truncated action")
        n = struct.unpack_from("<H", p, at + 1)[0]
        if at + 3 + n > end:
            raise Refused("action overruns tag")
        acts.append((code, p[at + 3:at + 3 + n])); at += 3 + n
    raise Refused("missing action terminator")


def _pool(body, translate, ed, utf8_ok):
    cnt = struct.unpack_from("<H", body, 0)[0]
    q, items = 2, []
    for _ in range(cnt):
        e = body.find(b"\0", q)
        if e < 0:
            raise Refused("unterminated pool string")
        items.append(body[q:e]); q = e + 1
    if q != len(body):
        raise Refused("pool length mismatch")
    new = []
    for it in items:
        n_ = _tr(translate, it, "AS constant", ed, utf8_ok)
        new.append(it if n_ is None else n_)
    return body if new == items else struct.pack("<H", cnt) + b"".join(i + b"\0" for i in new)


def _push(body, translate, ed, utf8_ok):
    q, parts, sizes = 0, [], {1: 4, 2: 0, 3: 0, 4: 1, 5: 1, 6: 8, 7: 4, 8: 1, 9: 2}
    while q < len(body):
        t = body[q]
        if t == 0:
            e = body.find(b"\0", q + 1)
            if e < 0:
                raise Refused("unterminated push string")
            s = body[q + 1:e]
            n_ = _tr(translate, s, "AS push", ed, utf8_ok)
            parts.append(b"\0" + (s if n_ is None else n_) + b"\0")
            q = e + 1
        elif t in sizes:
            parts.append(body[q:q + 1 + sizes[t]]); q += 1 + sizes[t]
        else:
            raise Refused("unknown push type")
    if q != len(body):
        raise Refused("push overruns")
    return b"".join(parts)


def actions_payload(p, skip, translate, ed, utf8_ok):
    """Rewrite top-level ConstantPool / Push strings of one action list."""
    acts, rest = _split_actions(p, skip)
    has_jump = any(c in JUMPS for c, _ in acts)
    out, changed = [], False
    for idx, (code, body) in enumerate(acts):
        nb = body
        if code == 0x88:
            nb = _pool(body, translate, ed, utf8_ok)
        elif code == 0x96:
            nb = _push(body, translate, ed, utf8_ok)
        if nb != body:
            if has_jump and idx != 0:
                raise Refused("string action after a branch in the same script")
            changed = True
        out.append((code, nb))
    if not changed:
        return p
    res = bytearray(p[:skip])
    for code, body in out:
        res += bytes([code]) if body is None else struct.pack("<BH", code, len(body)) + body
    return bytes(res) + b"\0" + rest


# --------------------------------------------------------------- ABC
def _u30(b, at):
    v = 0
    for i in range(5):
        c = b[at]; at += 1
        v |= (c & 0x7F) << (7 * i)
        if not c & 0x80:
            return v, at
    raise Refused("bad u30")


def _w30(v):
    out = bytearray()
    while True:
        c = v & 0x7F; v >>= 7
        if v:
            out.append(c | 0x80)
        else:
            out.append(c); return bytes(out)


def abc_payload(abc, translate, ed, utf8_ok):
    at = 4
    for _ in range(2):          # ints, uints
        n, at = _u30(abc, at)
        for _ in range(max(n - 1, 0)):
            _, at = _u30(abc, at)
    n, at = _u30(abc, at)       # doubles
    at += 8 * max(n - 1, 0)
    count_at = at
    n, at = _u30(abc, at)
    start = at
    items = []
    for _ in range(max(n - 1, 0)):
        ln, at = _u30(abc, at)
        if at + ln > len(abc):
            raise Refused("ABC string overruns")
        items.append(abc[at:at + ln]); at += ln
    end = at
    new_items = []
    for it in items:
        n_ = _tr(translate, it, "ABC string", ed, utf8_ok)
        new_items.append(it if n_ is None else n_)
    if new_items == items:
        return abc
    body = b"".join(_w30(len(i)) + i for i in new_items)
    return abc[:start] + body + abc[end:]


# --------------------------------------------------------------- PlaceObject clip actions
# Scaleform GFx::Controls components (buttons, tabs...) keep their inspectable
# properties, e.g. ``labelID``, in an init clip action of the PlaceObject2/3 tag:
# ConstantPool strings that the following Push actions index.  Only the pool
# strings change; every enclosing length (pool action, clip record, tag) is rebuilt.
CLIP_KEYPRESS = 0x00020000


def _skip_bits_struct(p, at, kind):
    """Byte offset after a MATRIX (kind 'm') or CXFORM (kind 'c') starting at ``at``."""
    bitpos = at * 8

    def bits(n):
        nonlocal bitpos
        if (bitpos + n + 7) // 8 > len(p):
            raise Refused("truncated PlaceObject")
        v = 0
        for _ in range(n):
            v = (v << 1) | ((p[bitpos >> 3] >> (7 - (bitpos & 7))) & 1)
            bitpos += 1
        return v

    if kind == "m":
        if bits(1):
            n = bits(5); bits(n); bits(n)
        if bits(1):
            n = bits(5); bits(n); bits(n)
        n = bits(5); bits(n); bits(n)
    else:
        has_add, has_mul = bits(1), bits(1)
        n = bits(4)
        if has_mul:
            bits(n); bits(n); bits(n); bits(n)
        if has_add:
            bits(n); bits(n); bits(n); bits(n)
    return (bitpos + 7) // 8


def place_object_payload(p, v3, translate, ed, utf8_ok):
    """PlaceObject2 (26) / PlaceObject3 (70): translate strings inside clip actions."""
    f1, f2, at = p[0], 0, 1
    if v3:
        f2, at = p[1], 2
    if not f1 & 0x80:
        return p
    at += 2                                     # depth
    if v3 and (f2 & 0x08 or (f2 & 0x10 and f1 & 0x02)):
        at = p.index(b"\0", at) + 1             # class name
    if f1 & 0x02:
        at += 2
    if f1 & 0x04:
        at = _skip_bits_struct(p, at, "m")
    if f1 & 0x08:
        at = _skip_bits_struct(p, at, "c")
    if f1 & 0x10:
        at += 2
    if f1 & 0x20:
        at = p.index(b"\0", at) + 1
    if f1 & 0x40:
        at += 2
    if v3 and f2 & 0x01:
        raise Refused("PlaceObject3 with filters")
    if v3 and f2 & 0x02:
        at += 1
    if at + 6 > len(p):
        raise Refused("truncated clip actions")
    head_end = at + 6                           # reserved u16 + all-events u32
    at = head_end
    records = []
    while True:
        if at + 4 > len(p):
            raise Refused("truncated clip action records")
        flags = struct.unpack_from("<I", p, at)[0]
        at += 4
        if flags == 0:
            break
        if at + 4 > len(p):
            raise Refused("truncated clip action record")
        size = struct.unpack_from("<I", p, at)[0]
        at += 4
        if at + size > len(p):
            raise Refused("clip action record overruns tag")
        records.append((flags, p[at:at + size]))
        at += size
    if at != len(p):
        raise Refused("bytes after clip actions")
    out, changed = bytearray(p[:head_end]), False
    for flags, body in records:
        nb = actions_payload(body, 1 if flags & CLIP_KEYPRESS else 0, translate, ed, utf8_ok)
        changed |= nb != body
        out += struct.pack("<II", flags, len(nb)) + nb
    out += b"\0\0\0\0"
    return bytes(out) if changed else p


# --------------------------------------------------------------- tag walk
def rewrite_tags(data, at, end, translate, ed, utf8_ok):
    out = bytearray()
    for code, hdr, ps, pe, long_form in split_tags(data, at, end):
        p = bytes(data[ps:pe])
        out_code = code
        if code == 37:
            np_ = edit_text_payload(p, translate, ed, utf8_ok)
            row = ed.symbol_fields.get(int.from_bytes(p[:2], "little"))
            if row:
                np_ = reshape_field(np_, row, ed)
        elif code in (11, 33):
            out_code, np_ = static_text_payload(p, code, translate, ed)
        elif code == 12:
            np_ = actions_payload(p, 0, translate, ed, utf8_ok)
        elif code == 59:
            np_ = actions_payload(p, 2, translate, ed, utf8_ok)
        elif code in (26, 70):
            snap = (len(ed.done), len(ed.skipped), len(ed.seen))
            try:
                np_ = place_object_payload(p, code == 70, getattr(translate, "label", translate), ed, utf8_ok)
            except (Refused, ValueError, IndexError, struct.error) as e:
                # one unparsable placement must not cost the whole movie
                del ed.done[snap[0]:], ed.seen[snap[2]:]
                ed.skipped[snap[1]:] = [("PlaceObject", "", "unparsed: %s" % e)]
                np_ = p
        elif code == 82:
            e = p.find(b"\0", 4)
            if e < 0:
                raise Refused("bad DoABC name")
            na = abc_payload(p[e + 1:], translate, ed, utf8_ok)
            np_ = p if na == p[e + 1:] else p[:e + 1] + na
        elif code == 72:
            np_ = abc_payload(p, translate, ed, utf8_ok)
        elif code == 39:
            if len(p) < 4:
                raise Refused("truncated DefineSprite")
            inner = rewrite_tags(p, 4, len(p), translate, ed, utf8_ok)
            np_ = p[:4] + inner if inner != p[4:] else p
        else:
            np_ = p
        if np_ is p:
            out += data[hdr:pe]
        else:
            out += tag_bytes(out_code, np_, long_form)
    return bytes(out)


def edit_movie(data, translate):
    """Return (new_movie_bytes, Edits).  Identical bytes when nothing matched."""
    data = bytes(data)
    sig = data[:3]
    if sig not in (b"FWS", b"GFX", b"CWS", b"CFX"):
        raise Refused("unsupported movie signature")
    compressed = sig in (b"CWS", b"CFX")
    size = struct.unpack_from("<I", data, 4)[0]
    if compressed:
        d = zlib.decompressobj()
        try:
            body = d.decompress(data[8:], size - 8 + 1)
        except zlib.error as e:
            raise Refused("zlib: %s" % e)
        if len(body) != size - 8 or d.unused_data:
            raise Refused("compressed length mismatch")
        plain = (b"GFX" if sig == b"CFX" else b"FWS") + data[3:8] + body
    else:
        if size != len(data):
            raise Refused("movie size mismatch")
        plain = data
    version = plain[3]
    ed = Edits()
    at = _rect_end(plain, 8) + 4
    if getattr(translate, "symbols", None):
        ed.symbol_fields = symbol_fields(plain, at, len(plain), translate.symbols)
    tags = rewrite_tags(plain, at, len(plain), translate, ed, version >= UTF8_MIN_VERSION)
    if tags == plain[at:]:
        return data, ed
    newplain = bytearray(plain[:at]) + tags
    struct.pack_into("<I", newplain, 4, len(newplain))
    if not compressed:
        return bytes(newplain), ed
    level = 9
    comp = zlib.compress(bytes(newplain[8:]), level)
    return sig + bytes(newplain[3:8]) + comp, ed
