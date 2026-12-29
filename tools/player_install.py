#!/usr/bin/env python3
"""Player-facing install / uninstall / update of the English files.

Builds the English files ON THE PLAYER'S PC from the translations committed in
this repo plus the player's own installed client.  No game file is ever
uploaded or distributed.  Everything is transactional (existing install
code); originals are backed up so uninstall restores them byte for byte.

    python tools/player_install.py install   --game-dir "D:\\WeGameApps\\逆战\\TGame"
    python tools/player_install.py uninstall --game-dir ...
    python tools/player_install.py update    --game-dir ...
"""
import argparse
import contextlib
import datetime
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nzqq_tr as tr  # noqa: E402
import dogtags  # noqa: E402
import ph_banners  # noqa: E402
import transactions  # noqa: E402
import incoming as incoming_mod  # noqa: E402
import export_f4_localizations as exporter  # noqa: E402
import pack_private_f4 as packer  # noqa: E402
import nzqq_f4_codec as codec  # noqa: E402
import install_progress  # noqa: E402
import release_text  # noqa: E402
from self_update import UpdateError  # noqa: E402

if os.name == "nt":  # the stock encoder needs OpenSSL, which Windows lacks
    import nzqq_f4_win
    codec.encode = nzqq_f4_win.encode

STATE_NAME = "player-install.json"
UNSUPPORTED = ("This game version is not supported yet. Please wait for an update of this "
               "translation repo (run update.bat later). Nothing was changed.")
PARTS = ("TGame", "Engine", "UI", "Loading", "Scoreboard", "Script")

# update.bat redoes only the pieces whose inputs or files changed.  Piece -> (name shown, backup parts).
# The map loading screens have their own check (loading_unchanged).
PIECES = {"text": ("game text", ("TGame", "Engine")), "ui": ("UI packages", ("UI",)),
          "pictures": ("in-game pictures", ("Scoreboard",)), "script": ("script labels", ("Script",))}
# Repo files that only one piece reads.  Every other file counts for all pieces, so a new file is never missed.
ONLY = {
    "ui": {"overrides/" + n + ".json" for n in (
        "channel-list-captions", "find-room-captions", "help-menu-lines", "name-plates", "quick-game-captions",
        "ui-field-font", "ui-field-width", "ui-field-wrap", "ui-gfx", "ui-labelid", "ui-movie-short", "ui-short",
        "ui-static-text", "ui-texture-captions")} | {"tools/" + n + ".py" for n in (
        "channel_list_gfx", "create_room_gfx", "find_room_gfx", "gfx_writer", "help_menu_gfx", "name_plates",
        "dogtags",
        "quick_game_gfx", "room_settings_gfx", "ui_install", "ui_package")},
    "pictures": {"overrides/" + n + ".json" for n in (
        "description-cards", "dialogue-boxes", "match-hud-banners", "match-hud-captions", "scoreboard-captions",
        "tab-scoreboard-captions", "ph-banners")} | {"tools/" + n + ".py" for n in (
        "badges", "description_cards", "dialogue_boxes", "match_banners", "match_hud", "ph_banners", "ph_effects")}
    | {"tools/fonts/" + n for n in ("RussoOne-Regular.ttf", "SairaSemiCondensed-Bold.ttf",
                                    "SairaSemiCondensed-Black.ttf", "OFL-RussoOne.txt", "OFL-SairaSemiCondensed.txt")},
    "script": {"overrides/script-strings.json", "tools/script_strings.py"},
}
VERSION_ONLY = {"ui": "ui-manifest.json", "pictures": "scoreboard-manifest.json", "script": "script-manifest.json"}
# previews and checks that the installer never runs
DEV_TOOLS = ("tools/audit_", "tools/hint_preview.py", "tools/loading_preview.py", "tools/dogtag_editor.py", "tools/label_width.py")


class Stop(Exception):
    """A plain-English reason to stop; nothing was changed."""


def own_folder():
    """<game>/_english when the game's Install.bat put this repo there with its own Python, else None."""
    base = tr.ROOT.parent
    return base if (base / "python" / "python.exe").is_file() else None


def data_root():
    """Backups and work files.  A copy inside a game folder keeps its own, so two games never mix."""
    return own_folder() or shared_root()


def shared_root():
    base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), ".local", "share")
    return Path(base) / "NiZhanTranslation"


