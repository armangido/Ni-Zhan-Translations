"""The achievement name plates (the player's title under their portrait) and how to wipe a title off one.

Each title is a picture: AchiCardIcon_<card id> in CookedPC/UI/UI_TGAchievement.upk, once in the group
AchiCardIcons and once in AchiCardIconsInGame.  overrides/name-plates.json holds a suggested English title per
card id; the player picks what to use in the dog tag editor (tools/dogtags.py)."""
import json
import re
from pathlib import Path


TABLE = Path(__file__).resolve().parents[1] / "overrides" / "name-plates.json"
NAME = re.compile(r"AchiCardIcon_(\d+)$")
STUB = 100      # some names also have an empty stub export


def table():
    return json.loads(TABLE.read_text("utf-8"))


def spec_for(card, size, data):
    """-> where the old title of one plate may be ("box": left, top, right, bottom), or None for an unknown
    layout."""
    if size == (512, 128):
        return {"box": [64 if card in data["early"] else 70, 12, 320, 62]}     # 70 keeps the icon's frame whole
    if size == (256, 64):
        return {"box": [4 if card in data["plain"] else 31, 6, 160, 31]}
    return None


LONGEST = 134    # no old title reaches further right than this (256 wide)
STROKES = ((50, 8), (28, 6))     # (colour step, steps in a column) that count as lettering
SLOPES = (-2, -1.5, -1, -0.7, -0.4, 0, 0.4, 0.7, 1, 1.5, 2)     # pixels right per pixel up


def lettering(rgba, w, h, spec):
    """-> (left, top, right, bottom) of the old title, or None.

    Worked out on a 256x64 copy, so the same numbers mean the same on every plate.  A column of lettering has
    many sharp steps, in either direction; the slanted end of the ribbon has only a few.  The title ends before
    the first wide run of quiet columns.  spec["end"] overrides where it ends."""
    n = max(1, h // 64)
    l, t, _, b = spec["box"]
    l, t, b = l // n, t // n, b // n
    colours = {}

    def colour(x, y):
        if (x, y) not in colours:
            total = [0, 0, 0]
            for j in range(n):
                for i in range(n):
                    at = ((y * n + j) * w + x * n + i) * 4
                    total = [v + c for v, c in zip(total, rgba[at:at + 3])]
            colours[x, y] = [v / (n * n) for v in total]
        return colours[x, y]

    def step(x, y, dx, dy, sharpness):
        return max(abs(p - q) for p, q in zip(colour(x, y), colour(x - dx, y - dy))) > sharpness

    for sharpness, tall in STROKES:       # the second pass is for thin or faint lettering
        end = spec["end"] // n if spec.get("end") else None
        if end is None:
            for x in range(l + 1, min(w // n - 4, LONGEST)):
                if sum(step(x, y, 1, 0, sharpness) or step(x, y, 0, 1, sharpness) for y in range(t + 2, b - 2)) >= tall:
                    if end is not None and x - end > 20 and end > l + 40:     # not the icon
                        break
                    end = x + 1
        if end is None:
            continue
        rows = [y for y in range(t, b) if sum(step(x, y, 1, 0, sharpness) for x in range(l + 1, end)) >= 4]
        if rows:
            break
    else:
        return None
    right = end * n if spec.get("end") else (end + 6) * n       # the glow round the last letter
    return l * n, max(t, min(rows) - 3) * n, min(w - 1, right), min(b, max(rows) + 4) * n


def erase(rgba, w, h, spec):
    """Take the old title off without leaving a flat box: each pixel under it is carried in from the ribbon just
    above and just below, along the slant at which those two edges agree best.  Stripes and shading run on."""
    area = lettering(rgba, w, h, spec)
    if area is None:
        return bytes(rgba)
    l, t, r, b = area
    n = max(1, h // 64)

    def sample(x, y):
        x = min(max(x, l - 2 * n), r + n)
        xi = int(x)
        f = x - xi
        a, c = (y * w + max(0, xi)) * 4, (y * w + min(w - 1, xi + 1)) * 4
        return [rgba[a + k] * (1 - f) + rgba[c + k] * f for k in range(3)]

    def edges(x, y, slope):
        above, below = [0, 0, 0], [0, 0, 0]
        for k in (1, 2):
            top, bottom = max(0, t - k), min(h - 1, b - 1 + k)
            above = [v + s / 2 for v, s in zip(above, sample(x + slope * (y - top), top))]
            below = [v + s / 2 for v, s in zip(below, sample(x + slope * (y - bottom), bottom))]
        return above, below

    cost = {}
    for slope in SLOPES:
        total = 0
        for x in range(l, r):
            above, below = edges(x, (t + b) // 2, slope)
            total += sum(abs(p - q) for p, q in zip(above, below))
            # the slant must also show within each edge: repeating stripes can agree across the gap by chance
            for near, far in ((max(0, t - 1), max(0, t - 2)), (min(h - 1, b), min(h - 1, b + 1))):
                total += 2 * sum(abs(p - q) for p, q in zip(sample(x, near), sample(x + slope * (near - far), far)))
        cost[slope] = total / (r - l)
    best = min(cost.values())
    weight = {s: ((best + 1) / (c + 1)) ** 6 for s, c in cost.items()}
    used = [s for s in SLOPES if weight[s] > 0.02]
    whole = sum(weight[s] for s in used)
    out = bytearray(rgba)
    for y in range(t, b):
        k = (y - t + 1) / (b - t + 1)
        for x in range(l, r):
            value = [0, 0, 0]
            for slope in used:
                above, below = edges(x, y, slope)
                value = [v + (p * (1 - k) + q * k) * weight[slope] for v, p, q in zip(value, above, below)]
            at = (y * w + x) * 4
            keep = max(0, x - (r - 6 * n) + 1) / (6 * n + 1)     # fade into the old picture at the right end
            out[at:at + 3] = bytes(min(255, max(0, round(v / whole * (1 - keep) + o * keep)))
                                   for v, o in zip(value, rgba[at:at + 3]))
    return bytes(out)
