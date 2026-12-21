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
from pathlib import Path

import nzqq_tr as tr
import ue3_texture as texture
import ue3_texture_write as writer
import upk_protected

CAPTIONS = Path(__file__).resolve().parents[1] / "overrides" / "ui-texture-captions.json"


class Unavailable(RuntimeError):
    """Pillow, a font or the Oodle library is missing: leave the texture alone."""


def table(root=None):
    path = (Path(root) / "overrides" / CAPTIONS.name) if root else CAPTIONS
    data = tr.load(path)
    return {rel: spec for rel, spec in data.items() if rel.startswith("CookedPC/")}


def paths(root=None):
    return tuple(sorted(table(root)))


def _font(size):
    try:
        from PIL import ImageFont
    except ImportError as e:
        raise Unavailable("Pillow is not installed") from e
    import scoreboard_texture

    font = scoreboard_texture.caption_font(size)
    if not hasattr(font, "getbbox") or type(font).__name__ != "FreeTypeFont":
        raise Unavailable("no TrueType font for the caption")
    return font


def repaint(rgba, w, h, spec):
    """-> RGBA bytes of the whole image with the caption box repainted."""
    try:
        from PIL import Image, ImageDraw, ImageFilter
    except ImportError as e:
        raise Unavailable("Pillow is not installed") from e
    l, t, r, b = spec["box"]
    if not (0 < l < r < w and 0 <= t < b <= h):
        raise ValueError("caption box outside the texture")
    source = Image.frombytes("RGBA", (w, h), bytes(rgba))
    image = source.copy()
    pixels = source.load()
    draw = ImageDraw.Draw(image)
    for y in range(t, b):
        left, right = pixels[l - 1, y], pixels[r, y]
        span = r - l + 1
        for x in range(l, r):
            k = x - l + 1
            draw.point((x, y), tuple(round((p * (span - k) + q * k) / span) for p, q in zip(left, right)))
    crop = source.crop(tuple(spec.get("glyphs", spec["box"]))).tobytes()
    glyphs = sorted((tuple(crop[i:i + 4]) for i in range(0, len(crop), 4)), key=lambda p: sum(p[:3]) * p[3])
    colour = glyphs[len(glyphs) * 99 // 100]
    label = spec["english"]
    room = r - l - 2 * spec.get("margin", 8)
    for size in range(spec["font_size"], 7, -1):
        font = _font(size)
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


def _blocks(raw, w, h, fmt, rgba, box):
    """Encode only the 4x4 blocks that cover box into a copy of the mip."""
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