def say(*a):
    print(*a, flush=True)


def quiet(verbose, fn, *a, **k):
    """Run an internal tool; hide its JSON output unless --verbose."""
    if verbose:
        return fn(*a, **k)
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*a, **k)


def new_bar(label, total, verbose):
    """A progress bar on the console; plain lines when output is redirected or --verbose prints in between."""
    return install_progress.Bar(label, total, live=False if verbose else None)


def cli(verbose, *argv):
    old = sys.argv
    sys.argv = ["nzqq_tr.py", *map(str, argv)]
    try:
        return quiet(verbose, tr.main)
    finally:
        sys.argv = old


# ---------- versions and client verification ----------

def supported_versions():
    out = []
    for d in sorted((tr.ROOT / "versions").glob("v[0-9]*")):
        t, e = d / "manifest.json", d / "engine-f4-source-manifest.json"
        if t.is_file() and e.is_file():
            out.append((d.name, tr.load(t), tr.load(e)))
    return out


def part_dirs(game):
    return {"TGame": game, "Engine": game.parent / "Engine", "UI": game, "Loading": game, "Scoreboard": game, "Script": game}


def installed_hashes(backup_root):
    """sha256 values of files written by earlier installs of ours, per part."""
    out = {}
    for part in PARTS:
        s = set()
        for _, _, log in transactions._logs(backup_root / part, tr):
            if log.get("state") in ("installed", "partial-uninstall"):
                s.update(e["installed_sha256"] for e in log["files"].values())
        out[part] = s
    return out


def classify(manifest, root, ours):
    """-> (original, ours, other) lists of relative paths for the F4 files."""
    orig, mine, other = [], [], []
    for rel, info in sorted(manifest["files"].items()):
        if info["format"] != "f4_container":
            continue
        p = tr.safe_path(root, rel)
        if not p.is_file():
            other.append(rel)
            continue
        h = tr.filehash(p)
        (orig if h == info["sha256"] else mine if h in ours else other).append(rel)
    return orig, mine, other


def detect(game, backup_root):
    """Pick the version matching the client. Returns dict(version, status, patched, ...).

    status: clean | installed.  patched: files changed by something else (a game patch); they are left alone.
    Raises Stop when most files are unknown, which means another game version.
    """
    dirs = part_dirs(game)
    if not game.is_dir():
        raise Stop("The TGame folder was not found: %s" % game)
    if not dirs["Engine"].is_dir():
        raise Stop("The Engine folder was not found next to TGame: %s" % dirs["Engine"])
    ours = installed_hashes(backup_root)
    best = None
    for version, mt, me in supported_versions():
        res = {}
        for part, m in (("TGame", mt), ("Engine", me)):
            res[part] = classify(m, dirs[part], ours[part])
        total = sum(len(x) for r in res.values() for x in r)
        orig = sum(len(r[0]) for r in res.values())
        mine = sum(len(r[1]) for r in res.values())
        other = [(p, rel) for p, r in res.items() for rel in r[2]]
        score = orig + mine
        if best is None or score > best[0]:
            best = (score, total, version, orig, mine, other)
        if not other:
            return {"version": version, "status": "installed" if mine else "clean",
                    "original": orig, "ours": mine, "manifests": (mt, me), "patched": []}
    if best is None:
        raise Stop("This repo has no supported game version.")
    score, total, version, orig, mine, other = best
    if score * 2 < total:
        raise Stop(UNSUPPORTED)
    mt, me = next((t, e) for v, t, e in supported_versions() if v == version)
    return {"version": version, "status": "installed" if mine else "clean",
            "original": orig, "ours": mine, "manifests": (mt, me), "patched": ["%s/%s" % x for x in other]}


def say_patched(info):
    if info["patched"]:
        say("%d text file(s) are different from game version %s (usually because of a game patch). They are left as "
            "they are; everything else is translated:" % (len(info["patched"]), info["version"]))
        for x in info["patched"][:20]:
            say("  " + x)


