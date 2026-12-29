#!/usr/bin/env python3
"""Get the newest translations before installing.  Used by install.bat and update.bat.

A git clone runs `git pull`.  A ZIP download fetches the newest version from GitHub and replaces the
files here.  Nothing in the game folder is touched.  If there is no internet, or anything else goes
wrong, it says so and the version already on this PC is used, so it always exits with 0.
"""
import io
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "armangido/Ni-Zhan-Translations"
BRANCH = "main"
STAMP = ".update-commit"  # which commit a ZIP copy has; ignored by git
# These folders must match GitHub exactly: a translation file that was removed there must go here too.
MIRROR = ("glossary", "overrides", "translations", "versions", "tools", "tests")
REQUIRED = ("install.bat", "update.bat", "tools/player_install.py", "tools/self_update.py", "versions/")
SHA = re.compile(r"[0-9a-f]{40}\Z")


class UpdateError(Exception):
    pass


def fetch(url, accept=None, timeout=60):
    headers = {"User-Agent": "ni-zhan-translation-updater"}
    if accept:
        headers["Accept"] = accept
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as r:
            return r.read()
    except OSError as e:
        # Python can miss a certificate that Windows itself knows, so try the curl that comes with Windows
        curl = Path(os.environ.get("SystemRoot", "")) / "System32" / "curl.exe"
        if os.name != "nt" or not curl.is_file():
            raise UpdateError(str(e)) from e
        args = [str(curl), "-f", "-s", "-S", "-L", "--max-time", str(timeout if timeout < 60 else 600)]
        for k, v in headers.items():
            args += ["-H", "%s: %s" % (k, v)]
        out = subprocess.run(args + [url], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        if out.returncode:
            raise UpdateError(out.stderr.decode(errors="replace").strip() or str(e)) from e
        return out.stdout


def newest_commit(timeout=20):
    """The newest commit id, or None when GitHub does not say (then the whole ZIP is downloaded)."""
    try:
        text = fetch("https://api.github.com/repos/%s/commits/%s" % (REPO, BRANCH),
                     "application/vnd.github.sha", timeout).decode("ascii", "replace").strip()
    except UpdateError:
        return None
    return text if SHA.match(text) else None


def read_zip(data):
    """-> (commit or None, {relative path: bytes}).  Checks the whole ZIP before anything is replaced."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            commit = z.comment.decode("ascii", "replace")
            files = {}
            for info in z.infolist():
                rel = info.filename.partition("/")[2]
                if not rel or info.is_dir():
                    continue
                if "\\" in rel or ":" in rel or any(p in ("", ".", "..", ".git") for p in rel.split("/")):
                    raise UpdateError("the download has an unexpected file name")
                files[rel] = z.read(info)  # also checks the CRC
    except (zipfile.BadZipFile, EOFError) as e:
        raise UpdateError("the download is damaged") from e
    for need in REQUIRED:
        if not any(f == need or (need.endswith("/") and f.startswith(need)) for f in files):
            raise UpdateError("the download is not complete")
    return (commit if SHA.match(commit) else None), files


def write_files(root, files):
    """Replace changed files one by one, then remove what no longer exists on GitHub.  -> files changed"""
    changed = 0
    for rel, data in files.items():
        dst = root / rel
        if dst.is_file() and dst.read_bytes() == data:
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.name + ".new")
        tmp.write_bytes(data)
        os.replace(tmp, dst)
        changed += 1
    for folder in MIRROR:
        for p in sorted((root / folder).rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts and p.relative_to(root).as_posix() not in files:
                p.unlink()
                changed += 1
    return changed


def update_zip(root):
    stamp = root / STAMP
    have = stamp.read_text().strip() if stamp.is_file() else None
    newest = newest_commit()
    if newest and newest == have:
        return "You already have the newest translations."
    print("Downloading the newest translations...", flush=True)
    data = fetch("https://codeload.github.com/%s/zip/%s" % (REPO, newest or "refs/heads/" + BRANCH))
    commit, files = read_zip(data)
    if stamp.is_file():
        stamp.unlink()  # if this stops halfway, the next run downloads everything again
    changed = write_files(root, files)
    if commit or newest:
        stamp.write_text(commit or newest)
    return "Got the newest translations (%d files changed)." % changed if changed else \
        "You already have the newest translations."


def update_git(root):
    print("Getting the newest translations...", flush=True)
    out = subprocess.run(["git", "-C", str(root), "pull", "--ff-only"], capture_output=True, text=True,
                         encoding="utf-8", errors="replace")
    if out.returncode:
        raise UpdateError("git pull: " + (out.stderr.strip().splitlines() or ["failed"])[-1])
    return "Got the newest translations."


def main(root=ROOT):
    try:
        import console
        console.no_click_freeze()
    except ImportError:      # an old copy without the file
        pass
    try:
        if (root / ".git").exists():
            if not shutil.which("git"):
                raise UpdateError("this is a git clone, but git is not installed")
            message = update_git(root)
        else:
            message = update_zip(root)
        print(message)
    except (UpdateError, OSError) as e:
        print("Could not get the newest translations (%s)." % e)
        print("Using the version that is already on this PC.")
    print(flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
