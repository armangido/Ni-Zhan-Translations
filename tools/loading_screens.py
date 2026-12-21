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
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import loading_render as R  # noqa: E402
import upk_protected  # noqa: E402
import ue3_texture  # noqa: E402
import ue3_texture_write  # noqa: E402

DEFAULT_GAME = "/mnt/media/NiZhan155Version/逆战/TGame"
NAMES = os.path.join(HERE, "..", "translations", "v155", "loading-screens.json")

# Font search: FONT_DIR (--font-dir / NZ_FONT_DIR), then the Windows fonts folder, then Liberation (Linux dev hosts).
# Real Times New Roman Bold / Arial Narrow are what the art was tuned for; a substitute is used with a warning.
TITLE_FONTS = ["timesbd.ttf", "/usr/share/fonts/truetype/msttcorefonts/Times_New_Roman_Bold.ttf",
               "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf", "times.ttf"]
SUB_FONTS = ["arialn.ttf", "/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Regular.ttf", "arial.ttf"]
SMALL_FONTS = ["arialnb.ttf", "arialnbd.ttf", "/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf", "arialbd.ttf"]
PREFERRED = {"timesbd.ttf", "arialn.ttf", "arialnb.ttf", "arialnbd.ttf"}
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
# Mode line under the title, per picture ("map/export" -> Chinese line -> English), read from the game's pictures
SUBTITLES = os.path.join(HERE, "..", "translations", "v155", "loading-subtitles.json")
# Hint text in the panels under the title block of the taller pictures (trap hints, score rules, event panel)
PANELS = os.path.join(HERE, "..", "translations", "v155", "loading-panels.json")
TITLE_MAX_W = 480 - 16
SUB_MAX_W = 458
SUB_MAX_CHARS = 46


def set_font_dir(path):
    global FONT_DIR
    FONT_DIR = path or ""


def _search_dirs():
    dirs = [FONT_DIR] if FONT_DIR else []
    win = os.environ.get("WINDIR") or os.environ.get("SystemRoot")
    if win:
        dirs.append(os.path.join(win, "Fonts"))
    return dirs


def _font(cands):
    for f in cands:
        paths = [f] if os.path.isabs(f) else [os.path.join(d, f) for d in _search_dirs()]
        for full in paths:
            if os.path.exists(full):
                return full
    raise FileNotFoundError("none of the fonts %s found (looked in %s)" % (", ".join(cands), _search_dirs() or "no font folder"))


def font_report():
    """-> (ok, [warning lines]).  ok is False if no usable font exists for some style."""
    warns, ok = [], True
    for label, cands in (("title", TITLE_FONTS), ("subtitle", SUB_FONTS), ("small title", SMALL_FONTS)):
        try:
            f = _font(cands)
            if os.path.basename(f).lower() not in PREFERRED:
                warns.append("%s font: substitute %s used (the art was tuned for %s); the look will differ" % (
                    label, os.path.basename(f), cands[0]))
        except FileNotFoundError as e:
            ok = False
            warns.append("%s font missing: %s" % (label, e))
    return ok, warns


def text_width(text, font, size, kern=0):
    return R.text_width(text, font, size, kern)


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


def render_image(title, subtitle, params=None, max_lines=2):
    """Style 1 (512x128 RGBA PIL image) and the wrapped subtitle lines.  max_lines=1 keeps the mode line on
    one line (shrinking the font if needed): pictures with panels under the title have no room for a second."""
    p = dict(params or PARAMS)
    tf, sf = _font(TITLE_FONTS), _font(SUB_FONTS)
    w = text_width(title, tf, p["title_size"], p["title_kern"])
    if w > TITLE_MAX_W:      # long title: shrink, and keep outline/halo proportional (size-aware)
        k = max(24, int(p["title_size"] * TITLE_MAX_W / w)) / p["title_size"]
        p["title_size"] = int(p["title_size"] * k)
        p["outline"] = max(2, round(p["outline"] * k))
        p["glow_sigma"] = round(p["glow_sigma"] * k, 2)
    lines = []
    if subtitle:
        # the AF art breaks lines at about 46 characters (its font is wider than Arial Narrow, so a pixel
        # limit alone would not reproduce the same breaks); a line still wider than the canvas shrinks the font
        lines = wrap_chars(subtitle, SUB_MAX_CHARS) if max_lines > 1 else [subtitle]
        w = max(text_width(t, sf, p["sub_size"], p["sub_kern"]) for t in lines)
        if w > SUB_MAX_W:
            p["sub_size"] = round(p["sub_size"] * SUB_MAX_W / w, 1)
    return R.render_style1(title, lines, p, tf, sf), lines


