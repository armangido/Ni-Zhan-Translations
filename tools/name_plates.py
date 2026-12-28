"""Paint English titles onto the achievement name plates (the player's title under their portrait).

Each title is a picture: AchiCardIcon_<card id> in CookedPC/UI/UI_TGAchievement.upk, once in the group
AchiCardIcons and once in AchiCardIconsInGame.  overrides/name-plates.json lists the English title per card
id.  The installer only patches the package when it is the listed original (ui-manifest.json), so no
per-texture hashes are kept.  All textures are replaced in one rebuild of the package."""
import json
import re
from pathlib import Path

import ue3_texture as texture
import ue3_texture_write as writer
import ui_texture_captions as captions
import upk_protected

TABLE = Path(__file__).resolve().parents[1] / "overrides" / "name-plates.json"
NAME = re.compile(r"AchiCardIcon_(\d+)$")
STUB = 100      # some names also have an empty stub export


def table():
    return json.loads(TABLE.read_text("utf-8"))


def spec_for(card, size, data):
    """-> how to repaint one plate, or None for an unknown layout.

    "box" is where the old title is taken off (from the icon's edge to past the longest title), "left" and
    "right" the columns of plain ribbon beside it that the fill is made from."""
    english = data["plates"][str(card)]
    if size == (512, 128):
        left = 64 if card in data["early"] else 70     # 70 keeps the icon's frame whole
        return {"box": [left, 14, 242, 60], "left": (left, left + 3), "feather": 4, "gap": 24, "pad": 7,
                "text": [76, 14, 232, 60], "font_size": 22, "english": english}
    if size == (256, 64):
        left = 4 if card in data["plain"] else 31
        right = 154 if card in data["wide"] else 132
        return {"box": [left, 6, right, 31], "left": (left, left + 2), "feather": 3, "gap": 6, "pad": 4,
                "text": [left + 3, 6, right - 4 if card in data["wide"] else 128, 31], "font_size": 12, "english": english}
    return None


def sharp(rgba, w, spec, x):
    """Whether column x has the sharp left-to-right steps that lettering has."""
    _, t, _, b = spec["box"]

    def light(x, y):
        at = (y * w + x) * 4
        return rgba[at] * 3 + rgba[at + 1] * 6 + rgba[at + 2]

    return sum(abs(light(x, y) - light(x - 1, y)) > 350 for y in range(t + 2, b - 2)) >= 3


def lettering_end(rgba, w, spec):
    """The column just past the old title: after the last one with sharp steps, before the first wide gap.  The
    ribbon itself runs sideways, and its slanted end has only a step or two per column."""
    l, _, r, _ = spec["box"]
    end = None
    for x in range(l + 2, r):
        if sharp(rgba, w, spec, x):
            if end is not None and x - end > spec["gap"] and end > l + 40:     # not the icon's own edge
                break
            end = x
    return r if end is None else min(r, end + spec["pad"])


