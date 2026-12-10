"""Feasibility prototype for English map loading-screen art ("LoadingWord", 512x128 RGBA).

NOT a production generator.  Renders title + subtitle with measured effect
parameters through ImageMagick (`convert`) and scores the result against a
reference RGBA PNG with simple pure-Python metrics.  Fonts are looked up on the
host; no font or game data is stored in the repository.
"""
import subprocess

W, H = 512, 128
TITLE_FONT = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SUB_FONT = "/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Regular.ttf"

# Parameters measured on the official English art (see reports/loading-screens-feasibility-v155.md)
P = {
    "title_size": 46, "title_xy": (14, 4),
    "outline": 3, "outline_rgb": "#181410", "glow_sigma": 2.0, "glow_alpha": 0.55,
    "fill_stops": ["#ffffff", "#f6f6ee", "#cdc2b4", "#948973", "#6a5844", "#d5be8b"],
    "sub_size": 27, "sub_x": 48, "sub_y": (62, 88), "sub_outline": 2,
    "sub_stops": ["#fffaf6", "#e8dfd5", "#cabfb4", "#8b8378", "#736552"],
    "flare_xy": (75, 53.5), "line_rgb": "#94a5e6",
}


def _run(args):
    subprocess.run(["convert"] + args, check=True)


def _text_mask(path, text, font, size, xy, kern=0):
    _run(["-size", "%dx%d" % (W, H), "xc:black", "-font", font, "-pointsize", str(size), "-fill", "white",
          "-kerning", str(kern), "-gravity", "NorthWest", "-annotate", "+%d+%d" % xy, text, "-colorspace", "Gray", path])


def _grad(path, stops, y0, y1):
    """Full-canvas vertical gradient, stops spread evenly between rows y0..y1."""
    n = len(stops)
    _run(["-size", "1x%d" % n] + ["xc:%s" % s for s in stops] + ["-append", "-filter", "triangle", "-resize",
         "%dx%d!" % (W, max(1, y1 - y0)), "-background", stops[0], "-gravity", "North", "-extent", "%dx%d+0-%d" % (W, H, y0), path])


def _with_alpha(src, mask, out):
    """Colour image `src` (RGB) given the grey mask as its alpha channel."""
    _run([src, "(", mask, "-alpha", "off", ")", "-compose", "CopyOpacity", "-composite", out])


def _layer(tmp, mask, grad, outline, o_rgb, glow_sigma, glow_alpha, out):
    solid = lambda c: ["-size", "%dx%d" % (W, H), "xc:" + c]
    _run([mask, "-morphology", "Dilate", "Disk:%d" % (outline + 1), "-blur", "0x%s" % glow_sigma, "-evaluate", "Multiply", str(glow_alpha),
          tmp + "_gm.png"])
    _run([mask, "-morphology", "Dilate", "Disk:%d" % outline, tmp + "_om.png"])
    _run(solid("#080608") + [tmp + "_gc.png"])
    _run(solid(o_rgb) + [tmp + "_oc.png"])
    _with_alpha(tmp + "_gc.png", tmp + "_gm.png", tmp + "_glow.png")
    _with_alpha(tmp + "_oc.png", tmp + "_om.png", tmp + "_out.png")
    _with_alpha(grad, mask, tmp + "_fill.png")
    _run(["-size", "%dx%d" % (W, H), "xc:none", tmp + "_glow.png", "-composite", tmp + "_out.png", "-composite",
          tmp + "_fill.png", "-composite", out])


def _flare(tmp, p, out):
    """Thin line across under the title plus a small lens-flare star centred ON the line: a bright
    white-blue core, a short horizontal streak and a tight halo (all gaussians, drawn with -fx)."""
    cx, cy = p["flare_xy"]
    ly = p.get("line_y", 53)
    sx = {k: p.get(k) for k in ("core_sx", "core_sy", "streak_sx", "streak_sy", "halo_sx", "halo_sy")}
    expr_g = lambda sx_, sy_: "exp(-((i-%g)^2/(2*%g^2)+(j-%g)^2/(2*%g^2)))" % (cx, sx_, cy, sy_)
    core = expr_g(sx["core_sx"], sx["core_sy"])
    streak = expr_g(sx["streak_sx"], sx["streak_sy"])
    halo = expr_g(sx["halo_sx"], sx["halo_sy"])
    amask, wmask, lmask = tmp + "_fa.png", tmp + "_fw.png", tmp + "_fl.png"
    sz = ["-size", "%dx%d" % (W, H), "xc:black"]
    _run(sz + ["-fx", "min(1,%g*%s+%g*%s+%s)" % (p["halo_a"], halo, p["streak_a"], streak, core), "-colorspace", "Gray", amask])
    _run(sz + ["-fx", "min(1,%g*%s+%g*%s)" % (p.get("core_w", 1.3), core, p.get("streak_w", 0.6), streak), "-colorspace", "Gray", wmask])
    # the line: 2 px, flat then fading to nothing by line_len
    f0, f1 = p.get("line_fade0", 150), p.get("line_len", 300)
    _run(sz + ["-fx", "(j>=%d && j<=%d) ? %g*min(1,max(0,(%g-i)/%g)) : 0" % (ly, ly + 1, p.get("line_alpha", 0.82), f1, max(1, f1 - f0)),
               "-colorspace", "Gray", lmask])
    star = tmp + "_fs.png"
    _run(["-size", "%dx%d" % (W, H), "xc:" + p.get("glow_rgb", "#5f84ff"), "(", "-size", "%dx%d" % (W, H), "xc:#f4f8ff", wmask,
          "-alpha", "off", "-compose", "CopyOpacity", "-composite", ")", "-compose", "Over", "-composite", "-alpha", "off", star])
    _with_alpha(star, amask, tmp + "_fstar.png")
    line = tmp + "_fln.png"
    _run(["-size", "%dx%d" % (W, H), "xc:" + p.get("line_rgb", "#94a5e6"), "-alpha", "off", line])
    _with_alpha(line, lmask, line)
    _run(["-size", "%dx%d" % (W, H), "xc:none", line, "-composite", tmp + "_fstar.png", "-composite", out])
    return out


