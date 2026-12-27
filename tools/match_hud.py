"""Repaint Chinese text that is painted into the in-match HUD textures (CookedPC/PVE/*HUD.upk).

The buy panel, its tooltip, the mission banners and the "attack" / "EXP" HUD labels are pictures, not strings,
so English is drawn onto them. overrides/match-hud-captions.json lists, per package and "Group.Name" texture,
the captions: the boxes to clear and the coloured text to draw. Run by scoreboard_texture.install, so the
packages share its manifest, backups and uninstall."""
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


def font(size, bold=False):
    from PIL import ImageFont

    win = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    lib = Path("/usr/share/fonts/truetype")
    name = "LiberationSans-%s.ttf" % ("Bold" if bold else "Regular")
    for path in (win / ("arialbd.ttf" if bold else "arial.ttf"), lib / "liberation2" / name, lib / "liberation" / name):
        if path.is_file():
            return ImageFont.truetype(str(path), size)
    raise ValueError("no TrueType font for the HUD captions")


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


def fit(spans, size, width, bold=False):
    """Largest font, from `size` down to 10 px, at which the coloured spans fit `width`."""
    for s in range(size, 9, -1):
        f = font(s, bold)
        if sum(f.getlength(text) for text, _ in spans) <= width:
            return f
    raise ValueError("caption does not fit: " + "".join(t for t, _ in spans))


def paint(image, caption):
    """Apply one caption to the RGBA image; returns the boxes that changed."""
    from PIL import Image, ImageDraw, ImageFilter

    w, h = image.size
    boxes = [tuple(b) for b in caption.get("erase", [])]
    icon = None
    if "icon" in caption:  # the "!" mark in front of a centred banner text moves with the text
        icon = image.crop(tuple(caption["icon"]))
        boxes.append(tuple(caption["icon"]))
    for box in caption.get("wipe", []):  # nothing behind the text: just make it transparent
        image.paste((0, 0, 0, 0), tuple(box))
    for l, t, r, b in boxes:
        if not (0 < l < r < w and 0 <= t < b <= h):
            raise ValueError("caption box outside the texture")
        _clear(image, (l, t, r, b))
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
    image.alpha_composite(layer)
    return boxes + [drawn]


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
        if original["format"] != "PF_DXT5" or [w, h] != list(spec["size"]):
            raise ValueError(name + ": unexpected size or format")
        image, boxes = repaint(texture.decode_dxt(raw, w, h, "PF_DXT5"), w, h, spec["captions"])
        rgba = image.tobytes()
        changed = raw
        for box in boxes:  # only the 4x4 blocks under a caption are encoded again
            changed = _blocks(changed, w, h, "PF_DXT5", rgba, box)
        lower = texture.decode_dxt(changed, w, h, "PF_DXT5") if len(original["mips"]) > 1 else None
        blob = writer.build_export(data, pkg, export, lower, w, h, export["offset"], base_dxt5=changed)
        if len(blob) > export["size"]:
            blob = writer.build_export(data, pkg, export, lower, w, h, pkg.data_end, base_dxt5=changed)
        data = upk_protected.rebuild(data, {export["index"]: blob})
        parsed = upk_protected.parse(data)
        written = find(parsed, name)[0]
        mips = texture.read_texture(data, parsed, written)["mips"]
        if (written["size"] != len(blob) or mips[0] != (w, h, changed)
                or [m[:2] for m in mips] != [m[:2] for m in original["mips"]]):
            raise ValueError(name + ": texture read-back failed")
    return data
