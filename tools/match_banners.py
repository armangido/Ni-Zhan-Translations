"""The mission lines and prompts of every map, painted into the HUD textures.

There are about 1,300 of them, so unlike tools/match_hud.py no boxes are listed: overrides/match-hud-banners.json
maps the SHA-1 (first 10 hex digits) of a picture's pixels to its English, and the layout is read from the
picture. Three layouts: a "Task: ..." banner, text on a backdrop, and text on nothing (with or without a "!"
mark in front). "|" in the English marks a gap where the game draws a key or a number.

Two kinds of picture are listed apart. "words": lettering only (key prompts, skill names, big results), so no
square first character is kept as a mark, and the English may use the whole picture. "buttons": lettering on
drawn art (hash -> [left, top, right, bottom] as fractions of the art), where only the inside of that box is
filled over from the art on either side of it."""
import hashlib
import re
import struct

import description_cards
import dialogue_boxes
import match_hud
import nzqq_tr as tr
import ue3_texture as texture
import ue3_texture_write as writer
import upk_protected
from ui_texture_captions import _blocks

DATA = "match-hud-banners.json"
NAMES = re.compile(r"(?i)task|mission|prompt|tip|goal|renwu|objective")


def table():
    path = tr.ROOT / "overrides" / DATA
    return tr.load(path) if path.is_file() else {"packages": [], "banners": {}}


def key(raw):
    return hashlib.sha1(raw).hexdigest()[:10]


