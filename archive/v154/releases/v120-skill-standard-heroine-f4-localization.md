# v120 — One residual Skills Standard Heroine label

**Status:** prepared, exact read-only source verification and seven synthetic safety tests passed; **not installed in the live game**.

After the v112 Skills-name patch, the user's screenshot still displayed an overflowing `Transform into Female Hero (Standard...)` card. Source tracing showed this specific text was **not** an `ItemChineseName` field in `Config/DefaultItemLibrary.ini`. The actual localized buff-tip source is in the F4 encrypted UTF-16LE localization module `TGame/Localization/CHT/TGATD4Game.cht`:

| Localization field | Current source value | New short source value |
| --- | --- | --- |
| `ChangeToFemaleHeroLowVersionBuffTips` | `Transform into Female Hero (Standard Edition)` | `Heroine (Std.)` |

This is a source-backed text change to a **specific localization field**, rather than broad substring replacements. That field may be reused in other game views; v120 is therefore **not guaranteed** to be Skills-card-only. No geometry changes are made. It is a candidate to resolve the single clipped skill name in Skills page 3/6.

## Exact source version and file safety

- Target `Localization/CHT/TGATD4Game.cht`, verified installed file size **1,428 bytes**, SHA-256 **`272a80fb625d56edb468197804e05701b0c2ad9d87b44ea4e154ca8745aec617`**.
- F4 is AES-ECB encrypted using the existing client-format key and zlib-compressed content. Decompressed source is UTF-16LE. One and only one occurrence of the full property assignment is replaced.
- The output is re-encrypted using the same structure, then decoded and compared against the modified UTF-16LE cleartext to validate the roundtrip before any disk write.
- Expected v120 patched output SHA-256: **`79906dcb8518b0e0281bdbe1a8ae511750e84e11b18d8d1be10aa7ed511443ca`**.
- The source is backed up byte-for-byte outside TGame, with a state manifest and original/patched SHA-256 guards. Restoration refuses unknown third-party changes or damaged backups.
- **v108 UI UPKs, v111 cooked script and v112 encrypted item-name catalog are completely untouched.**

## Usage when ready for next one-login test

The script is already on the authorized PC at `C:\Users\Admin\Downloads\nzqq_skill_standard_hero_v120.py`. Requires Python 3.10+ with `cryptography` installed. Run read-only scan while game is open:

~~~powershell
python "C:\Users\Admin\Downloads\nzqq_skill_standard_hero_v120.py" --scan
~~~

To apply or restore, **close Ni Zhan / TGame.exe** first:

~~~powershell
python "C:\Users\Admin\Downloads\nzqq_skill_standard_hero_v120.py" --apply
python "C:\Users\Admin\Downloads\nzqq_skill_standard_hero_v120.py" --restore
~~~

Keep the `NZQQ_v120_Backups` directory. The developer recommends a combined launch script for v119 + v120 so the user need not log into the game twice; see next release.

## Tests

- Real installed read-only source scan reported `[READY]` and no game modifications.
- Seven synthetic tests passed: scan read-only, exactly one property rewrite, encrypted F4 roundtrip and unrelated-field preservation, apply–restore–reapply, bad source SHA, running-game refusal, corrupted backup refusal, and foreign modification refusal.
- Real `--apply` with TGame still running refused before creating any v120 backup manifest. Zero live game files changed.

**This fixes a translation *candidate* in source. It is not yet confirmed to correct the rendered text until the next screenshot.**
