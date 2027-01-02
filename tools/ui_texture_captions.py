"""Repaint text baked into UI textures that sit inside the UI packages (the room's "玩家列表" banner).

The in-room player list header is not text at all: TGUI_Movies_NewUI.upk draws the Texture2D
MultiPlayerRoom_I530 (1024x128, DXT1, one Oodle-compressed mip) with 玩家列表 painted in the middle.
overrides/ui-texture-captions.json lists such textures per package (one caption, or several under
"captions": the Single Mode, Versus and Team A / Team B banners of the same panel). For each one the Chinese is
painted out (each row of the box is filled by blending the pixels just left and right of it, which
keeps the banner's shading), the English is drawn centered in the box in the colour of the original
glyphs with a soft dark shadow, and only the 4x4 blocks inside the box are encoded again. The base
mip's SHA-256 must match the listed one, so a texture the game changed is left alone.

Runs inside the UI package install (ui_install), after the movie edits, because the same package is
patched there. Drawing needs Pillow and a TrueType font (Arial Bold on Windows), and reading an
Oodle texture needs the game's Oodle library; without them the texture is left as it is and the
rest of the UI install goes on.
"""
import hashlib
import math
from pathlib import Path

import nzqq_tr as tr
import ue3_texture as texture
import ue3_texture_write as writer
import upk_protected

CAPTIONS = Path(__file__).resolve().parents[1] / "overrides" / "ui-texture-captions.json"
TITLE_FACE = Path(__file__).resolve().parent / "fonts" / "RussoOne-Regular.ttf"
TEXT_FACE = TITLE_FACE.with_name("SairaSemiCondensed-Bold.ttf")


class Unavailable(RuntimeError):
    """Pillow, a font or the Oodle library is missing: leave the texture alone."""


def table(root=None):
    path = (Path(root) / "overrides" / CAPTIONS.name) if root else CAPTIONS
    data = tr.load(path)
    return {rel: spec for rel, spec in data.items() if rel.startswith("CookedPC/")}


def paths(root=None):
    return tuple(sorted(table(root)))


def _font(size, face=None):
    try:
        from PIL import ImageFont
    except ImportError as e:
        raise Unavailable("Pillow is not installed") from e
    import scoreboard_texture

    if face == "title":     # the bundled square face, close to the game's own heavy Chinese one
        font = ImageFont.truetype(str(TITLE_FACE), size)
    elif face == "text":    # the bundled narrow bold face, close to the game's small Chinese labels
        font = ImageFont.truetype(str(TEXT_FACE), size)
    else:
        font = scoreboard_texture.caption_font(size, face)
    if not hasattr(font, "getbbox") or type(font).__name__ != "FreeTypeFont":
        raise Unavailable("no TrueType font for the caption")
    return font


