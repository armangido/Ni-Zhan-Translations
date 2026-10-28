# v138 — exact menu data source trace and Friends Settings heading fit

**Status: offline source audit + two SHA-verified candidates; NOT installed.** Based on the installed/partially QA-passed v137 branch [PR #42](https://github.com/armangido/Ni-Zhan-Translations/pull/42). The game was running during this investigation. All game files and existing backups remain unchanged.

## v137 screenshot findings preserved

Five user screenshots show **PASS** for full bottom-left `Members`, Friends level-100/nickname separation, `Act.` and `View`, main Friends footer and most Friends → Setup checkbox/radio captions. **FAIL** for all six Prep tabs and Armory → Gifts two Chinese labels; Friends `Mk` still visibly clips to `M`, Settings main heading clips to `Friend` and `Messages` clips to `Message`. No checkboxes/radios click/save screenshots or Rank Chart regression screenshots were provided.

## Native UI routing: Prep and Armory are separate controllers

Read-only decoded UTF-16 UnrealScript source embedded in `TGameGfxUI_New.u` identifies:

- `InSystem_ResearchRoom` / **Prep** → `GfxMovie_TalentRoom_New` (`GfxMovie_TalentRoom_New.uc`).
- `InSystem_AvatarRoom` / **Armory/Gifts** → `GfxMovie_AvatarRoom_New` (`GfxMovie_AvatarRoom_New.uc`).
- Both call `TGUI_MenuHelp.InitMenuData(..., UISystemType)`, which selects **`ResearchMainMenuList`** or **`AvatarMainMenuList`** (config(UI)). `DealInitMenuData` reads each `ShopClassify.Name` into `ItemObj.SetString("MainName", ...)` and submenu names into `SubName_*` fields, leaving type/selection IDs separate.

This is a concrete runtime data-production path. The v134-v137 P-code patch that injected six Prep captions and Gifts translations into one `AvatarRoom` GFX did not change either pictured screen and should **not be blindly repeated**. Two installed packages (`TGUI_Movies_NewUI.upk` and legacy `TGUI_Movies.upk`) contain separate `AvatarRoom` GFX, plus other `RightTag` menus; runtime choice of any single movie was not independently established. **Do not patch all movies**.

## Decrypted and re-encoded DefaultUI.ini — exact five-entry candidate

The installed `TGame/Config/DefaultUI.ini` is F4-prefixed, AES-ECB encrypted, with a little-endian uncompressed length followed by a zlib level-6 stream and zero padding. The decryption, GB18030 decode and **byte-identical re-encryption of the original source** were verified before staging.

- Installed file: **89,844 bytes**, SHA-256 `8cfe99cf6c07b9c9a6174672b07c61e2ccd56d84f758568bf20d2879eb76f8d8`.
- `[TGameGfxUI_New.TGUI_MenuHelp]` at source line 3182 contains six `ResearchMainMenuList` entries. The first five exactly match the Chinese Prep tabs shown in the user's screenshots:
  - **Type 8:** 猎场 → `Hunt`
  - **Type 9:** 塔防 → `Tower`
  - **Type 11:** 钢铁战士 → `Steel`
  - **Type 3:** 技能 → `Skill`
  - **Type 13:** 变异 → `Mut.`
- **Type 12** in the installed config is `杀戮` (**Slaughter**), **not** the pictured `宠物觉醒` (Pet Awakening). Therefore the *testable* candidate deliberately leaves Type 12 unchanged; its actual live caption source remains unresolved. A separate six-entry prototype was generated locally but **rejected for the release scope** to avoid mislabeling Slaughter.
- The same installed config's `AvatarMainMenuList` **already says** `Name="Gifts", SecondClassifyArray=((Type=0,Name="Received"),(Type=1,Name="Sent"))`. Thus those config lines **cannot explain** the screenshot's Chinese Gifts tabs. A different runtime source or override remains active.
- Read-only native UTF16 search found adjacent FStrings `收到的礼物` and `发送的礼物` inside installed `UTGame.u` at offsets **14,856,542** and **14,856,558**, respectively (both stored with `-6` character counts), and an occurrence of `收到的礼物` in `TGameGfxUI.u` at offset **1,860,818**. They are **source candidates only**, not verified runtime setters. The earlier six-label `UTGame.u` native patch was ineffective for Prep and is a warning against assuming serialized literals control the display.

**Offline five-entry test candidate:** `C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection\DefaultUI_v138_FIRST_FIVE_PREP_TABS_OFFLINE.ini`, **89,844 bytes**, SHA-256 **`919944ad07abdc623d72ae4bf9c70db5cf1c2774a9f2110ccd345ed61da2d0d7`**. Independent decrypt/compare confirmed **exactly five modified GB18030 configuration lines: 3204–3208**; Type 12, Gifts, every other menu entry and decoded config line are unchanged. The candidate round-trips through the game's F4/AES/zlib envelope. **Not installed; runtime behavior unknown.**

## Friends Settings: two static text fields, 22-byte fix

The screenshot's truncation is explained by two static text fields (`DefineEditTextTag`) in `GeneralPlayerList`, both marked `wordWrap=true`, `multiline=true` and not auto-sized:

- **ID 528**, existing `Friend Settings   ` (18 bytes), displays only `Friend` → proposed compact `Setup` padded to the original fixed byte length.
- **ID 526**, existing `Messages    ` (12 bytes), displays `Message` → proposed `Alerts` padded to original length.
- **ID 527** `Requests` remains unchanged because it already fits.

A SHA-guarded local GFX candidate changes **exactly 22 bytes** across those two original static captions. New GFX SHA `1856d11b1c01cecc6b81fbbf3ebb215344f44df763f8577f28f7d5817a4b1db9`; old installed v137 GFX SHA `d59d3160156fd8046e98bed3e18ff804da3d6ec0988f81f42de16a116c9bfc40`. Both remain **385,448 bytes**. FFDec parsed the candidate; independent XML comparison verified **18,081 nodes** before/after and **only two `DefineEditTextTag.initialText` changes**. All other Friends actions, the working Members button, checkbox/radio logic, row text and `Mk` (still needing a separate fit fix) remain byte-identical.

**Full-size Friends-only offline UPK clone:** `C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection\TGUI_Movies_NewUI_v138_FRIENDS_HEADER_FIT_OFFLINE_CANDIDATE.upk`, **203,473,453 bytes**, SHA-256 **`c80c70a60f6db8bf3390ab01e61f758aa5f5897b63c4e77cd02494c2af133b96`**; from installed v137 SHA `b4b615b0374d7048675d9767a2f6c24690fabd42208fff6030f2f5197f9b2120`. Independent verification proved only 22 bytes at the two fixed Friends caption offsets differ; the v130 Rank Chart GFX is unchanged.

## Safety and next steps

**NO v138 install or restore, no game backup mutation, and no changed installed files.** The v137 working UI and v132 backup are preserved. Do not install an unproven Gifts or Pet Awakening patch on the running game.

1. Trace whether the **five** config entries are read from the installed `DefaultUI.ini` during Prep rendering or overridden by another config/profile; use an explicitly approved closed-game single-config test only after SHA guards and backup/restore are prepared.
2. Identify the actual live source of the sixth Pet Awakening label and two Gifts subtabs before building a native/Flash patch. The Gifts entries in `DefaultUI.ini` are already English.
3. Prepare an approval-gated two-file installer (UI UPK + config) or separate tightly scoped tests, including independent backups of **both** originals; ensure all game/launcher processes are closed. No installer has been executed in v138.
4. Validate rendered `Setup`/`Alerts`, five Prep tab labels and navigation in TGame; check Gifts/Pet separately, Mk clipping and Rank Chart/Skills regressions. If any serious regression, close the game and use a verified rollback.

This PR contains only scripts and audit data, no proprietary extracted UI/config binaries or screenshots. **Status: source verified, candidate offline only, live visual QA pending.**


## Guarded two-file v138 installer prepared — read-only preflight PASS

Following the source audit, an **opt-in** guarded installer was created locally and committed as `tools/v138/nzqq_v138_install_restore_guarded.py`:

- `--preflight`: entirely read-only, confirms installed v137 UI SHA `b4b615b0374d7048675d9767a2f6c24690fabd42208fff6030f2f5197f9b2120`, original DefaultUI.ini SHA `8cfe99cf6c07b9c9a6174672b07c61e2ccd56d84f758568bf20d2879eb76f8d8`, exact two staged candidates and unchanged native/rank files. It independently verifies the sole two-caption UI GFX patch region.
- `--install --user-approved-install`: **not executed**. Only after the user explicitly approves this v138 experimental test and TGame/WeGame are closed, it creates a **new dedicated backup of both files** in `C:\Users\Admin\Downloads\NZQQ_v138_Backups`, SHA-verifies both, then installs the full UI UPK and DefaultUI.ini as separate guarded replacements; attempts rollback of any already-changed file if the second replacement fails. The two-file transaction is not globally atomic.
- `--restore`: **not executed**. Requires game/launcher closed and exact installed candidate/backup hashes to restore **both** previous v137 UI and original config.
- Correctly labels manifest `version=138` (avoids the inherited manifest label mistake from v137). Does not modify `UTGame.u`, the rank catalog or any older backup.

The script compiled and **read-only `--preflight` passed** with source and candidate files exactly matching expected hashes. No v138 backup or manifest was created, and **the installed game remains v137**. TGame/WeGame were closed at the latest read-only scan, but game-closed status **does not constitute installation approval**. Do not run `--install` as a negative test.

**Experimental uncertainty remains:** the first five `ResearchMainMenuList` lines are a strong source candidate but **not yet proven live** by an approved TGame test; Pet Awakening (source says Slaughter), Gifts (config already English), and cropped `Mk` are explicitly **out of scope** for this first v138 test.


## User custom UTGame.u compatibility and completed installation (2026-10-29)

The user ran the first v138 `--preflight` manually, which correctly **stopped before any installation**: the installed `UTGame.u` no longer matched the v132 native baseline. The user disclosed having separately installed something in `UTGame.u`. A read-only file audit established:

- Installed custom `UTGame.u`: **103,963,014 bytes**, SHA-256 **`313ad7e65ee871f177d74efb63de360775a4b049025fd26205d15b0dfb2535a1`**.
- The prior v132 candidate was the same size, SHA `9ec4dcdf75e45bb4efeb4f0838ae9ff7fa6c2bef6a0a3759d2780e7f0401cb5a`.
- An independent numpy bytewise comparison found **exactly 16 differing bytes**, restricted to offsets **16,131,152–16,131,169**, all within a same-length 18-character string field: `GBA_UpVideoSetting` → `ShowCommandlet    ` (four trailing spaces). The entire remainder of the ~104 MB binary is identical to the v132 candidate.
- **No attempt was made to revert, overwrite, or reinterpret this separately installed custom patch.** The installer guard was updated to require precisely the custom SHA above, and to save a separate verified snapshot before applying v138. It checks the custom native file again after installation and on restore. An unauthorized further native change will fail future preflight.

The corrected installer was tested in read-only `--preflight` and returned `CUSTOM_UTGAME_PINNED_AND_WILL_NOT_BE_MODIFIED`, `V138_PREFLIGHT_SHA_PASS_CONFIG_PLUS_FRIENDS_UI`, and `READ_ONLY_NO_FILE_WRITES`. With the user's already-explicit instruction **"ok do it"**, the game and launcher were reconfirmed closed, and the guarded `--install --user-approved-install` completed with **exit code 0**. Its log confirmed independent backups of **all three** files and the installation of **only the two intended** files:

`NEW_CUSTOM_UTGAME_BACKUP_VERIFIED_NO_NATIVE_GAME_WRITE`, `NEW_BACKUP_VERIFIED ui`, `NEW_BACKUP_VERIFIED config`, `V138_INSTALLED_TWO_FILES_AND_VERIFIED_VISUAL_QA_PENDING`.

A separate post-install verification script then read all files independently:

| File / status | SHA-256 | Verified bytes |
| --- | --- | ---: |
| **Installed v138 UI UPK** `TGUI_Movies_NewUI.upk` | `c80c70a60f6db8bf3390ab01e61f758aa5f5897b63c4e77cd02494c2af133b96` | 203,473,453 |
| **v137 UI backup** `NZQQ_v138_Backups/TGUI_Movies_NewUI_pre_v138.upk` | `b4b615b0374d7048675d9767a2f6c24690fabd42208fff6030f2f5197f9b2120` | 203,473,453 |
| **Installed v138 `DefaultUI.ini`** | `919944ad07abdc623d72ae4bf9c70db5cf1c2774a9f2110ccd345ed61da2d0d7` | 89,844 |
| **Original config backup** `NZQQ_v138_Backups/DefaultUI_pre_v138.ini` | `8cfe99cf6c07b9c9a6174672b07c61e2ccd56d84f758568bf20d2879eb76f8d8` | 89,844 |
| **Installed custom `UTGame.u` (untouched)** | `313ad7e65ee871f177d74efb63de360775a4b049025fd26205d15b0dfb2535a1` | 103,963,014 |
| **Custom native backup** `NZQQ_v138_Backups/UTGame_custom_pre_v138.u` | Same `313ad7e6…2535a1` | 103,963,014 |
| **Unchanged rank catalog** `DefaultRankData.ini` | `4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa` | 3,108 |

`NZQQ_v138_Backups/v138_install_manifest.json` independently verified as `version=138`, `state=installed_pre_visual_QA`. No TGame/WeGame process was running at the end of the post-install check. Updated installer source is committed in this PR; the installed user-custom native bytes are **not** committed.

**Current state: v138 installed and checksum-verified; live rendering/behavior is pending user screenshots.** Test the **five** Prep tab labels (Hunt, Tower, Steel, Skill, Mut.) and the two shortened Friends → Setup headers (Setup, Alerts). The **sixth Prep Pet Awakening tab**, the **two Gifts tabs** and **Friends `Mk` heading** were not modified in this release and may still need fixing. All earlier v137 Members/Friends improvements, v130 Rank Chart GFX and rank catalog should be regression checked. `--restore` requires closed TGame/WeGame and restores the previous v137 UI UPK and original config **without touching custom UTGame.u**. Keep the PR draft until screenshots.
