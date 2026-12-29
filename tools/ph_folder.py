"""Where the player's copy of Assault Fire PH is.  Both the dog tags and the mission banners read it (only read)."""
import json
import os
from pathlib import Path

import nzqq_tr as tr


def settings_path():
    """dog-tags.json, in which the dog tag editor also remembers the PH folder."""
    # player_install.data_root(), repeated because the installers that import this file are imported by it
    own = tr.ROOT.parent
    if not (own / "python" / "python.exe").is_file():
        own = Path(os.environ.get("LOCALAPPDATA")
                   or os.path.join(os.path.expanduser("~"), ".local", "share")) / "NiZhanTranslation"
    return own / "dog-tags.json"


def saved_folder():
    try:
        return str(json.loads(settings_path().read_text("utf-8-sig")).get("ph") or "")
    except (OSError, ValueError, AttributeError):
        return ""


def guesses(saved=""):
    """Folders that may hold PH: the remembered one, NZQQ_PH_DIR, then the usual places."""
    return [saved, os.environ.get("NZQQ_PH_DIR", "")] + [
        "%s:\\%s" % (drive, name) for drive in "DCE" for name in ("AssaultFirePH - Copy", "AssaultFirePH")]


def find():
    """-> the folder that holds PH's CookedPC (the game folder or its TGame folder), or None."""
    for folder in guesses(saved_folder()):
        if folder:
            for base in (Path(folder), Path(folder) / "TGame"):
                if (base / "CookedPC").is_dir():
                    return base
    return None
