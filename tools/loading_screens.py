"""English LoadingWord generator for the v155 HUD_Map_* packages.

  loading_screens.py render --title "The Altar" --subtitle "Survival - ..." OUT.png
  loading_screens.py build --map Maya_3 --out DIR [--game GAME_DIR]
  loading_screens.py build-all --out DIR [--game GAME_DIR]

`build` renders the 512x128 art, encodes it to DXT5 + LZO1X chunks and writes a patched COPY of
CookedPC/UI/Maps/HUD_Map_<map>.upk into DIR.  The game directory is only read.  Needs ImageMagick
`convert` and Liberation (or Times New Roman) fonts on the host; nothing is bundled.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import loading_feasibility as lf  # noqa: E402
import upk_protected  # noqa: E402
import ue3_texture  # noqa: E402
import ue3_texture_write  # noqa: E402

DEFAULT_GAME = "/mnt/media/NiZhan155Version/逆战/TGame"
NAMES = os.path.join(HERE, "..", "translations", "v155", "loading-screens.json")

TITLE_FONTS = ["timesbd.ttf", "/usr/share/fonts/truetype/msttcorefonts/Times_New_Roman_Bold.ttf",
               "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"]
SUB_FONTS = ["arialn.ttf", "/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Regular.ttf"]
FONT_DIR = os.environ.get("NZ_FONT_DIR", "")      # optional folder with timesbd.ttf / arialn.ttf (never committed)

# Tuned against the Assault Fire English art (coordinate search on Seashore_3, Factory_1, Maya_3)
PARAMS = {
    'core_sx': 8.0,
    'core_sy': 5.5,
    'streak_sx': 30.0,
    'streak_sy': 1.2,
    'halo_sx': 16.0,
    'halo_sy': 17.0,
    'halo_a': 0.75,
    'streak_a': 1.05,
    'core_w': 1.1,
    'streak_w': 1.0,
    'line_alpha': 0.66,
    'line_fade0': 120,
    'line_len': 210,
    'flare_xy': (72, 53.5),
    'line_y': 53,
    'glow_rgb': '#5f84ff',
    'line_rgb': '#94a5e6',
    'title_size': 46,
    'title_xy': (16, 4),
    'title_kern': -0.5,
    'outline': 5,
    'outline_rgb': '#181410',
    'glow_sigma': 2.0,
    'glow_alpha': 0.7,
    'fill_stops': ['#e6e4e2', '#dad8d0', '#c2bbb4', '#9e947d', '#796a57', '#b7a190'],
    'sub_size': 26,
    'sub_x': 48,
    'sub_y': (61, 0),
    'sub_lead': 26,
    'sub_kern': 0.5,
    'sub_outline': 3,
    'sub_stops': ['#e1dce7', '#cac1b7', '#ada39a', '#908472', '#73644c'],
    'sub_glow_sigma': 1.6,
    'sub_glow_alpha': 0.55,
    'bullet_size': 14,
    'bullet_xy': (23, 64),
}
STYLE = os.path.join(HERE, "..", "translations", "v155", "loading-style.json")
TITLE_MAX_W = 480 - 16
SUB_MAX_W = 458
SUB_MAX_CHARS = 46


def set_font_dir(path):
    global FONT_DIR
    FONT_DIR = path or ""


def _font(cands):
    for f in cands:
        full = f if os.path.isabs(f) else (os.path.join(FONT_DIR, f) if FONT_DIR else "")
        if full and os.path.exists(full):
            return full
    return cands[-1]


def text_width(text, font, size, kern=0):
    r = subprocess.run(["convert", "-font", font, "-pointsize", str(size), "-kerning", str(kern),
                        "label:" + text, "-format", "%w", "info:"], capture_output=True, text=True, check=True)
    return int(r.stdout)


def wrap_chars(text, limit, max_lines=2):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if cur and len(t) > limit and len(lines) < max_lines - 1:
            lines.append(cur)
            cur = w
        else:
            cur = t
    return lines + [cur] if cur else lines


def wrap(text, font, size, kern, max_w, max_lines=2):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if cur and text_width(t, font, size, kern) > max_w and len(lines) < max_lines - 1:
            lines.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def load_style(path=STYLE):
    """Tuned renderer parameters (+ averaged gradient default and per-map gradients for AF-matched maps)."""
    if not os.path.exists(path):
        return {}
    return json.load(open(path, encoding="utf-8"))


def params_for(map_name=None, style=None):
    style = load_style() if style is None else style
    p = dict(PARAMS)
    p.update({k: (tuple(v) if isinstance(v, list) else v) for k, v in style.get("params", {}).items()})
    g = style.get("per_map", {}).get(map_name) or style.get("default") or {}
    if "title" in g or "fill_stops" in g:
        p["fill_stops"] = g.get("title", g.get("fill_stops", p["fill_stops"]))
    if "sub" in g or "sub_stops" in g:
        p["sub_stops"] = g.get("sub", g.get("sub_stops", p["sub_stops"]))
    return p


def render(title, subtitle, out, params=None):
    p = dict(params or PARAMS)
    lf.TITLE_FONT, lf.SUB_FONT = _font(TITLE_FONTS), _font(SUB_FONTS)
    w = text_width(title, lf.TITLE_FONT, p["title_size"], p["title_kern"])
    if w > TITLE_MAX_W:      # long title: shrink, and keep outline/halo proportional (size-aware)
        k = max(24, int(p["title_size"] * TITLE_MAX_W / w)) / p["title_size"]
        p["title_size"] = int(p["title_size"] * k)
        p["outline"] = max(2, round(p["outline"] * k))
        p["glow_sigma"] = round(p["glow_sigma"] * k, 2)
    lines = []
    if subtitle:
        # the AF art breaks lines at about 46 characters (its font is wider than Arial Narrow, so a pixel
        # limit alone would not reproduce the same breaks); a line still wider than the canvas shrinks the font
        lines = wrap_chars(subtitle, SUB_MAX_CHARS)
        w = max(text_width(t, lf.SUB_FONT, p["sub_size"], p["sub_kern"]) for t in lines)
        if w > SUB_MAX_W:
            p["sub_size"] = round(p["sub_size"] * SUB_MAX_W / w, 1)
    with tempfile.TemporaryDirectory() as td:
        lf.render(title, lines, out, os.path.join(td, "x"), p)
        if not lines:        # no subtitle: drop the bullet square drawn by the shared renderer
            subprocess.run(["convert", out, "-region", "20x20+18+63", "-alpha", "set", "-channel", "A",
                            "-evaluate", "set", "0", "+channel", out], check=True)
    return lines


def load_names(path=NAMES):
    return json.load(open(path, encoding="utf-8"))["maps"]


def read_rgba(png):
    return subprocess.run(["convert", png, "-depth", "8", "rgba:-"], capture_output=True, check=True).stdout


# Style 2: small centred title texture (256x32), plain white-silver gradient, thin dark outline and shadow
SMALL = {"w": 256, "h": 32, "size": 26, "baseline": 26, "top": 5, "max_w": 244, "kern": 0,
         "stops": ["#ffffff", "#f0f4f6", "#d8e4ea", "#b7d4de", "#b4d0dc"], "outline": 1, "shadow": (1, 1),
         "outline_rgb": "#1c2c38", "shadow_rgb": "#0a141c", "shadow_alpha": 0.7}
SMALL_FONTS = ["arialnb.ttf", "/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf"]


def render_small(title, out, sp=SMALL):
    font = _font(SMALL_FONTS)
    size = sp["size"]
    w = text_width(title, font, size, sp["kern"])
    if w > sp["max_w"]:
        size = max(12, int(size * sp["max_w"] / w))
        w = text_width(title, font, size, sp["kern"])
    W, H = sp["w"], sp["h"]
    x = max(0, (W - w) // 2)
    with tempfile.TemporaryDirectory() as td:
        j = lambda n: os.path.join(td, n)
        run = lambda a: subprocess.run(["convert"] + a, check=True)
        run(["-size", "%dx%d" % (W, H), "xc:black", "-font", font, "-pointsize", str(size), "-kerning", str(sp["kern"]), "-fill", "white",
             "-annotate", "+%d+%d" % (x, sp["baseline"]), title, "-colorspace", "Gray", j("m.png")])
        n = len(sp["stops"])
        run(["-size", "1x%d" % n] + ["xc:%s" % c for c in sp["stops"]] + ["-append", "-filter", "triangle", "-resize",
            "%dx%d!" % (W, sp["baseline"] - sp["top"]), "-background", sp["stops"][0], "-gravity", "North", "-extent",
            "%dx%d+0-%d" % (W, H, sp["top"]), j("g.png")])
        wa = lambda src, mask, dst: run([src, "(", mask, "-alpha", "off", ")", "-compose", "CopyOpacity", "-composite", dst])
        wa(j("g.png"), j("m.png"), j("fill.png"))
        run([j("m.png"), "-morphology", "Dilate", "Disk:%d" % sp["outline"], j("om.png")])
        run(["-size", "%dx%d" % (W, H), "xc:" + sp["outline_rgb"], j("oc.png")])
        wa(j("oc.png"), j("om.png"), j("out.png"))
        sx, sy = sp["shadow"]
        run([j("om.png"), "-roll", "+%d+%d" % (sx, sy), "-blur", "0x0.8", "-evaluate", "Multiply", str(sp["shadow_alpha"]), j("sm.png")])
        run(["-size", "%dx%d" % (W, H), "xc:" + sp["shadow_rgb"], j("sc.png")])
        wa(j("sc.png"), j("sm.png"), j("sh.png"))
        run(["-size", "%dx%d" % (W, H), "xc:none", j("sh.png"), "-composite", j("out.png"), "-composite", j("fill.png"), "-composite", out])


def title_for(names, map_name, export_name):
    """English title for one LoadingWord export; variant suffixes (_H hardcore, HJ gilded) are spelled out."""
    core = export_name.split("_", 1)[1] if "_" in export_name else map_name
    hard = core.endswith("_H")
    core = core[:-2] if hard else core
    base = names.get(core) or names.get(map_name)
    if base is None:
        return None
    t = base["title"] + (" (Hardcore)" if hard else "") + (" (Gilded)" if map_name == "HJ" else "")
    return t, base["subtitle"]


def build(map_name, out_dir, game=DEFAULT_GAME, names=None, keep_png=True):
    """Patch every supported LoadingWord texture of the package (512x128 -> style 1, 256x32 -> style 2).
    Returns (dst, old_size, new_size, patched, skipped)."""
    names = names or load_names()
    src = os.path.join(game, "CookedPC", "UI", "Maps", "HUD_Map_%s.upk" % map_name)
    data = open(src, "rb").read()
    pkg = upk_protected.parse(data)
    os.makedirs(out_dir, exist_ok=True)
    cur, patched, skipped = data, [], []
    for e in pkg.exports:
        if not e["name"].lower().startswith("loadingword"):
            continue
        tt = title_for(names, map_name, e["name"])
        try:
            tex = ue3_texture.read_texture(cur, upk_protected.parse(cur), e)
        except Exception as ex:
            skipped.append((e["name"], "unreadable: %s" % ex))
            continue
        size = (tex["width"], tex["height"])
        if tt is None:
            skipped.append((e["name"], "no English name"))
            continue
        if tex["format"] != "PF_DXT5" or size not in ((512, 128), (256, 32)):
            skipped.append((e["name"], "unsupported %s %dx%d" % (tex["format"], size[0], size[1])))
            continue
        png = os.path.join(out_dir, "%s_%s_en.png" % (map_name, e["name"]))
        if size == (512, 128):
            render(tt[0], tt[1], png, params_for(map_name))
        else:
            render_small(tt[0], png)
        cur = ue3_texture_write.replace_texture(cur, e["name"], read_rgba(png), *size)
        patched.append(e["name"])
        if not keep_png:
            os.remove(png)
    if not patched:
        raise ValueError("nothing patched: %s" % skipped)
    dst = os.path.join(out_dir, "HUD_Map_%s.upk" % map_name)
    open(dst, "wb").write(cur)
    return dst, len(data), len(cur), patched, skipped


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render")
    r.add_argument("--title", required=True)
    r.add_argument("--subtitle", default="")
    r.add_argument("out")
    r.add_argument("--font-dir", default=FONT_DIR)
    for c in ("build", "build-all"):
        b = sub.add_parser(c)
        b.add_argument("--out", required=True)
        b.add_argument("--game", default=DEFAULT_GAME)
        b.add_argument("--names", default=NAMES)
        b.add_argument("--font-dir", default=FONT_DIR)
        if c == "build":
            b.add_argument("--map", required=True)
    a = ap.parse_args(argv)
    if shutil.which("convert") is None:
        ap.error("ImageMagick `convert` not found")
    set_font_dir(a.font_dir)
    if a.cmd == "render":
        print(render(a.title, a.subtitle, a.out, params_for()))
        return 0
    names = load_names(a.names)
    maps = [a.map] if a.cmd == "build" else sorted(names)
    for m in maps:
        try:
            dst, old, new, ok, skip = build(m, a.out, a.game, names, keep_png=a.cmd == "build")
            print("%s: %s (%d -> %d bytes) patched=%s skipped=%s" % (m, dst, old, new, ok, skip))
        except Exception as e:      # keep going in build-all
            print("%s: FAILED %s" % (m, e), file=sys.stderr)
            if a.cmd == "build":
                return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
