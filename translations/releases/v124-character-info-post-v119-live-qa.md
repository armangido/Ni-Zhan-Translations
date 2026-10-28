# v124 — Post-v119 Character Information PvP live QA

**Date:** 2026-10-28. **Status:** screenshot verification and read-only installer status. **No new patch or game-file change.**

The user supplied one live screenshot of **Character Information → PvP Mode** after v121 installed v119/v120. The active `TGame.exe` was confirmed running and the separate v119 `--scan` reported all three installed UPK packages matching expected patched hashes (11 + 3 + 5 edits). Screenshot is not committed to GitHub.

## Visually verified v119 improvements

| Previously visible | Now visible | Assessment |
| --- | --- | --- |
| `Hide Clan Na...` | `Hide Clan` | **Pass** — fits in checkbox label |
| `Show Match Priva...` | `Match Privacy` | **Pass** — fits in checkbox label |
| Chinese ranked-level toggle | `Ranked Lv.` | **Pass** — no Chinese in this label |
| `Versus Mod` | `Versus` | **Pass** — fits tab |
| `Ranked Stat` | `Rank Stats` | **Pass** — fits tab |
| `New Ranked` (crowded) | `New Rank` | **Pass** — fits tab |
| `胜率` in PvP mode statistics | `Win %` | **Pass** — fits last column |

The surrounding English `Char. Info`, `Rank Chart`, `Profile Card`, `PvP Mode`, `PvE Mode`, `Competitive Stats`, `Mode Stats`, `Melee Kills`, `Teamkills`, `DC Rate`, and `Win Rate` all remain readable. Rank progress and PvP statistics are still displayed; do not tamper with any numerical values.

## Outstanding issues visible in the same screenshot

| Current text or display | Why it still needs work | Safe follow-up |
| --- | --- | --- |
| `成就` left-side button | Untranslated `Achievements` button | Identify active text field; global replacement is unsafe because this word occurs in unrelated resources |
| `大统帅` | Chinese current-rank title | Trace rank tier ID and official/consistent English rank catalogue |
| `黑铁大元帅` | Chinese next-rank title | Trace dynamic rank source; do not invent title translations |
| `Classic`, `Zombie`, `All` shown as one letter per row | Left vertical navigation text-field geometry too narrow | Fix text orientation or GFX field width; changing strings alone may not help |
| `ROLEINFORMATION` | Small English subtitle reads without a separating space | `ROLE INFORMATION` as a cosmetic candidate once exact field constraints verified |
| `Ignore` in Iron Guard K/D | Meaning uncertain | Audit mode-stat semantics first; not declared a confirmed mistranslation |

The `(Replace rank)` line below `Ranked Lv.` remains readable and may be left unchanged. No fresh PvE-mode screenshot was supplied after v119; do not claim all PvE residual text has been retested.

## Source safety and test sequence

v114 tracked the prior Chinese and clipping problems; this screenshot resolves the seven checked v119 PvP targets. The remaining UI elements may originate in dynamic rank catalogues, duplicated Scaleform labels or text-field geometry. A future reversible installer must be built against the exact **post-v119 installed** UI resources, not reuse v114/v119 original-source offsets blindly.

The v122 Skills `Heroine (Std.)` item-name correction is currently **prepared, not applied**. Do not reinstall v120 or restart now just to test it. Preserve all v108/v111/v112/v119/v120 backups.

**Next QA in the same game login:** open the Imprint system's **Growth (first)** and **Auras (fifth)** tabs and capture a screenshot of the header; v119 should have changed the first/fifth tabs and shortened the Help link. The Weapon Dye button and other Imprint tab content were already documented previously, so only newly changed header labels need checking.

No game asset binaries, character/account details or screenshots are committed with this document.
