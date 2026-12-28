"""The character and boss dialogue boxes, painted into the HUD textures.

overrides/dialogue-boxes.json maps a picture's hash (match_banners.key) to [speaker, English]. "-" as the speaker
means the box has no name. Two layouts: the 512x256 blue box of the co-op maps, where the name and the line share
the lower panel, and the 512x512 story box, with a name plate, a text area and a "close" hint.
The pictures are repainted by match_banners.build_package in the same rebuild as the mission lines."""
import match_hud
import nzqq_tr as tr

DATA = "dialogue-boxes.json"
BLUE = (512, 256)
STORY = (512, 512)


def table():
    path = tr.ROOT / "overrides" / DATA
    return tr.load(path) if path.is_file() else {"packages": [], "named": {}, "boxes": {}}


def _wrap(text, font, width):
    lines = []
    for word in text.split():
        trial = lines[-1] + " " + word if lines else word
        if lines and font.getlength(trial) <= width:
            lines[-1] = trial
        else:
            lines.append(word)
    return lines


def fit(text, width, height, size, smallest=11):
    """-> (font, lines, line height): the largest size at which the text fits the area."""
    for size in range(size, smallest - 1, -1):
        font = match_hud.font(size)
        lines = _wrap(text, font, width)
        step = round(size * 1.4)
        if step * len(lines) <= height and all(font.getlength(line) <= width for line in lines):
            return font, lines, step
    raise ValueError("dialogue does not fit: " + text[:40])


def _colour(image, box):
    pixels = sorted(image.crop(box).convert("RGBA").getdata(), key=lambda p: sum(p[:3]) * p[3], reverse=True)
    return pixels[len(pixels) // 200][:3] + (255,)


def _from_column(x):
    """Fill each row with its pixel in a column that has no lettering (the story box's plate and panel)."""
    def clear(image, box):
        l, t, r, b = box
        for y in range(t, b):
            image.paste(image.getpixel((x, y)), (l, y, r, y + 1))
    return clear


def _from_rows(top, bottom):
    """Fill a box with the panel's own empty rows, mirrored back and forth so no seam shows."""
    def clear(image, box):
        from PIL import Image

        l, t, r, b = box
        strip = image.crop((l, top, r, bottom))
        flipped = strip.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        for i, y in enumerate(range(t, b, bottom - top)):
            image.paste((flipped if i % 2 == 0 else strip).crop((0, 0, r - l, min(bottom - top, b - y))), (l, y))
    return clear


def _write(image, box, text, size, right=False, clear=match_hud._clear):
    """Clear `box` and write `text` in the old lettering's colour."""
    from PIL import ImageDraw

    l, t, r, b = box
    colour = _colour(image, box)
    clear(image, box)
    font, lines, step = fit(text, r - l - 8, b - t - 4, size)
    draw = ImageDraw.Draw(image)
    for i, line in enumerate(lines):
        x = r - 4 - font.getlength(line) if right else l + 6
        draw.text((x, t + 3 + i * step), line, font=font, fill=colour)


def paint(image, speaker, english):
    """Repaint one dialogue box in place."""
    if image.size == BLUE:
        line = english if speaker == "-" else '%s: "%s"' % (speaker, english)
        _write(image, (19, 111, 350, 229), line, 17)
    elif image.size == STORY:
        # the box's art: a name plate, a panel whose rows from 320 to 400 are always empty, a hint at the bottom
        _write(image, (172, 76, 420, 122), speaker, 28, clear=_from_column(460))
        _write(image, (20, 146, 496, 320), '"%s"' % english, 24, clear=_from_rows(320, 400))
        _write(image, (290, 416, 496, 448), "Press E or Esc to close", 18, right=True, clear=_from_column(200))
    else:
        raise ValueError("unknown dialogue box size %dx%d" % image.size)
