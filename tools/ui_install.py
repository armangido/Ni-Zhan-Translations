"""Install / report / uninstall support for the GFX UI text (button and tab labels).

Players' client files are patched on their own PC; nothing of the game is stored
in this repo.  The ui-manifest lists the original sha256 of every UI package
that has translatable text, so a changed (updated) game is never patched.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nzqq_tr as tr  # noqa: E402
import parallel  # noqa: E402
import transactions  # noqa: E402
import create_room_gfx  # noqa: E402
import depot_fit_gfx  # noqa: E402
import end_score_gfx  # noqa: E402
import find_room_gfx  # noqa: E402
import channel_list_gfx  # noqa: E402
import quick_game_gfx  # noqa: E402
import gfx_writer  # noqa: E402
import help_menu_gfx  # noqa: E402
import profile_gfx  # noqa: E402
import room_list_gfx  # noqa: E402
import room_settings_gfx  # noqa: E402
import ui_package  # noqa: E402
import dogtags  # noqa: E402
import ui_texture_captions  # noqa: E402
import upk_protected  # noqa: E402

UI_DIR = "CookedPC/UI"
PART = "UI"
WIDE_RATIO = 2.0     # English width / Chinese width (em estimate)


def manifest_path(version):
    return tr.ROOT / "versions" / version / "ui-manifest.json"


def short_overrides():
    p = tr.ROOT / "overrides" / "ui-short.json"
    return tr.load(p) if p.is_file() else {}


def labelid_overrides():
    p = tr.ROOT / "overrides" / "ui-labelid.json"
    return tr.load(p) if p.is_file() else {}


def movie_overrides():
    """Short labels for one movie only (keyed by the movie's export name, any package)."""
    p = tr.ROOT / "overrides" / "ui-movie-short.json"
    return tr.load(p)["movies"] if p.is_file() else {}


def field_width_overrides():
    """Minimum widths (movie pixels) for right-aligned labels of one movie, keyed by the label's Chinese text."""
    p = tr.ROOT / "overrides" / "ui-field-width.json"
    return tr.load(p)["movies"] if p.is_file() else {}


def field_font_overrides():
    """Smaller font (pixels) for labels of one movie whose boxes are too narrow, keyed by the label's Chinese text."""
    p = tr.ROOT / "overrides" / "ui-field-font.json"
    return tr.load(p)["movies"] if p.is_file() else {}


def field_wrap_overrides():
    """Name fields of one movie that become two wrapped lines, keyed by the field's Chinese placeholder."""
    p = tr.ROOT / "overrides" / "ui-field-wrap.json"
    return tr.load(p)["movies"] if p.is_file() else {}


def field_box_overrides():
    """Fields of one movie that get a new box and alignment, keyed by the field's Chinese placeholder."""
    p = tr.ROOT / "overrides" / "ui-field-box.json"
    return tr.load(p)["movies"] if p.is_file() else {}


def field_bold_overrides():
    """Labels of one movie whose English needs <b>: their HTML asks for the bold Chinese font without it,
    so the game finds no Latin letters and draws empty boxes. Listed by the label's Chinese text."""
    p = tr.ROOT / "overrides" / "ui-field-bold.json"
    return tr.load(p)["movies"] if p.is_file() else {}


def symbol_text_overrides():
    """Font size and sideways shift for the text inside a named button symbol of one movie."""
    p = tr.ROOT / "overrides" / "ui-symbol-text.json"
    return tr.load(p)["movies"] if p.is_file() else {}


def static_text_overrides():
    """Static texts (drawn glyphs) to replace by an English text field, per movie, keyed by glyph indices."""
    p = tr.ROOT / "overrides" / "ui-static-text.json"
    return tr.load(p)["movies"] if p.is_file() else {}


def gfx_overrides():
    p = tr.ROOT / "overrides" / "ui-gfx.json"
    return tr.load(p) if p.is_file() else {}


def make_translate(glossary=None):
    """Exact-match translator (surrounding whitespace is kept)."""
    glossary = tr.dictionary()[0] if glossary is None else glossary
    short = short_overrides()
    gfx = gfx_overrides()

    labels = labelid_overrides()
    movies = movie_overrides()
    widths = field_width_overrides()
    statics = static_text_overrides()
    fonts = field_font_overrides()
    wraps = field_wrap_overrides()
    boxes = field_box_overrides()
    symbols = symbol_text_overrides()
    bolds = field_bold_overrides()

    def one(text, table=None, movie=None):
        core = text.strip()
        if not core:
            return None
        eng = ((movie or {}).get(core) or (table or {}).get(core) or short.get(core) or gfx.get(core)
               or glossary.get(core))
        if not isinstance(eng, str) or not eng or "\0" in eng or eng == core:
            return None
        return text[:len(text) - len(text.lstrip())] + eng + text[len(text.rstrip()):]

    def build(movie=None, width=None, static=None, font=None, wrap=None, box=None, symbol=None, bold=None):
        def label(text):
            """PlaceObject component properties (Scaleform labelID): short button wording first."""
            return one(text, labels, movie)

        def nodes(text):
            # Scaleform HTML text: translate only the text nodes, keep every tag byte for byte
            parts, changed = re.split(r"(<[^>]*>)", text), False
            wrap_bold = () if "<b>" in text.lower() else (bold or ())
            for i in range(0, len(parts), 2):
                n = one(parts[i], None, movie)
                if n is not None:
                    if parts[i].strip() in wrap_bold:
                        n = "<b>%s</b>" % n
                    parts[i], changed = n, True
            return "".join(parts) if changed else None

        def translate(text):
            if movie and "<" in text and any(p.strip() in movie for p in re.split(r"<[^>]*>", text) if p.strip()):
                # this movie's own short wording beats a whole-HTML catalog entry
                return nodes(text)
            r = one(text, None, movie)
            if r is not None or "<" not in text:
                return r
            return nodes(text)
        translate.label = label
        # Latin-only text is normally left alone; a movie may still fix one exact string (a typo in the game).
        translate.latin = tuple(k for k in (movie or {}) if not gfx_writer.gfx_has_han(k))
        translate.widths = width or {}
        translate.static = static or {}
        translate.fonts = font or {}
        translate.wraps = wrap or {}
        translate.boxes = box or {}
        translate.symbols = symbol or {}
        tables = (movies, widths, statics, fonts, wraps, boxes, symbols, bolds)
        translate.for_movie = lambda name: (
            build(*(table.get(name) for table in tables)) if any(table.get(name) for table in tables) else translate)
        return translate

    return build()


def ui_files(game):
    base = Path(game) / UI_DIR
    return sorted(p for p in base.rglob("*.upk") if p.is_file() and not p.is_symlink())


def patch_ui_package(raw, translate, version, rel):
    if version == "v155" and rel in help_menu_gfx.PATHS:
        # One-character Help lines first; the glossary pass then sees English and empty boxes only.
        raw, _lines = help_menu_gfx.patch_package(raw)
    if version == "v155" and rel in quick_game_gfx.PATHS:
        raw = quick_game_gfx.shrink_package(raw)
    new, report = ui_package.patch_package(raw, translate)
    if version == "v155" and rel in create_room_gfx.PATHS:
        new = create_room_gfx.patch_package(new)
    if version == "v155" and rel in channel_list_gfx.PATHS:
        new = channel_list_gfx.patch_package(new)
    if version == "v155" and rel in quick_game_gfx.PATHS:
        new = quick_game_gfx.patch_package(new)
    if version == "v155" and rel in find_room_gfx.PATHS:
        new = find_room_gfx.patch_package(new)
    if version == "v155" and rel in room_list_gfx.PATHS:
        new = room_list_gfx.patch_package(new)
    if version == "v155" and rel in room_settings_gfx.PATHS:
        new = room_settings_gfx.patch_package(new)
    if version == "v155" and rel in end_score_gfx.PATHS:
        new = end_score_gfx.patch_package(new)
    if version == "v155" and rel in profile_gfx.PATHS:
        new = profile_gfx.patch_package(new, rel)
    if version == "v155" and rel in depot_fit_gfx.PATHS:
        new = depot_fit_gfx.patch_package(new)
    if version == "v155" and rel in ui_texture_captions.paths():
        # Text painted into textures (the room's player list banner). Needs Pillow and the game's Oodle
        # library; without them the texture stays as it is and the labels above still install.
        notes = report.setdefault("textures", []) if isinstance(report, dict) else []
        try:
            new = ui_texture_captions.patch_package(new, rel, report=notes)
        except ui_texture_captions.Unavailable as e:
            notes.append("left alone: %s" % e)
    if version == "v155" and rel == dogtags.PACKAGE:
        # The name plates: the player's choices from the dog tag editor, else every plate's default.
        notes = report.setdefault("textures", []) if isinstance(report, dict) else []
        try:
            new = dogtags.patch_package(new, dogtags.load_settings() or dogtags.clean({}), report=notes)
        except ui_texture_captions.Unavailable as e:
            notes.append("left alone: %s" % e)
    return new, report


def patch_file(path, translate, version=None, rel=None):
    raw = path.read_bytes()
    if not upk_protected.is_protected(raw[:4]):
        raise upk_protected.Unsupported("not a protected package")
    new, report = patch_ui_package(raw, translate, version, rel)
    return raw, new, report


def verify(raw, new, report):
    """Re-scan the output: structure parses and every replacement is present."""
    upk_protected.parse(new)
    if new[8:125] != raw[8:125] or new[-128:] != raw[-128:] or new[:8] != raw[:8]:
        raise ValueError("protected header/footer changed")
    again, rep2 = ui_package.patch_package(new, lambda t: None)
    if again != new:
        raise ValueError("re-scan is not stable")
    seen = {e["index"]: set(e["seen"]) for e in rep2["exports"]}
    for e in report["exports"]:
        for _kind, _old, eng in e["edits"]:
            if eng not in seen.get(e["index"], ()):
                raise ValueError("English text missing after rewrite in export %s: %r" % (e["export"], eng))


def _em(text):
    """Rough display width in em: CJK/full-width char = 1.0, other = 0.5."""
    return sum(1.0 if ord(c) >= 0x2E80 else 0.5 for c in text)


def width_report(report, rel):
    rows = []
    for e in report["exports"]:
        for kind, old, new in e["edits"]:
            ratio = _em(new.strip()) / max(_em(old.strip()), 0.5)
            rows.append({"package": rel, "movie": e["export"], "kind": kind, "source": old.strip(), "english": new.strip(),
                         "chars": [len(old.strip()), len(new.strip())], "width_ratio": round(ratio, 2),
                         "wide": ratio > WIDE_RATIO, "short": None})
    return rows


def wide_summary(rows):
    """One line per (source, english); movies listed; widest first."""
    merged = {}
    for r in rows:
        if not r["wide"]:
            continue
        m = merged.setdefault((r["source"], r["english"]), dict(r, movies=set(), count=0))
        m["movies"].add(r["package"] + ":" + r["movie"])
        m["count"] += 1
    out = []
    for m in merged.values():
        m["movies"] = sorted(m["movies"])[:6]
        out.append({k: m[k] for k in ("source", "english", "chars", "width_ratio", "count", "movies", "short")})
    return sorted(out, key=lambda r: -r["width_ratio"])


def build_manifest(game, version, out_report=None):
    translate = make_translate()
    files, rows, skipped = {}, [], []
    for p in ui_files(game):
        rel = p.relative_to(game).as_posix()
        try:
            raw, new, report = patch_file(p, translate, version, rel)
        except upk_protected.Unsupported as e:
            skipped.append({"file": rel, "reason": str(e)}); continue
        if new == raw:
            continue
        verify(raw, new, report)
        files[rel] = {"size": len(raw), "sha256": tr.digest(raw), "edits": sum(len(e["edits"]) for e in report["exports"])}
        rows += width_report(report, rel)
        for e in report["exports"]:
            for s in e["skipped"]:
                skipped.append({"file": rel, "export": e["export"], "reason": s[2], "text": s[1]})
    manifest = {"schema": 1, "version": version, "files": files}
    if out_report:
        tr.save(out_report, {"wide_labels": wide_summary(rows), "skipped": skipped, "edits": len(rows)})
    return manifest, rows


# ------------------------------------------------------------------ install
def use_oodle(game):
    """Oodle-compressed textures (the room banner) are read with the game's own Oodle library, as the loading
    screens and scoreboards are. Without it those textures are left alone."""
    import ue3_texture
    if ue3_texture.oodle is None:
        try:
            import oodle
            ue3_texture.oodle = oodle.load(game)
        except Exception:  # noqa: BLE001 - no library just means the texture is skipped
            pass


_WORK = None     # (translate, version) of this process (see _setup)


def _setup(root, game, version, translate=None):
    global _WORK
    if translate is None:
        tr.ROOT = Path(root)
        translate = make_translate()
    use_oodle(game)
    _WORK = (translate, version)


def _patch_one(job):
    """(rel, path, original sha256) -> what to do with that package.  Reads only."""
    rel, path, sha = job
    translate, version = _WORK
    path = Path(path)
    if not path.is_file():
        return ("missing",)
    raw = path.read_bytes()
    cur = tr.digest(raw)
    if cur != sha:
        return ("other", cur)
    try:
        new, report = patch_ui_package(raw, translate, version, rel)
        verify(raw, new, report)
    except (ValueError, upk_protected.Unsupported) as e:
        return ("failed", str(e))
    return ("same",) if new == raw else ("new", new)


def plan(game, version, backup_root, translate=None, log=print, progress=None):
    """-> (plan items for transactions.apply_plan, messages).  Never raises for one bad file.

    progress, if given, is called as progress(done, total, note) as packages are checked."""
    mp = manifest_path(version)
    if not mp.is_file():
        return [], ["no UI manifest for this version"]
    manifest = tr.load(mp)
    prev = {}
    for _stamp, d, lg in transactions._logs(backup_root, tr):
        if lg.get("state") in ("installed", "partial-uninstall"):
            for rel, e in lg["files"].items():
                prev.setdefault(rel, []).append((d, e))
    items, msgs = [], []
    todo = sorted(manifest["files"].items())
    ours = transactions.our_files(game, [(rel, ref["sha256"]) for rel, ref in todo], backup_root, tr)
    # a file that still holds an older install of ours is built again from its backed up original
    jobs = [(rel, str(ours[rel][1] if rel in ours else tr.safe_path(game, rel)), ref["sha256"]) for rel, ref in todo]
    if translate is None:
        results = parallel.ordered(_patch_one, jobs, _setup, (str(tr.ROOT), str(game), version))
    else:      # a translator handed in cannot be sent to another process
        _setup(None, str(game), version, translate)
        results = map(_patch_one, jobs)
    results = iter(results)
    for n, (rel, ref) in enumerate(todo):
        if progress is not None:
            progress(n, len(todo), Path(rel).name)
        result = next(results)
        kind = result[0]
        current, saved, remembered = ours.get(rel, (None, None, False))
        if saved is not None and kind in ("new", "same"):
            new = result[1] if kind == "new" else saved.read_bytes()
            if tr.digest(new) == current and remembered:       # else list it again, so uninstall restores it
                msgs.append("already patched: %s" % rel)
            else:
                items.append({"rel": rel, "state": "ours-previous", "data": new, "original_sha256": ref["sha256"],
                              "installed_sha256": tr.digest(new), "size": len(new), "backup": saved})
            continue
        if kind == "missing":
            msgs.append("skipped %s: file not found" % rel)
        elif kind == "other":
            mine = any(e["installed_sha256"] == result[1] for _d, e in prev.get(rel, []))
            msgs.append("%s %s" % ("already patched:" if mine else "skipped (game file differs from the supported version):", rel))
        elif kind == "failed":
            msgs.append("skipped %s: %s" % (rel, result[1]))
        elif kind == "new":
            new = result[1]
            items.append({"rel": rel, "state": "original", "data": new, "original_sha256": ref["sha256"],
                          "installed_sha256": tr.digest(new), "size": len(new), "backup": None})
    if progress is not None:
        progress(len(todo), len(todo), "saving" if items else "")
    return items, msgs


def install(game, version, backup_root, apply=True, progress=None):
    items, msgs = plan(game, version, backup_root, progress=progress)
    if not items:
        return 0, msgs
    res = transactions.apply_plan(game, version, items, backup_root, tr, apply=apply)
    return (len(items) if res["applied"] else 0), msgs


def main(argv=None):
    p = argparse.ArgumentParser(description="UI (gfx) text tools")
    sub = p.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("manifest", help="build versions/<v>/ui-manifest.json + width report from a game dir")
    m.add_argument("--game-dir", type=Path, required=True)
    m.add_argument("--version", required=True)
    m.add_argument("--report", type=Path, required=True, help="outside the repo/game dir")
    a = p.parse_args(argv)
    if a.cmd == "manifest":
        manifest, rows = build_manifest(a.game_dir.resolve(), a.version, a.report)
        tr.save(manifest_path(a.version), manifest)
        print(json.dumps({"files": len(manifest["files"]), "edits": len(rows),
                          "wide": sum(r["wide"] for r in rows)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