def render(title, subtitle, out, params=None):
    img, lines = render_image(title, subtitle, params)
    img.save(out)
    return lines


def load_names(path=NAMES):
    return json.load(open(path, encoding="utf-8"))["maps"]


def read_rgba(png):
    from PIL import Image
    return Image.open(png).convert("RGBA").tobytes()


# Style 2: small centred title texture (256x32), plain white-silver gradient, thin dark outline and shadow
SMALL = {"w": 256, "h": 32, "size": 26, "baseline": 26, "top": 5, "max_w": 244, "kern": 0,
         "stops": ["#ffffff", "#f0f4f6", "#d8e4ea", "#b7d4de", "#b4d0dc"], "outline": 1, "shadow": (1, 1),
         "outline_rgb": "#1c2c38", "shadow_rgb": "#0a141c", "shadow_alpha": 0.7}


def render_small_image(title, sp=SMALL):
    font = _font(SMALL_FONTS)
    size = sp["size"]
    w = text_width(title, font, size, sp["kern"])
    if w > sp["max_w"]:
        size = max(12, int(size * sp["max_w"] / w))
    return R.render_style2(title, sp, font, size)


def render_small(title, out, sp=SMALL):
    render_small_image(title, sp).save(out)


def load_subtitles(path=SUBTITLES, short=False):
    """{"map/export": English mode line} for every picture whose line was read from the game ("" = no line).
    short=True prefers the one-line versions made for pictures with panels under the title."""
    if not os.path.exists(path):
        return {}
    d = json.load(open(path, encoding="utf-8"))
    shorts = d.get("short", {}) if short else {}
    return {k: shorts.get(zh, d["lines"][zh]) for k, zh in d["pictures"].items()}


def load_panels(path=PANELS):
    """{"map/export": [{"en", "box", "fill", "outline"}, ...]} hint lines in the panels of the taller pictures."""
    if not os.path.exists(path):
        return {}
    return json.load(open(path, encoding="utf-8"))["pictures"]


