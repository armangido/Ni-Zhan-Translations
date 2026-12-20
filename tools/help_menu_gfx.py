"""Rebuild the one-character text lines of the Help menu's key tables in English.

The Help menu (export HelpMenu in the two lobby UI packages) draws its key tables and some mode rules
with one DefineEditText per character, placed side by side. No single box can hold English, so each
line is read back from the placements (same row, small gaps between characters), looked up in
overrides/help-menu-lines.json, and written into the line's first box, which is widened to the room
the line has. The other boxes of the line are emptied. Lines that are not in the table, Latin-only
lines (key letters) and boxes placed more than once are left alone. This file holds no translation text.
"""
import json
import re
import struct
from pathlib import Path

import gfx_writer as gfx
import ui_package
import upk_protected

PATHS = ("CookedPC/UI/TGUI_Movies_NewUI.upk", "CookedPC/UI/TGUI_Movies.upk")
EXPORT = "HelpMenu"
TABLE = Path(__file__).resolve().parents[1] / "overrides" / "help-menu-lines.json"
ROW = 5          # px: characters of one row share a y within this
GAP = 40         # px: a wider gap between two characters starts a new line (a new table column)
WRAP = 22        # px: a line this close below another one, inside its span, continues it
MARGIN = 8       # px kept free before the next column
MIN_SIZE = 10    # smallest font size a line is shrunk to
HAN = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")
TEXT_NODE = re.compile(r"(<font\b[^>]*>)([^<]*)(</font>)", re.I)
SIZE = re.compile(r'(\bsize=")(\d+)(")', re.I)


def lines():
    return json.loads(TABLE.read_text("utf-8"))["lines"]


# ------------------------------------------------------------------ SWF bit fields
class Bits:
    def __init__(self, data, at):
        self.data, self.pos = data, at * 8

    def u(self, n):
        v = 0
        for _ in range(n):
            v = (v << 1) | ((self.data[self.pos >> 3] >> (7 - (self.pos & 7))) & 1)
            self.pos += 1
        return v

    def s(self, n):
        v = self.u(n)
        return v - (1 << n) if n and v >> (n - 1) else v


def read_rect(p, at):
    """(xmin, xmax, ymin, ymax) in twips, and the byte offset after the RECT."""
    b = Bits(p, at)
    n = b.u(5)
    vals = tuple(b.s(n) for _ in range(4))
    return vals, at + (5 + 4 * n + 7) // 8


