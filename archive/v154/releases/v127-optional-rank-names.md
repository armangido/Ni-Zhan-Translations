# v127 — Optional guarded English names for ranks 1–100

**State:** source-verified, installer prepared, **not installed in the game**. This is a translation candidate with reversible backup, not a demonstrated in-game improvement.

## Scope

The previous v117 inventory and the newer v126 screenshot cover the six Military Rank Chart pages. The actual installed rank source `TGame/Config/DefaultRankData.ini` was rechecked: **3,124 encrypted bytes**, SHA-256 **`61a2a66f5d62605a78922b94867ce169c6c9bea18ffc07edc24aa9567267d57c`**. Its decoded GBK text contains **201 `RankDatas` records**, levels 0–200. Levels **1–100** are the first five pages.

The [optional v127 installer](../../tools/legacy-installers/v127/nzqq_rank_names_optional_v127.py) replaces **exactly 100 `RankName` values** with English names from the v117 translation candidate table. Its [bundled 100-name mapping](../../tools/legacy-installers/v127/nzqq_v127_rank_short_names.json) is also available as a [reviewable translation list](../ui-rank-name-short-mapping-v127.json). Minor fit adjustments make the labels **ASCII-only, 6–16 characters**, including replacing a potential unsupported star glyph with `-Star` and shortening `Sgt. Maj.` to `SgtMaj` where required. Examples:

| Level | Original Chinese | Proposed label |
| ---: | --- | --- |
| 1 | 新兵 | `Recruit` |
| 2 | 二等兵一级 | `Pvt. 2nd I` |
| 10 | 初阶军士长一级 | `Jr. SgtMaj I` |
| 20 | 下士一级 | `Cpl. I` |
| 40 | 少尉一级 | `2nd Lt. I` |
| 70 | 准将一级 | `Brig. Gen. I` |
| 90 | 一星元帅 | `1-Star Marshal` |
| 95 | 一星元勋 | `1-Star Eminence` (**provisional terminology**) |
| 100 | 大统帅 | `Commander` (**provisional terminology**) |

**No official terminology approval is implied.** `准士官长`, `元勋`, and the level-100 title remain candidates. The 100 names are intentionally short display aliases rather than full ceremonial titles. As `RankName` is a **shared catalog field**, these translations may appear in Character Information, profiles, rank rewards, and other game UI — not only Military Rank Chart. Any additional clipping requires later layout work.

## In-place safety constraints

- The installer requires the **exact original rank catalogue hash and size**; it refuses updates or unknown client variants.
- It decrypts the F4 AES/zlib source **in memory**, verifies exactly **201 records with levels 0–200**, validates each original Chinese name against its expected level, and replaces only the value inside `RankName` at levels 1–100.
- It proves non-name fields remain byte-identical by reversing all 100 substitutions in memory and comparing with the original decompressed text.
- The candidate mapping is additionally validated for 100 unique level IDs and 16-character ASCII maximum. The resulting encrypted file is decrypted and compared again before writing.
- During `--apply`, the entire original encrypted file is backed up outside `TGame` to `NZQQ_v127_Backups`, with a manifest and SHA-256 verification. Replacements are atomic.
- `TGame.exe` **must be closed** for `--apply` or `--restore`. Restoration checks the original backup and rejects unrelated modifications.
- No v108/v111/v112/v119/v120 or uninstalled v122 files are changed by this candidate.

## Verification

The real installed file passed read-only `--scan` after v119/v120, with the expected encrypted output SHA-256 **`4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa`**. **No installed game file was changed.**

All **nine synthetic-only tests** passed: 100 exact field changes and preserved non-name data, no-write scan, apply/restore/reapply, unknown source hash rejection, wrong source rank name, missing mapping level, active-process refusal, corrupted backup refusal, and unrelated file-edit refusal.

## Usage

All files are available on the user's authorized Windows PC under `C:\Users\Admin\Downloads`. The default action is read-only:

~~~powershell
python "C:\Users\Admin\Downloads\nzqq_rank_names_optional_v127.py" --scan
~~~

**Do not apply yet while the game is running.** For the next game-closed single-batch install, use the combined launcher when available, or run the optional patch individually:

~~~powershell
python "C:\Users\Admin\Downloads\nzqq_rank_names_optional_v127.py" --apply
~~~

To restore v127 (after fully closing the game):

~~~powershell
python "C:\Users\Admin\Downloads\nzqq_rank_names_optional_v127.py" --restore
~~~

Keep the entire backup directory. The [Windows CMD launcher](../../tools/legacy-installers/v127/Run_NZQQ_v127.cmd) offers Scan, Apply, and Restore.

## Separate, unresolved rank-chart UI defects

**This patch does NOT fix** `RankInfo` spacing, title overlap with `Char. Info`, truncated first tab, or the five `undefined` tabs. The compiled NewUI/old UI movies contain the rank-chart-specific ActionScript constant table `PageBtnOne`–`PageBtnSix` followed by `RankClass`, `ShowRankList`, and six Chinese category literals (`新兵`, `士官`, `尉官`, `校官`, `将官`, `高阶元帅`). On the current post-v119 `TGUI_Movies_NewUI.upk`, these string constants occur near offsets **1,726,518–1,726,553**, and in the older `TGUI_Movies.upk` near **1,539,900**. Their coexistence with the visible `undefined` text does **not** establish the active tab data binding; no binary replacement is attempted until that can be proven.

The v122 Skills `Heroine (Std.)` item-name fix is also prepared but unapplied. For one game-login test, install v122 and v127 together only after closing the game and inspecting their `--scan` results.

**No proprietary game binaries or screenshots were committed.**