"""Install / manifest support for the English map loading screens (LoadingWord textures).

Same pattern as ui_install: the packages are patched ON THE PLAYER'S PC from their own HUD_Map_*.upk;
nothing of the game is stored here.  versions/<v>/loading-manifest.json lists the original sha256 of every
package we may patch (approved maps only: needs_review maps are rejected, packages that cannot be built or
fail the read-back check are not listed).  A package whose sha256 differs (game updated) is skipped.
Needs Pillow and the Windows fonts (Times New Roman Bold, Arial Narrow); without them nothing is installed.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nzqq_tr as tr  # noqa: E402
import transactions  # noqa: E402

PART = "Loading"
MAPS_DIR = "CookedPC/UI/Maps"


def manifest_path(version):
    return tr.ROOT / "versions" / version / "loading-manifest.json"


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
    return {"schema": 1, "version": version, "files": files}, rejected


def plan(game, version, backup_root, builder=None, check_fonts=True, log=print, *, manifest_file=None, progress=None):
    """-> (items for transactions.apply_plan, messages, summary).  Never raises for one bad package.

    progress, if given, is called as progress(done, total, note) instead of logging every 25 maps."""
    mp = manifest_path(version) if manifest_file is None else manifest_file
    summary = {"installed": [], "skipped": [], "grown": [], "warnings": []}
    if not mp.is_file():
        return [], ["no %s for this version" % mp.name], summary
    manifest = tr.load(mp)
    if builder is None:
        try:
            builder, ls = _builder()
        except ImportError as e:
            return [], ["Pillow is not installed (%s); loading screens skipped. Run: py -3.12 -m pip install pillow" % e], summary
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
    for n, (rel, ref) in enumerate(todo, 1):
        if progress is not None:
            progress(n - 1, len(todo), ref.get("map") or Path(rel).stem)
        elif n % 25 == 0:
            log("  loading screens: %d / %d" % (n, len(todo)))
        path = tr.safe_path(game, rel)
        if not path.is_file():
            summary["skipped"].append((rel, "file not found"))
            continue
        raw = path.read_bytes()
        cur = tr.digest(raw)
        if cur != ref["sha256"]:
            mine = any(e["installed_sha256"] == cur for e in prev.get(rel, []))
            summary["skipped"].append((rel, "already patched" if mine else "game file differs from the supported version"))
            continue
        try:
            new, _patched = builder(rel, raw)
        except Exception as e:  # noqa: BLE001 - a failed build or read-back check skips just this map
            summary["skipped"].append((rel, "build/read-back failed: %s" % str(e)[:80]))
            continue
        if new == raw:
            continue
        items.append({"rel": rel, "state": "original", "data": new, "original_sha256": ref["sha256"],
                      "installed_sha256": tr.digest(new), "size": len(new), "backup": None})
        summary["installed"].append(rel)
        if len(new) != len(raw):
            summary["grown"].append("%s (%d -> %d bytes)" % (rel, len(raw), len(new)))
    if progress is not None:
        progress(len(todo), len(todo), "saving" if items else "")
    for rel, why in summary["skipped"]:
        msgs.append("skipped %s: %s" % (rel, why))
    return items, msgs, summary


def install(game, version, backup_root, apply=True, builder=None, check_fonts=True, log=print, *, manifest_file=None,
            progress=None):
    items, msgs, summary = plan(game, version, backup_root, builder, check_fonts, log, manifest_file=manifest_file,
                                progress=progress)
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