def write_rect(vals):
    n = max(max(abs(v) for v in vals).bit_length() + 1, 1)
    bits = n.to_bytes(1, "big")[0] & 31
    acc, count = bits, 5
    for v in vals:
        acc = (acc << n) | (v & ((1 << n) - 1))
        count += n
    pad = (-count) % 8
    return (acc << pad).to_bytes((count + pad) // 8, "big")


def read_matrix_translate(p, at):
    b = Bits(p, at)
    if b.u(1):
        n = b.u(5); b.s(n); b.s(n)
    if b.u(1):
        n = b.u(5); b.s(n); b.s(n)
    n = b.u(5)
    return b.s(n), b.s(n)


# ------------------------------------------------------------------ DefineEditText
def edit_text_parts(p):
    """(character id, rect twips, flags offset, flags, text start, text end) of a DefineEditText payload."""
    cid = int.from_bytes(p[:2], "little")
    rect, at = read_rect(p, 2)
    flags_at = at
    flags = int.from_bytes(p[at:at + 2], "big")
    at += 2
    if flags & 0x0100:
        at += 2
    if flags & 0x0080:
        at = p.index(b"\0", at) + 1
    if flags & 0x0180:
        at += 2
    if flags & 0x0400:
        at += 4
    if flags & 0x0200:
        at += 2
    if flags & 0x0020:
        at += 9
    at = p.index(b"\0", at) + 1
    if not flags & 0x8000:
        return cid, rect, flags_at, flags, None, None
    end = p.index(b"\0", at)
    if end + 1 != len(p):
        raise ValueError("trailing DefineEditText bytes")
    return cid, rect, flags_at, flags, at, end


def html_set(html, text, size=None):
    """Replace the one text node of a field's HTML (and its font size); refuse anything else."""
    nodes = TEXT_NODE.findall(html)
    if len(nodes) != 1:
        raise ValueError("help box is not one text node: %r" % html[:80])
    esc = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    out = TEXT_NODE.sub(lambda m: m.group(1) + esc + m.group(3), html, count=1)
    if size is not None:
        out = SIZE.sub(lambda m: m.group(1) + str(size) + m.group(3), out, count=1)
    return out


def html_text(html):
    return "".join(n[1] for n in TEXT_NODE.findall(html)) if "<" in html else html


def html_size(html):
    m = SIZE.search(html)
    return int(m.group(2)) if m else 12


def em_width(text, size):
    """SimHei draws Latin half-width and CJK full-width."""
    return sum(size if HAN.match(c) else size / 2 for c in text)


# ------------------------------------------------------------------ movie scan
def scan(movie):
    """Fields {id: (payload, text)} and placements [(sprite, id, x_twips, y_twips)] of a GFX movie."""
    fields, places = {}, []

    def walk(data, at, end, sprite):
        for code, hdr, ps, pe, long_form in gfx.split_tags(data, at, end):
            p = data[ps:pe]
            if code == 39:
                walk(p, 4, len(p), int.from_bytes(p[:2], "little"))
            elif code == 37:
                cid, rect, _fa, _fl, ts, te = edit_text_parts(p)
                fields[cid] = (p, p[ts:te].decode("utf-8", "replace") if ts is not None else "", rect)
            elif code in (26, 70):
                flags = p[0]
                at2 = 1 if code == 26 else 2
                at2 += 2  # depth
                if code == 70 and p[1] & 0x08:
                    at2 = p.index(b"\0", at2) + 1
                if flags & 0x02 and flags & 0x04:
                    cid = int.from_bytes(p[at2:at2 + 2], "little")
                    places.append((sprite, cid) + read_matrix_translate(p, at2 + 2))
                elif flags & 0x02:
                    places.append((sprite, int.from_bytes(p[at2:at2 + 2], "little"), 0, 0))

    walk(movie, gfx._rect_end(movie, 8) + 4, len(movie), 0)
    return fields, places


def find_lines(fields, places):
    """Lines of one-character boxes: [{sprite, y, x0, x1, ids, text, rows}] with px coordinates."""
    one = {cid for cid, (_p, text, rect) in fields.items()
           if len(html_text(text).strip()) == 1 and rect[1] - rect[0] < 20 * 20}
    counts = {}
    for sprite, cid, x, y in places:
        counts[cid] = counts.get(cid, 0) + 1
    by_sprite = {}
    for sprite, cid, x, y in places:
        if cid in one:
            by_sprite.setdefault(sprite, []).append((y / 20, x / 20, cid))
    found = []
    for sprite, pts in sorted(by_sprite.items()):
        rows = []
        for y, x, cid in sorted(pts):
            if rows and abs(rows[-1][0] - y) <= ROW:
                rows[-1][1].append((x, cid))
            else:
                rows.append([y, [(x, cid)]])
        segs = []
        for y, row in rows:
            row.sort()
            cur = [row[0]]
            for pt in row[1:]:
                if pt[0] - cur[-1][0] > GAP:
                    segs.append((y, cur))
                    cur = []
                cur.append(pt)
            segs.append((y, cur))
        blocks = []
        for y, seg in segs:
            for b in blocks:
                if 0 < y - b["y1"] <= WRAP and seg[0][0] < b["x1"] and seg[-1][0] > b["x0"] - 120:
                    b["pts"] += seg
                    b["y1"], b["rows"] = y, b["rows"] + 1
                    break
            else:
                blocks.append({"sprite": sprite, "y": y, "y1": y, "x0": seg[0][0], "x1": seg[-1][0],
                               "pts": list(seg), "rows": 1})
        for b in blocks:
            b["ids"] = [cid for _x, cid in b["pts"]]
            b["text"] = "".join(html_text(fields[cid][1]).strip() for cid in b["ids"])
            b["shared"] = any(counts[cid] > 1 for cid in b["ids"])
            found.append(b)
    return found


def split_known(block, table):
    """A row that holds a label and its description with a narrow gap: split it where both halves are known."""
    if block["text"] in table:
        return [block]
    text = block["text"]
    for k in range(1, len(block["ids"])):
        head = "".join(text[:k])
        if head in table and text[k:] in table:
            a, b = dict(block), dict(block)
            a["ids"], a["pts"], a["text"] = block["ids"][:k], block["pts"][:k], head
            b["ids"], b["pts"], b["text"] = block["ids"][k:], block["pts"][k:], text[k:]
            b["x0"] = block["pts"][k][0]
            a["x1"] = block["pts"][k - 1][0]
            return [a, b]
    return [block]


def plan(movie, table=None):
    """{character id: new DefineEditText payload} and the lines translated."""
    table = lines() if table is None else table
    fields, places = scan(movie)
    blocks = [p for b in find_lines(fields, places) for p in split_known(b, table)]
    done, edits = [], {}
    for b in blocks:
        english = table.get(b["text"])
        if not english or not HAN.search(b["text"]) or b["shared"]:
            continue
        # room: up to the next line on the same rows, else to the widest line end of this column
        others = [o for o in blocks if o is not b and o["sprite"] == b["sprite"]]
        nxt = [o["x0"] for o in others if o["x0"] > b["x0"] + 1 and abs(o["y"] - b["y"]) <= ROW]
        col_end = max([o["pts"][-1][0] + 14 for o in others + [b] if abs(o["x0"] - b["x0"]) <= 20] + [b["x1"] + 14])
        right = min(nxt) - MARGIN if nxt else col_end
        first = b["ids"][0]
        p, html, rect = fields[first]
        start = b["pts"][0][0]
        width = right - start
        size = html_size(html)
        while em_width(english, size) > width * b["rows"] and size > MIN_SIZE:
            size -= 1
        rows = b["rows"] if em_width(english, size) > width else 1
        height = rows * (size + 5) + 4
        x0, _x1, y0, _y1 = rect
        new_rect = (x0, x0 + int(round(width * 20)), y0, y0 + int(round(height * 20)))
        edits[first] = (new_rect, html_set(html, english, size), rows > 1)
        for cid in b["ids"][1:]:
            edits[cid] = (None, html_set(fields[cid][1], ""), False)
        done.append({"source": b["text"], "english": english, "size": size, "width": round(width), "rows": rows,
                     "sprite": b["sprite"]})
    payloads = {}
    for cid, (new_rect, html, wrap) in edits.items():
        p = fields[cid][0]
        _cid, rect, flags_at, flags, ts, te = edit_text_parts(p)
        if new_rect is not None:
            flags = (flags | 0x6000) if wrap else (flags & ~0x4000)
            flags &= ~0x0040  # no AutoSize: the box keeps the room given
            _old, after = read_rect(p, 2)
            head = p[:2] + write_rect(new_rect) + flags.to_bytes(2, "big") + p[after + 2:ts]
        else:
            head = p[:ts]
        payloads[cid] = head + html.encode("utf-8") + b"\0"
    return payloads, done


def rewrite(movie, payloads):
    def walk(data, at, end):
        out = bytearray()
        for code, hdr, ps, pe, long_form in gfx.split_tags(data, at, end):
            p = data[ps:pe]
            if code == 39:
                inner = walk(p, 4, len(p))
                np_ = p[:4] + inner if inner != p[4:] else p
            elif code == 37 and int.from_bytes(p[:2], "little") in payloads:
                np_ = payloads[int.from_bytes(p[:2], "little")]
            else:
                np_ = p
            out += data[hdr:pe] if np_ is p else gfx.tag_bytes(code, np_, long_form)
        return bytes(out)

    at = gfx._rect_end(movie, 8) + 4
    body = walk(movie, at, len(movie))
    new = movie[:at] + body
    return new[:4] + struct.pack("<I", len(new)) + new[8:]


def movies(raw):
    for export in upk_protected.parse(raw).exports:
        if export["name"] != EXPORT or not export["size"]:
            continue
        payload = raw[export["offset"]:export["offset"] + export["size"]]
        for length, start, count in ui_package.find_movies(payload):
            yield export["index"], payload, length, start, count


def patch_package(raw, table=None):
    """Return (new package bytes, translated lines). Unchanged bytes when no line is known."""
    replaced, done = {}, []
    for export, payload, length, start, count in movies(raw):
        movie = payload[start:start + count]
        if movie[:3] != b"GFX":
            continue
        payloads, lines_done = plan(movie, table)
        if not payloads:
            continue
        updated = rewrite(movie, payloads)
        scan(updated)  # the rewritten movie must parse
        value = struct.pack("<iii", len(updated) + 4, 0, len(updated))
        replaced[export] = payload[:length] + value + updated + payload[start + count:]
        done += lines_done
    if not replaced:
        return raw, done
    output = upk_protected.rebuild(raw, replaced)
    for export, payload, length, start, count in movies(output):
        if export in replaced and payload != replaced[export]:
            raise ValueError("Help menu movie failed package read-back")
    return output, done
