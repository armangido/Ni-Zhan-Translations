# v112 — Optional Skills card name-shortening patch

**Status: experimental optional installer, exact installed catalog source verified; not yet applied or in-game verified.**

## Why v108/v111 did not change the long Skills card labels

- v108 provides 54 fixed-offset UPK text edits, including a shorter Skills help sentence, but **not** the dynamic Skills-card item names or the six Chinese top tabs.
- v111 changes twelve experimental Armory tooltip label literals in `TGameGfxUI.u` and has no Skills code.
- The source of the visible dynamic names was traced read-only to the **`ItemChineseName` fields in `TGame/Config/DefaultItemLibrary.ini`**. This is an F4 AES-ECB encrypted, zlib-compressed catalog. Earlier broad scans of UI movie files could not find these catalog names.

## Exactly what v112 changes

The tool operates on **only one existing file**: `TGame/Config/DefaultItemLibrary.ini`. It rewrites exact named item fields, not skill descriptions, IDs, icons, slot counts, or any UI geometry. **17 old-to-new English names, 19 individual `ItemChineseName` field matches** were verified in the installed 2026-10-28 client:

| Existing long name | New compact name |
| --- | --- |
| All Evils Return to Their Origin | Evil Returns |
| Transforming Heroine Sarah | Heroine Sarah |
| Transforming Heroine Rita | Heroine Rita |
| Transforming Heroine Ciri | Heroine Ciri |
| Dragon Princess - Empress of Judgment | Dragon Empress |
| Transforming Heroine - Blasphemous Angel | Blasphemous Angel |
| Transforming Heroine - Longxi | Heroine Longxi |
| Transforming Heroine - Lingyu | Heroine Lingyu |
| Transforming Heroine - Loving Angel | Loving Angel |
| Transforming Heroine - Fallen Angel | Fallen Angel |
| Transforming Heroine - Radiant Night Angel | Radiant Night |
| Transforming Heroine - Lingshuang | Heroine Lingshuang |
| Transforming Heroine - Wangshu | Heroine Wangshu |
| Transforming Heroine - Liying | Heroine Liying |
| Transforming Heroine - Yingxuan | Heroine Yingxuan |
| Transform into a Hero | Hero Form |
| Female Hero Transformation (Advanced) | Heroine (Adv.) |

**Important trade-off:** `ItemChineseName` is a **shared catalog field**, so names can also appear shortened in inventory, equipment details and other screens. The script is *not* a true Skills-card-only alias implementation. It also **cannot fix collisions caused by text boxes and icons** if even the shorter names exceed their available geometry, the six untranslated Chinese category tabs, the `Remove` button, or texture-based lettering. This is a practical test of the confirmed name source, not the final GFX layout solution.

## How to use on Windows

The files are available in `tools/legacy-installers/v112` and already saved to `C:\Users\Admin\Downloads` on the authorized Windows PC:

- `nzqq_skills_short_names_v112.py` — read-only scan / apply / restore
- `Run_NZQQ_v112.cmd` — menu-driven launcher
- `test_nzqq_skills_short_names_v112.py` — synthetic-only safety tests

Open PowerShell:

~~~powershell
# Read-only test, works while TGame.exe is running:
python 'C:\Users\Admin\Downloads\nzqq_skills_short_names_v112.py' --scan

# CLOSE TGame.exe completely before this:
python 'C:\Users\Admin\Downloads\nzqq_skills_short_names_v112.py' --apply

# CLOSE TGame.exe before restoring:
python 'C:\Users\Admin\Downloads\nzqq_skills_short_names_v112.py' --restore
~~~

Or double-click `C:\Users\Admin\Downloads\Run_NZQQ_v112.cmd` and choose **1 Scan, 2 Apply, or 3 Restore**. Python 3.10+ and `cryptography` are required; the tool does not access the internet or install anything.

## Precautions and validation

- The script accepts only the exact previously audited encrypted catalog size (1,333,588 bytes) and SHA-256 `c593e41b4f7b8c0ff1c9267b0ea6614847524c52e4b82b5b02b247885b45e406`.
- The scanner decrypts the F4 catalog **in memory** and checks the exact `ItemChineseName` field counts for all 17 strings. It changes no game files.
- Apply refuses to run if `TGame.exe` is running and writes a byte-for-byte original backup to `NZQQ_v112_Backups` **outside TGame** before any catalog edit.
- Re-encryption uses AES-ECB, the original `TGAMEINIFILESKEY` format, zlib compression and the four-byte original decompressed-length header. The result is decrypted again and checked for exact equality with the rewritten plaintext before writing.
- The installer atomically replaces the catalog and records original and new SHA-256 hashes in a manifest. Restore verifies backup hashes and refuses to overwrite any unrecognized external edits. Existing v108 UI-UPK edits and v111 `.u` edits are in **different files**.
- The exact installed client read-only `--scan` passed with 19 fields / 17 names and a no-write report. Seven synthetic-data unit tests passed, including F4 roundtrip, scan without writes, apply–restore–reapply, wrong SHA, TGame-running guard, corrupted backup, and third-party modified file.

**Not yet verified:** the shortened labels have not been observed inside the relaunched game. Keep the backup folder and report screenshots of Skills page 3/6 after applying. If the UI still overlaps or other screens change undesirably, close TGame and run `--restore`.
