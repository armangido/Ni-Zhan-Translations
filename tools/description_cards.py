"""Trap, monster and skill descriptions, reward lines and card-pick lines, painted into the HUD textures.

overrides/description-cards.json maps a picture's hash (match_banners.key) to what to write:
  trap     the dark panel: name, place, what it does, and optionally the awakening line and unlock tag
  monster  the panel with the monster's icon on the left
  line     a sentence on nothing
  tip      the red box of a job or skill, with an optional heading
  columns  names spread along one strip, each written where the old one starts
  patches  lettering at fixed places, each filled over from the picture beside it
  word     a big result word such as MISSION FAILED, or one animated frame's share of it
  stamp    a short word inside a tilted stamp
  caption  an in-match prompt in its own shape, with a gap where the game draws a key
  notice   a two-line prompt behind a "!" mark, which is kept
  badge    a player title or other lettering on an emblem (tools/badges.py)
  hint     a line of advice on nothing, in the game-like face
  bubble   a mutant or hero skill description on its speech bubble, which is widened to make room for the English
  pickcard the strip under a mutant's picture on the choose-a-mutant screen: its name and its skill
  tag      a small name tag beside a player: heavy letters with a dark edge, in the old tag's footprint
  seal     the big tilted word over a choose-a-hero card (heavy slanted serif with a glow, like the Chinese)
  sign     a short word on a small plate, which may be widened to hold the English
  lock     the two words on the small tag of a locked trap
  redstamp a tilted red stamp on nothing, frame and word both drawn again
  keyrow   a line of advice with drawn mouse and key pictures in it
The pictures are repainted by match_banners.build_package in the same rebuild as the mission lines."""
import re

import badges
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


def _scanlines(image, box, every=4):
    """The newer trap cards repeat their background every four rows, so each row is copied from the darkest row
    of its kind.  _flatten would keep the glow around the Chinese as pale bands."""
    l, t, r, b = box
    clean = {}
    for y in range(t, b):
        row = image.crop((l, y, r, y + 1))
        light = sum(sum(p[:3]) for p in row.convert("RGBA").getdata())
        if y % every not in clean or light < clean[y % every][0]:
            clean[y % every] = (light, row)
    for y in range(t, b):
        image.paste(clean[y % every][1], (l, y))


def _draw(image, x, y, text, font, colour, anchor="la"):
    from PIL import Image, ImageDraw, ImageFont

    if match_hud.in_game_face():
        # drawn four times as large and brought down: small text keeps even letter spacing and soft edges
        big = ImageFont.truetype(font.path, font.size * 4)
        layer = Image.new("RGBA", (image.width * 4, image.height * 4), (0, 0, 0, 0))
        draw = ImageDraw.Draw(layer)
        draw.text(((x + 1) * 4, (y + 1) * 4), text, font=big, fill=(0, 0, 0, 170), anchor=anchor)
        draw.text((x * 4, y * 4), text, font=big, fill=colour, anchor=anchor)
        image.alpha_composite(layer.resize(image.size, Image.LANCZOS))
        return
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
    (_scanlines if spec.get("scanlines") else _flatten)(image, (l + 5, t + 5, r - 4, b - 4))
    width, height = r - l - 13, b - t - 9
    title = spec["title"]
    tag = spec.get("tag", "")
    for size in range(15, 10, -1):  # as large as the Chinese title, smaller only to leave room for the tag
        head = match_hud.font(size, True)
        small = match_hud.font(size - 3)
        if head.getlength(title) + (small.getlength(tag) + 8 if tag else 0) <= width:
            break
    else:
        small = match_hud.font(8)
        if head.getlength(title) + small.getlength(tag) + 8 > width:
            small = None
    _draw(image, l + 7, t + 6, title, head, TITLE)
    if tag and small:
        _draw(image, r - 6, t + 8, tag, small, BODY, anchor="ra")
    blocks = [("Place: " + spec["place"], BODY, False, 0), (spec["body"], BODY, False, 0)]
    if spec.get("awaken"):
        blocks.append((spec["awaken"], GOLD, False, 0))
    _rows(image, l + 7, t + 26, fit(blocks, width, height - 20, 14))


