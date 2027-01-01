"""Repaint Chinese text that is painted into the in-match HUD textures (CookedPC/PVE/*HUD.upk).

The buy panel, its tooltip, the mission banners and the "attack" / "EXP" HUD labels are pictures, not strings,
so English is drawn onto them. overrides/match-hud-captions.json lists, per package and "Group.Name" texture,
the captions: the boxes to clear and the coloured text to draw. Run by scoreboard_texture.install, so the
packages share its manifest, backups and uninstall."""
import contextlib
import math
import os
from pathlib import Path

import nzqq_tr as tr
import ue3_texture as texture
import ue3_texture_write as writer
import upk_protected
from scoreboard_texture import find_textures
from ui_texture_captions import _blocks

CAPTIONS = "match-hud-captions.json"


def table():
    path = tr.ROOT / "overrides" / CAPTIONS
    if not path.is_file():
        return {}
    return {k: v for k, v in tr.load(path).items() if k.startswith("CookedPC/")}


def find(pkg, name):
    """find_textures, plus ".Name" for a texture that sits directly in its package (ChallengeHUD's BuyBG)."""
    if not name.startswith("."):
        return find_textures(pkg, name)
    return [e for e in pkg.exports if e["name"] == name[1:] and e["outer"] == 0 and e["class_index"] < 0
            and pkg.imports[-e["class_index"] - 1]["name"] == "Texture2D"]


# Faces close to the game's own heavy, square Chinese ones (SIL Open Font License, texts beside the files)
FACES = {"title": "RussoOne-Regular.ttf", "text": "SairaSemiCondensed-Bold.ttf",
         "heavy": "SairaSemiCondensed-Black.ttf"}
_GAME_FACE = [False]


@contextlib.contextmanager
def game_face():
    """Inside, font() gives the game-like faces instead of Arial (used for the mutant mode pictures)."""
    before, _GAME_FACE[0] = _GAME_FACE[0], True
    try:
        yield
    finally:
        _GAME_FACE[0] = before


def in_game_face():
    return _GAME_FACE[0]


def face(name, size):
    from PIL import ImageFont

    return ImageFont.truetype(str(Path(__file__).resolve().parent / "fonts" / FACES[name]), size)


def font(size, bold=False):
    from PIL import ImageFont

    if _GAME_FACE[0]:
        return face("title" if bold else "text", size)
    win = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    lib = Path("/usr/share/fonts/truetype")
    name = "LiberationSans-%s.ttf" % ("Bold" if bold else "Regular")
    for path in (win / ("arialbd.ttf" if bold else "arial.ttf"), lib / "liberation2" / name, lib / "liberation" / name):
        if path.is_file():
            return ImageFont.truetype(str(path), size)
    raise ValueError("no TrueType font for the HUD captions")


def serif(size):
    """Heavy slanted serif, for the words the game writes in a slanted song face."""
    from PIL import ImageFont

    win = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    lib = Path("/usr/share/fonts/truetype")
    name = "LiberationSerif-BoldItalic.ttf"
    for path in (win / "timesbi.ttf", lib / "liberation2" / name, lib / "liberation" / name):
        if path.is_file():
            return ImageFont.truetype(str(path), size)
    return font(size, True)


def _clear(image, box):
    """Fill a box row by row, blending the pixels just left and right of it (keeps scanlines and gradients)."""
    l, t, r, b = box
    px = image.load()
    for y in range(t, b):
        left, right = px[l - 1, y], px[r, y]
        span = r - l + 1
        for x in range(l, r):
            k = x - l + 1
            px[x, y] = tuple(round((p * (span - k) + q * k) / span) for p, q in zip(left, right))


