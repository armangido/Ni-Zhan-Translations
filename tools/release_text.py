#!/usr/bin/env python3
"""The client from armangido/cookedpc was packed with an older English text already in 247 text files.

Those files are not the Chinese originals this translation is built from, so the version check refused
that client.  When exactly those files are found, the originals are downloaded and put back first.
versions/<v>/cookedpc-release.json lists only file hashes; every original is checked against the
version's own manifest before anything in the game folder is changed.
"""
import io
import zipfile

import nzqq_tr as tr
import transactions
from self_update import UpdateError, fetch

LIST = "cookedpc-release.json"


def find(game, version, manifests, ours):
    """-> (info, [(part, rel, path, sha256 of the original)]) for files that still have the release's text.

    ours: hashes written by our own installs, per part.  Some of our files are identical to the release's,
    and those are installed English that must stay."""
    p = tr.ROOT / "versions" / version / LIST
    if not p.is_file():
        return None, []
    info, todo = tr.load(p), []
    roots = {"TGame": game, "Engine": game.parent / "Engine"}
    for part, files in info["files"].items():
        for rel, sha in files.items():
            path = tr.safe_path(roots[part], rel)
            if sha not in ours[part] and path.is_file() and tr.filehash(path) == sha:
                todo.append((part, rel, path, manifests[part]["files"][rel]["sha256"]))
    return info, todo


def restore(game, version, manifests, ours, say, get=fetch):
    """Put the originals back.  Raises UpdateError, with nothing changed, if the download is not right."""
    info, todo = find(game, version, manifests, ours)
    if not todo:
        return 0
    say("This client came with an older English text. Downloading the original text files (about 4 MB)...")
    try:
        with zipfile.ZipFile(io.BytesIO(get(info["originals_url"]))) as z:
            data = [z.read(part + "/" + rel) for part, rel, _, _ in todo]
    except (zipfile.BadZipFile, KeyError, EOFError) as e:
        raise UpdateError("the download of the original text files is damaged") from e
    if any(tr.digest(d) != sha for d, (_, _, _, sha) in zip(data, todo)):
        raise UpdateError("the downloaded text files are not the originals")
    for d, (_, _, path, _) in zip(data, todo):
        transactions.atomic_replace(path, d)
    say("Original text files put back: %d." % len(todo))
    return len(todo)
