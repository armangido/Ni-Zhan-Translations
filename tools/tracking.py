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


def _hash_all(paths, tr, cache, workers, progress):
    """sha256 for each path, in parallel; reuse cache when size+mtime match."""
    import os, sys
    from concurrent.futures import ThreadPoolExecutor
    out, todo = {}, []
    for path in paths:
        st = path.stat()
        key = str(path)
        hit = cache.get(key)
        if hit and hit[0] == st.st_size and hit[1] == st.st_mtime_ns:
            out[path] = hit[2]
        else:
            todo.append((path, st.st_size, st.st_mtime_ns))
    total = sum(t[1] for t in todo)
    done = [0, 0]
    def one(item):
        path, size, mtime = item
        return item, tr.filehash(path)
    with ThreadPoolExecutor(max_workers=workers or min(8, (os.cpu_count() or 2))) as ex:
        for (path, size, mtime), digest in ex.map(one, todo):
            out[path] = digest
            cache[str(path)] = [size, mtime, digest]
            done[0] += 1; done[1] += size
            if progress:
                print("\rhashing %d/%d files, %.1f/%.1f GB (cached %d)" % (
                    done[0], len(todo), done[1] / 1e9, total / 1e9, len(paths) - len(todo)),
                    end="", file=sys.stderr, flush=True)
    if progress and todo:
        print(file=sys.stderr)
    return out


def status(root, manifest, install_log_dir, tr, cache=None, workers=None, progress=False,
           baseline=None, save_baseline=False):
    """Classify every tracked client file against the scanned manifest.

    baseline: {rel: sha256} for .u/.upk packages saved by an earlier run.
    save_baseline: record the current package hashes into baseline (in place).
    """
    cache = {} if cache is None else cache
    baseline = {} if baseline is None else baseline
    ours = installed_hashes(install_log_dir, tr)
    files = {}
    known = manifest["files"]
    present = {}
    for rel in known:
        path = tr.safe_path(root, rel)
        if path.is_file():
            present[rel] = path
        else:
            files[rel] = "missing"
    extra = {}
    for path in tracked_paths(root, tr):
        rel = path.relative_to(root).as_posix()
        if rel not in known:
            extra[rel] = path
    hashes = _hash_all(list(present.values()) + list(extra.values()), tr, cache, workers, progress)
    for rel, path in present.items():
        current = hashes[path]
        if current == known[rel]["sha256"]:
            files[rel] = "unchanged"
        elif current in ours.get(rel, ()):
            files[rel] = "ours-installed"
        else:
            files[rel] = "changed-by-game"
    if save_baseline:
        baseline.clear()
        baseline.update({rel: hashes[path] for rel, path in extra.items()})
    for rel, path in extra.items():
        current = hashes[path]
        if rel in baseline:
            files[rel] = "unchanged" if current == baseline[rel] else (
                "ours-installed" if current in ours.get(rel, ()) else "changed-by-game")
        else:
            files[rel] = "ours-installed" if current in ours.get(rel, ()) else "new"
    for rel in baseline:
        if rel not in extra and rel not in files:
            files[rel] = "missing"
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
