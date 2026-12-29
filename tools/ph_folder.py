"""The parts of Assault Fire PH that the translation draws from, kept in this repo under overrides/ph-art, so no
copy of that game is needed.  The folder is laid out like PH's TGame folder, and its packages hold only the objects
that are used (tools/ph_bundle.py makes them).  Both the dog tags and the mission banners read it."""
import os
from pathlib import Path

import nzqq_tr as tr

ART = tr.ROOT / "overrides" / "ph-art"


def settings_path():
    """dog-tags.json, in which the dog tag editor also remembers the PH folder."""
    # player_install.data_root(), repeated because the installers that import this file are imported by it
    own = tr.ROOT.parent
    if not (own / "python" / "python.exe").is_file():
        own = Path(os.environ.get("LOCALAPPDATA")
                   or os.path.join(os.path.expanduser("~"), ".local", "share")) / "NiZhanTranslation"
    return own / "dog-tags.json"


def find():
    """-> the folder that holds the bundled CookedPC, or None when it is missing."""
    return ART if (ART / "CookedPC").is_dir() else None
