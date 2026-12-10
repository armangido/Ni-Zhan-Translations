"""Pillow renderer for the English LoadingWord art (no ImageMagick).

Style 1 = 512x128 title + subtitle (flare line, bullet); style 2 = 256x32 centred title.  Every number
comes from loading_screens.PARAMS / SMALL (tuned against the Assault Fire art).  Requires Pillow.
"""
import math

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H = 512, 128


def hexrgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


_fonts = {}


def font(path, size):
    key = (path, round(size * 4))
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(path, size)
    return _fonts[key]


def _positions(text, fnt, kern):
    xs, x = [], 0.0
    for ch in text:
        xs.append(x)
        x += fnt.getlength(ch) + kern
    return xs


def text_width(text, path, size, kern=0):
    """Ink width of the string drawn glyph by glyph with `kern` extra spacing."""
    fnt = font(path, size)
    xs = _positions(text, fnt, kern)
    first = next((fnt.getbbox(c)[0] for c in text if c.strip()), 0)
    last = max((x + fnt.getbbox(c)[2] for x, c in zip(xs, text) if c.strip()), default=0)
    return int(math.ceil(last - first))


def text_mask(size_wh, text, path, size, xy, kern=0, baseline=False):
    """'L' mask of `text`; xy is the top-left of the line box (ascender), or the baseline origin if baseline."""
    img = Image.new("L", size_wh, 0)
    d = ImageDraw.Draw(img)
    fnt = font(path, size)
    anchor = "ls" if baseline else "la"
    for x, ch in zip(_positions(text, fnt, kern), text):
        if ch.strip():
            d.text((xy[0] + x, xy[1]), ch, fill=255, font=fnt, anchor=anchor)
    return img


def disk_dilate(mask, r):
    if r <= 0:
        return mask
    out = mask
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + r * 0.5 and (dx or dy):
                out = ImageChops.lighter(out, ImageChops.offset(mask, dx, dy))
    return out


def gradient(size_wh, stops, y0, y1):
    """Vertical gradient: stops spread evenly over rows y0..y1 (triangle filter); stops[0] outside."""
    w, h = size_wh
    n = len(stops)
    cols = [hexrgb(s) for s in stops]
    k = max(1, y1 - y0)
    img = Image.new("RGB", size_wh, cols[0])
    px = img.load()
    for r in range(k):
        t = (r + 0.5) * n / k - 0.5
        t = min(max(t, 0), n - 1)
        i = min(int(t), n - 2) if n > 1 else 0
        f = t - i
        c = tuple(int(round(cols[i][j] + ((cols[i + 1][j] - cols[i][j]) * f if n > 1 else 0))) for j in range(3))
        if 0 <= y0 + r < h:
            for x in range(w):
                px[x, y0 + r] = c
    return img


def _solid(size_wh, rgb, mask):
    img = Image.new("RGBA", size_wh, hexrgb(rgb) + (0,) if isinstance(rgb, str) else tuple(rgb) + (0,))
    img.putalpha(mask)
    return img


def layer(size_wh, mask, grad, outline, o_rgb, glow_sigma, glow_alpha):
    glow = disk_dilate(mask, outline + 1).filter(ImageFilter.GaussianBlur(glow_sigma)).point(lambda v: int(v * glow_alpha + 0.5))
    out = Image.new("RGBA", size_wh, (0, 0, 0, 0))
    out = Image.alpha_composite(out, _solid(size_wh, "#080608", glow))
    out = Image.alpha_composite(out, _solid(size_wh, o_rgb, disk_dilate(mask, outline)))
    fill = grad.convert("RGBA")
    fill.putalpha(mask)
    return Image.alpha_composite(out, fill)


