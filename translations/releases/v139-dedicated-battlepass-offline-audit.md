# v139 — Dedicated Battle Pass menu and reward UI captions, offline-staged

**State: exact-size offline candidates built; independent XML and full-package validation passed; installer read-only preflight passed; NOT installed or visually approved.**

This follows v138 [PR #43](https://github.com/armangido/Ni-Zhan-Translations/pull/43). The user supplied four post-v138 screenshots: **Friends Settings `Setup` and `Alerts` now fit**, and previous Members/Friends fixes remain; **all six Prep tabs remain Chinese** despite the v138 five-entry `DefaultUI.ini` config patch. The last screenshot shows the separate **Pass/Battle Pass section** with Chinese navigation, buttons and reward lanes. No new screenshot proves rank/skills regression behavior.

## Critical discovery: separate BattlePass UPK (not general NewUI)

The installed `TGame/CookedPC/UI` contains **`TGUI_Movies_NewUI_BattlePass.upk`**, separately from `TGUI_Movies_NewUI.upk`. The dedicated Pass package is **8,443,578 bytes**, SHA-256 **`d583a10b48c13056548e51017c36faa3ad2ece73d8ee210e3ec2086ff1e9d35b`**, and contains **seven embedded GFX movies**. Three movies contain the exact caption constructor/static text sources pictured:

| GFX absolute UPK offset | Fixed GFX size | Source SHA-256 | v139 candidate SHA-256 | Intended source |
| --- | ---: | --- | --- | --- |
| 592,353 | 42,830 | `d393e8dc27b2276f6b11579bc11d28c00ce64a9399d440f400ef36bcd7c9b1f5` | `1d7e5762e2b668c65f18d61fbd32f62db624ef46ad35d323b8d02f1c556b99d1` | `BattlePassTabBtn` constructors: Pass / Tasks / Rankings |
| 396,031 | 195,741 | `ca597504aabcfca92c50e4ff1150480d6768e7e89644066585ebe493e084dae6` | `ef816f8794eda4e170fde6ab2a98a013595a08bfab445c897362783e80698f00` | Main rewards: Buy Levels / Claim All |
| 635,662 | 142,594 | `569a84872ade4b543ccd0788fd994a31eb9ee2abf5b063f90b227918e0483dab` | `b1780a1b96bd7b15878c90fedc6e29bec2d78a7ea7bab2549320732dc388617c` | Reward track text and task-page buttons |

Each movie's source ActionScript was identified with FFDec; the **three main tabs** come from `BattlePassTabBtn` / `BattlePassTabBtnWithRedPoint` `labelID` constructor assignments, not vague text scans. The main reward buttons are specific `ButtonBuyLevel` and `ButtonDrawAll` constructors; the reward track text corresponds to static edit fields IDs 110, 113, and 116. Additional task tabs are `ButtonSubmenu1` constructors. The main reward page also duplicates Buy Levels as two static edit text fields (IDs 162 and 163); both are patched to avoid visual fallbacks.

## Exact caption scope (14 source sites)

All GFX replacement strings are UTF-8 **exactly the same byte length** as their original Chinese strings, with trailing ASCII spaces when needed. There is no restructuring, reflow, repacking, font change, click-action deletion or change to reward IDs / amounts.

| Original source | Proposed displayed text | Number of patched source sites |
| --- | --- | ---: |
| `战令` | **Pass** | 1 |
| `任务` | **Tasks** | 1 |
| `排行榜` | **Ranks** | 1 |
| `购买等级` | **Buy Levels** | 4 (1 action + 2 static in reward movie; 1 action in task movie) |
| `一键领取` | **Claim All** | 2 |
| `猎场` | **Hunt** | 1 |
| `塔防` | **Tower** | 1 |
| `非PVE` | **NonPVE** | 1 |
| `赛季任务` | **Season Tasks** | 1 |
| `每周任务` | **Weekly Tasks** | 1 |

`tools/v139/nzqq_stage_pass_captions_v139.py` pins the exact source package hash, each embedded GFX hash, each replacement absolute-within-GFX offset, the literal Chinese source, its size and the owning XML action/static field.

**Explicit omissions:** The screenshot's separate vertical `免费` (Free) decoration is **not yet proven as an independent text field**; the only matches in the targeted reward movie were inside test-data reward-name strings, which were intentionally not patched. Do **not** globally replace `免费` or alter test-data reward descriptions. Some top-of-screen icons, event banner artwork and other unrelated Chinese promotional text are also outside scope. Runtime overrides remain possible until QA.

## Separate encrypted configuration: Final Reward

`TGame/Config/DefaultBattlePassSystem.ini` is a **1,268-byte** encrypted F4 / AES-ECB / zlib / GB18030 file, original SHA-256 **`9bbc54b99727685799fa5b95b17952198ce2dae1fbf09beda1cfa8b1f8b2311a`**. Its `[TGameGfxUI.GfxMovie_BattlePassReward]` section contains `GrandPriceOptionTitle="终极奖励"`. An offline, independently verified candidate changes **only decoded line 66** to `GrandPriceOptionTitle="Final Reward"`. The original decrypt/re-encrypt roundtrip was byte-identical, and the candidate also decrypts correctly. All mission descriptions, pass unlock item IDs, task rules and remaining configuration lines are unchanged.

Offline candidate `DefaultBattlePassSystem_v139_FINAL_REWARD_OFFLINE.ini` is **1,268 bytes**, SHA **`a84541bfb7dff1c92961b412d120ee013e21d98f55a4b39ac3dc8ef15c59dfc1`**. Its actual rendering remains to be checked; the v138 Prep config failure is a reason not to claim success from configuration source alone.

## Independent structural verification

`tools/v139/nzqq_verify_pass_v139.py` passed all checks from the installed original and staged outputs:

- Full dedicated Pass UPK **8,443,578 bytes before and after**, staged SHA **`80812fb0bd2a6ee8766ed44e47b1d23413bdea3e70dad6fbe1489a78f01f10a7`**. **Exactly 132 binary bytes differ**, all within the 14 explicitly scoped caption ranges inside the three GFX movies. The other four embedded GFX, all package metadata and every byte outside the intended ranges are unchanged.
- FFDec parsed XML for **all three modified GFX movies**, preserving **1,898 / 10,582 / 9,859** XML nodes. Changed XML records are exactly **3 `CLIPACTIONRECORD`** (tab constructors), **2 `CLIPACTIONRECORD` + 2 `DefineEditTextTag`** (reward page), and **4 `CLIPACTIONRECORD` + 3 `DefineEditTextTag`** (task page). All action byte lengths are preserved.
- Encrypted `DefaultBattlePassSystem.ini` candidate changes **exactly one decoded line**, and both source and candidate file sizes/hash checks pass.
- Independently confirmed installed v138 `TGUI_Movies_NewUI.upk` SHA **`c80c70a60f6db8bf3390ab01e61f758aa5f5897b63c4e77cd02494c2af133b96`** and custom `UTGame.u` SHA **`313ad7e65ee871f177d74efb63de360775a4b049025fd26205d15b0dfb2535a1`** remain unchanged.

**Offline package path:** `C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection\TGUI_Movies_NewUI_BattlePass_v139_OFFLINE_CANDIDATE.upk`.

## Approval-gated installer prepared, not run

`tools/v139/nzqq_v139_pass_install_restore_guarded.py` syntax checks and **read-only `--preflight` passed**, invoking the independent XML/source comparison. It will install **only the separate dedicated BattlePass UPK** and **the separate BattlePass config file** when the user explicitly authorizes a future test **and** TGame/WeGame are closed; it requires `--install --user-approved-install`. It creates a **new** `C:\Users\Admin\Downloads\NZQQ_v139_Backups` holding exact original backups and a v139 manifest, SHA-checks both pre/post and offers closed-game `--restore`. On partial failure it attempts recovery of whichever of these two files changed. This is a per-file, not fully atomic two-file transaction.

The installer *also* pins without changing these current installed artifacts: **v138 main NewUI UPK**, **v138 DefaultUI.ini**, the user's **custom `UTGame.u`** and the **v127 English rank catalog**. Older v108–v138 backups remain intact.

**No v139 install, restore, backup, manifest, or game-path write was performed.** TGame was observed running during source audit. Do not interpret read-only preflight as approval to install.

### Requested live QA when the user later closes game and approves

Check Pass main tabs **Pass / Tasks / Ranks**, reward controls **Buy Levels / Claim All**, **Hunt / Tower / NonPVE** track labels, task-page **Season Tasks / Weekly Tasks**, and the **Final Reward** heading. Test navigation, claiming/reward selections without performing unintended purchases, and whether the unpatched **Free** lane remains Chinese. Confirm previous **v138 Friends Setup `Setup` and `Alerts`**, Members, Friends row and v130 Rank Chart unchanged. **Prep six Chinese tabs remain unresolved and should not be represented as fixed by v139.**

**Release status: offline source/structural QA passed; uninstalled, pending in-game screenshot QA.**


## 2026-10-29 — user-approved v139 installation and independent verification

User explicitly approved the v139 install with "do it." A live device check showed both **TGame and WeGame closed**. The local guarded installer's `--preflight` completed with exit 0 and reported `V139_PASS_PREFLIGHT_OK_TWO_ONLY_FILES_ALL_OTHER_GAME_ASSETS_PINNED`. The install was then executed with `--install --user-approved-install`, which completed **exit code 0**, reported:

- `NEW_BACKUP_VERIFIED BattlePass UPK`
- `NEW_BACKUP_VERIFIED BattlePass config`
- `V139_INSTALLED_TWO_PASS_FILES_WITH_VERIFIED_BACKUPS_VISUAL_QA_PENDING`

A completely separate post-install verifier `tools/v139/nzqq_v139_verify_post_install_independent.py` confirmed each installed package, backup, and protected file against a pinned exact SHA-256:

| Artifact | Expected/observed SHA-256 | Bytes |
| --- | --- | ---: |
| Installed `TGUI_Movies_NewUI_BattlePass.upk` | `80812fb0bd2a6ee8766ed44e47b1d23413bdea3e70dad6fbe1489a78f01f10a7` | 8,443,578 |
| `NZQQ_v139_Backups/TGUI_Movies_NewUI_BattlePass_pre_v139.upk` | `d583a10b48c13056548e51017c36faa3ad2ece73d8ee210e3ec2086ff1e9d35b` | 8,443,578 |
| Installed `DefaultBattlePassSystem.ini` | `a84541bfb7dff1c92961b412d120ee013e21d98f55a4b39ac3dc8ef15c59dfc1` | 1,268 |
| `NZQQ_v139_Backups/DefaultBattlePassSystem_pre_v139.ini` | `9bbc54b99727685799fa5b95b17952198ce2dae1fbf09beda1cfa8b1f8b2311a` | 1,268 |
| Preserved installed v138 main NewUI UPK | `c80c70a60f6db8bf3390ab01e61f758aa5f5897b63c4e77cd02494c2af133b96` | 203,473,453 |
| Preserved installed v138 DefaultUI.ini | `919944ad07abdc623d72ae4bf9c70db5cf1c2774a9f2110ccd345ed61da2d0d7` | 89,844 |
| Preserved user-custom `UTGame.u` | `313ad7e65ee871f177d74efb63de360775a4b049025fd26205d15b0dfb2535a1` | 103,963,014 |
| Preserved rank catalog `DefaultRankData.ini` | `4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa` | 3,108 |

The new `NZQQ_v139_Backups/v139_install_manifest.json` independently verified `version=139`, `state=installed_pre_visual_QA`, exactly two changed-file entries and the pinned custom native hash. No TGame/WeGame processes were running at the end of verification.

**Current v139 state: INSTALLED, checksums/backup integrity verified, visual in-game QA NOT YET PERFORMED.** Keep PR Draft until screenshots verify Pass/Tasks/Ranks, Buy Levels, Claim All, Hunt/Tower/NonPVE, task submenu and Final Reward text without visual regression. Free lane remains out of patch scope; the six Prep tabs still showed Chinese in the last post-v138 screenshot. Rollback uses the guarded v139 installer `--restore` with TGame/WeGame closed and restores **only the two Battle Pass files** from verified backups; preserves v138 and custom UTGame unchanged.
