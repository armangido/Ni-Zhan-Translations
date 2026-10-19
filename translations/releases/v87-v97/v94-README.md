# NZQQ Clan English translation — v93 source scan + v94 guarded installer

Source: the user's 2026-10-19 Clan screenshot, which shows Chinese tabs,
headers, member controls and bottom buttons. Translation mappings are ready.
**This is not yet a confirmed fully translated Clan UI.** The user's actual
Clan GFX/UPK source has not been inspected, and screenshot-based partial
English labels may be clipped by a Scaleform text field rather than stored
incorrectly.

## Files

- `nzqq_clan_source_scan_v93.py` — read-only, searches installed UI packages
  and localization files for Chinese/partial-English text. Outputs one JSON
  report with source file SHA-256, byte offsets and encodings. May skip
  F4-encrypted or compressed resources.
- `nzqq_clan_english_v94.py` — uses that report, and produces per-file JSON
  manifests in `NZQQ_Clan_v94_Manifests/<game-relative-path>/v94.json`.
  Requires >=4 different Clan-specific texts within a tightly grouped range
  before it will change a package. Patches equal-byte-width UTF-8 only.
- `NZQQ_Clan_v94_Translation_Manifest.json` — mapping/review data, not a
  substitute for a verified binary patch.

## Use — Windows, Python 3.12 (no package installation)

Close TGame before applying/restoring.

```powershell
cd $env:USERPROFILE\Downloads
py -3.12 .\nzqq_clan_source_scan_v93.py --game-dir "D:\WeGame\逆战(30)\TGame"
py -3.12 .\nzqq_clan_english_v94.py --game-dir "D:\WeGame\逆战(30)\TGame" --plan
```

First check `NZQQ_Clan_Source_Scan_v93.json` and
`NZQQ_Clan_v94_Plan.json` for the identified offsets and skipped text.
If a plan contains verified operations and you wish to apply them:

```powershell
py -3.12 .\nzqq_clan_english_v94.py --game-dir "D:\WeGame\逆战(30)\TGame" --apply
```

This creates `NZQQ_Clan_v94_Recovery.json` before the first edit. **Keep this
small journal file**; it is required for restoration. No huge UPK backup is
created. Installation must not proceed if the packages have changed since
the scan. Files are never modified if there are no qualifying Clan clusters.

Restore:

```powershell
py -3.12 .\nzqq_clan_english_v94.py --game-dir "D:\WeGame\逆战(30)\TGame" --restore
```

The patcher does not alter server protocol, Clan permissions, or nickname
validation. It cannot automatically repair text-field clipping, graphical
labels, F4 config strings or strings in packed/compressed GFX data. The
`Clan announcement (up`, `Reputation Li` and `0 [ 0~49Players ]` items are
**diagnostic-only** until the actual source and widget widths are verified.
If the scan finds no safe Clan cluster, upload the JSON to continue analysis.