def flare(p):
    """Thin line across + lens-flare star centred on it (gaussian core, short streak, tight halo)."""
    cx, cy = p["flare_xy"]
    ly = p.get("line_y", 53)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()
    f0, f1 = p.get("line_fade0", 150), p.get("line_len", 300)
    lc = hexrgb(p.get("line_rgb", "#94a5e6"))
    gc, wc = hexrgb(p.get("glow_rgb", "#5f84ff")), (0xf4, 0xf8, 0xff)
    g = lambda dx, dy, sx, sy: math.exp(-(dx * dx / (2 * sx * sx) + dy * dy / (2 * sy * sy)))
    for y in range(max(0, int(cy - 4 * p["halo_sy"])), min(H, int(cy + 4 * p["halo_sy"]) + 1)):
        for x in range(0, min(W, int(max(cx + 4 * p["halo_sx"], f1)) + 1)):
            dx, dy = x - cx, y - cy
            core = g(dx, dy, p["core_sx"], p["core_sy"])
            streak = g(dx, dy, p["streak_sx"], p["streak_sy"])
            halo = g(dx, dy, p["halo_sx"], p["halo_sy"])
            a = min(1.0, p["halo_a"] * halo + p["streak_a"] * streak + core)
            wv = min(1.0, p["core_w"] * core + p["streak_w"] * streak)
            r = [gc[i] + (wc[i] - gc[i]) * wv for i in range(3)]
            if ly <= y <= ly + 1:           # the line sits under the star
                la = p.get("line_alpha", 0.82) * min(1.0, max(0.0, (f1 - x) / max(1, f1 - f0)))
                oa = a + la * (1 - a)
                if oa > 0:
                    r = [(r[i] * a + lc[i] * la * (1 - a)) / oa for i in range(3)]
                a = oa
            if a > 0.002:
                px[x, y] = (int(r[0] + .5), int(r[1] + .5), int(r[2] + .5), int(a * 255 + .5))
    # the line beyond the star window
    for y in (ly, ly + 1):
        for x in range(0, W):
            if px[x, y][3] == 0:
                la = p.get("line_alpha", 0.82) * min(1.0, max(0.0, (f1 - x) / max(1, f1 - f0)))
                if la > 0.002:
                    px[x, y] = lc + (int(la * 255 + .5),)
    return img


def bullet(p):
    bs = p.get("bullet_size", 14)
    bx, by = p.get("bullet_xy", (20, 65))
    top, bot = hexrgb(p.get("bullet_top", "#e6dccd")), hexrgb(p.get("bullet_bot", "#7a6a58"))
    box = Image.new("RGBA", (bs + 4, bs + 4), hexrgb("#181410") + (255,))
    d = ImageDraw.Draw(box)
    for r in range(bs):
        f = r / max(1, bs - 1)
        d.line([(2, 2 + r), (2 + bs - 1, 2 + r)], fill=tuple(int(top[i] + (bot[i] - top[i]) * f) for i in range(3)) + (255,))
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    img.paste(box, (bx - 2, by - 2))
    return img


def render_style1(title, lines, p, title_font, sub_font):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tx, ty = p["title_xy"]
    m = text_mask((W, H), title, title_font, p["title_size"], (tx, ty), p.get("title_kern", 0))
    g = gradient((W, H), p["fill_stops"], ty + 9, ty + 42)
    img = Image.alpha_composite(img, layer((W, H), m, g, p["outline"], p["outline_rgb"], p["glow_sigma"], p["glow_alpha"]))
    for i, line in enumerate(lines):
        y = p["sub_y"][0] + i * p.get("sub_lead", 26)
        m = text_mask((W, H), line, sub_font, p["sub_size"], (p["sub_x"], y), p.get("sub_kern", 0))
        g = gradient((W, H), p["sub_stops"], y + 4, y + 24)
        img = Image.alpha_composite(img, layer((W, H), m, g, p["sub_outline"], p["outline_rgb"],
                                               p.get("sub_glow_sigma", 1.2), p.get("sub_glow_alpha", 0.4)))
    if lines:
        img = Image.alpha_composite(img, bullet(p))
    return Image.alpha_composite(img, flare(p))


def render_style2(title, sp, path, size):
    w, h = sp["w"], sp["h"]
    tw = text_width(title, path, size, sp["kern"])
    x = max(0, (w - tw) // 2)
    m = text_mask((w, h), title, path, size, (x, sp["baseline"]), sp["kern"], baseline=True)
    g = gradient((w, h), sp["stops"], sp["top"], sp["baseline"])
    om = disk_dilate(m, sp["outline"])
    sx, sy = sp["shadow"]
    sm = ImageChops.offset(om, sx, sy).filter(ImageFilter.GaussianBlur(0.8)).point(lambda v: int(v * sp["shadow_alpha"] + .5))
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    img = Image.alpha_composite(img, _solid((w, h), sp["shadow_rgb"], sm))
    img = Image.alpha_composite(img, _solid((w, h), sp["outline_rgb"], om))
    fill = g.convert("RGBA")
    fill.putalpha(m)
    return Image.alpha_composite(img, fill)


def downscale(img, nw, nh):
    return img.convert("RGBa").resize((nw, nh), Image.BOX).convert("RGBA")
