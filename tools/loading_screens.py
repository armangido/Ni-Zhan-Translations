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
import ue3_texture  # noqa: E402
import ue3_texture_write  # noqa: E402

DEFAULT_GAME = "/mnt/media/NiZhan155Version/逆战/TGame"
NAMES = os.path.join(HERE, "..", "translations", "v155", "loading-screens.json")

TITLE_FONTS = ["/usr/share/fonts/truetype/msttcorefonts/Times_New_Roman_Bold.ttf",
               "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"]
SUB_FONTS = ["/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Regular.ttf"]

# Tuned against the Assault Fire English art (coordinate search on Seashore_3, Factory_1, Maya_3)
PARAMS = {
    "title_size": 46, "title_xy": (16, 4), "title_kern": -0.5,
    "outline": 5, "outline_rgb": "#181410", "glow_sigma": 2.0, "glow_alpha": 0.55,
    "fill_stops": ["#ffffff", "#f6f6ee", "#cdc2b4", "#948973", "#6a5844", "#d5be8b"],
    "sub_size": 26, "sub_x": 48, "sub_y": (63, 0), "sub_lead": 26, "sub_kern": 0.5, "sub_outline": 2,
    "sub_stops": ["#fffaf6", "#e8dfd5", "#cabfb4", "#8b8378", "#736552"],
    "flare_xy": (75, 53), "line_rgb": "#7b89bd",
}
TITLE_MAX_W = 480 - 16
SUB_MAX_W = 452
SUB_SQUEEZE_W = 490


def _font(cands):
    return next((f for f in cands if os.path.exists(f)), cands[-1])


def text_width(text, font, size, kern=0):
    r = subprocess.run(["convert", "-font", font, "-pointsize", str(size), "-kerning", str(kern),
                        "label:" + text, "-format", "%w", "info:"], capture_output=True, text=True, check=True)
    return int(r.stdout)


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


def render(title, subtitle, out, params=PARAMS):
    p = dict(params)
    lf.TITLE_FONT, lf.SUB_FONT = _font(TITLE_FONTS), _font(SUB_FONTS)
    w = text_width(title, lf.TITLE_FONT, p["title_size"], p["title_kern"])
    if w > TITLE_MAX_W:
        p["title_size"] = max(24, int(p["title_size"] * TITLE_MAX_W / w))
    lines = []
    if subtitle:
        w = text_width(subtitle, lf.SUB_FONT, p["sub_size"], p["sub_kern"])
        if SUB_MAX_W < w <= SUB_SQUEEZE_W:      # nearly fits: shrink slightly instead of wrapping one word
            p["sub_size"] = round(p["sub_size"] * SUB_MAX_W / w, 1)
            lines = [subtitle]
        else:
            lines = wrap(subtitle, lf.SUB_FONT, p["sub_size"], p["sub_kern"], SUB_MAX_W)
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


def build(map_name, out_dir, game=DEFAULT_GAME, names=None, keep_png=True):
    names = names or load_names()
    n = names[map_name]
    src = os.path.join(game, "CookedPC", "UI", "Maps", "HUD_Map_%s.upk" % map_name)
    data = open(src, "rb").read()
    os.makedirs(out_dir, exist_ok=True)
    png = os.path.join(out_dir, "LoadingWord_%s_en.png" % map_name)
    render(n["title"], n["subtitle"], png)
    new = ue3_texture_write.replace_texture(data, "LoadingWord_" + map_name, read_rgba(png))
    dst = os.path.join(out_dir, "HUD_Map_%s.upk" % map_name)
    open(dst, "wb").write(new)
    if not keep_png:
        os.remove(png)
    return dst, len(data), len(new)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render")
    r.add_argument("--title", required=True)
    r.add_argument("--subtitle", default="")
    r.add_argument("out")
    for c in ("build", "build-all"):
        b = sub.add_parser(c)
        b.add_argument("--out", required=True)
        b.add_argument("--game", default=DEFAULT_GAME)
        b.add_argument("--names", default=NAMES)
        if c == "build":
            b.add_argument("--map", required=True)
    a = ap.parse_args(argv)
    if shutil.which("convert") is None:
        ap.error("ImageMagick `convert` not found")
    if a.cmd == "render":
        print(render(a.title, a.subtitle, a.out))
        return 0
    names = load_names(a.names)
    maps = [a.map] if a.cmd == "build" else sorted(names)
    for m in maps:
        try:
            dst, old, new = build(m, a.out, a.game, names, keep_png=a.cmd == "build")
            print("%s: %s (%d -> %d bytes)" % (m, dst, old, new))
        except Exception as e:      # keep going in build-all
            print("%s: FAILED %s" % (m, e), file=sys.stderr)
            if a.cmd == "build":
                return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
