# v117 — Live Military Rank Chart: levels 1–100, rebirth medals and tab placeholders

**Status:** six user screenshots reviewed; encrypted rank catalog traced read-only; no v117 game changes or installation. This document records proposed English translations, not a visually verified patch.

## Screenshot coverage

The user opened all six tabs in Character Information > Rank Chart during the same logged-in game session after applying v108 and v112:

| Tab | Exact screenshot content | Correct short tab label candidate |
| --- | --- | --- |
| 1 | Ranks 1–20 (Recruit through Corporal Grade 1) | `1–20` |
| 2 | Ranks 21–40 | `21–40` |
| 3 | Ranks 41–60 | `41–60` |
| 4 | Ranks 61–80 | `61–80` |
| 5 | Ranks 81–100 | `81–100` |
| 6 | Ten Grand Marshal/rebirth medals after rank 100 | `Rebirth` |

The selected tab changes correctly and each five-column rank grid has the expected 20 rank cards. The sixth page shows ten rebirth medal categories, each with a `0/10` counter. Preserve the numeric values, icons, card order and OK button.

## Source discovery: exact rank-name data

A read-only script decoded **`TGame/Config/DefaultRankData.ini`**, stored as F4 AES-ECB-encrypted zlib data with GBK-encoded text, in memory on the authorized desktop. The file is **3,124 bytes**, SHA-256 **`61a2a66f5d62605a78922b94867ce169c6c9bea18ffc07edc24aa9567267d57c`**. Its `UTGame.TGPlayerScoreData` section contains **201 RankDatas entries** (0 through 200), of which levels **1–100** match the first five rank chart pages and their Chinese names.

Example matches:

| Level | Confirmed original `RankName` | Proposed English |
| ---: | --- | --- |
| 1 | 新兵 | Recruit |
| 2 | 二等兵一级 | Private 2nd Class, Grade 1 |
| 20 | 下士一级 | Corporal, Grade 1 |
| 40 | 少尉一级 | Second Lieutenant, Grade 1 |
| 70 | 准将一级 | Brigadier General, Grade 1 |
| 90 | 一星元帅 | 1-Star Marshal |
| 95 | 一星元勋 | 1-Star Eminence **(terminology uncertain)** |
| 100 | 大统帅 | Grand Commander **(candidate)** |

The full [level-by-level candidate table](../ui-rank-levels-1-to-100-candidates-v117.json) includes both full English and shorter card text for all 100. **English terminology is not officially verified and has not been displayed in the game**, especially for `准士官长`, `元勋`, and the title for level 100. Source name matches are confirmed; proposed translations must be reviewed before installing.

**Scope caveat:** the rank catalog is a *shared source* and modifying `RankName` may affect profiles, rank rewards and other screens. Do not claim the chart reads live from this config until the runtime binding is tested. A later patch must use exact SHA-256 checks, preserve byte-for-byte original backups, verify F4 re-encoding and support restoration, and leave all non-name fields unchanged.

## Unfinished UI issues in the screenshots

- The rank modal's `Military Ranks` title (installed via v108) overlaps the underlying Character Info header, leaving the visible `Char... Military Ranks` collision. The title position needs UI-layer or layout work.
- A subtitle renders **`RANK RANK`**, whose literal exists at byte offset **1,732,421** in installed `TGUI_Movies_NewUI.upk`. Replacing with a meaningful short subtitle such as `Rank Overview` is a candidate, but verify exact field width.
- Tab 1 shows **`New recruit, no...`**, clipped by its width.
- Repeated Chinese developer placeholder **`一级页标`** appears across tab positions. Read-only UI movie scans locate the original string in `TGUI_Movies_NewUI.upk` at many places, not just one rank-tab instance.
- Several remaining tab fields render the literal **`undefined`**. This token is common across the broader UI, so *globally replacing the word `undefined` is unsafe*. Trace rank-tab population/Scaleform binding and give tabs six defined range/category names.
- The last tab, once selected, shows the placeholder **`一二三四`**. The proposed label is `Rebirth`.
- Rank card captions for levels 1–100 remain Chinese despite the translated chart title. The text is sourced or mirrored in the rank catalog; changing image file paths in `UI_TGAchievement.upk` is **not** a safe localization technique.
- The sixth-page rebirth explanation, beginning `After reaching level 100, the character can go to the Ambassador in the main city...`, is clipped at the right. Repair width or a concise text label after verifying the full source.
- The ten rebirth medal captions remain Chinese. Use the established exact ten-name v103 candidate glossary (Black Iron, Steel, Bronze, Silver, Gold, Platinum, Diamond, Supreme, Pinnacle and Armed Forces Grand Marshal), but confirm whether labels are rendered as text or baked into badge graphics.

## Read-only findings

On the **running** game client, the script `tools/legacy-installers/v117/nzqq_rank_source_and_tabs_v117.py` read the F4 rank catalog and scanned the two relevant UI movie UPKs and `TGameGfxUI.u` for the remaining placeholders. It confirmed 100 unique level names for 1–100 and candidate UI strings including `RANK RANK`, `一级页标`, `一二三四`, and many general-purpose occurrences of `undefined`. No original game assets or screenshots were committed.

Source validation only: `changed_game_files=0`. Local structured trace saved as `C:\Users\Admin\Downloads\NZQQ_v117_RankSourceAndTabs.json`.

## Follow-up

The user can keep the game open for the final **Armory hover-tooltip** screenshot. After that, prepare one combined, reversible future installer that targets the **already modified post-v108** UPK baselines, the appropriate encrypted text/catalog sources and verified UI bindings. Preserve v108/v111/v112 backups. This is an **audit and translation candidate set**, not an installer.