def _plate(image, spec):
    """Rebuild a shaded plate under lettering from the picture itself, when its left and right sides differ
    from its middle (the repair marker: a see-through patch behind the words).  "across" gives a clean column
    on each side and one in the middle; "rows" have no lettering and show how the shading runs across.
    Blending only the two sides, as _clear does, would lose the middle and drag in the frame."""
    left, right, mid = spec["across"]
    l, t, r, b = spec["box"]
    old = image.copy().load()
    new = image.load()

    def side(x, y, c):
        k = (x - left) / (right - left)
        return old[left, y][c] * (1 - k) + old[right, y][c] * k

    for c in range(4):
        rise = [old[mid, y][c] - side(mid, y, c) for y in spec["rows"]]
        den = sum(d * d for d in rise)
        for x in range(l, r):
            num = sum((old[x, y][c] - side(x, y, c)) * d for y, d in zip(spec["rows"], rise))
            share = max(0.0, min(1.0, num / den)) if den else 0.0
            for y in range(t, b):
                value = side(x, y, c) + share * (old[mid, y][c] - side(mid, y, c))
                pixel = list(new[x, y])
                pixel[c] = max(0, min(255, round(value)))
                new[x, y] = tuple(pixel)


def _soften(image, spec):
    """Even out the colour of a triangle's face, so no box shows behind the words.  Over "rows", from the
    frame on the left ("edge" is how far in it starts, moving "slope" per row below row "bend", where the
    slanting frame gets close) to the same on the right, each colour becomes the smooth blend of the pixels around that area.  Alpha is left alone.
    -> the box holding the area."""
    w = image.width
    top, bottom = spec["rows"]
    px = image.load()
    area = []
    for y in range(top, bottom):
        inset = round(spec["edge"] + spec["slope"] * max(0, y - spec.get("bend", top)))
        area += [(x, y) for x in range(inset + 1, w - 1 - inset)]
    around = {p: ((p[0] - 1, p[1]), (p[0] + 1, p[1]), (p[0], p[1] - 1), (p[0], p[1] + 1)) for p in area}
    for c in range(3):
        value = {q: px[q][c] for p in area for q in around[p]}
        value.update((p, px[p][c]) for p in area)
        for _ in range(300):
            for p in area:
                value[p] += 1.8 * (sum(value[q] for q in around[p]) / 4 - value[p])
        for p in area:
            pixel = list(px[p])
            pixel[c] = max(0, min(255, round(value[p])))
            px[p] = tuple(pixel)
    left = min(x for x, _ in area)
    return left, top, w - left, bottom


def fit(spans, size, width, bold=False):
    """Largest font, from `size` down to 10 px, at which the coloured spans fit `width`."""
    for s in range(size, 9, -1):
        f = font(s, bold)
        if sum(f.getlength(text) for text, _ in spans) <= width:
            return f
    raise ValueError("caption does not fit: " + "".join(t for t, _ in spans))