def erase(rgba, w, h, spec):
    """Take the old title off: each row of the box becomes the ribbon's own colour, running from the plain
    pixels at its left to those at its right.  The row colours are medians over a few rows, so a stray pixel
    of lettering in a sample cannot leave a streak, and the right end fades into the old picture."""
    l, t, _, b = spec["box"]
    r = lettering_end(rgba, w, spec)     # nothing past the old title is touched

    def side(columns):
        rows = []
        for y in range(t, b):
            pixels = sorted((tuple(rgba[(y * w + x) * 4:(y * w + x) * 4 + 4]) for x in range(*columns)),
                            key=lambda p: p[0] + p[1] + p[2])
            rows.append(pixels[len(pixels) // 2])
        smooth = []
        for i in range(len(rows)):
            near = sorted(rows[max(0, i - 2):i + 3], key=lambda p: p[0] + p[1] + p[2])
            smooth.append(near[len(near) // 2])
        return smooth

    right = side((r, min(w, r + 4)))
    begun = any(sharp(rgba, w, spec, x) for x in range(spec["left"][0] + 1, spec["left"][1]))
    left = right if begun else side(spec["left"])     # a title that starts early would smear
    out = bytearray(rgba)
    feather = spec["feather"]
    for y in range(t, b):
        for x in range(l, r + feather):
            k = min(1, (x - l + 1) / (r - l + 1))
            new = [p + (q - p) * k for p, q in zip(left[y - t], right[y - t])]
            at = (y * w + x) * 4
            keep = max(0, (x - r + 1) / (feather + 1))     # past the box the old picture comes back
            out[at:at + 4] = bytes(round(n * (1 - keep) + o * keep) for n, o in zip(new, rgba[at:at + 4]))
    return bytes(out)


def repaint(rgba, w, h, spec):
    """The old title taken off, then the English one written from the left, next to the icon."""
    l, t, r, b = spec["text"]
    pixels = sorted((tuple(rgba[(y * w + x) * 4:(y * w + x) * 4 + 4]) for y in range(t, b) for x in range(l, r)),
                    key=lambda p: sum(p[:3]) * p[3])
    colour = pixels[len(pixels) * 99 // 100]
    clean = erase(rgba, w, h, spec)
    draw = {"english": spec["english"], "box": spec["text"], "font_size": spec["font_size"], "painted": True,
            "colour": colour, "align": "left", "outline": 1, "margin": 1}
    size, squeeze = lettering_size(spec)
    return captions.repaint(clean, w, h, dict(draw, font_size=size, squeeze=squeeze))


def lettering_size(spec):
    """The plates' one size, narrowed a little before it is made smaller, so a long title stays on its ribbon."""
    l, _, r, _ = spec["text"]
    room = r - l - 4     # the margin and the outline
    for size in range(spec["font_size"], 7, -1):
        width = captions._font(size).getlength(spec["english"])
        for squeeze in (1.0, 0.9, 0.8):
            if width * squeeze <= room:
                return size, squeeze
    return 8, 0.7


def patch_package(raw, report=None, only=None, progress=None):
    """-> new package bytes.  only: card ids to limit the work to (tests and previews)."""
    data = table()
    pkg = upk_protected.parse(raw)
    todo = []
    for e in pkg.exports:
        found = NAME.match(e["name"])
        if (not found or e["size"] <= STUB or e["class_index"] >= 0
                or pkg.imports[-e["class_index"] - 1]["name"] != "Texture2D"):
            continue
        card = int(found[1])
        if str(card) in data["plates"] and (only is None or card in only):
            todo.append((card, e))
    done, blobs, skipped = {}, {}, []
    end = pkg.data_end
    for n, (card, export) in enumerate(sorted(todo, key=lambda t: t[1]["index"])):
        if progress is not None:
            progress(n, len(todo))
        try:
            original = texture.read_texture(raw, pkg, export)
            w, h, mip = original["mips"][0]
        except texture.OodleUnavailable as e:
            raise captions.Unavailable(str(e)) from e
        fmt = original["format"]
        spec = spec_for(card, (w, h), data)
        if spec is None or fmt not in ("PF_DXT1", "PF_DXT5"):
            skipped.append(card)
            continue
        key = (card, mip)       # the two groups usually hold the same picture
        if key not in done:
            _, _, rgba = texture.decode(original)
            rgba = repaint(rgba, w, h, spec)
            done[key] = captions._blocks(mip, w, h, fmt, rgba, [spec["box"][0], spec["box"][1],
                                                          spec["box"][2] + spec["feather"], spec["box"][3]]), rgba
        blocks, rgba = done[key]    # rgba also makes the smaller mips, where a texture has them
        blob = writer.build_export(raw, pkg, export, rgba, w, h, export["offset"], base_dxt5=blocks, fmt=fmt)
        if len(blob) > export["size"]:
            # appended after the last payload; rebuild() writes appended blobs in export-index order
            blob = writer.build_export(raw, pkg, export, rgba, w, h, end, base_dxt5=blocks, fmt=fmt)
            end += len(blob)
        blobs[export["index"]] = blob
    new = upk_protected.rebuild(raw, blobs)
    parsed = upk_protected.parse(new)
    by_index = {e["index"]: e for e in parsed.exports}
    for card, export in todo:
        if export["index"] in blobs:
            written = by_index[export["index"]]
            blob = blobs[export["index"]]
            if new[written["offset"]:written["offset"] + written["size"]] != blob:
                raise ValueError("name plate %d: read-back failed" % card)
    if report is not None:
        report.append("name plates: %d painted" % len(blobs))
        if skipped:
            report.append("name plates: unknown layout left alone for %s" % sorted(set(skipped)))
    return new
