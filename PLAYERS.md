# English for Ni Zhan (逆战) - player guide

This installs English text into **your own** game. The English files are built
on your PC from the translations in this repo and your own installed game.
No game files are included here and **nothing is uploaded anywhere**.

## What you need

- Windows with the Chinese 逆战 (WeGame) client installed.
- **Python 3.12** from <https://www.python.org/downloads/release/python-3120/>
  (during setup tick "Add python.exe to PATH").
- Game version **v155**. Other versions are refused until this repo supports them.
- Close the game before installing.

## Install

1. Download this repo (green "Code" button, "Download ZIP") and unzip it, or `git clone` it.
2. Double-click **install.bat**.
3. It looks for the game in `D:\WeGameApps\逆战\TGame` and `C:\WeGameApps\逆战\TGame`.
   If it cannot find it, paste the path of your `TGame` folder.
4. Wait a few minutes. It ends with: `English installed: N files. To undo run uninstall.bat`

If the game is not exactly the supported version (or was already changed by
something else), it stops and tells you. Nothing is changed in that case.

## Undo

Double-click **uninstall.bat**. Your original files come back exactly.
If the game itself changed a file since the install, that file is left alone
and listed on screen.

## When new translations come out

Double-click **update.bat**. It downloads the newest translations (if you used
`git clone`; otherwise download the repo again first), removes the old install
and installs again with everything included. If nothing is new it says
"already up to date".

## After a game update

1. Run **uninstall.bat** (before the game updates, if you can).
2. Let the game update.
3. Wait until this repo says it supports the new game version, then run **update.bat** or **install.bat**.

If you install on a game version this repo does not know, it says "This game
version is not supported yet" and changes nothing.

## Where things are stored

`%LOCALAPPDATA%\NiZhanTranslation\backups` holds your original files (needed
for uninstall - do not delete it). `...\work` is temporary and cleaned up.
