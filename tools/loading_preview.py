"""Local preview of the map loading screens: each map's Chinese title picture next to the English one.

  py -3.12 tools/loading_preview.py --game-dir "D:\\WeGameApps\\逆战\\TGame"        (preview-loading.bat does this)

Reads the game's HUD_Map_*.upk packages (or, when the English screens are already installed, the originals the
installer backed up), draws the English titles in memory exactly as the installer would, and writes PNG pictures
plus an index.html into a preview folder outside the game (default %LOCALAPPDATA%\\NiZhanTranslation\\loading-preview).
Then it serves that folder at http://127.0.0.1:8765/ on this PC only, until Ctrl+C.  Nothing in the game folder
is changed.  Needs Pillow, like the loading screens themselves.
"""
import argparse
import concurrent.futures
import html
import http.server
import json
import os
import sys
import webbrowser
from functools import partial
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nzqq_tr as tr  # noqa: E402
import transactions  # noqa: E402

PORT = 8765


def data_root():
    base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), ".local", "share")
    return Path(base) / "NiZhanTranslation"


def original_bytes(game, rel, want_sha, backup_root):
    """The unpatched package: the game's own file if it still matches the manifest, else the installer's backup."""
    p = tr.safe_path(game, rel)
    if p.is_file():
        raw = p.read_bytes()
        if tr.digest(raw) == want_sha:
            return raw, "game"
    if backup_root is not None:
        for _stamp, d, _log in transactions._logs(Path(backup_root), tr):
            b = d / "original" / rel
            if b.is_file():
                raw = b.read_bytes()
                if tr.digest(raw) == want_sha:
                    return raw, "backup"
    return None, None


def _init_worker(game, font_dir):
    import loading_install
    import loading_screens as ls
    ls.set_font_dir(font_dir)
    loading_install.use_oodle(game)


