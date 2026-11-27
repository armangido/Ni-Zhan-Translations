# NZQQ translation changes v87–v97 (2026-10-19)

This release collects **source-only**, per-game-file translation data and
optional Python tools since the v86 push. Original game executables, UPKs,
GFX movies, texture export dumps, screenshots, and personal gameplay logs
are **not** included in the repository.

## What is included

| Versions | Module | Status |
| --- | --- | --- |
| v87–v90 | Altar loading texture (`HUD_Map_Maya_3.LoadingWord_Maya_3`) | Real original export analyzed; approved English ALTAR artwork is embedded in v90 installer; tested offline. **In-game v90 not confirmed**. |
| v91–v92 | Nickname setup | Raw text located in three client UI packages; checksum-guarded same-byte-length installer. In-game not confirmed. |
| v93–v94 | Clan initial window | User's source scan located 117 proposed text replacements over three movie packages. Later screenshot shows many translated labels. Source plan does not prove all 117 rendered as expected. |
| v95 | Clan additional management labels | New source-scanning installer and per-game-file candidate manifests; several labels subsequently shown in English. Some remain clipped. |
| v96 | Clan and Shard Pool | Guarded candidate string patching; synthetic apply/repeat/restore passed. Remaining untranslated or layout-only fields documented. |
| v97 | Clan, Shard Pool, Store / Armory audit | Ten screenshots reviewed; candidate text patcher and per-game-file manifests. **Not yet run/confirmed on client's installation**. The images show Store screens, not an open Armory panel. |

## Browse by exact game package

- [Patch index](../patches/index.json): exact target game file and patch version.
- `translations/patches/CookedPC/UI/Input.upk/v92.json`: nickname labels.
- `translations/patches/CookedPC/UI/TGUI_Movies.upk/`: v92 and v94–v97.
- `translations/patches/CookedPC/UI/TGUI_Movies_NewUI.upk/`: v92 and v94–v97.
- `translations/patches/CookedPC/UI/TGUI_Movies_NewUI_Two.upk/`: v94–v97.
- `translations/patches/CookedPC/UI/TGUI_NewMovies.upk/` and `TGUI_Movies_NewUI_Armor.upk/`: shard/store v96–v97 candidate routing.
- `translations/loading-screens/HUD_Map_Maya_3/`: v87 source, v89 and v90 loading-texture manifests.

**Versions v95–v97 have source candidates, not fabricated fixed offsets.**
The matching local Python installer writes a per-file plan containing real
found offsets after it verifies the user's installed UPK and nearby anchors.
An empty `operations` array in a checked-in candidate manifest means that
the repository has *not* verified a binary edit at that location.

## Optional source-only tools

- `tools/loading-screens/nzqq_loadingword_audit_v87.py` and v88 decoder; v89/v90 installers.
- `tools/legacy-installers/v91/` and `v92/`: nickname scanner and installer.
- `tools/legacy-installers/v93/` through `v97/`: Clan scanner and successive guarded patchers.

Use Python 3.12. Read the individual version READMEs before running
`--apply`. Keep the recovery receipts and close TGame before patching.
Installers use original-byte guards and/or exact package checksums; they
do not guarantee translations where the source is dynamic, encrypted,
compressed, or drawn by an unsupported UI movie.

## Known unresolved text and layout

The reported clipped / untranslated examples include `Clan announcement (up`,
`Reputation Li`, Bronze grade, Barren Land territory, Clan Card dropdown
`无`, Clan ranking filters, event heading overlaps, Store category tabs,
item cards that cut off long names, currency/count formatting, and some
Shard Pool labels. Actual GFX movie layout changes—not plain UTF-8 substitution—
are still needed for font size, field width, padding, and ellipsis behavior.

Source references: [v97 screenshot audit](v97-screenshot-audit.md) and
[v97 implementation guide](v97-README.md).

**Do not treat a successful script run or an English screenshot as proof that
all UI layout issues are fixed.** The v97 installer remains experimental until
a client `--plan` report and screenshots verify each affected movie.
