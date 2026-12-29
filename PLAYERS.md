# English for Ni Zhan (逆战) - player guide

This installs English text into **your own** game. The English files are built
on your PC from the translations in this repo and your own installed game.
No game files are included here and **nothing is uploaded anywhere**.

## The easy way (recommended)

If you got the game from [armangido/cookedpc](https://github.com/armangido/cookedpc), download its
[Install.bat](https://github.com/armangido/cookedpc/releases/download/v155/Install.bat) again, run it, enter your
game folder and choose **1** ("Play in English"). It needs no Python. The **Ni Zhan** shortcut, on the desktop and in
the Start menu, then gets new translations at every start, so you never need update.bat. To go back to Chinese, run
it again and choose **2**.

The rest of this guide is for the manual way, with a game installed by WeGame.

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
4. Wait a few minutes. The slow steps (building the English files, the UI packages and the
   loading screens) each show a progress bar with a rough time left, for example
   `Loading screens [############------------------]  40%  100/250  about 2 min left`.
   It ends with: `English installed: N files. To undo run uninstall.bat`
   (When the output goes to a file instead of the window, or you set `NZQQ_NO_PROGRESS=1`,
   you get a plain line every 10% instead of the bar.)

Files that a game patch changed are left as they are and listed; everything else is translated.
If most text files are different (another game version), it stops and changes nothing.

## Undo

Double-click **uninstall.bat**. Your original files come back exactly.
If the game itself changed a file since the install, that file is left alone
and listed on screen.

## When new translations come out

Double-click **update.bat**. It downloads the newest translations by itself (a ZIP download works
too, you don't need git), removes the old install and installs again with everything included.
Without internet it uses the translations you already have. If nothing is new it says
"already up to date".
It only redoes what changed since your last install. To redo everything, type `.\update.bat --force`
in a command window opened in this folder.

## After a game update

1. Run **uninstall.bat** (before the game updates, if you can).
2. Let the game update.
3. Wait until this repo says it supports the new game version, then run **update.bat** or **install.bat**.

If you install on a game version this repo does not know, it says "This game
version is not supported yet" and changes nothing.

## Where things are stored

`%LOCALAPPDATA%\NiZhanTranslation\backups` holds your original files (needed
for uninstall - do not delete it). `...\work` is temporary and cleaned up.
With the easy way they are in the `_english` folder inside your game folder instead.

## Button and tab labels (UI packages)

Besides the text files, install.bat / update.bat now also translate labels that live inside
the Scaleform UI packages (`TGame\CookedPC\UI\*.upk`, for example "战令", "换肤", "匹配模式").
Only text with an exact reviewed translation is changed; pictures are never touched.
Originals are backed up and restored byte for byte by uninstall.bat. No extra Python packages are needed.

If the menus misbehave, run `install.bat --no-ui` (or create an empty file `no-ui.txt` next to install.bat),
or run uninstall.bat and then install again with `--no-ui`. Labels that are too long for their box:
put a shorter English text in `overrides/ui-short.json` as `{"中文": "Short"}`; see
`reports/ui-gfx-wide-labels-v155.json` for the longest ones.

## Dog tags (the name plates under your portrait)

The dog tags stay as the game has them until you press Save in the editor. Run **dogtag-editor.bat**: it opens a page on
your PC with every plate. For each one you can use Assault Fire PH's English plate (if you have a copy of that
game), add your own small English under the Chinese title, or leave it in Chinese. Press **Save**, close the game and run update.bat.
Plates that have the same picture in Assault Fire PH use its English one unless you change them; every other plate
gets a suggested English name, small under the Chinese. **Left, all plates** at the top moves that English on
every plate at once (6 unless you change it). If the editor
does not find Assault Fire PH it asks for the folder. Both games are only read by the editor.

## Map loading screens (English titles)

install.bat / update.bat also replace the title art on the map loading screens (the "LoadingWord" pictures in
`TGame\CookedPC\UI\Maps\HUD_Map_*.upk`) with English text in the same style. The pictures are drawn on your PC
from your own game files (nothing is downloaded or shared), which takes a few minutes. Requirements: the Windows
fonts Times New Roman Bold and Arial Narrow (normally in `C:\Windows\Fonts`) and Python's Pillow package, which
install.bat installs for you (`requirements.txt`). If either is missing the loading screens are skipped with a
message and the rest of the translation still installs.

Only maps whose English name was reviewed are changed, and only if your `HUD_Map_*.upk` is byte-identical to the
supported game version (otherwise it is skipped, for example after a game update). Every new picture is read back
and checked before it is installed. Some packages end up slightly larger than the original; the install output and
the install state file list them. Originals are backed up and restored byte for byte by uninstall.bat.

update.bat only draws the loading screens again when something about them changed: an English map name, the
style, the drawing code, the fonts, the Pillow version or your game's map packages. Otherwise it keeps the screens
already installed and says "The map loading screens have not changed since the last install, so they are kept".
If one of the installed packages is missing or no longer what the last install wrote, they are drawn again. The
first update after this change still draws them once, because older installs did not record what they were drawn
from.

To skip this part run `install.bat --no-loading` (or create an empty file `no-loading.txt` next to install.bat).