def went_back(game, backup_root):
    """True when files we translated hold the game's original again (a game patch or a repair put them back)."""
    dirs = part_dirs(game)
    for part in PARTS:
        logs = [(stamp, log) for stamp, _, log in transactions._logs(backup_root / part, tr) if log.get("state") == "installed"]
        for stamp, log in logs[-1:]:
            for rel, e in log["files"].items():
                p, saved = tr.safe_path(dirs[part], rel), tr.safe_path(backup_root / part / stamp / "original", rel)
                # same size first: that makes this quick enough to run at every start of the game
                if (p.is_file() and saved.is_file() and p.stat().st_size == saved.stat().st_size
                        and tr.filehash(p) == e["original_sha256"]):
                    return True
    return False


# ---------- build id ----------

def content_digest(version):
    h = hashlib.sha256()
    r = tr.ROOT
    for sub in ("translations/" + version, "overrides", "glossary", "tools", "versions/" + version):
        base = r / sub
        for p in sorted(base.rglob("*")) if base.is_dir() else []:
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
                h.update(p.relative_to(r).as_posix().encode() + b"\0" + p.read_bytes() + b"\0")
    h.update(dogtags.fingerprint())      # the choices saved by the dog tag editor
    h.update(ph_banners.fingerprint())   # the Assault Fire PH copy the mission banners come from
    return h.hexdigest()


# ---------- what can be kept ----------

def piece_inputs(version, piece):
    """sha256 of every repo file that can change what this piece writes."""
    r = tr.ROOT
    skip = set()
    for other in PIECES:
        if other != piece:
            skip |= ONLY.get(other, set())
            if other in VERSION_ONLY:
                skip.add("versions/%s/%s" % (version, VERSION_ONLY[other]))
    h = hashlib.sha256()
    for sub in ("translations/" + version, "overrides", "glossary", "tools", "versions/" + version):
        base = r / sub
        for p in sorted(base.rglob("*")) if base.is_dir() else []:
            rel = p.relative_to(r).as_posix()
            if (p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc" and rel not in skip
                    and not rel.startswith(DEV_TOOLS)):
                h.update(rel.encode() + b"\0" + p.read_bytes() + b"\0")
    if piece == "ui":
        h.update(dogtags.fingerprint())
    if piece == "pictures":
        h.update(ph_banners.fingerprint())
    return h.hexdigest()


def piece_files(game, version, piece):
    """sha256 of every game file this piece may write, as it is on disk now."""
    folder = tr.ROOT / "versions" / version
    dirs = part_dirs(game)
    if piece == "text":
        lists = [(dirs["TGame"], "manifest.json"), (dirs["Engine"], "engine-f4-source-manifest.json")]
    else:
        lists = [(game, VERSION_ONLY[piece])]
    h = hashlib.sha256()
    for root, name in lists:
        if not (folder / name).is_file():
            continue
        for rel, info in sorted(tr.load(folder / name)["files"].items()):
            if info.get("format", "f4_container") != "f4_container" and piece == "text":
                continue
            p = tr.safe_path(root, rel)
            h.update(("%s/%s %s\n" % (name, rel, tr.filehash(p) if p.is_file() else "-")).encode())
    return h.hexdigest()


def drawing_library():
    """Installing or updating Pillow changes what the drawn pictures look like."""
    try:
        import PIL
        return PIL.__version__
    except ImportError:
        return None


def piece_key(game, version, piece):
    """What an installed piece was made from + what is on disk now; None if unknown (then it is redone)."""
    try:
        return {"inputs": piece_inputs(version, piece), "files": piece_files(game, version, piece),
                "pillow": None if piece in ("text", "script") else drawing_library()}
    except (OSError, ValueError, KeyError):
        return None


def unchanged_pieces(game, version, state, wanted):
    """The pieces that redoing would leave byte for byte as they are."""
    if not state or state.get("state") != "installed" or state.get("version") != version:
        return set()
    saved = state.get("pieces") or {}
    return {piece for piece in wanted if saved.get(piece) and piece_key(game, version, piece) == saved[piece]}


def repo_commit():
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(tr.ROOT), capture_output=True, text=True, timeout=20)
        if out.returncode == 0:
            return out.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    stamp = tr.ROOT / ".update-commit"  # written by self_update.py in a ZIP copy
    return stamp.read_text().strip() if stamp.is_file() else "unknown"


def read_state(backup_root):
    p = backup_root / STATE_NAME
    return tr.load(p) if p.is_file() else None


# ---------- build ----------