def _text_colour(img, box):
    """Average colour of the brightest pixels in box: the colour the Chinese hint text was drawn in."""
    px = list(img.crop(box).getdata())
    px = [q for q in px if q[3] > 200]
    if not px:
        return (230, 220, 200, 255)
    px.sort(key=lambda q: q[0] + q[1] + q[2])
    top = px[-max(1, len(px) // 25):]
    return tuple(sum(q[i] for q in top) // len(top) for i in range(3)) + (255,)


def paint_panels(rgba, size, rows):
    """Replace the Chinese hint lines of a taller picture: each box is refilled from the rows just above and
    below it (the panel's own gradient), or cleared where the line sits on a transparent background, and the
    English is drawn in the Chinese text's colour, shrunk to fit the box."""
    from PIL import Image, ImageDraw, ImageFont
    img = Image.frombytes("RGBA", size, bytes(rgba))
    px = img.load()
    font_path = _font(SMALL_FONTS)
    for row in rows:
        x0, y0, x1, y1 = row["box"]
        colour = _text_colour(img, (x0, y0, x1, y1))
        for x in range(x0, x1):
            top, bot = px[x, y0], px[x, y1 - 1]
            for y in range(y0, y1):
                if row.get("fill") == "clear":
                    px[x, y] = (0, 0, 0, 0)
                else:
                    t = (y - y0) / max(1, y1 - 1 - y0)
                    px[x, y] = tuple(int(a + (b - a) * t + .5) for a, b in zip(top, bot))
        avail, size_px = x1 - x0 - 6, 15
        font = ImageFont.truetype(font_path, size_px)
        while size_px > 9 and font.getlength(row["en"]) > avail:
            size_px -= 1
            font = ImageFont.truetype(font_path, size_px)
        d = ImageDraw.Draw(img)
        asc, desc = font.getmetrics()
        ty = (y0 + y1) // 2 - (asc + desc) // 2
        d.text((x0 + 3, ty), row["en"], font=font, fill=colour,
               stroke_width=1 if row.get("outline") else 0, stroke_fill=(30, 22, 16, 255))
    return img.tobytes()


def title_for(names, map_name, export_name, subtitles=None):
    """English (title, subtitle) for one LoadingWord export, or None.

    Most packages hold one title picture; some hold several (Factory_50: one per boss, Seashore: Search &
    Destroy and Free-for-all).  Those are listed under the map's "variants", keyed by the export's suffix.
    Variant suffixes (_H hardcore) are spelled out; the HJ package holds the Gilded (流金) and Hardcore (硬核)
    pictures of other maps, so there a plain picture is "(Gilded)" and an _H one "(Hardcore)".
    `subtitles` (load_subtitles()) gives the mode line read from that very picture; it wins over the map's
    "subtitle", because one package can hold pictures of different modes."""
    tt = _title_from_names(names, map_name, export_name)
    key = "%s/%s" % (map_name, export_name)
    if tt is not None and subtitles and key in subtitles:
        return tt[0], subtitles[key]
    return tt


def _title_from_names(names, map_name, export_name):
    core = export_name.split("_", 1)[1] if "_" in export_name else map_name
    entry = names.get(map_name) or {}
    var = (entry.get("variants") or {}).get(core)
    if var is not None:
        return var["title"], var.get("subtitle", entry.get("subtitle", ""))
    hard = core.endswith("_H")
    core = core[:-2] if hard else core
    base = names.get(core) or names.get(map_name)
    if base is None:
        return None
    if map_name == "HJ":
        tag = " (Hardcore)" if hard else " (Gilded)"
    else:
        tag = " (Hardcore)" if hard else ""
    return base["title"] + tag, base["subtitle"]


def is_approved(names, map_name):
    """Maps flagged needs_review are rejected by the owner: never generated, never installed."""
    n = names.get(map_name)
    return bool(n) and not n.get("needs_review")


# Title pictures the renderer draws whole: 512x128 (style 1) and 256x32 (style 2).  Wider or taller
# LoadingWord pictures hold the same 512x128 title block in their top-left corner with extra art under it
# (trap and score hints, event panels): see compose_large().
STYLE1, STYLE2 = (512, 128), (256, 32)
SMALL_REST = 32   # a strip under the title block lower than this is part of the title art, not a panel


def is_large(size):
    return size not in (STYLE1, STYLE2) and size[0] >= STYLE1[0] and size[1] >= STYLE1[1]


def keeps_panels(size):
    """Taller pictures keep the art under their title block (see compose_large)."""
    return is_large(size) and size[0] == STYLE1[0] and size[1] - STYLE1[1] >= SMALL_REST


def title_band(old_rgba, w, h):
    """Rows 0..band-1 hold the title block of a larger picture: it ends at the first fully transparent row
    after row 64 (the gap above the first panel, row 95 in every v155 picture), or at row 128."""
    for y in range(64, min(h, STYLE1[1])):
        row = old_rgba[y * w * 4:y * w * 4 + STYLE1[0] * 4]
        if max(row[3::4]) <= 8:
            return y
    return STYLE1[1]


def compose_large(title_rgba, old_rgba, size):
    """RGBA bytes of a size[0] x size[1] picture: the English title block at the top left, the original art
    below it kept as it is (trap hints, event panels).  When the strip below the 512x128 block is too low to
    be a separate panel (512x136), or the picture is wider than the block (1024x128, a longer subtitle line),
    everything outside the block is cleared, since it is the rest of the Chinese title."""
    w, h = size
    keep_below = keeps_panels(size)
    band = title_band(old_rgba, w, h) if keep_below else STYLE1[1]
    out = bytearray(old_rgba) if keep_below else bytearray(w * h * 4)
    bw = STYLE1[0] * 4
    for y in range(band):
        out[y * w * 4:y * w * 4 + bw] = title_rgba[y * bw:(y + 1) * bw]
    return bytes(out)


def build_bytes(map_name, data, names=None, allow_review=False, subtitles=None):
    """Patch every supported LoadingWord texture of the package bytes `data` (512x128 -> style 1,
    256x32 -> style 2, larger -> style 1 block at the top, see compose_large).  Returns (new_bytes, patched
    export names, [(export, reason)] skipped).  Every patched texture is decoded back with our reader and
    compared to the source image (alpha error, structure, other exports untouched); a package that fails any
    check raises ValueError.  Exports are addressed by table position, because a name can repeat."""
    names = names or load_names()
    if not allow_review and not is_approved(names, map_name):
        raise ValueError("map is not approved (needs_review or unknown)")
    subtitles = load_subtitles() if subtitles is None else subtitles
    short_subtitles, panels = load_subtitles(short=True), load_panels()
    pkg = upk_protected.parse(data)
    cur, patched, skipped = data, [], []
    for pos, e in enumerate(pkg.exports):
        if not e["name"].lower().startswith("loadingword"):
            continue
        tt = title_for(names, map_name, e["name"], subtitles)
        try:
            cp = upk_protected.parse(cur)
            tex = ue3_texture.read_texture(cur, cp, cp.exports[pos])
        except Exception as ex:
            skipped.append((e["name"], "unreadable: %s" % ex))
            continue
        size = (tex["width"], tex["height"])
        if tt is None:
            skipped.append((e["name"], "no English name"))
            continue
        if tex["format"] != "PF_DXT5" or not (size in (STYLE1, STYLE2) or is_large(size)):
            skipped.append((e["name"], "unsupported %s %dx%d" % (tex["format"], size[0], size[1])))
            continue
        if size == STYLE2:
            rgba = render_small_image(tt[0]).tobytes()
        elif keeps_panels(size):        # 95-row title block, hint panels below: one mode line, panels translated
            key = "%s/%s" % (map_name, e["name"])
            sub = short_subtitles.get(key, tt[1]) if subtitles else tt[1]
            img, _ = render_image(tt[0], sub, params_for(map_name), max_lines=1)
            rgba = compose_large(img.tobytes(), bytes(ue3_texture.decode(tex)[2]), size)
            if panels.get(key):
                rgba = paint_panels(rgba, size, panels[key])
        else:
            img, _ = render_image(tt[0], tt[1], params_for(map_name))
            rgba = img.tobytes()
            if size != STYLE1:
                rgba = compose_large(rgba, bytes(ue3_texture.decode(tex)[2]), size)
        prev, cur = cur, ue3_texture_write.replace_texture(cur, e["name"], rgba, *size, position=pos)
        _check_written(cur, prev, pos, rgba, size)
        patched.append(e["name"])
    if not patched:
        raise ValueError("nothing patched: %s" % skipped)
    return cur, patched, skipped


def _check_written(new, old, position, rgba, size):
    """Read-back round trip: parse, header/footer, untouched exports, decoded alpha close to the source."""
    pkg, opkg = upk_protected.parse(new), upk_protected.parse(old)
    if new[:125] != old[:125] or new[-128:] != old[-128:]:
        raise ValueError("protected header/footer changed")
    if [e["name"] for e in pkg.exports] != [e["name"] for e in opkg.exports]:
        raise ValueError("export table changed")
    e = pkg.exports[position]
    tex = ue3_texture.read_texture(new, pkg, e)
    if (tex["format"], tex["width"], tex["height"]) != ("PF_DXT5",) + size:
        raise ValueError("written texture has the wrong format/size")
    _, _, got = ue3_texture.decode(tex)
    n = size[0] * size[1]
    alpha_err = sum(abs(rgba[4 * i + 3] - got[4 * i + 3]) for i in range(n)) / n
    if alpha_err > 3.5:
        raise ValueError("read-back alpha error %.2f too large" % alpha_err)
    for k, (x, o) in enumerate(zip(pkg.exports, opkg.exports)):        # by table position: names can repeat
        if k != position and new[x["offset"]:x["offset"] + x["size"]] != old[o["offset"]:o["offset"] + o["size"]]:
            raise ValueError("unrelated export %s changed" % x["name"])


def build(map_name, out_dir, game=DEFAULT_GAME, names=None, keep_png=True, allow_review=False):
    names = names or load_names()
    src = os.path.join(game, "CookedPC", "UI", "Maps", "HUD_Map_%s.upk" % map_name)
    data = open(src, "rb").read()
    os.makedirs(out_dir, exist_ok=True)
    new, patched, skipped = build_bytes(map_name, data, names, allow_review)
    dst = os.path.join(out_dir, "HUD_Map_%s.upk" % map_name)
    open(dst, "wb").write(new)
    return dst, len(data), len(new), patched, skipped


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
            b.add_argument("--allow-review", action="store_true", help="dev only: build a needs_review map")
    a = ap.parse_args(argv)
    set_font_dir(a.font_dir if hasattr(a, "font_dir") else "")
    ok, warns = font_report()
    for w in warns:
        print("WARNING:", w, file=sys.stderr)
    if not ok:
        ap.error("no usable fonts")
    if a.cmd == "render":
        print(render(a.title, a.subtitle, a.out, params_for()))
        return 0
    names = load_names(a.names)
    maps = [a.map] if a.cmd == "build" else sorted(m for m in names if is_approved(names, m))
    for m in maps:
        try:
            dst, old, new, ok, skip = build(m, a.out, a.game, names, allow_review=getattr(a, "allow_review", False))
            print("%s: %s (%d -> %d bytes) patched=%s skipped=%s" % (m, dst, old, new, ok, skip))
        except Exception as e:      # keep going in build-all
            print("%s: FAILED %s" % (m, e), file=sys.stderr)
            if a.cmd == "build":
                return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
