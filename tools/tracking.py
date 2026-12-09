"""Read-only tracking of client files and source-string changes between versions.

Nothing here writes into the game directory.  .u/.upk files are tracked only.
"""

CODE_SUFFIXES = (".u", ".upk")


def installed_hashes(install_log_dir, tr):
    """rel -> set of installed sha256 values recorded by any install log."""
    out = {}
    if install_log_dir is None or not install_log_dir.is_dir():
        return out
    for log in sorted(install_log_dir.glob("*/install-log.json")):
        data = tr.load(log)
        for rel, entry in data.get("files", {}).items():
            out.setdefault(rel, set()).add(entry["installed_sha256"])
    return out


def tracked_paths(root, tr):
    paths = set(tr.resources(root))
    cooked = root / "CookedPC"
    if cooked.is_dir():
        for p in cooked.rglob("*"):
            if p.is_file() and not p.is_symlink() and p.suffix.lower() in CODE_SUFFIXES:
                paths.add(p)
    return paths


def status(root, manifest, install_log_dir, tr):
    """Classify every tracked client file against the scanned manifest."""
    ours = installed_hashes(install_log_dir, tr)
    files = {}
    known = manifest["files"]
    for rel, info in known.items():
        path = tr.safe_path(root, rel)
        if not path.is_file():
            files[rel] = "missing"
            continue
        current = tr.filehash(path)
        if current == info["sha256"]:
            files[rel] = "unchanged"
        elif current in ours.get(rel, ()):
            files[rel] = "ours-installed"
        else:
            files[rel] = "changed-by-game"
    for path in sorted(tracked_paths(root, tr)):
        rel = path.relative_to(root).as_posix()
        if rel in known:
            continue
        current = tr.filehash(path)
        files[rel] = "ours-installed" if current in ours.get(rel, ()) else "new"
    counts = {}
    for state in files.values():
        counts[state] = counts.get(state, 0) + 1
    return {"version": manifest["version"], "counts": dict(sorted(counts.items())),
            "files": dict(sorted(files.items()))}


def _identity(row):
    ctx = tuple(row.get(k) for k in ("file", "section", "key", "occurrence"))
    if any(x is not None for x in ctx):
        return "|".join(str(x) for x in ctx)
    return "id:" + str(row.get("id"))


def _rows(doc):
    rows = doc.get("rows", doc.get("entries"))
    if not isinstance(rows, list):
        raise ValueError("export must contain a rows or entries list")
    out = {}
    for row in rows:
        if not isinstance(row.get("source"), str):
            continue
        key = _identity(row)
        if key in out:
            raise ValueError("duplicate identity in export: " + key)
        out[key] = row["source"]
    return out


def source_diff(old_doc, new_doc):
    old, new = _rows(old_doc), _rows(new_doc)
    added = [{"identity": k, "source": new[k]} for k in sorted(new.keys() - old.keys())]
    removed = [{"identity": k, "source": old[k]} for k in sorted(old.keys() - new.keys())]
    changed = [{"identity": k, "old_source": old[k], "new_source": new[k]}
               for k in sorted(old.keys() & new.keys()) if old[k] != new[k]]
    queue = sorted({r["source"] for r in added} | {r["new_source"] for r in changed})
    return {"counts": {"added": len(added), "removed": len(removed), "changed": len(changed),
                       "review_queue": len(queue)},
            "added": added, "removed": removed, "changed": changed, "review_queue": queue}