def render_map(job):
    """-> {"map", "title", "pictures": [{"export", "size", "zh", "en"}], "error"}  (runs in a worker process)."""
    import upk_protected
    import ue3_texture
    import loading_screens as ls
    from PIL import Image
    m, raw, out_dir = job
    out = {"map": m, "pictures": [], "error": None}
    names = ls.load_names()
    out["title"] = names.get(m, {}).get("title", "")
    try:
        new, patched, _skipped = ls.build_bytes(m, raw, names)
    except Exception as e:  # noqa: BLE001 - shown on the page
        out["error"] = str(e)[:200]
        return out
    old_pkg, new_pkg = upk_protected.parse(raw), upk_protected.parse(new)
    for pos, e in enumerate(new_pkg.exports):
        if e["name"] not in patched:
            continue
        try:
            t_new = ue3_texture.read_texture(new, new_pkg, e)
            t_old = ue3_texture.read_texture(raw, old_pkg, old_pkg.exports[pos])
        except Exception:  # noqa: BLE001 - the empty stub of a repeated name
            continue
        pic = {"export": e["name"], "size": "%dx%d" % (t_new["width"], t_new["height"])}
        for key, t in (("zh", t_old), ("en", t_new)):
            w, h, rgba = ue3_texture.decode(t)
            fn = "%s__%d_%s.png" % (m, pos, key)
            Image.frombytes("RGBA", (w, h), bytes(rgba)).save(Path(out_dir) / fn)
            pic[key] = fn
        out["pictures"].append(pic)
    return out


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Ni Zhan loading screens: Chinese and English</title>
<style>
body{background:#1b1d22;color:#e6e6e6;font:14px system-ui,sans-serif;margin:16px}
h1{font-size:20px;margin:0 0 4px} .note{color:#9aa0a6;margin:0 0 12px}
input{background:#2a2d34;color:#eee;border:1px solid #444;padding:6px 8px;width:320px;margin-bottom:12px}
.map{border-top:1px solid #333;padding:10px 0} .map h2{font-size:15px;margin:0 0 6px}
.map h2 small{color:#9aa0a6;font-weight:normal} .row{display:flex;gap:16px;flex-wrap:wrap;margin:6px 0}
.pic{background:#2a2a30;padding:6px} .pic div{color:#9aa0a6;font-size:12px;margin-bottom:4px}
img{display:block;max-width:100%} .err{color:#f28b82}
</style></head><body>
<h1>Map loading screens: Chinese and English</h1>
<p class="note">{{COUNT}} maps, drawn on this PC from your game files. Left: the game's Chinese picture. Right: what the
installer puts in. Nothing in the game was changed.</p>
<input id="q" placeholder="Filter by map or title" oninput="f()">
{{BODY}}
<script>
function f(){var q=document.getElementById('q').value.toLowerCase();
document.querySelectorAll('.map').forEach(function(d){d.style.display=d.dataset.k.indexOf(q)>=0?'':'none';});}
</script></body></html>
"""


def page(results):
    esc = html.escape
    parts = []
    for r in sorted(results, key=lambda r: r["map"].lower()):
        key = (r["map"] + " " + r.get("title", "")).lower()
        rows = []
        for p in r["pictures"]:
            rows.append('<div class="row"><div class="pic"><div>Chinese %s</div><img src="%s" alt=""></div>'
                        '<div class="pic"><div>English</div><img src="%s" alt=""></div></div>'
                        % (esc(p["size"]), esc(p["zh"]), esc(p["en"])))
        if r.get("error"):
            rows.append('<p class="err">Not drawn: %s</p>' % esc(r["error"]))
        parts.append('<div class="map" data-k="%s"><h2>%s <small>%s</small></h2>%s</div>'
                     % (esc(key), esc(r.get("title", "")), esc(r["map"]), "".join(rows)))
    return PAGE.replace("{{COUNT}}", str(len(results))).replace("{{BODY}}", "\n".join(parts))


def build(game, version, out_dir, backup_root, maps=None, font_dir="", workers=None, log=print):
    import loading_install
    mf = tr.load(loading_install.manifest_path(version))["files"]
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.png"):
        old.unlink()
    jobs, missing = [], []
    for rel, ref in sorted(mf.items()):
        if maps and ref["map"] not in maps:
            continue
        raw, _src = original_bytes(game, rel, ref["sha256"], backup_root)
        if raw is None:
            missing.append(ref["map"])
            continue
        jobs.append((ref["map"], raw, str(out_dir)))
    results = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=workers, initializer=_init_worker,
                                                initargs=(str(game), font_dir)) as ex:
        for n, r in enumerate(ex.map(render_map, jobs), 1):
            results.append(r)
            if n % 25 == 0 or n == len(jobs):
                log("  drawn %d / %d maps" % (n, len(jobs)))
    for m in missing:
        results.append({"map": m, "title": "", "pictures": [],
                        "error": "original package not found (game file changed and no installer backup)"})
    (out_dir / "index.html").write_text(page(results), encoding="utf-8")
    return results


def serve(out_dir, port=PORT, open_browser=True):
    handler = partial(http.server.SimpleHTTPRequestHandler, directory=str(out_dir))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    url = "http://127.0.0.1:%d/" % port
    print("Open %s in your browser. Press Ctrl+C here to stop." % url, flush=True)
    if open_browser:
        webbrowser.open(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--game-dir", type=Path, required=True, help="the client's TGame folder (only read)")
    p.add_argument("--version", default="v155")
    p.add_argument("--out", type=Path, help="preview folder (default: %%LOCALAPPDATA%%\\NiZhanTranslation\\loading-preview)")
    p.add_argument("--backup-root", type=Path, help="installer backups, to find originals of installed screens")
    p.add_argument("--maps", help="comma-separated map names (default: every map the installer draws)")
    p.add_argument("--font-dir", default="")
    p.add_argument("--port", type=int, default=PORT)
    p.add_argument("--no-serve", action="store_true", help="only write the pictures and index.html")
    p.add_argument("--no-browser", action="store_true")
    a = p.parse_args(argv)
    try:
        import PIL  # noqa: F401
    except ImportError:
        print("Pillow is not installed. Run: py -3.12 -m pip install pillow")
        return 1
    game = a.game_dir.resolve()
    out = (a.out or data_root() / "loading-preview").resolve()
    if out == game or out.is_relative_to(game):
        print("ERROR: the preview folder must be outside the game folder.")
        return 1
    backup = (a.backup_root or data_root() / "backups").resolve() / "Loading"
    maps = set(a.maps.split(",")) if a.maps else None
    print("Drawing the loading screens into %s (this takes a few minutes) ..." % out, flush=True)
    res = build(game, a.version, out, backup, maps, a.font_dir)
    bad = [r["map"] for r in res if r.get("error")]
    print("%d maps drawn%s." % (len(res) - len(bad), (", %d not drawn (see the page)" % len(bad)) if bad else ""))
    print("Page: %s" % (out / "index.html"))
    if not a.no_serve:
        serve(out, a.port, not a.no_browser)
    return 0


if __name__ == "__main__":
    sys.exit(main())