def _colour(pixels):
    """Median of the brightest tenth of the pixels."""
    pixels = sorted(pixels, key=lambda p: sum(p[:3]) * p[3], reverse=True)
    r, g, b = pixels[len(pixels) // 20][:3] if pixels else (255, 255, 255)
    return "#%02x%02x%02x" % (r, g, b)


def _runs(columns):
    """[start, end) of each stretch of True."""
    out, start = [], None
    for x, on in enumerate(list(columns) + [False]):
        if on and start is None:
            start = x
        elif not on and start is not None:
            out.append((start, x))
            start = None
    return out


def layout(image, english, words=False, bare=False, gap=None):
    """-> captions for match_hud.paint (they also wipe the old text). bare: lettering with a heavy shadow and
    nothing else, which would pass for a backdrop: all of it is wiped. gap: [where the left part ends, where the
    right part starts] in pixels, for a picture whose glow hides how wide the drawn key's place is."""
    from PIL import Image, ImageChops

    w, h = image.size
    key_gap = gap
    parts = english.split("|")
    alpha = image.getchannel("A")
    value = ImageChops.lighter(ImageChops.lighter(image.getchannel("R"), image.getchannel("G")), image.getchannel("B"))
    lit = ImageChops.multiply(value, alpha)  # what shows: a pale but see-through backdrop counts as dark
    px = image.load()
    if english.startswith("Task: "):
        kx, ky = w / 256, h / 64
        box = [round(14 * kx), round(19 * ky), round(249 * kx), round(44 * ky)]
        sample = [px[x, y] for y in range(box[1], box[3]) for x in range(box[0], box[2])]
        return [{"erase": [box], "spans": [[english, _colour(sample)]], "x": round(24 * kx), "y": round(32 * ky),
                 "size": round(18 * ky), "max": round(218 * kx)}]
    solid = alpha.point(lambda a: 255 if a > 40 else 0)
    bbox = solid.getbbox()
    if not bbox:
        raise ValueError("empty picture")
    area = solid.crop(bbox)
    backdrop = not bare and area.histogram()[255] > 0.8 * area.width * area.height
    words = words or bare
    if backdrop:  # text is what is clearly brighter than the backdrop around it
        inner = lit.crop(bbox)
        counts = inner.histogram()
        median, seen = 0, 0
        for median, n in enumerate(counts):
            seen += n
            if seen * 2 >= inner.width * inner.height:
                break
        mask = ImageChops.multiply(lit.point(lambda v: 255 if v > min(median + 70, 235) else 0), solid)
    else:
        mask = ImageChops.multiply(value.point(lambda v: 255 if v > 90 else 0), solid)
    text = mask.getbbox()
    if not text:
        raise ValueError("no text found")
    m = mask.load()
    runs = _runs(any(m[x, y] for y in range(h)) for x in range(w))
    icon = None
    if not backdrop and len(runs) > 1:
        a, b = runs[0]
        part = mask.crop((a, 0, b, h)).getbbox()
        width, height = b - a, part[3] - part[1]
        filled = solid.crop((a, part[1], b, part[3])).histogram()[255] / (width * height)
        square = 0.4 * h <= width <= 0.8 * h and height >= 0.4 * h and filled > 0.75
        mark = width <= 0.2 * h and height >= 0.4 * h
        if not words and (mark or (square and len(parts) == 1)):
            icon = [max(a - 3, 1), max(part[1] - 3, 0), min(b + 3, w - 1), min(part[3] + 3, h)]
            runs = runs[1:]
    if len(runs) < len(parts):
        raise ValueError("fewer pieces than the English has parts")
    gaps = sorted(sorted(range(len(runs) - 1), key=lambda i: runs[i + 1][0] - runs[i][1], reverse=True)[:len(parts) - 1])
    pieces, first = [], 0
    for gap in gaps + [len(runs) - 1]:
        pieces.append((runs[first][0], runs[gap][1]))
        first = gap + 1
    if key_gap:
        pieces = [(pieces[0][0], key_gap[0]), (key_gap[1], pieces[1][1])]
    body = mask.crop((runs[0][0], 0, runs[-1][1], h)).getbbox()
    top, bottom = body[1], body[3]
    y = (top + bottom) // 2
    size = max(12, min(round((bottom - top) * 1.0), 64 if words else 30))
    sample = [px[x, yy] for a, b in pieces for yy in range(top, bottom) for x in range(a, b) if m[x, yy]]
    colour = _colour(sample)
    if backdrop:
        erase = [[max(text[0] - 4, 1), max(text[1] - 3, 0), min(text[2] + 4, w - 1), min(text[3] + 3, h)]]
        wipe = []
    else:
        erase = []
        wipe = [[icon[2] if icon else 0, 0, w, h]]
    if words and len(parts) == 1:
        left, right = runs[0][0], runs[-1][1]
        caption = {"erase": erase, "wipe": [] if backdrop else [[0, 0, w, h]], "spans": [[english, colour]],
                   "y": y, "size": size}
        if left < 0.2 * w and (left + right) < 0.8 * w:  # written from the left edge
            caption.update(x=max(left, 2), align="left", max=w - max(left, 2) - 2)
        else:
            caption.update(x=w // 2, align="center", max=w - 6)
        if not backdrop:
            caption["shadow"] = 140
        return [caption]
    captions = []
    for i, (part, (a, b)) in enumerate(zip(parts, pieces)):
        caption = {"erase": erase if i == 0 else [], "wipe": wipe if i == 0 else [], "spans": [[part, colour]],
                   "y": y, "size": size}
        if len(parts) == 1:
            if icon:
                caption.update(icon=icon, x=(icon[0] + b) // 2, align="center", max=w - 16 - (icon[2] - icon[0]))
                caption["wipe"] = [[0, 0, w, h]]
            else:
                caption.update(x=(a + b) // 2, align="center", max=2 * min((a + b) // 2, w - (a + b) // 2) - 8)
        elif i == 0 and icon:  # the mark moves left to make room for the longer English
            caption.update(icon=icon, x=b, align="right", max=b - (icon[2] - icon[0]) - 12)
            caption["wipe"] = [[0, 0, b + 2, h], [pieces[1][0] - 2, 0, w, h]]
        elif i == 0:
            caption.update(x=b, align="right", max=b - 4)
        else:
            right = pieces[i + 1][0] - 6 if i + 1 < len(parts) else w - 4
            caption.update(x=a, align="left", max=right - a)
        if not backdrop:
            caption["shadow"] = 140
        captions.append(caption)
    return captions


def button(image, english, box):
    """Fill over the lettering inside `box` from the art left and right of it, then write the English there."""
    bbox = image.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox()
    if not bbox:
        raise ValueError("empty picture")
    width, height = bbox[2] - bbox[0], bbox[3] - bbox[1]
    left = max(bbox[0] + round(box[0] * width), bbox[0] + 1)
    right = min(bbox[0] + round(box[2] * width), bbox[2] - 1)
    top, bottom = bbox[1] + round(box[1] * height), bbox[1] + round(box[3] * height)
    px = image.load()
    changed = []
    for y in range(top, bottom):
        a, b = px[left - 1, y], px[right, y]
        for x in range(left, right):
            t = (x - left + 1) / (right - left + 1)
            new = tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(4))
            old = px[x, y]
            difference = sum(abs(old[i] - new[i]) for i in range(3))
            if difference > 90:
                changed.append((difference, y, old))
            px[x, y] = new
    if not changed:
        raise ValueError("no text found")
    changed.sort(reverse=True)
    rows = sorted(y for _, y, _ in changed)
    first, last = rows[len(rows) // 50], rows[-1 - len(rows) // 50]
    size = max(9, min(last - first + 1, 40))
    colour = _colour([p for _, _, p in changed[:max(len(changed) // 4, 1)]])
    match_hud.paint(image, {"erase": [], "spans": [[english, colour]], "x": (left + right) // 2,
                            "y": (top + bottom) // 2, "align": "center", "size": size,
                            "max": right - left, "shadow": 140})


def paint(image, english, words=False, box=None, bare=False, gap=None):
    """Repaint one picture in place."""
    if box:
        button(image, english, box)
        return
    for caption in layout(image, english, words, bare, gap):
        match_hud.paint(image, caption)


def build_package(data, banners, skip=(), report=None, named=(), words=(), buttons=None, dialogs=None,
                  labels=None, bare=(), gaps=None):
    """Repaint every listed picture of one package in one rebuild, then replace its listed text labels
    -> new package bytes."""
    from PIL import Image, ImageChops

    pkg = upk_protected.parse(data)
    replaced, written, end = {}, {}, pkg.data_end
    for e in sorted(pkg.exports, key=lambda e: e["index"]):
        c = e["class_index"]
        if not (c < 0 and pkg.imports[-c - 1]["name"] == "Texture2D" and e["size"]):
            continue
        outer = pkg.exports[e["outer"] - 1]["name"] if e["outer"] > 0 else ""
        full = "%s.%s" % (outer, e["name"])
        if not (full in named or NAMES.search(e["name"] + " " + outer)) or full in skip:
            continue
        try:
            original = texture.read_texture(data, pkg, e)
            w, h, raw = original["mips"][0]
            english, box = banners.get(key(raw)), (dialogs or {}).get(key(raw))
            fmt = original["format"]
            opaque = isinstance(box, dict) and box.get("black") and fmt == "PF_DXT1"
            if not (english or box) or not (fmt == "PF_DXT5" or opaque):
                continue
            before = Image.frombytes("RGBA", (w, h), bytes(texture.decode_dxt(raw, w, h, fmt)))
            after = before.copy()
            if isinstance(box, dict):
                description_cards.paint(after, box)
            elif box:
                dialogue_boxes.paint(after, *box)
            elif match_hud.in_game_face() and "|" not in english and description_cards.KEY.match(english):
                description_cards.keyprompt(after, english)
            else:
                paint(after, english, words=key(raw) in words, box=(buttons or {}).get(key(raw)),
                      bare=key(raw) in bare, gap=(gaps or {}).get(key(raw)))
            box = ImageChops.difference(before, after).getbbox(alpha_only=False)
            rgba = after.tobytes()
            changed = _blocks(raw, w, h, fmt, rgba, box)
            lower = texture.decode_dxt(changed, w, h, fmt) if len(original["mips"]) > 1 else None
            blob = writer.build_export(data, pkg, e, lower, w, h, e["offset"], base_dxt5=changed, fmt=fmt)
            if len(blob) > e["size"]:
                blob = writer.build_export(data, pkg, e, lower, w, h, end, base_dxt5=changed, fmt=fmt)
                end += len(blob)
        except Exception as error:  # noqa: BLE001 - one odd picture is reported, the others still install
            if report is not None:
                report.append("%s.%s: %s" % (outer, e["name"], str(error)[:60]))
            continue
        replaced[e["index"]] = blob
        written[e["index"]] = (w, h, changed)
    if not replaced:
        return relabel(data, labels, report)
    new = upk_protected.rebuild(data, replaced)
    parsed = upk_protected.parse(new)
    for e in parsed.exports:
        if e["index"] in written and texture.read_texture(new, parsed, e)["mips"][0] != written[e["index"]]:
            raise ValueError(e["name"] + ": texture read-back failed")
    return relabel(new, labels, report)


def relabel(data, labels, report=None):
    """Replace {Chinese: English} text stored in a package, in place: each is a serialized UTF-16 string, rewritten
    as ASCII of the same byte size (padded with spaces). A label that is not there is reported."""
    if not labels:
        return data
    out = bytearray(data)
    for source, english in labels.items():
        old = struct.pack("<i", -(len(source) + 1)) + source.encode("utf-16-le") + b"\0\0"
        size = len(old) - 4
        if not english.isascii() or len(english) >= size:
            raise ValueError("label %r must be ASCII, at most %d characters" % (english, size - 1))
        new = struct.pack("<i", size) + english.ljust(size - 1).encode("ascii") + b"\0"
        at = out.find(old)
        if at < 0 and report is not None:
            report.append("%s: text not found" % source)
        while at >= 0:
            out[at:at + len(old)] = new
            at = out.find(old, at + len(new))
    return bytes(out)
