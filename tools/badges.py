"""Player title badges and other emblem lettering, painted into HUD textures.

Used by the "badge" kind of tools/description_cards.py. spec:
  box     [left, top, right, bottom] around the Chinese lettering, in pixels of the picture
  text    the English
  colour  the accent [r, g, b] of the badge
  bare    nothing but lettering inside the box: it is cleared, not filled in, and no ribbon is drawn
  plain   the lettering sits on a flat plate: the box is painted as the plate and no ribbon is drawn
  face    optional [top, bottom] colours of the English; white fading into the accent without it
  flash   one of the game's blurred white animation frames of a badge
  size    optional tallest the English may be, in pixels
  black   an opaque frame on black (needed to repaint a DXT1 picture)"""
import match_hud

WHITE = (255, 255, 255)


def _mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _fill_from_around(image, box):
    """Replace the box with a smooth blend of the art around it (the lettering covered the art, so there is
    nothing to recover)."""
    from PIL import Image, ImageDraw, ImageFilter

    pre = image.convert("RGBa")          # premultiplied, so clear pixels add no colour
    hole = Image.new("L", image.size, 0)
    ImageDraw.Draw(hole).rounded_rectangle(box, radius=(box[3] - box[1]) // 3, fill=255)
    work = pre.copy()
    work.paste((0, 0, 0, 0), mask=hole)
    for radius in (16, 16, 12, 12, 8, 8, 6, 4, 4, 3, 2, 2):
        blurred = work.filter(ImageFilter.GaussianBlur(radius))
        work = Image.composite(blurred, pre, hole)
    image.paste(work.convert("RGBA"), (0, 0))


def _words(size, text, width, height):
    """The English as a mask with room for its outline, at the largest size that fits."""
    from PIL import Image, ImageDraw

    for points in range(height, 7, -1):
        font = match_hud.font(points, True)
        left, top, right, bottom = font.getbbox(text)
        if right - left <= width and bottom - top <= height:
            break
    else:
        raise ValueError("does not fit: " + text)
    mask = Image.new("L", size, 0)
    return mask, font, ImageDraw.Draw(mask)


def _flat(image, box):
    """Paint the box as the plate it sits on: a smooth run from the plate just above it to the plate just below,
    inside the plate's own outline."""
    l, t, r, b = box

    def plate(y):
        row = [image.getpixel((x, y)) for x in range(l, r)]
        return [sorted(p[i] for p in row)[len(row) // 2] for i in range(4)]

    top, bottom = plate(t - 2), plate(b + 1)
    for y in range(t, b):
        fill = _mix(top, bottom, (y - t) / max(b - t - 1, 1)) + (round(top[3] + (bottom[3] - top[3]) * (y - t) / (b - t)),)
        for x in range(l, r):
            if image.getpixel((x, y))[3]:
                image.putpixel((x, y), fill)


def _lettering(image, box, text, colour, height, ends=None):
    from PIL import Image, ImageDraw, ImageFilter

    l, t, r, b = box
    mask, font, draw = _words(image.size, text, r - l - 6, height)
    centre = ((l + r) // 2, (t + b) // 2)
    draw.text(centre, text, font=font, fill=255, anchor="mm")
    letters = mask.getbbox()
    outline = mask.filter(ImageFilter.MaxFilter(5))
    glow = outline.filter(ImageFilter.GaussianBlur(3))
    dark = _mix(colour, (0, 0, 0), 0.7)
    for layer, ink, strength in ((glow, colour, 0.9), (outline, dark, 1.0)):
        part = Image.new("RGBA", image.size, ink + (0,))
        part.putalpha(layer.point(lambda a: round(a * strength)))
        image.alpha_composite(part)
    face = Image.new("RGBA", image.size, WHITE + (255,))
    draw = ImageDraw.Draw(face)
    high, low = ends or (WHITE, _mix(colour, WHITE, 0.45))
    for y in range(letters[1], letters[3]):
        k = max(0.0, (y - letters[1]) / max(letters[3] - letters[1] - 1, 1) - 0.35) / 0.65
        draw.line([(0, y), (image.width, y)], fill=_mix(high, low, k) + (255,))
    face.putalpha(mask)
    image.alpha_composite(face)


def _ribbon(image, box, colour):
    """A dark name strip with pointed ends and an accent edge."""
    from PIL import Image, ImageDraw

    l, t, r, b = box
    scale = 4
    big = Image.new("RGBA", (image.width * scale, image.height * scale), (0, 0, 0, 0))
    mid, tip = (t + b) / 2, (b - t) * 0.4
    points = [(l, mid), (l + tip, t), (r - tip, t), (r, mid), (r - tip, b), (l + tip, b)]
    ImageDraw.Draw(big).polygon([(x * scale, y * scale) for x, y in points],
                                fill=_mix(colour, (0, 0, 0), 0.62) + (225,),
                                outline=_mix(colour, WHITE, 0.35) + (255,), width=2 * scale)
    image.alpha_composite(big.resize(image.size, Image.LANCZOS))


def _clear(image, box):
    """Take the box out, with a soft edge so a glow around it does not end in a hard line."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter

    hole = Image.new("L", image.size, 0)
    ImageDraw.Draw(hole).rounded_rectangle(box, radius=10, fill=255)
    keep = ImageChops.invert(hole.filter(ImageFilter.GaussianBlur(3)))
    image.putalpha(ImageChops.multiply(image.getchannel("A"), keep))


def _flash(image, spec):
    """The blurred white frame: the same layout, washed out and smeared sideways."""
    from PIL import Image, ImageFilter

    box = spec["box"]
    _fill_from_around(image, box)
    words = Image.new("RGBA", image.size, (0, 0, 0, 0))
    _lettering(words, box, spec["text"], (170, 170, 170), box[3] - box[1] - 14)
    smear = words.convert("RGBa")
    out = smear.copy()
    for step, shift in enumerate((-6, -3, 3, 6)):
        moved = Image.new("RGBa", image.size)
        moved.paste(smear, (shift, 0))
        out = Image.blend(out, moved, 1 / (step + 2))
    out = out.filter(ImageFilter.GaussianBlur(1)).convert("RGBA")
    image.alpha_composite(out)


def paint(image, spec):
    """Repaint one picture in place."""
    if spec.get("flash"):
        _flash(image, spec)
        return
    l, t, r, b = box = spec["box"]
    colour = tuple(spec["colour"])
    ends = [tuple(c) for c in spec["face"]] if spec.get("face") else None
    if spec.get("bare") or spec.get("plain"):
        (_clear if spec.get("bare") else _flat)(image, box)
        _lettering(image, box, spec["text"], colour, spec.get("size", b - t - 8), ends)
        return
    _fill_from_around(image, box)
    strip = [l, t + 3, r, b - 3]
    _ribbon(image, strip, colour)
    inset = (b - t) // 6
    _lettering(image, [l + inset, strip[1], r - inset, strip[3]], spec["text"], colour, b - t - 16, ends)
