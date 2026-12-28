"""The achievement name plates (the player's title under their portrait) and how to wipe a title off one.

Each title is a picture: AchiCardIcon_<card id> in CookedPC/UI/UI_TGAchievement.upk, once in the group
AchiCardIcons and once in AchiCardIconsInGame.  overrides/name-plates.json holds a suggested English title per
card id and, under "wipe", where a Chinese title ends when it has a gap in it; the player picks what to use in the dog tag editor (tools/dogtags.py)."""
import json
import re
from pathlib import Path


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
        return {"box": [left, 14, 242, 60], "left": (left, left + 3), "feather": 4, "gap": 36, "pad": 7,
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
    r = spec.get("end") or lettering_end(rgba, w, spec)     # nothing past the old title is touched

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
