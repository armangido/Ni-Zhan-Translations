"""Before/after preview of the hint pictures: the trap hint and the AD14 map boxes (preview.bat does this).

  py -3.12 tools/hint_preview.py --game-dir "D:\\WeGameApps\\逆战\\TGame"

Reads the two game packages (or the originals the installer backed up), paints the English in memory exactly as
the installer would, writes hints.html with the pictures into a folder outside the game and opens it. Nothing in
the game folder is changed. Needs Pillow."""
import argparse
import base64
import html
import io
import sys
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nzqq_tr as tr  # noqa: E402
import match_hud  # noqa: E402
import player_install  # noqa: E402
import ue3_texture as texture  # noqa: E402
import upk_protected  # noqa: E402
from loading_preview import original_bytes  # noqa: E402

HINTS = {"CookedPC/ATD/UI/ATDGameUIAssert.upk": [".HUD_TransferTrapTipTex"],
         "CookedPC/UI/AD14HUD.upk": ["Final.CountDownTip", "Help.OpenLocalMapTip", "Help.OpenMapTip",
                                     "Help.ReturnGlobalMapTip", "Help.TransferTip"]}
SCALE = 3


def picture(data, name):
    """-> an <img> of one texture on a dark background, enlarged."""
    from PIL import Image

    pkg = upk_protected.parse(data)
    w, h, rgba = texture.decode(texture.read_texture(data, pkg, match_hud.find(pkg, name)[0]))
    image = Image.new("RGBA", (w, h), (60, 70, 80, 255))
    image.alpha_composite(Image.frombytes("RGBA", (w, h), bytes(rgba)))
    out = io.BytesIO()
    image.resize((w * SCALE, h * SCALE), Image.NEAREST).save(out, "PNG")
    return '<img alt="" src="data:image/png;base64,%s">' % base64.b64encode(out.getvalue()).decode()


def build(game, version, backup_root, log=print):
    """-> (the page, how many pictures it shows)."""
    manifest = tr.load(tr.ROOT / "versions" / version / "scoreboard-manifest.json")["files"]
    rows, shown = [], 0
    for rel, names in HINTS.items():
        raw, _source = original_bytes(game, rel, manifest[rel]["sha256"], backup_root)
        if raw is None:
            log("Skipped %s: not the supported game file, and no installer backup of it." % rel)
            continue
        captions = match_hud.table()[rel]
        new = match_hud.build_textures(raw, {name: captions[name] for name in names})
        for name in names:
            rows.append("<h2>%s</h2><p>Chinese</p>%s<p>English</p>%s"
                        % (html.escape(name.lstrip(".")), picture(raw, name), picture(new, name)))
            shown += 1
    page = ('<!doctype html><meta charset="utf-8"><title>Hint pictures: Chinese and English</title>'
            '<style>body{background:#1b1d22;color:#e6e6e6;font:14px system-ui,sans-serif;margin:16px}'
            'h2{font-size:15px;border-top:1px solid #333;padding-top:12px}img{display:block;max-width:100%%}'
            '</style><h1>Hint pictures: Chinese and English</h1>%s' % "".join(rows))
    return page, shown


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--game-dir", type=Path, required=True, help="the client's TGame folder (only read)")
    p.add_argument("--version", default="v155")
    p.add_argument("--out", type=Path, help="preview folder outside the game")
    p.add_argument("--backup-root", type=Path, help="installer backups, to find originals of installed pictures")
    p.add_argument("--no-browser", action="store_true")
    a = p.parse_args(argv)
    try:
        import PIL  # noqa: F401
    except ImportError:
        print("Pillow is not installed. Run: py -3.12 -m pip install pillow")
        return 1
    game = a.game_dir.resolve()
    out = (a.out or player_install.data_root() / "hint-preview").resolve()
    if out == game or out.is_relative_to(game):
        print("ERROR: the preview folder must be outside the game folder.")
        return 1
    if texture.oodle is None:
        import oodle
        texture.oodle = oodle.load(game)
    backup = (a.backup_root or player_install.data_root() / "backups").resolve() / "Scoreboard"
    try:
        page, shown = build(game, a.version, backup)
    except (ValueError, OSError, KeyError) as e:
        print("ERROR: %s" % e)
        return 1
    if not shown:
        return 1
    out.mkdir(parents=True, exist_ok=True)
    target = out / "hints.html"
    target.write_text(page, encoding="utf-8")
    print("%d pictures written to %s" % (shown, target))
    if not a.no_browser:
        webbrowser.open(target.as_uri())
    return 0


if __name__ == "__main__":
    sys.exit(main())