def _title(image, caption):
    """Big lettering on nothing (the map banners): the old picture's colours, a fill that darkens downwards
    and a dark edge, centred where the old lettering was.  "box" limits the rows one line may use (else the
    whole picture's lettering is replaced); "glow" makes the white streak copy the game flashes."""
    from PIL import Image, ImageDraw

    w, h = image.size
    area = tuple(caption.get("box", (0, 0, w, h)))
    old = image.crop(area)
    seen = old.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox() or (0, 0, old.width, old.height)
    data = old.crop(seen).tobytes()
    solid = [tuple(data[i:i + 3]) for i in range(0, len(data), 4) if data[i + 3] > 200]
    bright = sorted(solid, key=sum)
    fill = bright[len(bright) * 9 // 10] if bright else (255, 255, 255)
    dark = [c for c in bright if sum(c) < 3 * 110]
    edge = dark[len(dark) // 2] if dark else (20, 20, 20)
    if caption.get("glow"):
        fill, edge = (255, 255, 255), (255, 255, 255)
    height, width = seen[3] - seen[1], seen[2] - seen[0]
    lines = caption["title"].count("\n") + 1
    room_w = w - 12 if w <= 512 else min(w - 12, int(width * 1.4))
    room_h = min(area[3] - area[1], int(height * (1.6 if lines > 1 else 1.08)))
    probe = ImageDraw.Draw(image)
    for size in range(int(room_h * 1.15 / lines) + 1, 8, -1):
        f = font(size, True)
        stroke = max(1, size // 14)
        l, t, r, b = probe.multiline_textbbox((0, 0), caption["title"], font=f, stroke_width=stroke,
                                              align="center", spacing=1)
        if r - l <= room_w and b - t <= room_h:
            break
    else:
        raise ValueError("title does not fit: " + caption["title"])
    l, t, r, b = int(l), int(t), int(r + 1), int(b + 1)
    tw, th = r - l, b - t
    cx = area[0] + (seen[0] + seen[2]) // 2
    cy = area[1] + (seen[1] + seen[3]) // 2
    x = min(max(cx - tw // 2, 2), w - 2 - tw)
    y = min(max(cy - th // 2, 0), h - th)
    body = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(body).multiline_text((-l, -t), caption["title"], font=f, fill=255, align="center", spacing=1)
    rim = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(rim).multiline_text((-l, -t), caption["title"], font=f, fill=255, align="center", spacing=1,
                                       stroke_width=stroke, stroke_fill=255)
    ink = Image.new("RGBA", (tw, th), edge + (0,))
    ink.putalpha(rim)
    ramp = Image.new("RGBA", (tw, th))
    draw = ImageDraw.Draw(ramp)
    for row in range(th):
        k = 1 - 0.3 * max(0, row / max(th - 1, 1) - 0.35) / 0.65
        draw.line([(0, row), (tw, row)], fill=tuple(round(c * k) for c in fill) + (255,))
    ink.paste(ramp, (0, 0), body)
    image.paste((0, 0, 0, 0), area)
    layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    layer.paste(ink, (x, y))
    if caption.get("glow"):  # smeared sideways, like the game's flash picture
        strip = layer.crop((0, y, w, y + th))
        smear = strip.resize((max(1, w // 24), th), Image.BOX).resize((w, th), Image.BICUBIC)
        layer.paste(Image.blend(strip, smear, 0.75), (0, y))
    image.alpha_composite(layer)
    drawn = layer.getbbox()
    if drawn is None:
        raise ValueError("empty title")
    return [area, drawn]


def _lettering(text, cap, width, top, bottom, outline, shadow, ink=(8, 6, 8)):
    """Heavy condensed letters `cap` pixels high, narrowed when wider than `width`, filled from `top` down to
    `bottom` inside a dark edge and a soft shadow (the game's own pop-up lettering) -> RGBA picture."""
    from PIL import Image, ImageColor, ImageDraw, ImageFilter

    scale = 4                                        # drawn large and scaled down, for clean edges
    l, t, r, b = face("heavy", 100).getbbox("H")
    f = face("heavy", round(100 * cap * scale / (b - t)))
    edge, pad = outline * scale, (outline + shadow * 2) * scale
    l, t, r, b = f.getbbox(text)
    size = (r - l + 2 * pad, b - t + 2 * pad)
    body, rim = Image.new("L", size, 0), Image.new("L", size, 0)
    ImageDraw.Draw(body).text((pad - l, pad - t), text, font=f, fill=255)
    ImageDraw.Draw(rim).text((pad - l, pad - t), text, font=f, fill=255, stroke_width=edge, stroke_fill=255)
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    soft = rim.filter(ImageFilter.GaussianBlur(shadow * scale)).point(lambda v: min(255, v * 220 // 255))
    out.putalpha(soft)
    dark = Image.new("RGBA", size, tuple(ink) + (0,))
    dark.putalpha(rim)
    out.alpha_composite(dark)
    first, last = body.getbbox()[1], body.getbbox()[3] - 1
    ramp = Image.new("RGBA", size)
    draw = ImageDraw.Draw(ramp)
    a, z = ImageColor.getrgb(top), ImageColor.getrgb(bottom)
    for y in range(size[1]):
        k = min(max((y - first) / max(last - first, 1), 0), 1)
        draw.line([(0, y), (size[0], y)], fill=tuple(round(p + (q - p) * k) for p, q in zip(a, z)) + (255,))
    out.paste(ramp, (0, 0), body)
    # `width` is for the letters; the edge and shadow come on top
    letters = body.getbbox()
    squeeze = min(1.0, width * scale / (letters[2] - letters[0]))
    return out.resize((max(round(size[0] * squeeze / scale), 1), round(size[1] / scale)), Image.LANCZOS)


def _place(image, picture, box):
    """Put `picture` centred on `box`, cut at the texture's edges -> the box it covers."""
    from PIL import Image

    x = (box[0] + box[2] - picture.width) // 2
    y = (box[1] + box[3] - picture.height) // 2
    layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    layer.paste(picture, (x, y))
    image.alpha_composite(layer)
    drawn = layer.getbbox()
    if drawn is None:
        raise ValueError("empty lettering")
    return drawn


def _radial_fill(image, box, centre, feather=4):
    """Rebuild `box` of a round badge from its sides: each pixel takes what lies the same distance from the
    centre just above and below the horizontal, left and right, where no lettering is."""
    from PIL import Image, ImageDraw, ImageFilter

    cx, cy = centre
    w, h = image.size
    px = image.copy().load()

    def sample(x, y):
        x, y = min(max(x, 0), w - 1.001), min(max(y, 0), h - 1.001)
        x0, y0 = int(x), int(y)
        fx, fy = x - x0, y - y0
        a, b, c, d = px[x0, y0], px[x0 + 1, y0], px[x0, y0 + 1], px[x0 + 1, y0 + 1]
        return [(a[i] * (1 - fx) + b[i] * fx) * (1 - fy) + (c[i] * (1 - fx) + d[i] * fx) * fy for i in range(4)]

    angles = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in (-8, -2, 4, 176, 182, 188)]
    patch = image.copy()
    new = patch.load()
    l, t, r, b = box
    for y in range(t, b):
        for x in range(l, r):
            radius = math.hypot(x - cx, y - cy)
            found = sorted((sample(cx + radius * c, cy + radius * s) for c, s in angles), key=lambda v: sum(v[:3]))
            middle = found[1:-1]             # the brightest and darkest are left out (glints, lightning)
            new[x, y] = tuple(round(sum(v[i] for v in middle) / len(middle)) for i in range(4))
    mask = Image.new("L", image.size, 0)
    ImageDraw.Draw(mask).rectangle([l + feather, t + feather, r - 1 - feather, b - 1 - feather], fill=255)
    image.paste(patch, (0, 0), mask.filter(ImageFilter.GaussianBlur(feather)))


def _word(image, caption):
    """A pop-up word on nothing (the "Ammo +1" kind): the old lettering is replaced where it stood.
    "blur" draws the flash that plays over such a word: the letters' shape only, softened. "backing" is the
    colour behind it where the picture is not see-through."""
    from PIL import Image, ImageFilter

    l, t, r, b = box = caption["box"]
    image.paste(tuple(caption.get("backing", (0, 0, 0, 0))), (0, 0) + image.size)
    flash = "blur" in caption
    if "drop" in caption:  # the thick coloured edge under the letters
        colour = "#%02x%02x%02x" % tuple(caption["drop"])
        _place(image, _lettering(caption["word"], b - t, r - l, colour, colour, 1, 1, tuple(caption["drop"])),
               [l, t + 4, r, b + 4])
    _place(image, _lettering(caption["word"], b - t, r - l, caption.get("top", "#f8f8f8"),
                             caption.get("bottom", "#a8a6a8"), 0 if flash else 1, 0 if flash else 2,
                             caption.get("ink", (8, 6, 8))), box)
    if flash:
        soft = image.filter(ImageFilter.GaussianBlur(caption["blur"]))
        if "backing" not in caption:  # see-through: stays white, only its strength is softened
            white = Image.new("RGBA", image.size, (255, 255, 255, 0))
            white.putalpha(soft.getchannel("A"))
            soft = white
        image.paste(soft)
    return [(0, 0) + image.size]


def _badge(image, caption):
    """A round pickup badge with its name across the lower half: the art under the old name is rebuilt."""
    l, t, r, b = box = caption["box"]
    w, h = image.size
    area = (max(l - 12, 0), max(t - 9, 0), min(r + 12, w), min(b + 14, h))
    _radial_fill(image, area, caption["centre"])
    drawn = _place(image, _lettering(caption["badge"], b - t - 16, r - l - 16, caption["top"], caption["bottom"],
                                     3, 3), box)
    return [area, drawn]


def _crest(image, caption):
    """A word across crossed weapons (the Revenge emblem): the old lettering is cleared back to the soft glow
    around the art and the new word drawn over the gap."""
    from PIL import Image, ImageDraw, ImageFilter

    l, t, r, b = area = caption["clear"]
    glow = tuple(caption["glow"])
    mask = Image.new("L", image.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(area, radius=12, fill=255)
    image.paste(Image.new("RGBA", image.size, glow), (0, 0), mask.filter(ImageFilter.GaussianBlur(3)))
    # the dark edge of the old letters reaches a little further than the letters themselves
    px = image.load()
    reach = (l, max(t - 12, 0), r, min(b + 12, image.height))
    for y in range(reach[1], reach[3]):
        for x in range(reach[0], reach[2]):
            red, green, blue, alpha = px[x, y]
            if alpha > glow[3] and red < 140:
                px[x, y] = glow
    drawn = _place(image, _lettering(caption["crest"], caption["cap"], caption["width"], caption["top"],
                                     caption["bottom"], 5, 5, (58, 16, 16)), caption["box"])
    return [(reach[0] - 8, max(reach[1] - 2, 0), reach[2] + 8, min(reach[3] + 2, image.height)), drawn]


def paint(image, caption):
    """Apply one caption to the RGBA image; returns the boxes that changed."""
    from PIL import Image, ImageDraw, ImageFilter

    if caption.get("mirror"):  # stored back to front because the game draws it flipped: paint it the right way round
        width = image.width
        flipped = image.transpose(Image.FLIP_LEFT_RIGHT)
        boxes = paint(flipped, {k: v for k, v in caption.items() if k != "mirror"})
        image.paste(flipped.transpose(Image.FLIP_LEFT_RIGHT))
        return [(width - r, t, width - l, b) for l, t, r, b in boxes]
    if caption.get("game_face"):  # square, heavy lettering like the Chinese instead of Arial
        with game_face():
            return paint(image, {k: v for k, v in caption.items() if k != "game_face"})
    if "title" in caption:
        return _title(image, caption)
    if "word" in caption:
        return _word(image, caption)
    if "badge" in caption:
        return _badge(image, caption)
    if "crest" in caption:
        return _crest(image, caption)
    w, h = image.size
    boxes = [tuple(b) for b in caption.get("erase", [])]
    icon = None
    if "icon" in caption:  # the "!" mark in front of a centred banner text moves with the text
        icon = image.crop(tuple(caption["icon"]))
        boxes.append(tuple(caption["icon"]))
    wiped = [tuple(b) for b in caption.get("wipe", [])]
    for box in wiped:  # nothing behind the text: just make it transparent
        image.paste((0, 0, 0, 0), box)
    for l, t, r, b in boxes:
        if not (0 < l < r < w and 0 <= t < b <= h):
            raise ValueError("caption box outside the texture")
        if "fill" in caption:  # a patterned backdrop: cover the old text with a plain plate
            image.paste(tuple(caption["fill"]), (l, t, r, b))
        else:
            _clear(image, (l, t, r, b))
    if "plate" in caption:
        _plate(image, caption["plate"])
        boxes.append(tuple(caption["plate"]["box"]))
    if "soften" in caption:
        boxes.append(_soften(image, caption["soften"]))
    spans = caption["spans"]
    f = fit(spans, caption["size"], caption["max"], caption.get("bold", False))
    length = sum(f.getlength(text) for text, _ in spans)
    gap = 10 if icon else 0
    total = length + gap + (icon.width if icon else 0)
    align = caption.get("align", "left")
    x = caption["x"] - {"left": 0, "center": total / 2, "right": total}[align]
    y = caption["y"]
    if align == "center":  # a longer line than the original may need to move off its centre to stay inside
        x = min(max(x, 2), w - 2 - total)
    x = round(x)
    layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    start = x
    if icon:
        layer.paste(icon, (x, y - icon.height // 2))
        x += icon.width + gap
    for text, colour in spans:
        draw.text((x, y), text, font=f, fill=colour, anchor="lm")
        x += f.getlength(text)
    drawn = layer.getbbox()
    if drawn is None:
        raise ValueError("empty caption")
    if drawn[0] < 0 or drawn[2] > w or start < 0 or x > w:
        raise ValueError("caption leaves the texture")
    if caption.get("shadow"):
        alpha = layer.getchannel("A").filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(2))
        glow = Image.new("RGBA", image.size, (0, 0, 0, 0))
        glow.putalpha(alpha.point(lambda a: a * caption["shadow"] // 255))
        image.alpha_composite(glow)
        drawn = (max(drawn[0] - 5, 0), max(drawn[1] - 5, 0), min(drawn[2] + 5, w), min(drawn[3] + 5, h))
    if caption.get("halo"):  # the soft coloured glow the game's own lettering has, [red, green, blue, strength]
        red, green, blue, strength = caption["halo"]
        alpha = layer.getchannel("A").filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.5))
        glow = Image.new("RGBA", image.size, (red, green, blue, 0))
        glow.putalpha(alpha.point(lambda a: a * strength // 255))
        image.alpha_composite(glow)
        drawn = (max(drawn[0] - 5, 0), max(drawn[1] - 5, 0), min(drawn[2] + 5, w), min(drawn[3] + 5, h))
    image.alpha_composite(layer)
    return boxes + wiped + [drawn]  # only these boxes are written back into the game's picture


def repaint(rgba, w, h, captions):
    """-> (PIL image, changed boxes)."""
    from PIL import Image

    image = Image.frombytes("RGBA", (w, h), bytes(rgba))
    boxes = []
    for caption in captions:
        boxes += paint(image, caption)
    return image, boxes


def build_textures(data, textures, report=None):
    """textures: {"Group.Name[#k]": {"size": [w, h], "captions": [...]}} of one package -> new package bytes."""
    for name, spec in sorted(textures.items()):
        pkg = upk_protected.parse(data)
        found = find(pkg, name)
        if not found:
            raise ValueError("texture not found: " + name)
        export = found[0]
        try:
            original = texture.read_texture(data, pkg, export)
        except texture.OodleUnavailable:
            if report is not None:
                report.append("%s: Oodle library not available, left alone" % name)
            continue
        w, h, raw = original["mips"][0]
        fmt = original["format"]
        if fmt not in ("PF_DXT5", "PF_DXT1") or [w, h] != list(spec["size"]):
            raise ValueError(name + ": unexpected size or format")
        image, boxes = repaint(texture.decode_dxt(raw, w, h, fmt), w, h, spec["captions"])
        rgba = image.tobytes()
        changed = raw
        for box in boxes:  # only the 4x4 blocks under a caption are encoded again
            changed = _blocks(changed, w, h, fmt, rgba, box)
        lower = texture.decode_dxt(changed, w, h, fmt) if len(original["mips"]) > 1 else None
        blob = writer.build_export(data, pkg, export, lower, w, h, export["offset"], base_dxt5=changed, fmt=fmt)
        if len(blob) > export["size"]:
            blob = writer.build_export(data, pkg, export, lower, w, h, pkg.data_end, base_dxt5=changed, fmt=fmt)
        data = upk_protected.rebuild(data, {export["index"]: blob})
        parsed = upk_protected.parse(data)
        written = find(parsed, name)[0]
        mips = texture.read_texture(data, parsed, written)["mips"]
        if (written["size"] != len(blob) or mips[0] != (w, h, changed)
                or [m[:2] for m in mips] != [m[:2] for m in original["mips"]]):
            raise ValueError(name + ": texture read-back failed")
    return data
