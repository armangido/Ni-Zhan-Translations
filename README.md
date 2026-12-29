# Ni Zhan (逆战) English translation

An English translation mod for the Chinese Ni Zhan client (WeGame), game version **v155**.

The translations are mostly AI-assisted, so some wording may be inaccurate. Corrections are welcome.

No game files are included in this repo. The English files are built on your own PC from your own
installed game, and nothing is uploaded anywhere.

## For players: the easy way (recommended)

Use this if you got the game from [armangido/cookedpc](https://github.com/armangido/cookedpc). You don't need
Python, and new translations install by themselves.

1. Download [Install.bat](https://github.com/armangido/cookedpc/releases/download/v155/Install.bat).
   If you have an older copy, download it again.
2. Close the game and its launcher, then double-click `Install.bat`. If Windows warns about an unknown
   publisher, click **More info > Run anyway**.
3. Enter your game folder.
   - **You already have the game:** choose **1**. The game is not downloaded again.
   - **New install:** type **Y** when it asks about English. It then downloads the whole game (about 59 GB).
4. Start the game with the **Ni Zhan** shortcut on your desktop, or type `Ni Zhan` in Windows search.

**Updates:** the shortcut looks for new translations each time. A window opens only when there is something to
install, and the game starts after it. Without internet the game starts as usual. If you open
`TCLS\Client.exe` yourself, the game works but does not get new translations.

**Back to Chinese:** run `Install.bat` again and choose **2**.

## For players: the manual way

Use this for a game installed with WeGame. Here you run `update.bat` yourself to get new translations.
The `install.bat` below is the one in this repo, not the `Install.bat` above.

### What you need

- Windows with the Chinese 逆战 (WeGame) client, version **v155**. Other versions are refused.
- [Python 3.12](https://www.python.org/downloads/release/python-3120/). During setup, tick
  "Add python.exe to PATH" and "py launcher".
- Close the game before you install, update or uninstall.

### Install

1. Download this repo (green "Code" button, then "Download ZIP") and unzip it, or `git clone` it.
   Both ways, `install.bat` and `update.bat` get the newest translations by themselves.
2. Double-click **install.bat**.
3. It looks for the game in `C:`, `D:` or `E:\WeGameApps\逆战\TGame`. If it can't find it, paste the
   path of your `TGame` folder (or put that path in a file named `game-dir.txt` next to install.bat).
4. Wait a few minutes. It ends with `English installed: N files. To undo run uninstall.bat`.

A few files changed by a game patch are left as they are and listed. If most files are different (another
game version), it stops and changes nothing.

### Update

Double-click **update.bat** when new translations come out. It downloads the newest translations by
itself, then reinstalls with everything included, or says "already up to date". You don't need git or
a new ZIP. Without internet it uses the translations you already have.
It only redoes what changed since your last install (game text, UI packages, in-game pictures, script labels,
loading screens). To redo everything, run `.\update.bat --force` in the translation folder.

### Uninstall

Double-click **uninstall.bat**. Your original files are restored exactly. Any file the game itself
has changed since the install is left alone and listed on screen.

Your originals are backed up in `%LOCALAPPDATA%\NiZhanTranslation\backups`. Don't delete that folder,
because uninstall needs it.

### After a game update

1. Run **uninstall.bat**, before the game updates if you can.
2. Let the game update.
3. Once this repo supports the new version, run **update.bat** or **install.bat**.

### What gets translated

- Text in the game's config and localization files (items, missions, skills, store and so on).
- Button and tab labels inside the UI packages.
- Map loading screen titles, drawn on your PC in the original style. This needs the Windows fonts
  Times New Roman Bold and Arial Narrow; install.bat installs the Pillow package it uses. If either is
  missing, this part is skipped and the rest still installs.
- Some in-game pictures, such as the Tab scoreboards, mission banners, and trap and mission hints.
- Some labels in the game's compiled scripts.

Only text with a reviewed English translation is changed. To leave a part out, add an option when
running install.bat or update.bat from a command prompt: `--no-ui`, `--no-loading`, `--no-scoreboard`
or `--no-script`. You can also create an empty `no-ui.txt` or `no-loading.txt` next to install.bat.

To compare the hint pictures (the trap hint and the AD14 map boxes), run **preview.bat**.

To compare the loading screens before installing, run **preview-loading.bat**. It opens each map's
Chinese and English screens side by side in your browser and only reads your game files.

### Known limits

- Only game version v155 is supported.
- Some text is still in Chinese, and some English labels may be cut off where the box is small.
- Many pictures with text baked in are still in Chinese.

More detail for players is in [PLAYERS.md](PLAYERS.md).

## Contributing

### Repo layout

- `glossary/`: reviewed Chinese-to-English translations, matched on the exact Chinese text.
- `overrides/`: translations that only apply in one place (a specific file, section and key), plus
  UI fixes such as shorter labels in `ui-short.json`.
- `translations/v155/`: map and mode names, loading screen titles and style, and `incoming/` for new
  translation batches.
- `versions/v155/`: hashes of the original game files the installer may change. No game content.
- `tools/`: the installer (`player_install.py`) and the translation tools (`nzqq_tr.py` and others).
  Python 3.10+ and the standard library, plus Pillow for the loading screens.
- `tests/`: unit tests using synthetic data.
- `drafts/`: unreviewed machine drafts. These are never installed.
- `archive/`: older v154 data, kept for history. Don't edit it.
- `docs/`: technical notes ([maintainer notes](docs/maintainer-notes.md), [UI packages](docs/ui-gfx.md)).

### Adding or fixing a translation

1. Copy `tools/new_batch_template.json` to `translations/v155/incoming/<batch-name>.json`.
2. For each entry, fill in the file, section, key, occurrence (1 if it appears once), the exact
   Chinese source and the English text. Add `field` to change only one field inside a structured value.
3. Run the tests. Entries are checked for format tokens, numbers and placeholders, and duplicates or
   conflicts with existing overrides are errors.
4. Open a pull request.

If an English label is too long for its box, add a shorter one to `overrides/ui-short.json` as
`{"中文": "Short"}`. `reports/ui-gfx-wide-labels-v155.json` lists the longest labels.

### Running the tests

    python -m unittest discover -s tests

### Ground rules

- Never commit game files, decrypted or exported game text, or generated packages. Keep them in
  `local/`, which Git ignores.
- Don't move machine drafts into `glossary/` without reviewing them.