def _stacked_gold(image, spec):
    """The results screen's side panel: two staggered lines of tall, slanted gold lettering (本局 / 排名) painted
    over a gridded panel.  The box is rebuilt first: rows that had grid lines are copied from "period" rows
    higher up (a whole number of grid squares), shaded by how the clean "reference" column differs between
    the two rows; the plain rows below take the reference column's colour.  Each English line is then drawn
    in its own box with the row by row colours of the Chinese line it replaces."""
    from PIL import Image, ImageDraw, ImageFilter

    l, t, r, b = spec["box"]
    ref, grid_end, period = spec["reference"], spec["grid_end"], spec["period"]
    source = image.copy()
    old, pixels = source.load(), image.load()
    for y in range(t, b):
        for x in range(l, r):
            if y < grid_end:
                shade = [p - q for p, q in zip(old[ref, y], old[ref, y - period])]
                pixels[x, y] = tuple(max(0, min(255, v + d)) for v, d in zip(old[x, y - period], shade))
            else:
                pixels[x, y] = old[ref, y]
    for label, box, source_rows in spec["lines"]:
        colours = []
        for y in range(*source_rows):
            gold = [p for p in (old[x, y] for x in range(l, r)) if p[3] > 200 and p[0] > 150 and p[0] - p[2] > 15]
            if len(gold) > 4:
                colours.append(tuple(sum(p[i] for p in gold) // len(gold) for i in range(3)))
        if not colours:
            raise ValueError("no lettering colour for " + label)
        # the painted strokes leave stripes from row to row; average a few rows for a clean gradient
        colours = [tuple(sum(c[i] for c in colours[max(0, n - 4):n + 5]) // len(colours[max(0, n - 4):n + 5])
                         for i in range(3)) for n in range(len(colours))]
        x0, y0, x1, y1 = box
        width, height = x1 - x0, y1 - y0
        lean = round(height * spec.get("lean", 0.12))
        for size in range(spec["font_size"], 7, -1):
            font = _font(size, spec.get("face"))
            a, c, d, e = ImageDraw.Draw(image).textbbox((0, 0), label, font=font)
            if d - a + lean <= width:
                break
        else:
            raise ValueError("caption does not fit: " + label)
        ink = Image.new("L", (d - a, e - c), 0)
        ImageDraw.Draw(ink).text((-a, -c), label, font=font, fill=255)
        ink = ink.resize((ink.width, height), Image.LANCZOS)     # the movie squashes this texture's height
        ink = ink.transform((ink.width + lean, height), Image.AFFINE,
                            (1, lean / height, -lean, 0, 1, 0), Image.BICUBIC)
        fill = Image.new("RGBA", ink.size)
        for y in range(height):
            fill.paste(colours[y * len(colours) // height] + (255,), (0, y, ink.width, y + 1))
        fill.putalpha(ink)
        left = x0 if spec["lines"].index([label, box, source_rows]) == 0 else x1 - ink.width
        shadow = Image.new("RGBA", image.size, (0, 0, 0, 0))
        shadow.paste((10, 14, 35, spec.get("shadow", 140)), (left + 2, y0 + 3), ink)
        image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(1.5)))
        image.alpha_composite(fill, (left, y0))


def repaint(rgba, w, h, spec):
    """-> RGBA bytes of the whole image with the caption box repainted."""
    try:
        from PIL import Image, ImageDraw, ImageFilter
    except ImportError as e:
        raise Unavailable("Pillow is not installed") from e
    # "wipe": the old lettering sits in a smaller rectangle than the room the new label may use (a badge)
    l, t, r, b = spec.get("wipe", spec["box"])
    bl, bt, br, bb = spec["box"]
    clear = spec.get("clear", False)
    polygon = spec.get("erase_polygon")    # lettering inside a tilted frame that stays
    inside = 0 <= l < r <= w if clear or polygon or spec.get("ribbon") else 0 < l < r < w
    if not (inside and 0 <= t < b <= h and 0 <= bl <= l and r <= br <= w and 0 <= bt <= t and b <= bb <= h):
        raise ValueError("caption box outside the texture")
    if spec.get("smooth") and not 0 < t < b < h:
        raise ValueError("no rows above and below the caption box to blend")
    source = Image.frombytes("RGBA", (w, h), bytes(rgba))
    if spec.get("painter") == "stacked_gold":
        _stacked_gold(source, spec)
        return source.tobytes()
    image = source.copy()
    pixels = source.load()
    draw = ImageDraw.Draw(image)
    slant = spec.get("slant", 0)          # pixels the painted lettering rises per pixel to the right
    rise = slant * (r - l)
    if spec.get("painted"):     # the caller has already taken the old lettering off
        pass
    elif spec.get("ribbon"):
        _plain_ribbon(image, spec["box"])
    elif polygon:
        draw.polygon([tuple(point) for point in polygon], fill=(0, 0, 0, 0))
    elif clear:
        image.paste((0, 0, 0, 0), (l, t, r, b))
    elif spec.get("smooth"):    # a plate shaded both ways: fill the box smoothly from all four sides
        _smooth(image, (l, t, r, b))
    elif spec.get("solid"):     # a flat badge: paint the colour round the lettering over the whole box
        ring = [pixels[x, y] for x in range(l, r) for y in (t, b - 1)]
        ring += [pixels[x, y] for x in (l, r - 1) for y in range(t, b)]
        image.paste(max(set(ring), key=ring.count), (l, t, r, b))
    else:
        span = r - l + 1
        for x in range(l, r):
            k = x - l + 1
            up = slant * (x - l)
            # rows run along the slant: between the pixel left of the box and the one right of it
            for y in range(max(t, round(t + rise - up)), min(b, round(b - up))):
                left = pixels[l - 1, min(h - 1, round(y + up))]
                right = pixels[r, max(0, round(y + up - rise))]
                draw.point((x, y), tuple(round((p * (span - k) + q * k) / span) for p, q in zip(left, right)))
    crop = source.crop(tuple(spec.get("glyphs", spec["box"]))).tobytes()
    glyphs = sorted((tuple(crop[i:i + 4]) for i in range(0, len(crop), 4)), key=lambda p: sum(p[:3]) * p[3])
    # "dark": dark lettering on a light plate, so take the darkest pixels instead of the brightest
    colour = glyphs[len(glyphs) // 100 if spec.get("dark") else len(glyphs) * 99 // 100] if glyphs else (255,) * 4
    if "colour" in spec:
        colour = tuple(spec["colour"])
    label = spec["english"]
    if clear or polygon or slant or "squeeze" in spec or "angle" in spec:
        _place(image, spec, label, colour)
        if "reveal" in spec:
            _reveal(image, source, spec)
        return image.tobytes()
    room = r - l - 2 * spec.get("margin", 8)
    for size in range(spec["font_size"], 7, -1):
        font = _font(size, spec.get("face"))
        x0, y0, x1, y1 = draw.textbbox((0, 0), label, font=font)
        if x1 - x0 <= room and y1 - y0 <= b - t:
            break
    else:
        raise ValueError("caption does not fit: " + label)
    if spec.get("align") == "left":
        x = l + spec.get("margin", 8) - x0
    else:
        x = l + (r - l - (x1 - x0)) // 2 - x0
    y = t + (b - t - (y1 - y0)) // 2 - y0
    shadow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).text((x + 1, y + 2), label, font=font, fill=(0, 0, 0, round(spec.get("shadow", 150) * colour[3] / 255)))
    shadow = shadow.filter(ImageFilter.GaussianBlur(2))
    image.alpha_composite(shadow.crop((l, t, r, b)), (l, t))
    text = Image.new("RGBA", image.size, (0, 0, 0, 0))
    ImageDraw.Draw(text).text((x, y), label, font=font, fill=colour)
    image.alpha_composite(text.crop((l, t, r, b)), (l, t))
    return image.tobytes()


def _smooth(image, box, rounds=300):
    """Fill the box from the pixels around it: every pixel ends up the average of its four neighbours."""
    l, t, r, b = box
    pixels = image.load()
    w, h = r - l + 2, b - t + 2
    grid = [[[float(v) for v in pixels[l - 1 + x, t - 1 + y]] for x in range(w)] for y in range(h)]
    for y in range(1, h - 1):      # start from the row blend, which is already close
        for x in range(1, w - 1):
            grid[y][x] = [p + (q - p) * x / (w - 1) for p, q in zip(grid[y][0], grid[y][w - 1])]
    for _ in range(rounds):
        for y in range(1, h - 1):
            for x in range(1, w - 1):
                grid[y][x] = [(a + c + d + e) / 4 for a, c, d, e in
                              zip(grid[y - 1][x], grid[y + 1][x], grid[y][x - 1], grid[y][x + 1])]
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            pixels[l - 1 + x, t - 1 + y] = tuple(round(v) for v in grid[y][x])


def _plain_ribbon(image, box):
    """Take the lettering off a yellow corner ribbon: its stripes run across, so every other pixel of a row
    gets that row's yellow.  Alpha is kept, and with it the ribbon's shape."""
    l, t, r, b = box
    pixels = image.load()

    def yellow(p):
        return p[3] > 200 and p[0] > 170 and 120 < p[1] < 210 and p[2] < 70

    rows = {}
    for y in range(t, b):
        found = sorted(pixels[x, y][:3] for x in range(l, r) if yellow(pixels[x, y]))
        if found:
            rows[y] = found[len(found) // 2]
    if not rows:
        raise ValueError("no ribbon colour in the caption box")
    for y in range(t, b):
        colour = rows[min(rows, key=lambda row: abs(row - y))]
        for x in range(l, r):
            if pixels[x, y][3]:
                pixels[x, y] = colour + (pixels[x, y][3],)


def _reveal(image, source, spec):
    """For the frames of an animation that wipes a logo in or out: show each column of the new lettering
    only as strongly as the old lettering showed at the same place.  "reveal" is the old lettering's left
    and right edge in a full frame."""
    l, t, r, b = spec["box"]
    first, last = spec["reveal"]
    old = source.getchannel("A")
    alpha = image.getchannel("A")
    for x in range(l, r):
        at = first + (x - l) * (last - first) // (r - l)
        shown = old.crop((at, t, at + 1, b)).getextrema()[1]
        column = alpha.crop((x, t, x + 1, b)).point(lambda v, shown=shown: v * shown // 255)
        alpha.paste(column, (x, t))
    image.putalpha(alpha)


def _place(image, spec, label, colour):
    """Draw a label that the game stretches or that sits on a slant.

    "squeeze" is the width factor applied in texture pixels (the movie scales the texture unevenly, so
    this keeps the letters' shape on screen), "slant" turns the label, "outline" adds a dark edge.
    "angle" turns the label that many degrees (negative: reading downwards) about "centre"; "stretch" then
    scales the turned label, for a texture the movie draws at another height than it is painted."""
    from PIL import Image, ImageDraw

    l, t, r, b = spec["box"]
    slant, squeeze, edge = spec.get("slant", 0), spec.get("squeeze", 1), spec.get("outline", 0)
    room_w = r - l - 2 * spec.get("margin", 2)
    room_h = b - t - slant * (r - l)
    probe = ImageDraw.Draw(image)
    lines = spec.get("align", "center")     # a left aligned label of several lines keeps one left edge
    for size in range(spec["font_size"], 7, -1):
        font = _font(size, spec.get("face"))
        x0, y0, x1, y1 = probe.textbbox((0, 0), label, font=font, stroke_width=edge, align=lines,
                                             spacing=spec.get("spacing", 4))
        # several lines can measure to fractions of a pixel
        x0, y0, x1, y1 = math.floor(x0), math.floor(y0), math.ceil(x1), math.ceil(y1)
        if (x1 - x0) * squeeze <= room_w and y1 - y0 <= room_h:
            break
    else:
        raise ValueError("caption does not fit: " + label)
    ink = Image.new("RGBA", (x1 - x0, y1 - y0), colour[:3] + (0,))
    ImageDraw.Draw(ink).text((-x0, -y0), label, font=font, fill=colour, stroke_width=edge, align=lines,
                             spacing=spec.get("spacing", 4), stroke_fill=tuple(spec.get("edge_colour", (25, 22, 45))) + (colour[3],))
    ink = ink.resize((max(1, round(ink.width * squeeze)), ink.height), Image.LANCZOS)
    if slant:
        ink = ink.rotate(math.degrees(math.atan(slant)), Image.BICUBIC, expand=True)
    if "angle" in spec:
        ink = ink.rotate(spec["angle"], Image.BICUBIC, expand=True)
    if "stretch" in spec:
        fx, fy = spec["stretch"]
        ink = ink.resize((max(1, round(ink.width * fx)), max(1, round(ink.height * fy))), Image.LANCZOS)
    x = l + (spec.get("margin", 2) if spec.get("align") == "left" else (r - l - ink.width) // 2)
    y = t + (b - t - ink.height) // 2
    if "centre" in spec:
        x, y = spec["centre"][0] - ink.width // 2, spec["centre"][1] - ink.height // 2
    layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    layer.paste(ink, (x, y))
    image.alpha_composite(layer.crop((l, t, r, b)), (l, t))


def _blocks(raw, w, h, fmt, rgba, box):
    """Encode only the 4x4 blocks that cover box into a copy of the mip."""
    if fmt == "PF_A8R8G8B8":
        return writer.encode(fmt, w, h, rgba)
    size = 16 if fmt == "PF_DXT5" else 8
    out = bytearray(raw)
    l, t, r, b = box
    bw = (w + 3) // 4
    for by in range(t // 4, (b + 3) // 4):
        for bx in range(l // 4, (r + 3) // 4):
            block = bytearray()
            for j in range(4):
                o = ((by * 4 + j) * w + bx * 4) * 4
                block += rgba[o:o + 16]
            offset = (by * bw + bx) * size
            out[offset:offset + size] = writer.encode(fmt, 4, 4, bytes(block))
    return bytes(out)


def _export(pkg, name):
    found = [e for e in pkg.exports if e["name"] == name and e["class_index"] < 0
             and pkg.imports[-e["class_index"] - 1]["name"] == "Texture2D"]
    if len(found) != 1:
        raise ValueError("expected one texture %s, found %d" % (name, len(found)))
    return found[0]


def patch_package(raw, rel, specs=None, report=None):
    """-> new package bytes. Textures whose base mip is not the listed original are left alone (noted in report)."""
    specs = table()[rel] if specs is None else specs
    data = raw
    for name, spec in sorted(specs.items()):
        if name.startswith("_"):
            continue
        pkg = upk_protected.parse(data)
        export = _export(pkg, name)
        try:
            original = texture.read_texture(data, pkg, export)
        except texture.OodleUnavailable as e:
            raise Unavailable(str(e)) from e
        w, h, mip = original["mips"][0]
        fmt = original["format"]
        if [w, h] != list(spec["size"]) or fmt != spec["format"]:
            raise ValueError("%s: unexpected size or format" % name)
        if hashlib.sha256(mip).hexdigest() != spec["mip_sha256"]:
            if report is not None:
                report.append("%s: not the known texture, left alone" % name)
            continue
        if len(original["mips"]) != 1:
            raise ValueError("%s: expected one mip" % name)
        _, _, rgba = texture.decode(original)
        changed = mip
        for caption in spec.get("captions", [spec]):
            rgba = repaint(rgba, w, h, caption)
            changed = _blocks(changed, w, h, fmt, rgba, caption["box"])
        blob = writer.build_export(data, pkg, export, None, w, h, export["offset"], base_dxt5=changed, fmt=fmt)
        if len(blob) > export["size"]:
            blob = writer.build_export(data, pkg, export, None, w, h, pkg.data_end, base_dxt5=changed, fmt=fmt)
        data = upk_protected.rebuild(data, {export["index"]: blob})
        parsed = upk_protected.parse(data)
        written = _export(parsed, name)
        if written["size"] != len(blob) or texture.read_texture(data, parsed, written)["mips"] != [(w, h, changed)]:
            raise ValueError("%s: texture read-back failed" % name)
        if report is not None:
            report.append("%s: %s" % (name, ", ".join("%s -> %s" % (c["source"], c["english"])
                                                       for c in spec.get("captions", [spec]))))
    return data