def monster(image, spec):
    l, t, r, b = _panel(image)
    _flatten(image, (l + 92, t + 5, r - 4, b - 4))
    rows = fit([("Monster Trait", TITLE, True, 2), (spec["body"], BODY, False, 0)], r - l - 100, b - t - 12, 13)
    _rows(image, l + 94, t + 8, rows)


def bubble(image, spec):
    """Take the lettering off the bubble (rows with lettering are blended from the clean plate rows above and
    below), stretch a narrow bubble to the whole picture by repeating one clean column near its right end, and
    wrap the English inside it."""
    from PIL import Image

    w, h = image.size
    alpha = image.getchannel("A")
    plate = alpha.point(lambda a: 255 if a > 8 else 0).getbbox()
    words = alpha.point(lambda a: 255 if a > 200 else 0).getbbox()
    if not plate or not words:
        raise ValueError("empty picture")
    right = plate[2]
    top, bottom = 3, h - (14 if h > 40 else 10)        # the tail hangs below the plate
    if plate[3] - words[3] <= 2:                       # lettering on nothing: there is no plate to keep
        bottom = plate[3]
    end = min(max(right - 9, words[2] + 2), w - 3)     # past the text, short of the slanted corner
    left = max(words[0] - 3, 1)
    rows = [[image.getpixel((x, y)) for x in range(left, end)] for y in range(top, bottom)]
    lit = [max(p[3] * sum(p[:3]) for p in row) for row in rows]
    limit = max(min(lit) * 2, 6000)
    clean = [i for i, value in enumerate(lit) if value <= limit]
    plain = {i: sorted(rows[i], key=lambda p: (p[3], sum(p[:3])))[len(rows[i]) // 2] for i in clean}
    if not clean:                                      # no clean row at all: each row's own darkest pixels
        plain = {i: sorted(row, key=lambda p: (p[3], sum(p[:3])))[len(row) // 10] for i, row in enumerate(rows)}
    for i in range(len(rows)):
        if i in clean:
            continue
        above = max((j for j in plain if j <= i), default=None)
        below = min((j for j in plain if j >= i), default=None)
        a, b = plain[above if above is not None else below], plain[below if below is not None else above]
        k = 0 if above is None or below is None or above == below else (i - above) / (below - above)
        colour = tuple(round(p + (q - p) * k) for p, q in zip(a, b))
        image.paste(colour, (left, top + i, end, top + i + 1))
    extra = w - 5 - right
    if extra > 8:
        cut = right - 30
        wide = Image.new("RGBA", image.size, (0, 0, 0, 0))
        wide.paste(image.crop((0, 0, cut, h)), (0, 0))
        wide.paste(image.crop((cut, 0, cut + 1, h)).resize((extra, h), Image.NEAREST), (cut, 0))
        wide.paste(image.crop((cut, 0, right, h)), (cut + extra, 0))
        image.paste(wide, (0, 0))
        right += extra
    x = words[0]
    size = 14 if match_hud.in_game_face() else 13
    rows = fit([(spec["body"], (244, 248, 250, 255), False, 0)], right - x - 9, bottom - top, size, smallest=10)
    _rows(image, x, top + (bottom - top - sum(row[3] for row in rows)) // 2, rows)


def tag(image, spec):
    """Heavy square letters with a thick edge and a light-to-deep fill, drawn large and then brought to the
    old tag's height; a long word is narrowed rather than made small, so it stays as tall as the Chinese."""
    from PIL import Image, ImageDraw

    l, t, r, b = _panel(image)
    font, edge = match_hud.face("heavy", 68), 9
    x0, y0, x1, y1 = font.getbbox(spec["text"], stroke_width=edge)
    size = (x1 - x0, y1 - y0)
    letters, rim = Image.new("L", size), Image.new("L", size)
    ImageDraw.Draw(letters).text((-x0, -y0), spec["text"], font=font, fill=255)
    ImageDraw.Draw(rim).text((-x0, -y0), spec["text"], font=font, fill=255, stroke_width=edge, stroke_fill=255)
    out = Image.new("RGBA", size, tuple(spec["edge"]) + (0,))
    out.putalpha(rim)
    top, bottom = spec["colours"]
    box = letters.getbbox()
    ramp = Image.new("RGBA", size)
    draw = ImageDraw.Draw(ramp)
    for y in range(size[1]):
        k = min(max((y - box[1]) / max(box[3] - box[1] - 1, 1), 0), 1)
        draw.line([(0, y), (size[0], y)], fill=tuple(round(p + (q - p) * k) for p, q in zip(top, bottom)) + (255,))
    out.paste(ramp, (0, 0), letters)
    height = b - t
    width = min(round(size[0] * height / size[1]), spec.get("width", 44), image.width - l)
    image.paste((0, 0, 0, 0), (0, 0) + image.size)
    image.alpha_composite(out.resize((width, height), Image.LANCZOS), (l, t))


def seal(image, spec):
    """Take the old word off the dark card inside its corner marks, stripe the middle again, and write the
    English across it, tilted, in a heavy slanted serif with a glow."""
    from PIL import Image, ImageDraw, ImageFilter

    l, t, r, b = _panel(image)
    w, h = r - l, b - t
    dark = image.getpixel((l + 9, (t + b) // 2))
    draw = ImageDraw.Draw(image)
    draw.rectangle((l + 8, t + 8, r - 9, b - 9), fill=dark)
    stripes = Image.new("RGBA", (w - 36, h - 18), (0, 0, 0, 0))
    lines = ImageDraw.Draw(stripes)
    for x in range(-stripes.height, stripes.width, 9):
        lines.line([(x, stripes.height), (x + stripes.height, 0)], fill=(70, 76, 90, 170), width=4)
    image.alpha_composite(stripes, (l + 18, t + 9))
    for size in range(44, 12, -1):
        font = match_hud.serif(size)
        x0, y0, x1, y1 = font.getbbox(spec["text"], stroke_width=3)
        if x1 - x0 <= w - 12:
            break
    part = Image.new("L", (x1 - x0 + 16, y1 - y0 + 16))
    ImageDraw.Draw(part).text((8 - x0, 8 - y0), spec["text"], font=font, fill=255)
    wide = part.filter(ImageFilter.MaxFilter(5))
    word = Image.new("RGBA", part.size, tuple(spec["glow"]) + (0,))
    word.putalpha(wide.filter(ImageFilter.GaussianBlur(2.5)))
    for colour, mask in ((spec["glow"], wide), (spec["colour"], part)):
        layer = Image.new("RGBA", part.size, tuple(colour) + (0,))
        layer.putalpha(mask)
        word.alpha_composite(layer)
    word = word.rotate(spec.get("angle", 13), Image.BICUBIC, expand=True)
    image.alpha_composite(word, ((l + r - word.width) // 2, (t + b - word.height) // 2))


def sign(image, spec):
    """Repaint a small plate in its own colour (spec "box" may be wider than the old one) and write on it."""
    from PIL import ImageDraw

    l, t, r, b = spec["box"]
    colour = image.getpixel(tuple(spec["sample"]))
    ImageDraw.Draw(image).rectangle((l, t, r - 1, b - 1), fill=colour)
    for size in range(spec.get("size", 17), 8, -1):
        font = match_hud.face("text", size)
        if font.getlength(spec["text"]) <= r - l - 4:
            break
    else:
        raise ValueError("does not fit: " + spec["text"])
    ImageDraw.Draw(image).text(((l + r) // 2, (t + b) // 2), spec["text"], font=font,
                               fill=tuple(spec["colour"]) + (255,), anchor="mm")


KEY = re.compile(r"^(Press|Hold) (F|E|V|right-click|Space)(?= |$)")


def _teal(image):
    """True when the old lettering has the game's blue-green glow."""
    pixels = [p for p in image.convert("RGBA").getdata() if p[3] > 80]
    return sum(1 for p in pixels if p[2] > 140 and p[1] > 110 and p[0] < 110) > len(pixels) // 8


def keyprompt(image, english):
    """A "press F" line as the game letters it: heavy white, the key (or the whole "Hold ...") edged in red,
    the rest edged dark, or glowing blue-green where the Chinese did."""
    from PIL import Image, ImageDraw, ImageFilter

    found = KEY.match(english)
    if found.group(1) == "Hold" and len(found.group(2)) > 1:
        parts = [(found.group(0), True), (english[found.end():], False)]
    else:
        parts = [(found.group(1) + " ", False), (found.group(2), True), (english[found.end():], False)]
    w, h = image.size
    box = image.getchannel("A").point(lambda a: 255 if a > 120 else 0).getbbox() or (0, 0, w, h)
    teal = _teal(image)
    for size in range(21, 9, -1):
        plain = match_hud.face("heavy", size)
        big = match_hud.face("heavy", size + 4)
        fonts = [big if red and len(text) == 1 else plain for text, red in parts]
        total = sum(f.getlength(text) for f, (text, _) in zip(fonts, parts)) + 2
        if total <= w - 8:
            break
    else:
        raise ValueError("prompt does not fit: " + english)
    image.paste((0, 0, 0, 0), (0, 0, w, h))
    x = (w - total) / 2
    baseline = (box[1] + box[3]) // 2 + round(size * 0.36)
    for font, (text, red) in zip(fonts, parts):
        edge = ((200, 62, 30) if teal else (190, 24, 58)) if red else ((24, 130, 168) if teal else (20, 22, 30))
        stroke = 2 if red or teal else 1
        mask = Image.new("L", (w, h))
        ImageDraw.Draw(mask).text((x, baseline), text, font=font, fill=255, anchor="ls", stroke_width=stroke,
                                  stroke_fill=255)
        under = Image.new("RGBA", (w, h), edge + (0,))
        under.putalpha(mask.filter(ImageFilter.GaussianBlur(2)))
        image.alpha_composite(under)
        ImageDraw.Draw(image).text((x, baseline), text, font=font, fill=(255, 252, 250, 255), anchor="ls",
                                   stroke_width=stroke, stroke_fill=edge + (255,))
        x += font.getlength(text) + (1 if red else 0)


def pickcard(image, spec):
    """Cover the strip under the portrait with a plate of its own dark green and write the name over the skill
    (side by side, as in Chinese, the English would be too small to read)."""
    from PIL import ImageDraw

    l, t, r, b = _panel(image)
    ImageDraw.Draw(image).rectangle((l + 1, b - 30, r - 2, b - 2), fill=(12, 48, 40, 255))
    for text, size, colour, y in ((spec["name"], 13, (255, 255, 255, 255), b - 22),
                                  ("Skill: " + spec["skill"], 11, (40, 210, 130, 255), b - 9)):
        for points in range(size, 7, -1):
            font = match_hud.font(points, True)
            if font.getlength(text) <= r - l - 6:
                break
        else:
            raise ValueError("does not fit: " + text)
        _draw(image, (l + r) // 2, y, text, font, colour, anchor="mm")


def line(image, spec):
    w, h = image.size
    image.paste((0, 0, 0, 0), (0, 0, w, h))
    rows = fit([(spec["body"], (255, 255, 255, 255), True, 0)], w - 12, h - 4, 18)
    y = (h - sum(row[3] for row in rows)) // 2
    for text, font, colour, step in rows:
        _draw(image, w // 2, y, text, font, colour, anchor="ma")
        y += step


def notice(image, spec):
    w, h = image.size
    solid = image.getchannel("A").point(lambda a: 255 if a > 40 else 0)
    lit = [bool(solid.crop((x, 0, x + 1, h)).getbbox()) for x in range(w)]
    if True not in lit or False not in lit[lit.index(True):]:
        raise ValueError("no mark found")
    left = lit.index(False, lit.index(True)) + 2
    if left > w // 4:
        raise ValueError("no mark found")
    image.paste((0, 0, 0, 0), (left, 0, w, h))
    rows = fit([(spec["body"], (255, 255, 255, 255), True, 0)], w - left - 16, h - 8, 26)
    y = (h - sum(row[3] for row in rows)) // 2
    for text, font, colour, step in rows:
        _draw(image, (left + w) // 2, y, text, font, colour, anchor="ma")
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


def _vertical(image, box):
    """Fill the box by running each column from the pixel above it to the pixel below it: a ribbon whose colour
    changes along its length stays as it was."""
    l, t, r, b = box
    px = image.load()
    for x in range(l, r):
        top, bottom = px[x, t - 1], px[x, b]
        for y in range(t, b):
            k = (y - t + 1) / (b - t + 1)
            px[x, y] = tuple(round(p + (q - p) * k) for p, q in zip(top, bottom))


def _inpaint(image, box):
    """Take pale lettering off art that must stay (the dark ink blot): the pale pixels and their outline are
    filled ring by ring from the pixels around them."""
    from PIL import Image, ImageFilter

    l, t, r, b = box
    part = image.crop(box).convert("RGBA")
    pale = Image.new("L", part.size)
    pale.putdata([255 if p[3] > 30 and p[1] > 55 and p[2] > 45 else 0 for p in part.getdata()])
    pale = pale.filter(ImageFilter.MaxFilter(7))
    mask = pale.load()
    w, h = part.size
    _grow(part, {(x, y) for y in range(h) for x in range(w) if mask[x, y]})
    image.paste(part, (l, t))


def _grow(part, todo):
    w, h = part.size
    px = part.load()
    while todo:
        ring = {}
        for x, y in todo:
            near = [px[i, j] for i, j in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
                    if 0 <= i < w and 0 <= j < h and (i, j) not in todo]
            if near:
                ring[x, y] = tuple(sum(c) // len(near) for c in zip(*near))
        if not ring:
            break
        for at, colour in ring.items():
            px[at] = colour
        todo -= set(ring)


def _splash(image, box):
    """Take the lettering off the red splash.  The splash reaches above and below the line of text, so only the
    columns that have red just outside the box belong to it: they are filled from the red in and around them,
    everything else in the box goes."""
    from PIL import Image

    l, t, r, b = box
    top, bottom = max(t - 10, 0), min(b + 10, image.height)
    part = image.crop((l, top, r, bottom)).convert("RGBA")
    w, h = part.size
    px = part.load()

    def red(p):
        return p[3] > 60 and p[0] > 80 and p[1] < 45 and p[2] < 45

    rows = [y for y in range(h) if not t - top <= y < b - top]
    inside = [any(red(px[x, y]) for y in rows) for x in range(w)]
    last = None
    for x in range(w):  # close the narrow gaps between drops
        if inside[x]:
            if last is not None and x - last <= 8:
                inside[last:x] = [True] * (x - last)
            last = x
    todo = set()
    for y in range(t - top, b - top):
        for x in range(w):
            if not inside[x]:
                px[x, y] = (0, 0, 0, 0)
            elif not red(px[x, y]):
                todo.add((x, y))
    _grow(part, todo)
    image.paste(part, (l, top))


def _fill(image, box, patch):
    from PIL import ImageDraw

    how = patch.get("fill", "clear" if patch.get("clear") else "flat")
    if how == "none":  # an earlier patch already cleared the place
        return
    if how == "sides":  # each row runs from the pixel left of the box to the one right of it
        match_hud._clear(image, box)
        return
    if how == "clear":  # lettering on nothing
        image.paste((0, 0, 0, 0), box)
    elif how == "vertical":
        _vertical(image, box)
    elif how == "inpaint":
        _inpaint(image, box)
    elif how == "splash":
        _splash(image, box)
    elif how == "plate":  # a plate in the art's own colours, under the English
        ImageDraw.Draw(image).rounded_rectangle(box, 16, fill=tuple(patch["plate"]) + (255,),
                                                outline=tuple(patch["rim"]) + (255,), width=2)
    elif how == "label":  # busy art behind: a dark plate for the English
        ImageDraw.Draw(image).rounded_rectangle(box, 9, fill=(22, 44, 58, 255), outline=(235, 222, 190, 255), width=2)
    else:
        _flatten(image, box)


def _brightest(image, box):
    pixels = sorted(image.crop(box).convert("RGBA").getdata(), key=lambda p: sum(p[:3]) * p[3])
    return pixels[len(pixels) * 97 // 100][:3] + (255,)


def patches(image, spec):
    """Every old label is taken off first, then the English is written, so boxes may overlap."""
    from PIL import ImageDraw

    dx, dy = _panel(image)[:2] if spec.get("relative") else (0, 0)
    todo = []
    for patch in spec["patches"]:
        l, t, r, b = patch["box"]
        box = (l + dx, t + dy, r + dx, b + dy)
        colour = patch.get("colour", BODY)
        colour = _brightest(image, box) if colour == "auto" else tuple(colour)
        todo.append((patch, box, colour))
    for patch, box, _ in todo:
        _fill(image, box, patch)
    draw = ImageDraw.Draw(image)
    for patch, (l, t, r, b), colour in todo:
        if not patch["text"]:
            continue
        rows = fit([(patch["text"], colour, patch.get("bold", False), 0)], r - l - 2, b - t,
                   patch.get("size", 14))
        y = t if patch.get("top") else t + (b - t - sum(row[3] for row in rows)) // 2
        align = patch.get("align", "left")
        x, anchor = {"left": (l + 1, "la"), "center": ((l + r) // 2, "ma"), "right": (r - 1, "ra")}[align]
        for text, font, fill, step in rows:
            if patch.get("stroke"):
                draw.text((x, y), text, font=font, fill=fill, anchor=anchor,
                          stroke_width=patch.get("thick", 2), stroke_fill=tuple(patch["stroke"]))
            else:
                _draw(image, x, y, text, font, fill, anchor=anchor)
            y += step


def _lettering(spec, size):
    """The whole word as a mask filling the box, cut down to the letters of this frame."""
    from PIL import Image, ImageDraw

    text = spec["text"]
    l, t, r, b = spec["box"]
    font = match_hud.face(spec["face"], 96) if "face" in spec else match_hud.font(96, True)
    left, top, right, bottom = font.getbbox(text)
    whole = Image.new("L", (right - left, bottom - top))
    ImageDraw.Draw(whole).text((-left, -top), text, font=font, fill=255)
    slant = spec.get("slant", 0)
    width = r - l - round(slant * (b - t))     # the lean takes its room from the box
    whole = whole.resize((width, b - t), Image.LANCZOS)
    if "part" in spec:
        first, last = (round((font.getlength(text[:i]) - left) * width / (right - left)) for i in spec["part"])
        cut = Image.new("L", whole.size)
        cut.paste(whole.crop((first, 0, last, b - t)), (first, 0))
        whole = cut
    if slant:
        whole = whole.transform((r - l, b - t), Image.AFFINE, (1, slant, -slant * (b - t), 0, 1, 0), Image.BICUBIC)
    mask = Image.new("L", size)
    mask.paste(whole, (l, t))
    return mask


def word(image, spec):
    """A big result word.  Some are animated as one picture per character, all on the same canvas, so each frame
    gets its share of the letters at the place they have in the whole word.  style: solid lettering, the white
    motion blur the game flashes over it, or the hollow outline it starts with.  "wipe" takes old lettering off art
    that stays, "over" writes on top of that art, "then" lists further words of the same picture."""
    for box, how in spec.get("wipe", ()):
        _fill(image, tuple(box), {"fill": how})
    _finish(image, spec, _lettering(spec, image.size), spec.get("box"))
    for more in spec.get("then", ()):
        word(image, more)


def _finish(image, spec, mask, box):
    """Turn a lettering mask into the picture: the style's colours over a cleared canvas."""
    from PIL import Image, ImageFilter

    clear = Image.new("RGBA", image.size, (0, 0, 0, 0))

    def layer(colour, alpha):
        out = Image.new("RGBA", image.size, tuple(colour) + (255,))
        out.putalpha(alpha)
        return out

    style = spec.get("style", "solid")
    if style == "blur":
        w, h = image.size
        smear = mask.resize((max(w // 10, 1), h), Image.BOX).resize((w, h), Image.BILINEAR)
        soft = Image.blend(mask, smear, 0.6).filter(ImageFilter.GaussianBlur(1.5))
        clear.alpha_composite(layer((255, 255, 255), soft.point(lambda a: min(255, a * 3 // 2))))
    elif style == "outline":
        glow = mask.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(3))
        clear.alpha_composite(layer((120, 55, 30), glow))
        ring = mask.filter(ImageFilter.MaxFilter(5))
        ring.paste(0, (0, 0), mask.filter(ImageFilter.MinFilter(3)))
        clear.alpha_composite(layer((255, 255, 255), ring))
    else:
        l, t, r, b = box
        upper, lower = spec["colours"]
        shade = Image.new("RGBA", image.size, tuple(upper) + (255,))
        for y in range(t, b):
            k = (y - t) / max(b - t - 1, 1)
            shade.paste(tuple(round(p + (q - p) * k) for p, q in zip(upper, lower)) + (255,), (0, y, image.width, y + 1))
        shade.putalpha(mask)
        edge = mask.filter(ImageFilter.MaxFilter(spec.get("thick", 5)))
        if "drop" in spec:     # [right, down, r, g, b]: the letters' own shadow
            fallen = Image.new("L", image.size)
            fallen.paste(edge, tuple(spec["drop"][:2]))
            clear.alpha_composite(layer(spec["drop"][2:], fallen))
        clear.alpha_composite(layer(spec.get("edge", (12, 14, 16)), edge))
        clear.alpha_composite(shade)
    if spec.get("over"):
        image.alpha_composite(clear)
    else:
        image.paste(clear, (0, 0))


def _words(text, box, size):
    """One piece of a prompt as a mask of its own size, made smaller and then narrower until it fits its box."""
    from PIL import Image, ImageDraw

    width, height = box[2] - box[0], box[3] - box[1]
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    for points in range(size, max(round(size * 0.8), 8) - 1, -1):
        font = match_hud.font(points, True)
        l, t, r, b = probe.multiline_textbbox((0, 0), text, font=font, align="center", spacing=2)
        if r - l <= width and b - t <= height:
            break
    part = Image.new("L", (round(r - l), round(b - t)))
    ImageDraw.Draw(part).multiline_text((-l, -t), text, font=font, fill=255, align="center", spacing=2)
    if part.width > width or part.height > height:
        part = part.resize((min(part.width, width), min(part.height, height)), Image.LANCZOS)
    return part


def caption(image, spec):
    """In-match prompts: each piece [text, box, align] keeps the letters' own shape.  Two pieces leave the gap
    where the game draws a key."""
    from PIL import Image

    mask = Image.new("L", image.size)
    for text, box, align in spec["pieces"]:
        part = _words(text, box, spec["size"])
        room = box[2] - box[0] - part.width
        x = box[0] + {"left": 0, "center": room // 2, "right": room}[align]
        mask.paste(part, (x, box[1] + (box[3] - box[1] - part.height) // 2))
    _finish(image, spec, mask, mask.getbbox())
    if spec.get("black"):     # a flash kept on a black backdrop, with no see-through
        backdrop = Image.new("RGBA", image.size, (0, 0, 0, 255))
        backdrop.alpha_composite(image)
        image.paste(backdrop, (0, 0))


def stamp(image, spec):
    """Lettering inside a tilted stamp: cover the old word with the stamp's own dark ink and write at its angle."""
    from PIL import Image, ImageDraw

    cx, cy = spec["centre"]
    w, h = spec["area"]
    pixels = sorted(image.crop((cx - 12, cy - 6, cx + 12, cy + 6)).convert("RGBA").getdata(),
                    key=lambda p: sum(p[:3]))
    ink = pixels[len(pixels) // 5][:3] + (255,)
    part = Image.new("RGBA", (w * 4, h * 4), ink)
    for size in range(spec.get("size", 13) * 4, 27, -1):
        font = match_hud.font(size, True)
        if font.getlength(spec["text"]) <= part.width - 8:
            break
    ImageDraw.Draw(part).text((part.width // 2, part.height // 2), spec["text"], font=font,
                              fill=tuple(spec["colour"]), anchor="mm")
    part = part.rotate(spec["angle"], Image.BICUBIC, expand=True)
    part = part.resize((round(part.width / 4), round(part.height / 4)), Image.LANCZOS)
    image.alpha_composite(part, (cx - part.width // 2, cy - part.height // 2))


def hint(image, spec):
    """One line of advice with no backdrop, in the game-like face, where the Chinese line was."""
    from PIL import Image, ImageDraw
    box = image.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox()
    if not box:
        raise ValueError("empty picture")
    width, height = box[2] - box[0], box[3] - box[1]
    with match_hud.game_face():
        for size in range(48, 9, -1):
            font = match_hud.font(size, True)
            l, t, r, b = font.getbbox(spec["text"], stroke_width=2)
            if r - l <= width and b - t <= height:
                break
    image.paste(Image.new("RGBA", image.size, (0, 0, 0, 0)))
    ImageDraw.Draw(image).text(((box[0] + box[2]) // 2, (box[1] + box[3]) // 2), spec["text"], font=font,
                               fill=(255, 255, 255, 255), anchor="mm", stroke_width=2, stroke_fill=(12, 12, 14, 255))


def lock(image, spec):
    """The small tag on a locked trap: two short words inside its frame."""
    from PIL import Image, ImageDraw

    ground = image.getpixel((16, 15))
    colour = max(image.getdata(), key=lambda p: sum(p[:3]) * p[3])[:3] + (255,)
    image.paste(ground, (4, 4, 28, 29))
    layer = Image.new("RGBA", (image.width * 4, image.height * 4), colour[:3] + (0,))
    draw = ImageDraw.Draw(layer)
    for text, y in zip(spec["lines"], (10, 21)):
        for size in range(11, 6, -1):
            font = match_hud.face("text", size * 4)
            if font.getlength(text) <= 24 * 4:
                break
        draw.text((64, y * 4), text, font=font, fill=colour, anchor="mm")
    image.alpha_composite(layer.resize(image.size, Image.LANCZOS))


def redstamp(image, spec):
    """A tilted red stamp on nothing (frame and word), drawn again around the English."""
    from PIL import Image, ImageDraw

    reds = sorted((p for p in image.getdata() if p[3] > 200 and p[0] > 2 * p[1]), key=lambda p: p[0])
    colour = reds[len(reds) // 2][:3] + (255,)
    long, short = 66 * 4, 17 * 4
    part = Image.new("RGBA", (long, short), colour[:3] + (0,))
    draw = ImageDraw.Draw(part)
    draw.rectangle((2, 2, long - 3, short - 3), outline=colour, width=6)
    for size in range(14 * 4, 6 * 4, -1):
        font = match_hud.face("heavy", size)
        if font.getlength(spec["text"]) <= long - 22:
            break
    draw.text((long // 2, short // 2), spec["text"], font=font, fill=colour, anchor="mm")
    part = part.rotate(spec["angle"], Image.BICUBIC, expand=True)
    part = part.resize((round(part.width / 4), round(part.height / 4)), Image.LANCZOS)
    image.paste((0, 0, 0, 0), (0, 0) + image.size)
    image.alpha_composite(part, ((image.width - part.width) // 2, (image.height - part.height) // 2))


def keyrow(image, spec):
    """A line of advice with the game's drawn mouse and key pictures in it: the pictures are cut out and set into
    the English sentence, lettered white with a red edge on a soft shadow like the Chinese."""
    from PIL import Image, ImageDraw, ImageFilter

    width, height = image.size
    parts = [part if isinstance(part, str) else image.crop(tuple(part)) for part in spec["parts"]]
    middle = next((p[1] + p[3]) // 2 for p in spec["parts"] if not isinstance(p, str))
    gap = 3
    for size in range(18, 9, -1):
        font = match_hud.face("heavy", size)
        widths = [font.getlength(p) if isinstance(p, str) else p.width for p in parts]
        total = sum(widths) + gap * (len(parts) - 1)
        if total <= width - 6:
            break
    else:
        raise ValueError("line does not fit")
    shade = Image.new("L", image.size)
    words = Image.new("RGBA", image.size, (120, 24, 24, 0))
    under, over = ImageDraw.Draw(shade), ImageDraw.Draw(words)
    x = (width - total) / 2
    icons = []
    for part, wide in zip(parts, widths):
        if isinstance(part, str):
            under.text((x, middle), part, font=font, fill=150, anchor="lm", stroke_width=5, stroke_fill=150)
            over.text((x, middle), part, font=font, fill=(248, 240, 240, 255), anchor="lm", stroke_width=1,
                      stroke_fill=(150, 30, 30, 255))
        else:
            icons.append((part, (round(x), middle - part.height // 2)))
        x += wide + gap
    canvas = Image.new("RGBA", image.size, (0, 0, 0, 0))
    canvas.putalpha(shade.filter(ImageFilter.GaussianBlur(4)))
    canvas.alpha_composite(words)
    for icon, at in icons:
        canvas.alpha_composite(icon, at)
    image.paste(canvas, (0, 0))


KINDS = {"trap": trap, "monster": monster, "line": line, "tip": tip, "columns": columns, "patches": patches,
         "word": word, "hint": hint, "stamp": stamp, "caption": caption,
         "notice": notice, "badge": badges.paint, "bubble": bubble, "pickcard": pickcard, "tag": tag,
         "seal": seal, "sign": sign, "lock": lock, "redstamp": redstamp, "keyrow": keyrow}


def paint(image, spec):
    """Repaint one picture in place.  The trap cards, and any picture marked "game_face", are lettered in the faces
    that match the game's Chinese ones."""
    if spec["type"] == "trap" or spec.get("game_face"):
        with match_hud.game_face():
            KINDS[spec["type"]](image, spec)
    else:
        KINDS[spec["type"]](image, spec)
