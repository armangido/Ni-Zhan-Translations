"""Guarded text-only editor for Scaleform GFX / SWF movies.

Changes ONLY text: DefineEditText initial text, AS1/AS2 constant-pool and
push strings, AVM2 (ABC) string constants.  Never touches shapes, fonts or
bitmaps.  Every length (tag, sprite, movie) is recomputed; anything that is
not understood raises ``Refused`` so the caller can skip the movie.

``translate(text) -> str | None`` decides what is replaced (exact match only).
"""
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


def gfx_has_han(text):
    return any("㐀" <= c <= "鿿" or "豈" <= c <= "﫿" for c in text)


# --------------------------------------------------------------- DefineEditText
def edit_text_payload(p, translate, ed, utf8_ok):
    end = len(p)
    at = _rect_end(p, 2)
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
    if flags & 0x0180:
        at += 2
    if flags & 0x0400:
        at += 4
    if flags & 0x0200:
        at += 2
    if flags & 0x0020:
        at += 9
    e = cstr(at)                      # variable name
    at = e + 1
    if not flags & 0x8000:
        return p
    e = cstr(at)
    if e + 1 != end:
        raise Refused("trailing DefineEditText bytes")
    new = _tr(translate, p[at:e], "DefineEditText", ed, utf8_ok)
    return p if new is None else p[:at] + new + b"\0"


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
        if code == 37:
            np_ = edit_text_payload(p, translate, ed, utf8_ok)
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
            out += tag_bytes(code, np_, long_form)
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