def build(game, version, work_root, verbose, patched=()):
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    work = work_root / stamp
    if work.exists():
        shutil.rmtree(work)
    package = work / "package"
    counts = {}
    parts = [(part, root) for part, root in part_dirs(game).items() if part in ("TGame", "Engine")]
    with new_bar("Building", 3 * len(parts), verbose) as bar:
        for i, (part, root) in enumerate(parts):
            ref = tr.ROOT / "versions" / version / ("manifest.json" if part == "TGame" else "engine-f4-source-manifest.json")
            export = work / "export" / part
            staged = work / "staged" / part
            bar.update(3 * i, part + ": reading game files")
            # work on a copy with only the files we know: a game patch may have changed or added others
            known = [rel for rel, f in tr.load(ref)["files"].items()
                     if f["format"] == "f4_container" and part + "/" + rel not in patched]
            if not known:
                continue
            source = work / "source" / part
            for rel in known:
                (source / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(tr.safe_path(root, rel), source / rel)
            quiet(verbose, exporter.export, source, export, ref)
            mf = work / "export" / (part + "-manifest.json")
            tr.save(mf, tr.scan(export, version))
            bar.update(3 * i + 1, part + ": adding English")
            cli(verbose, "stage", "--game-dir", export, "--version", version, "--manifest", mf,
                "--output", staged, "--all")
            bar.update(3 * i + 2, part + ": packing")
            try:
                quiet(verbose, packer.pack, source, export, staged, ref, package / part, verify_all=True)
            except ValueError as e:
                if "no changed files" in str(e):
                    continue
                raise
            counts[part] = len(tr.load(package / part / "private-f4-manifest.json")["files"])
        bar.update(3 * len(parts), "")
    if not counts:
        raise Stop("The translations changed no files for this client; nothing to install.")
    return package, counts, work


def installed_count(res):
    return sum(1 for r in res.values() for p in r["plan"] if p["state"] != "already-installed")


def do_install(game, backup_root, work_root, verbose, repo_info=None, ui=True, loading=True, scoreboard=True,
               kept_loading=None, script=True, kept=()):
    """kept: pieces (see PIECES) that update left installed because redoing them would change nothing.
    kept_loading: (loading info, loading cache key) from the previous install when update decided the
    loading screens installed now are still up to date; they were not uninstalled and are not drawn again."""
    info = detect(game, backup_root)
    version = info["version"]
    digest = content_digest(version)
    state = read_state(backup_root)
    if info["status"] == "installed" and "text" not in kept:
        if (state and state.get("content_sha256") == digest and state.get("state") == "installed"
                and not went_back(game, backup_root)):
            say("English is already installed and up to date. Nothing to do.")
            return 0
        raise Stop("English is already installed, but this repo has newer translations. "
                   "Run update.bat to get them.")
    say_patched(info)
    failed, work = set(), None
    if "text" in kept:
        n = (state or {}).get("files", 0)
    else:
        say("Game version %s detected. Building English files on this PC (this takes a few minutes)..." % version)
        package, counts, work = build(game, version, work_root, verbose, info["patched"])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = _install_package(game, version, package, backup_root)
        if verbose:
            say(out.getvalue())
        if rc:
            raise Stop("Install failed; nothing was changed.")
        n = sum(counts.values())
    ui_note = None
    if ui and "ui" not in kept:
        ui_note = install_ui(game, version, backup_root, verbose)
        if ui_note.startswith("UI labels were NOT"):
            failed.add("ui")
    load_cache = None
    if kept_loading is not None:
        load_info, load_cache = kept_loading
        load_note = ("Loading screens: unchanged since the last install, kept as they are (%d maps, nothing "
                     "redrawn)." % load_info.get("installed", 0))
    elif loading:
        load_note, load_info = install_loading(game, version, backup_root, verbose)
        if load_info and load_info.get("installed") and not load_info.get("error"):
            load_cache = loading_cache_key(game, version)
    else:
        load_note, load_info = None, None
    if scoreboard and "pictures" not in kept:
        import scoreboard_texture

        say("Translating the in-game pictures (scoreboards, mission lines, cards)...")
        with new_bar("In-game pictures", 0, verbose) as bar:
            count, messages, _summary = scoreboard_texture.install(game, version, backup_root / "Scoreboard",
                                                                   progress=bar)
        for message in messages:
            say("In-game pictures: " + message)
        if count:
            say("In-game pictures: translated %d packages." % count)
        say(ph_banners.summary())
    if script and "script" not in kept and not install_script(game, version, backup_root):
        failed.add("script")
    wanted = {"text": True, "ui": ui, "pictures": scoreboard, "script": script}
    pieces = {piece: piece_key(game, version, piece) for piece in PIECES if wanted[piece] and piece not in failed}
    inc = incoming_mod.summary(incoming_mod.load_all(tr, version))
    tr.save(backup_root / STATE_NAME, {
        "schema": 1, "state": "installed", "version": version, "commit": repo_commit(),
        "content_sha256": digest, "incoming": inc, "files": n, "loading": load_info, "loading_cache": load_cache,
        "pieces": pieces,
        "time": datetime.datetime.now(datetime.timezone.utc).isoformat()})
    if work is not None:
        shutil.rmtree(work, ignore_errors=True)
    say("English installed: %d files. To undo run uninstall.bat" % n)
    if ui_note is not None:
        say(ui_note)
    if load_note is not None:
        say(load_note)
    return 0


def install_ui(game, version, backup_root, verbose):
    """Button/tab labels inside the protected UI packages.  Never fails the main install."""
    try:
        import ui_install
        say("Translating button and tab labels in the UI packages (large files, please wait)...")
        with new_bar("UI packages", 0, verbose) as bar:
            n, msgs = ui_install.install(game, version, backup_root / "UI", progress=bar)
        if verbose or n == 0:
            for m in msgs:
                say("  " + m)
        note = "UI labels: %d packages translated (disable with --no-ui, undo with uninstall.bat)." % n
        tags = dogtags.summary()
        return note + "\n" + tags if tags else note
    except Exception as e:  # noqa: BLE001 - the F4 text is already installed and valid
        return "UI labels were NOT installed (%s). The rest of the translation is installed." % e


def install_loading(game, version, backup_root, verbose):
    """English map loading screens (needs Pillow + Windows fonts).  Never fails the main install.
    Returns (message, info for the install state/log)."""
    try:
        import loading_install
        say("Generating English map loading screens (this takes a few minutes)...")
        with new_bar("Loading screens", 0, verbose) as bar:
            n, msgs, summ = loading_install.install(game, version, backup_root / "Loading", log=say, progress=bar)
        for m in msgs[: (len(msgs) if verbose or n == 0 else 5)]:
            say("  " + m)
        info = {"installed": n, "skipped": len(summ["skipped"]), "grown": summ["grown"], "warnings": summ["warnings"]}
        if summ["grown"]:
            say("  %d loading-screen package(s) are larger than the original (listed in the install log):" % len(summ["grown"]))
            for g in summ["grown"][:10]:
                say("    " + g)
        return ("Loading screens: %d maps translated, %d skipped (disable with --no-loading, undo with uninstall.bat)."
                % (n, len(summ["skipped"])), info)
    except Exception as e:  # noqa: BLE001 - the F4 text is already installed and valid
        return "Loading screens were NOT installed (%s). The rest of the translation is installed." % e, {"error": str(e)}


def loading_cache_key(game, version):
    """What the installed loading screens were drawn from + what is on disk now; None if unknown."""
    try:
        import loading_install
        return loading_install.cache_key(game, version)
    except Exception:  # noqa: BLE001 - unknown just means "draw them again"
        return None


def loading_unchanged(game, version, backup_root, state):
    """True when the loading screens installed now are exactly what drawing them again would give: same titles,
    style, drawing code, fonts, Pillow and game packages as at the last install, and every listed package still
    holds what that install left there (nothing missing, replaced or restored)."""
    if not state or state.get("state") != "installed" or state.get("version") != version:
        return False
    prev, info = state.get("loading_cache"), state.get("loading") or {}
    if not prev or info.get("error") or not info.get("installed"):
        return False
    if not installed_hashes(backup_root).get("Loading"):
        return False
    return loading_cache_key(game, version) == prev


def install_script(game, version, backup_root):
    """Labels written into compiled script code (Depot sub-tabs, chat tags, room difficulty).  Never fails the main install."""
    try:
        import script_strings

        count, messages, _summary = script_strings.install(game, version, backup_root / "Script")
        for message in messages:
            say("Script labels: " + message)
        if count:
            say("Script labels: translated the Depot sub-tabs, chat tags and room difficulty names.")
        return True
    except Exception as e:  # noqa: BLE001 - the F4 text is already installed and valid
        say("Script labels were NOT installed (%s). The rest of the translation is installed." % e)
        return False


def _install_package(game, version, package, backup_root):
    old = sys.argv
    sys.argv = ["nzqq_tr.py", "install", "--game-dir", str(game), "--engine-dir", str(part_dirs(game)["Engine"]),
                "--version", version, "--package", str(package), "--backup-root", str(backup_root), "--apply"]
    try:
        return tr.main()
    finally:
        sys.argv = old


def do_uninstall(game, backup_root, verbose, keep=()):
    """keep: parts left installed (update keeps loading screens that are still up to date)."""
    dirs = part_dirs(game)
    restored, already, left = 0, 0, []
    found = False
    for part in PARTS:
        if part in keep:
            continue
        b = backup_root / part
        if not b.is_dir() or not dirs[part].is_dir():
            continue
        try:
            res = transactions.uninstall(dirs[part], b, tr, apply=True)
        except ValueError as e:
            if str(e).startswith(("no installed batch", "unknown install stamp")):
                continue
            raise
        found = True
        if verbose:
            say(json.dumps(res, ensure_ascii=False, indent=2, default=str))
        for r in res["plan"]:
            if r["state"] == "restore":
                restored += 1
            elif r["state"] == "already-original":
                already += 1
            else:
                left.append("%s/%s (%s)" % (part, r["rel"], r["state"]))
    if not found:
        say("No English install was found. Nothing to undo.")
        return 0, []
    state = read_state(backup_root)
    if state:
        state["state"] = "partial-uninstall" if left else "uninstalled"
        tr.save(backup_root / STATE_NAME, state)
    say("Original files restored: %d." % restored)
    if left:
        say("%d file(s) were changed by the game since the install and were left alone "
            "(the game's own version stays):" % len(left))
        for x in left[:20]:
            say("  " + x)
    return restored, left


def do_update(game, backup_root, work_root, verbose, ui=True, loading=True, scoreboard=True, script=True,
              force=False):
    info = detect(game, backup_root)  # an unknown game version stops here, before anything is removed
    state = read_state(backup_root)
    if (not force and info["status"] == "installed" and state and state.get("state") == "installed"
            and state.get("content_sha256") == content_digest(info["version"]) and not went_back(game, backup_root)):
        say_patched(info)
        say("English is already up to date (translations from commit %s). Nothing to do." % str(state.get("commit"))[:10])
        return 0
    wanted = [piece for piece, on in (("text", True), ("ui", ui), ("pictures", scoreboard), ("script", script)) if on]
    kept = set() if force else unchanged_pieces(game, info["version"], state, wanted)
    kept_loading = None
    if not force and loading and loading_unchanged(game, info["version"], backup_root, state):
        kept_loading = (state["loading"], state["loading_cache"])
        say("The map loading screens have not changed since the last install, so they are kept (no redraw).")
    if kept:
        say("Also unchanged, so kept: %s." % ", ".join(PIECES[x][0] for x in wanted if x in kept))
        redo = [PIECES[x][0] for x in wanted if x not in kept]
        say("Redoing: %s." % ", ".join(redo) if redo else "Nothing in the game files needs to be redone.")
    keep = [part for piece in kept for part in PIECES[piece][1]] + (["Loading"] if kept_loading else [])
    if any((backup_root / part).is_dir() for part in PARTS if part not in keep):
        say("Removing the previous install..." if not kept else "Removing the parts to be redone...")
        do_uninstall(game, backup_root, verbose, keep=keep)
    return do_install(game, backup_root, work_root, verbose, ui=ui, loading=loading, scoreboard=scoreboard,
                      kept_loading=kept_loading, script=script, kept=kept)


def restore_release_text(game, backup_root):
    """The cookedpc client has an older English text built in; put the Chinese originals back first."""
    ours = installed_hashes(backup_root)
    for version, mt, me in supported_versions():
        try:
            release_text.restore(game, version, {"TGame": mt, "Engine": me}, ours, say)
        except UpdateError as e:
            raise Stop("Could not get the original text files: %s. Nothing was changed. "
                       "Check your internet connection and try again." % e)


def take_over(game, backup_root, shared, verbose):
    """The player already installed English with a separate copy of this repo: undo that one first, because only
    its backups can.  From then on the copy in the game folder does everything."""
    if shared == backup_root or any((backup_root / part).is_dir() for part in PARTS) or not shared.is_dir():
        return
    if is_for_game(game, shared):
        say("English was installed here before with a separate download. Replacing it...")
        do_uninstall(game, shared, verbose)


def is_for_game(game, backup_root):
    """True when these records belong to this game folder.  The PC can have a second game whose records must stay.

    A few of our files are identical to the text the cookedpc client came with, so those prove nothing."""
    shipped = {}
    for p in sorted((tr.ROOT / "versions").glob("*/" + release_text.LIST)):
        for part, files in tr.load(p)["files"].items():
            shipped.setdefault(part, set()).update(files.values())
    same = total = 0
    for part in ("TGame", "Engine"):
        logs = [log for _, _, log in transactions._logs(backup_root / part, tr)
                if log.get("state") in ("installed", "partial-uninstall")]
        for rel, e in (logs[-1]["files"] if logs else {}).items():
            if e["installed_sha256"] in shipped.get(part, ()):
                continue
            total += 1
            path = tr.safe_path(part_dirs(game)[part], rel)
            same += path.is_file() and tr.filehash(path) == e["installed_sha256"]
    return same * 2 > total


def needs_update(game, backup_root):
    """English is installed but older than this repo or partly gone, so install must do what update does."""
    state = read_state(backup_root)
    info = detect_for_update(game, backup_root) if state and state.get("state") == "installed" else None
    return bool(info and info["status"] == "installed" and (
        state.get("content_sha256") != content_digest(info["version"]) or went_back(game, backup_root)))


def detect_for_update(game, backup_root):
    try:
        return detect(game, backup_root)
    except Stop:
        return None  # patched/unknown: uninstall decides what is safe


def main(argv=None):
    import console
    console.no_click_freeze()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=("install", "uninstall", "update"))
    p.add_argument("--game-dir", type=Path, required=True, help="the client's TGame folder")
    p.add_argument("--backup-root", type=Path)
    p.add_argument("--work-root", type=Path)
    p.add_argument("--verbose", action="store_true")
    p.add_argument("--force", action="store_true", help="update: redo everything, even what has not changed")
    p.add_argument("--no-ui", action="store_true", help="do not translate the gfx UI packages (button/tab labels)")
    p.add_argument("--no-loading", action="store_true", help="do not translate the map loading screens")
    p.add_argument("--no-scoreboard", action="store_true", help="do not translate the scoreboard textures (the Tab scoreboards of PvE, PvP and other modes)")
    p.add_argument("--no-script", action="store_true", help="do not translate labels inside compiled script code")
    a = p.parse_args(argv)
    no_loading = a.no_loading or bool(os.environ.get("NZQQ_NO_LOADING")) or (tr.ROOT / "no-loading.txt").exists()
    no_ui = a.no_ui or bool(os.environ.get("NZQQ_NO_UI")) or (tr.ROOT / "no-ui.txt").exists()
    game = a.game_dir.resolve()
    backup = (a.backup_root or data_root() / "backups").resolve()
    work = (a.work_root or data_root() / "work").resolve()
    for d in (backup, work):
        if d == game or d.is_relative_to(game):
            say("ERROR: work/backup folders must be outside the game folder.")
            return 1
    try:
        if a.command != "uninstall":
            if a.backup_root is None:
                take_over(game, backup, (shared_root() / "backups").resolve(), a.verbose)
            restore_release_text(game, backup)
        if a.command == "install" and needs_update(game, backup):
            a.command = "update"
        if a.command == "install":
            return do_install(game, backup, work, a.verbose, ui=not no_ui, loading=not no_loading, scoreboard=not a.no_scoreboard,
                              script=not a.no_script)
        if a.command == "update":
            return do_update(game, backup, work, a.verbose, ui=not no_ui, loading=not no_loading, scoreboard=not a.no_scoreboard,
                              script=not a.no_script, force=a.force)
        _, left = do_uninstall(game, backup, a.verbose)
        return 1 if left else 0
    except Stop as e:
        say("STOPPED: " + str(e))
        return 1
    except (ValueError, OSError, RuntimeError, KeyError) as e:
        say("ERROR: %s" % e)
        if a.verbose:
            raise
        return 1


if __name__ == "__main__":
    sys.exit(main())
