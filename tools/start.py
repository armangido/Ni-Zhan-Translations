#!/usr/bin/env python3
"""The "Ni Zhan" shortcut runs this with pythonw.exe, so there is no window.

It looks for newer translations.  If there are any, play.bat opens in a window, installs them and starts the game.
Otherwise the launcher starts right away.  No internet, a slow answer or any error also just starts the launcher.
"""
import json
import os
import subprocess
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT.parents[1]
WAIT = 5  # seconds for the whole online check
# Changes here never change the game
NOT_GAME = ("tests/", "docs/", "reports/", "archive/", "drafts/")


def online_is_newer(have):
    import self_update
    newest = self_update.newest_commit(timeout=WAIT)
    if not newest or newest == have:
        return False
    if not have:
        return True
    try:
        found = json.loads(self_update.fetch("https://api.github.com/repos/%s/compare/%s...%s" % (
            self_update.REPO, have, newest), "application/vnd.github+json", WAIT))
        files = [f["filename"] for f in found["files"]]
    except (self_update.UpdateError, ValueError, KeyError, TypeError):
        return True
    # GitHub lists 300 files at most
    return len(files) >= 300 or any(not f.startswith(NOT_GAME) and not f.endswith(".md") for f in files)


def installed_is_old(game, backup_root):
    """The files in the game are not the ones this copy makes: never finished, or put back by a game patch."""
    import player_install as pi
    state = pi.read_state(backup_root)
    return not (state and state.get("state") == "installed" and state.get("content_sha256") == pi.content_digest(
        state["version"]) and not pi.went_back(game, backup_root))


def needs_window():
    if installed_is_old(GAME / "TGame", ROOT.parent / "backups"):
        return True
    stamp = ROOT / ".update-commit"
    have = stamp.read_text().strip() if stamp.is_file() else None
    answer = []

    def ask():
        try:
            answer.append(online_is_newer(have))
        except Exception:  # noqa: BLE001 - the game must start
            pass
    t = threading.Thread(target=ask, daemon=True)
    t.start()
    t.join(WAIT)
    return bool(answer and answer[0])


def game_is_running():
    out = subprocess.run(["tasklist", "/fi", "imagename eq TGame.exe"], capture_output=True, timeout=10,
                         creationflags=subprocess.CREATE_NO_WINDOW).stdout
    return b"TGame.exe" in out


def first_copy():
    """False when a second click started this again while the first one is still checking."""
    import ctypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    first_copy.handle = k.CreateMutexW(None, False, "NiZhanEnglishStart")
    return ctypes.get_last_error() != 183  # ERROR_ALREADY_EXISTS


def launch(window):
    target = ROOT / "play.bat" if window else GAME / "TCLS" / "Client.exe"
    os.startfile(str(target), cwd=str(target.parent))


def main():
    window = False
    try:
        if not first_copy():
            return
        window = not game_is_running() and needs_window()
    except Exception:  # noqa: BLE001 - the game must start
        pass
    try:
        launch(window)
    except OSError:  # for example "No" to the Windows permission question
        pass


if __name__ == "__main__":
    main()
    os._exit(0)  # do not wait for a slow online check
