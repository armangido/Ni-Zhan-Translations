"""Trap, monster and skill descriptions, reward lines and card-pick lines, painted into the HUD textures.

overrides/description-cards.json maps a picture's hash (match_banners.key) to what to write:
  trap     the dark panel: name, place, what it does, and optionally the awakening line and unlock tag
  monster  the panel with the monster's icon on the left
  line     a sentence on nothing
  tip      the red box of a job or skill, with an optional heading
  columns  names spread along one strip, each written where the old one starts
  patches  lettering at fixed places, each filled over from the picture beside it
The pictures are repainted by match_banners.build_package in the same rebuild as the mission lines."""
import match_hud
import nzqq_tr as tr
from dialogue_boxes import _wrap

DATA = "description-cards.json"
TITLE = (90, 205, 225, 255)
BODY = (232, 244, 255, 255)
GOLD = (245, 205, 115, 255)
PINK = (255, 214, 214, 255)


def table():
    path = tr.ROOT / "overrides" / DATA
    return tr.load(path) if path.is_file() else {"packages": [], "named": {}, "boxes": {}}


def _panel(image):
    box = image.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox()
    if not box:
        raise ValueError("empty picture")
    return box


def _flatten(image, box):
    """Take the lettering off a flat panel.  The lettering is always lighter than the panel, so each row of the
    box becomes one of the row's darkest pixels (scanlines stay, and a row mostly full of lettering still works)."""
    l, t, r, b = box
    for y in range(t, b):
        row = image.crop((l, y, r, y + 1)).convert("RGBA")
        pixels = sorted((row.getpixel((x, 0)) for x in range(r - l)), key=lambda p: sum(p[:3]))
        image.paste(pixels[len(pixels) // 12], (l, y, r, y + 1))


def _draw(image, x, y, text, font, colour, anchor="la"):
    from PIL import ImageDraw

    draw = ImageDraw.Draw(image)
    draw.text((x + 1, y + 1), text, font=font, fill=(0, 0, 0, 170), anchor=anchor)
    draw.text((x, y), text, font=font, fill=colour, anchor=anchor)


def fit(blocks, width, height, size, smallest=8):
    """blocks: [(text, colour, bold, extra points)] -> [(line, font, colour, line height)] at the largest size."""
    for size in range(size, smallest - 1, -1):
        out = []
        for text, colour, bold, extra in blocks:
            font = match_hud.font(size + extra, bold)
            out += [(line, font, colour, round((size + extra) * 1.22)) for line in _wrap(text, font, width)]
        if sum(row[3] for row in out) <= height and all(row[1].getlength(row[0]) <= width for row in out):
            return out
    raise ValueError("does not fit: " + blocks[-1][0][:40])


def _rows(image, x, y, rows):
    for line, font, colour, step in rows:
        _draw(image, x, y, line, font, colour)
        y += step


def trap(image, spec):
    l, t, r, b = _panel(image)
    _flatten(image, (l + 5, t + 5, r - 4, b - 4))
    width, height = r - l - 13, b - t - 9
    title = spec["title"]
    tag = spec.get("tag", "")
    head = match_hud.font(13, True)
    _draw(image, l + 7, t + 6, title, head, TITLE)
    if tag:
        for size in range(11, 7, -1):
            small = match_hud.font(size)
            if head.getlength(title) + small.getlength(tag) + 8 <= width:
                break
        else:
            small = None
        if small:
            _draw(image, r - 6, t + 7, tag, small, BODY, anchor="ra")
    blocks = [("Place: " + spec["place"], BODY, False, 0), (spec["body"], BODY, False, 0)]
    if spec.get("awaken"):
        blocks.append((spec["awaken"], GOLD, False, 0))
    _rows(image, l + 7, t + 23, fit(blocks, width, height - 17, 12))


def monster(image, spec):
    l, t, r, b = _panel(image)
    _flatten(image, (l + 92, t + 5, r - 4, b - 4))
    rows = fit([("Monster Trait", TITLE, True, 2), (spec["body"], BODY, False, 0)], r - l - 100, b - t - 12, 13)
    _rows(image, l + 94, t + 8, rows)


def line(image, spec):
    w, h = image.size
    image.paste((0, 0, 0, 0), (0, 0, w, h))
    rows = fit([(spec["body"], (255, 255, 255, 255), True, 0)], w - 12, h - 4, 18)
    y = (h - sum(row[3] for row in rows)) // 2
    for text, font, colour, step in rows:
        _draw(image, w // 2, y, text, font, colour, anchor="ma")
        y += step


def tip(image, spec):
    l, t, r, b = _panel(image)
    _flatten(image, (l + 7, t + 6, r - 6, b - 6))
    blocks = [(spec["body"], PINK, False, 0)]
    if spec.get("title"):
        blocks.insert(0, (spec["title"], (255, 255, 255, 255), True, 1))
    rows = fit(blocks, r - l - 22, b - t - 10, 13)
    _rows(image, l + 12, t + (b - t - sum(row[3] for row in rows)) // 2, rows)


def columns(image, spec):
    """Each name starts where the old one did; a gap wider than 20 pixels separates two names."""
    w, h = image.size
    solid = image.getchannel("A").point(lambda a: 255 if a > 60 else 0)
    starts, last, pixels = [], None, []
    for x in range(w):
        if solid.crop((x, 0, x + 1, h)).getbbox():
            if last is None or x - last > 20:
                starts.append(x)
            last = x
    texts = spec["texts"]
    if len(starts) != len(texts):
        raise ValueError("expected %d names, found %d" % (len(texts), len(starts)))
    pixels = sorted(image.getdata(), key=lambda p: sum(p[:3]) * p[3], reverse=True)
    colour = pixels[len(pixels) // 100][:3] + (255,)
    image.paste((0, 0, 0, 0), (0, 0, w, h))
    for i, (text, x) in enumerate(zip(texts, starts)):
        room = (starts[i + 1] - 6 if i + 1 < len(starts) else w) - x
        for size in range(14, 7, -1):
            font = match_hud.font(size)
            if font.getlength(text) <= room:
                break
        else:
            raise ValueError("does not fit: " + text)
        _draw(image, x, h // 2, text, font, colour, anchor="lm")


def patches(image, spec):
    dx, dy = _panel(image)[:2] if spec.get("relative") else (0, 0)
    for patch in spec["patches"]:
        l, t, r, b = patch["box"]
        l, t, r, b = l + dx, t + dy, r + dx, b + dy
        if patch.get("clear"):  # lettering on nothing
            image.paste((0, 0, 0, 0), (l, t, r, b))
        else:
            _flatten(image, (l, t, r, b))
        colour = tuple(patch.get("colour", BODY))
        rows = fit([(patch["text"], colour, patch.get("bold", False), 0)], r - l - 2, b - t,
                   patch.get("size", 14))
        y = t + (b - t - sum(row[3] for row in rows)) // 2
        align = patch.get("align", "left")
        x, anchor = {"left": (l + 1, "la"), "center": ((l + r) // 2, "ma"), "right": (r - 1, "ra")}[align]
        for text, font, fill, step in rows:
            _draw(image, x, y, text, font, fill, anchor=anchor)
            y += step


KINDS = {"trap": trap, "monster": monster, "line": line, "tip": tip, "columns": columns, "patches": patches}


def paint(image, spec):
    """Repaint one picture in place."""
    KINDS[spec["type"]](image, spec)
