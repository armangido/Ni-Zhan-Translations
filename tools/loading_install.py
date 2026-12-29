"""Install / manifest support for the English map loading screens (LoadingWord textures).

Same pattern as ui_install: the packages are patched ON THE PLAYER'S PC from their own HUD_Map_*.upk;
nothing of the game is stored here.  versions/<v>/loading-manifest.json lists the original sha256 of every
package we may patch (approved maps only: needs_review maps are rejected, packages that cannot be built or
fail the read-back check are not listed).  A package whose sha256 differs (game updated) is skipped.
Needs Pillow and the Windows fonts (Times New Roman Bold, Arial Narrow); without them nothing is installed.
"""
import argparse
import ast
import hashlib
import importlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nzqq_tr as tr  # noqa: E402
import parallel  # noqa: E402
import transactions  # noqa: E402

PART = "Loading"
MAPS_DIR = "CookedPC/UI/Maps"
TOOLS = Path(__file__).resolve().parent
CACHE_SCHEMA = 1


def manifest_path(version):
    return tr.ROOT / "versions" / version / "loading-manifest.json"


# ---------- "are the installed screens still up to date?" (used by update.bat to skip the redraw) ----------

def renderer_modules(start="loading_screens"):
    """tools/*.py modules the drawing code is made of: `start` and everything it imports from tools/, followed
    transitively (static imports only, read with ast, so Pillow is not needed).  nzqq_tr / transactions are not
    reached from loading_screens: they only record the install, they never change a pixel."""
    seen, todo = set(), [start]
    while todo:
        m = todo.pop()
        p = TOOLS / (m + ".py")
        if m in seen or not p.is_file():
            continue
        seen.add(m)
        for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                todo.extend(a.name.split(".")[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                todo.append(node.module.split(".")[0])
    return sorted(seen)


def _renderer_info():
    try:
        import PIL
        from PIL import features
        return "pillow %s freetype %s" % (PIL.__version__, features.version("freetype2"))
    except Exception:  # noqa: BLE001 - only part of the fingerprint
        return "no pillow"


def input_digest(version, ls=None):
    """sha256 over everything that decides how the screens are drawn: the English titles, the tuned style, the
    loading manifest (original package hashes = game version), the drawing code, the fonts that would be used and
    the Pillow/FreeType version.  None when it cannot be worked out (Pillow missing, no manifest): then the screens
    are always drawn again.  `ls` is the loading_screens module (tests pass a stand-in)."""
    mp = manifest_path(version)
    if not mp.is_file():
        return None
    if ls is None:
        try:
            import loading_screens as ls
        except ImportError:
            return None
    h = hashlib.sha256()

    def add(label, data):
        h.update(label.encode("utf-8") + b"\0" + data + b"\0")

    def add_file(label, path):
        p = Path(path)
        add(label, p.read_bytes() if p.is_file() else b"<missing>")

    add("schema", str(CACHE_SCHEMA).encode())
    add("version", version.encode())
    add_file("manifest", mp)
    add_file("names", ls.NAMES)
    add_file("style", ls.STYLE)
    add_file("subtitles", ls.SUBTITLES)
    add_file("panels", ls.PANELS)
    for m in ["loading_install"] + renderer_modules():
        add_file("tools/%s.py" % m, TOOLS / (m + ".py"))
    for label in ("TITLE_FONTS", "SUB_FONTS", "SMALL_FONTS"):
        try:
            f = ls._font(getattr(ls, label))
            add_file("font %s %s" % (label, Path(f).name.lower()), f)
        except FileNotFoundError:
            add("font %s" % label, b"<missing>")
    add("renderer", _renderer_info().encode())
    return h.hexdigest()


def disk_fingerprint(game, version):
    """sha256 over the current hash of every package the manifest lists (missing files count too).  Any later
    change to one of them (game update, repair, file deleted or replaced) changes the fingerprint."""
    mp = manifest_path(version)
    if not mp.is_file():
        return None
    h = hashlib.sha256()
    for rel in sorted(tr.load(mp)["files"]):
        p = tr.safe_path(game, rel)
        h.update(rel.encode("utf-8") + b"\0" + (tr.filehash(p) if p.is_file() else "missing").encode() + b"\0")
    return h.hexdigest()


def cache_key(game, version, ls=None):
    """{"inputs", "files"} describing the screens as they are now, or None when unknown."""
    inputs = input_digest(version, ls)
    if inputs is None:
        return None
    files = disk_fingerprint(game, version)
    return None if files is None else {"schema": CACHE_SCHEMA, "inputs": inputs, "files": files}


def use_oodle(game):
    """A few title pictures are Oodle-compressed: decode them with the game's own Oodle library (see oodle.py).
    Without one those maps are skipped, as before.  The patched pictures are written back LZO-compressed."""
    import ue3_texture
    if ue3_texture.oodle is None:
        import oodle
        ue3_texture.oodle = oodle.load(game)
    return ue3_texture.oodle is not None


def names_digest(ls=None):
    """sha256 of the English titles file the manifest was built from (the manifest test compares it)."""
    if ls is None:
        import loading_screens as ls
    data = json.loads(Path(ls.NAMES).read_text(encoding="utf-8"))     # parsed: line endings do not count
    return tr.digest(json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf-8"))


def _builder():
    import loading_screens as ls
    names = ls.load_names()

    def build(rel, raw):
        name = Path(rel).name[len("HUD_Map_"):-len(".upk")]
        new, patched, skipped = ls.build_bytes(name, raw, names)
        return new, patched
    return build, ls


def make_manifest(game, version, log=print):
    """Original hashes of every approved package that builds and passes the read-back check."""
    build, ls = _builder()
    use_oodle(game)
    names = ls.load_names()
    files, rejected = {}, {}
    for p in sorted((Path(game) / MAPS_DIR).glob("HUD_Map_*.upk")):
        m = p.name[len("HUD_Map_"):-len(".upk")]
        if not ls.is_approved(names, m):
            rejected[m] = "needs_review or no English name"
            continue
        raw = p.read_bytes()
        try:
            new, patched = build(p.relative_to(game).as_posix(), raw)
        except Exception as e:  # noqa: BLE001 - listed, never installed
            rejected[m] = str(e)[:80]
            continue
        files["%s/%s" % (MAPS_DIR, p.name)] = {"map": m, "size": len(raw), "sha256": tr.digest(raw),
                                               "exports": patched, "grows": len(new) != len(raw)}
    return {"schema": 1, "version": version, "names_sha256": names_digest(ls), "files": files}, rejected


_BUILD = None     # the builder of this process (see _setup)


def _setup(root, factory, builder=None):
    """factory: (module, function, arguments) that makes the builder, so that every worker process can make its own."""
    global _BUILD
    if builder is None:
        tr.ROOT = Path(root)
        module, name, args = factory
        builder = getattr(importlib.import_module(module), name)(*args)
    _BUILD = builder


def _draw_one(job):
    """(rel, path, original sha256) -> what to do with that package.  Reads only."""
    rel, path, sha = job
    path = Path(path)
    if not path.is_file():
        return ("missing",)
    raw = path.read_bytes()
    cur = tr.digest(raw)
    if cur != sha:
        return ("other", cur)
    try:
        new, _patched = _BUILD(rel, raw)
    except Exception as e:  # noqa: BLE001 - a failed build or read-back check skips just this package
        return ("failed", str(e)[:80])
    return ("same",) if new == raw else ("new", new, len(raw))


def loading_builder(game):
    """The builder of the loading screens, for a worker process."""
    build, _ls = _builder()
    use_oodle(game)
    return build


def plan(game, version, backup_root, builder=None, check_fonts=True, log=print, *, manifest_file=None, progress=None,
         factory=None):
    """-> (items for transactions.apply_plan, messages, summary).  Never raises for one bad package.

    progress, if given, is called as progress(done, total, note) instead of logging every 25 maps."""
    mp = manifest_path(version) if manifest_file is None else manifest_file
    summary = {"installed": [], "skipped": [], "grown": [], "warnings": []}
    if not mp.is_file():
        return [], ["no %s for this version" % mp.name], summary
    manifest = tr.load(mp)
    if builder is None and factory is None:
        factory = ("loading_install", "loading_builder", (str(game),))
        try:
            _unused, ls = _builder()
        except ImportError as e:
            return [], ["Pillow is not installed (%s); loading screens skipped. Run: py -3.12 -m pip install pillow" % e], summary
        use_oodle(game)
        if check_fonts:
            ok, warns = ls.font_report()
            summary["warnings"] = warns
            if not ok:
                return [], warns + ["required fonts missing; loading screens skipped"], summary
    prev = {}
    for _stamp, d, lg in transactions._logs(backup_root, tr):
        if lg.get("state") in ("installed", "partial-uninstall"):
            for rel, e in lg["files"].items():
                prev.setdefault(rel, []).append(e)
    items, msgs = [], list(summary["warnings"])
    todo = sorted(manifest["files"].items())
    ours = transactions.our_files(game, [(rel, ref["sha256"]) for rel, ref in todo], backup_root, tr)
    # a file that still holds an older install of ours is built again from its backed up original
    jobs = [(rel, str(ours[rel][1] if rel in ours else tr.safe_path(game, rel)), ref["sha256"]) for rel, ref in todo]
    if builder is None:
        results = parallel.ordered(_draw_one, jobs, _setup, (str(tr.ROOT), factory))
    else:      # a builder handed in cannot be sent to another process
        _setup(None, None, builder)
        results = map(_draw_one, jobs)
    results = iter(results)
    for n, (rel, ref) in enumerate(todo, 1):
        if progress is not None:
            progress(n - 1, len(todo), ref.get("map") or Path(rel).stem)
        elif n % 25 == 0:
            log("  loading screens: %d / %d" % (n, len(todo)))
        result = next(results)
        kind = result[0]
        current, saved, remembered = ours.get(rel, (None, None, False))
        if saved is not None and kind in ("new", "same"):
            new = result[1] if kind == "new" else saved.read_bytes()
            if tr.digest(new) == current and remembered:       # else list it again, so uninstall restores it
                summary["skipped"].append((rel, "already patched"))
                continue
            items.append({"rel": rel, "state": "ours-previous", "data": new, "original_sha256": ref["sha256"],
                          "installed_sha256": tr.digest(new), "size": len(new), "backup": saved})
            summary["installed"].append(rel)
            continue
        if kind == "missing":
            summary["skipped"].append((rel, "file not found"))
        elif kind == "other":
            mine = any(e["installed_sha256"] == result[1] for e in prev.get(rel, []))
            summary["skipped"].append((rel, "already patched" if mine else "game file differs from the supported version"))
        elif kind == "failed":
            summary["skipped"].append((rel, "build/read-back failed: %s" % result[1]))
        elif kind == "new":
            new, size = result[1], result[2]
            items.append({"rel": rel, "state": "original", "data": new, "original_sha256": ref["sha256"],
                          "installed_sha256": tr.digest(new), "size": len(new), "backup": None})
            summary["installed"].append(rel)
            if len(new) != size:
                summary["grown"].append("%s (%d -> %d bytes)" % (rel, size, len(new)))
    if progress is not None:
        progress(len(todo), len(todo), "saving" if items else "")
    for rel, why in summary["skipped"]:
        msgs.append("skipped %s: %s" % (rel, why))
    return items, msgs, summary


def install(game, version, backup_root, apply=True, builder=None, check_fonts=True, log=print, *, manifest_file=None,
            progress=None, factory=None):
    items, msgs, summary = plan(game, version, backup_root, builder, check_fonts, log, manifest_file=manifest_file,
                                progress=progress, factory=factory)
    if items:
        res = transactions.apply_plan(game, version, items, backup_root, tr, apply=apply)
        if not res["applied"]:
            summary["installed"], summary["grown"] = [], []
            items = []
        else:
            tr.save(Path(backup_root) / ("report-%s.json" % res["stamp"]),
                    {k: summary[k] for k in ("installed", "skipped", "grown", "warnings")})
    return len(items), msgs, summary


def main(argv=None):
    p = argparse.ArgumentParser(description="loading-screen manifest tool")
    sub = p.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("manifest", help="build versions/<v>/loading-manifest.json from a game dir (read only)")
    m.add_argument("--game-dir", type=Path, required=True)
    m.add_argument("--version", required=True)
    m.add_argument("--font-dir", default="")
    m.add_argument("--report", type=Path, help="write the rejected list here (outside the repo)")
    a = p.parse_args(argv)
    import loading_screens as ls
    ls.set_font_dir(a.font_dir)
    manifest, rejected = make_manifest(a.game_dir.resolve(), a.version)
    tr.save(manifest_path(a.version), manifest)
    if a.report:
        tr.save(a.report, rejected)
    print(json.dumps({"files": len(manifest["files"]), "rejected": len(rejected),
                      "grows": sum(f["grows"] for f in manifest["files"].values())}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
