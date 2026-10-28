# v119 — Guarded post-v108 UI text-fit patch (experimental)

**Status:** prepared, all three real-client read-only scans pass; six synthetic tests pass. **Not applied to the running game.**

## Goal and source baselines

After user tested v108/v111/v112 in the same game session, screens v114–v118 showed translated UI strings clipping in narrow Flash fields. This follow-up targets **19 selected fixed-length text strings across three UI UPKs on the exact already-installed post-v108 baseline**. It intentionally does *not* edit GFX geometry, live assets, v111 weapon stats, v112 item names, rank catalog, Skills category tabs, artwork or encrypted config.

| Installed post-v108 file | Size (bytes) | Verified SHA-256 | Number of edits |
| --- | ---: | --- | ---: |
| `TGUI_Movies_NewUI.upk` | 203,473,453 | `2d42557770545d125b8d7518e7d366a5c34ba882b7c80a099e56f3e3e9aa17b6` | 11 |
| `TGUI_Movies_NewUI_Two.upk` | 105,570,169 | `840095fa5f1037c06c6247f56c253f8b56a6f72c8538fee42cbfc87ea0325be4` | 3 |
| `TGUI_Movies_NewUI_Mark.upk` | 30,351,504 | `d08fc7150b64e24872ba14a17f180068d5759bc7686638c082b0b4da8cb94187` | 5 |

These source hashes were verified read-only on the installed client *after* v108; they differ from the original v108 source hashes. The installer refuses any other client version.

## Exact short label replacements

| UI context | Current stored text (on-screen may be clipped) | New text |
| --- | --- | --- |
| Mutation first tab, both NewUI packages | `Talent Gear` | `Talents` |
| Mutation second tab, both NewUI packages | `Mutant Setup` | `Mutants` |
| Character Info PvP tab | `Versus Mode` | `Versus` |
| Character Info PvP tab | `Ranked Stats` | `Rank Stats` |
| Character Info PvP tab | `New Ranked` | `New Rank` |
| Character Info top checkbox, both NewUI packages | `Hide Clan Name` | `Hide Clan` |
| Character Info privacy checkbox | `Show Match Privacy` | `Match Privacy` |
| Character Info top checkbox | `显示天梯赛等级 (取代军衔等级)` | `Ranked Lv.` |
| Character Info PvP / additional mode-stat table headers (two occurrences) | `胜率` | `Win %` |
| Military Rank Chart subtitle | `RANK RANK` | `Rank Info` |
| Imprint Help menu | `How to Play` | `Help` |
| Imprint first tab | `Imprint XP` | `Growth` |
| Imprint third tab | `Epic Gallery` | `Epic` |
| Imprint fourth tab | `Weapon Dye` | `Dye` |
| Imprint fifth tab | `Imprint Aura` | `Auras` |

Existing v108 ASCII padding is intentionally accounted for in the exact source byte guards. Each replacement is no longer than its exact current source field, and the remaining field bytes are space-padded; UI package sizes remain unchanged. Every edit is checked against its expected offset, a terminal NUL or bold HTML marker, and where applicable the nearby `labelID` Scaleform field anchor. Other copies of similar strings elsewhere remain untouched.

**Terminology trade-off:** `Ranked Lv.` abbreviates the checkbox that controls showing ranked level rather than the ordinary rank. The shorter `Rank Stats` and `New Rank` tab captions are UI-display aliases, not changes to game mechanics.

## What this patch deliberately does NOT fix

- **Armory weapon hover:** v111 still renders the Fire Rate label incorrectly as `射R` although both candidate source constructors contain `FR`. The v118 investigation did not confirm the cause; modifying the same byte offsets again would be unsafe.
- **Skills:** all six category tabs in Chinese, card field geometry and one remaining `Transform into Female Hero (Standard)` name. v119 does not touch the shared item catalog.
- **Character Info:** `成就` Achievements button still requires a longer/dynamic text field, `纷争` difficulty/official rank terms not verified; vertical category labels still wrap.
- **Mutation:** mixed dynamic `人类Can Equip1Passive`, mutant names and abilities, clipping in portrait cards and ownership overlays; source origins still need field/font/GFX inspection.
- **Imprint:** Help-dialog Chinese paragraphs, Collection central `敬请期待`, embedded Epic Gallery Chinese orb artwork, and any empty-state data issues.
- **Military Rank Chart:** 100 rank names, medal catalog, tab `undefined` placeholders, and title overlap still await verified dynamic bindings/geometry edits.
- **Armory inventory:** `背包` loadout markers, vertical Hide, and clipped compact buttons.

These are tracked in v114 through v118 reports; this installer is intentionally narrower than the full remaining-work backlog. **On-screen appearance remains unverified until the next game launch.**

## Install once when the game is closed

These files have been saved to the authorized Windows PC in `C:\Users\Admin\Downloads`: `nzqq_ui_fit_patch_v119.py`, `Run_NZQQ_v119.cmd`, and `test_nzqq_ui_fit_v119.py`.

Read-only scan works while the game is running:

~~~powershell
python "C:\Users\Admin\Downloads\nzqq_ui_fit_patch_v119.py" --scan
~~~

To apply later, fully **close `TGame.exe`**, then run:

~~~powershell
python "C:\Users\Admin\Downloads\nzqq_ui_fit_patch_v119.py" --apply
~~~

Or double-click `Run_NZQQ_v119.cmd` and choose 2. Keep the entire `NZQQ_v119_Backups` folder beside the script.

To restore, fully close the game and run:

~~~powershell
python "C:\Users\Admin\Downloads\nzqq_ui_fit_patch_v119.py" --restore
~~~

**Restore order matters:** If you ever restore v108, **restore v119 first**. v108 recognizes only the post-v108 hashes, not post-v119 hashes. The v119 backups contain the full post-v108 files. v111 and v112 are in separate source files and are not changed by v119.

## Validation and safeguards

- The real Windows client's read-only preflight passed **11 + 3 + 5 = 19** exact guarded edits on all three post-v108 source hashes. No file changes occurred.
- Six synthetic tests passed: no-write scan, apply → restore → reapply, refusing unknown source, refusing running game, refusing unexpected external edits during restoration, and refusing corrupt backups.
- An actual `--apply` attempt while the game remained running was blocked before any backup manifests were created (`TGame.exe is running`).
- Full original-before-v119 backup copies (about 339 MB in total) are written and SHA-256 checked **before any game UPK changes**. Additional free-space checks protect atomic temp writes.
- Apply and Restore require `TGame.exe` to be stopped. Both use atomic file replacement and SHA-256 checks. Restore preflights *all* target source and backup hashes before replacing any file.
- In the event of unexpected partial failure, retain backups and run guarded `--restore` with TGame closed; an external edit can cause refusal rather than data loss.
- **No original UPK/GFX binaries, fonts, assets or game screenshots are committed to GitHub.**

**Release result:** source-verified, reversible partial text-fit fix, staged for the next single-login test. No claims of complete localization.