def render(title, sub_lines, out, tmp, params=P):
    p = params
    t_mask, t_grad, t_layer = tmp + "_tm.png", tmp + "_tg.png", tmp + "_tl.png"
    _text_mask(t_mask, title, TITLE_FONT, p["title_size"], p["title_xy"], p.get("title_kern", 0))
    _grad(t_grad, p["fill_stops"], p["title_xy"][1] + 9, p["title_xy"][1] + 42)
    _layer(tmp + "_t", t_mask, t_grad, p["outline"], p["outline_rgb"], p["glow_sigma"], p["glow_alpha"], t_layer)
    layers = [t_layer]
    for i, line in enumerate(sub_lines):
        m, g, l = "%s_sm%d.png" % (tmp, i), "%s_sg%d.png" % (tmp, i), "%s_sl%d.png" % (tmp, i)
        y = p["sub_y"][0] + i * p.get("sub_lead", 26)
        x = p["sub_x"]
        _text_mask(m, line, SUB_FONT, p["sub_size"], (x, y), p.get("sub_kern", 0))
        _grad(g, p["sub_stops"], y + 4, y + 24)
        _layer("%s_s%d" % (tmp, i), m, g, p["sub_outline"], p["outline_rgb"], p.get("sub_glow_sigma", 1.2), p.get("sub_glow_alpha", 0.4), l)
        layers.append(l)
    # bullet square, flare line and glow
    fx, fy = p["flare_xy"]
    bs = p.get("bullet_size", 14)
    bx, by = p.get("bullet_xy", (20, 65))
    bullet = tmp + "_b.png"
    _run(["-size", "%dx%d" % (bs, bs), "gradient:%s-%s" % (p.get("bullet_top", "#e6dccd"), p.get("bullet_bot", "#7a6a58")),
          "-bordercolor", "#181410", "-border", "2", "-background", "none",
          "-gravity", "NorthWest", "-extent", "%dx%d-%d-%d" % (W, H, bx - 2, by - 2), bullet])
    layers.append(bullet)
    flare = tmp + "_f.png"
    layers.append(_flare(tmp, p, flare))
    args = ["-size", "%dx%d" % (W, H), "xc:none"]
    for l in layers:
        args += [l, "-composite"]
    _run(args + [out])


def read_rgba(path):
    return subprocess.run(["convert", path, "-depth", "8", "rgba:-"], capture_output=True, check=True).stdout


def score(a_path, b_path, bg=(70, 88, 106)):
    """Mean absolute error (0..255) on alpha and on RGB composited over a flat background, plus a
    coarse windowed SSIM on the composited luminance (8x8 blocks, stdlib only)."""
    a, b = read_rgba(a_path), read_rgba(b_path)
    n = W * H
    ae = 0
    rgbe = 0
    la, lb = [], []
    for i in range(n):
        ra, ga, ba, aa = a[4 * i:4 * i + 4]
        rb, gb, bb, ab = b[4 * i:4 * i + 4]
        ae += abs(aa - ab)
        ca = [(c * aa + k * (255 - aa)) / 255 for c, k in zip((ra, ga, ba), bg)]
        cb = [(c * ab + k * (255 - ab)) / 255 for c, k in zip((rb, gb, bb), bg)]
        rgbe += sum(abs(x - y) for x, y in zip(ca, cb)) / 3
        la.append(0.299 * ca[0] + 0.587 * ca[1] + 0.114 * ca[2])
        lb.append(0.299 * cb[0] + 0.587 * cb[1] + 0.114 * cb[2])
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    tot = cnt = 0
    for by in range(0, H - 7, 4):
        for bx in range(0, W - 7, 4):
            xs = [la[(by + j) * W + bx + i] for j in range(8) for i in range(8)]
            ys = [lb[(by + j) * W + bx + i] for j in range(8) for i in range(8)]
            ma, mb = sum(xs) / 64, sum(ys) / 64
            va = sum((x - ma) ** 2 for x in xs) / 63
            vb = sum((y - mb) ** 2 for y in ys) / 63
            cv = sum((x - ma) * (y - mb) for x, y in zip(xs, ys)) / 63
            tot += ((2 * ma * mb + c1) * (2 * cv + c2)) / ((ma * ma + mb * mb + c1) * (va + vb + c2))
            cnt += 1
    return {"mae_alpha": ae / n, "mae_rgb": rgbe / n, "ssim": tot / cnt}
