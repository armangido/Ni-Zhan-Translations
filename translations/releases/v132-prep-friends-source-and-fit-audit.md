# v132 — Prep tab localization and Friends panel overflow: screenshot/source audit

**Status:** live screenshot defects confirmed; active resource ownership and Friends ActionScript geometry proved; **read-only source investigation only**. No installed file was modified. v131's rebirth translation is intentionally **deferred** at the user's request. Preserve v130's fixed six rank tabs, v127 names 1–100, v122 Skills Heroine, and all existing backups.

## User screenshot observations (2026-10-28)

### Prep / Talent and Skills panel (first screenshot)

The small mode/category tabs across the top of the right Prep panel remain Chinese:

| Rendered original | Meaning | Short English candidate **only** |
| --- | --- | --- |
| 猎场 | Hunting grounds / PvE | Hunt |
| 塔防 | Tower defense | Tower |
| 钢铁战士 | Steel Warrior | Steel |
| 技能 | Skills | Skills |
| 变异 | Mutation | Mutant |
| 宠物觉醒 | Pet awakening | Pet Awk. |

The six tabs are visually narrow. Do not replace them with full English phrases before measuring **the exact active tab controls and native binding paths**. Multiple skill-card captions (e.g. *Indestruc...*, *Fast Rel...*) are additionally cut off in the fixed-width cards. These are a **separate card label fit issue**; shorten only the confirmed affected skill labels or adjust their exact text fields, not every English skill globally.

### Friends popup (second screenshot)

The Friends window has multiple independent defects: clipped column headings (`Ran...`, `Player Na...`), headings crowded together (`Ma...Status`), a remaining Chinese affinity-like column `默契`, a clipped `Review` action, the clipped `Add Friend` footer, and footer buttons still Chinese (`附近玩家` and `设置`). The Friends list, navigation, buttons, status, and social functionality must remain intact.

## Active v130 package pinned and resources isolated

Source is the currently installed `TGame/CookedPC/UI/TGUI_Movies_NewUI.upk` (**203,473,453 bytes**, SHA-256 `6e47ff68253e54c3758619f7c2e7167f9b53acf03a7392dce09002720a457159`). Local-only read-only exports were validated at their exact GFX headers/lengths:

| GFX / identified UI | UPK byte offset | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| `AvatarRoom` / Prep character and talent UI | 2,079,164 | 889,253 | `896fe58f8b09950709c8cd067bbd186c0054f3414685a95e7ae5bb635e5fb272` |
| `GeneralPlayerList` / Friends panel | 9,858,862 | 385,448 | `1c05f4a5493e97826007050d2e1767ad36d6d2ad618f316c70c30080e2b11177` |
| Additional game-mode/tab movie — ownership **not** established | 41,361,720 | 363,136 | `978bfef56756378767bad1b089f592ec69f20a6e57f33dc4bac2b54288ed95c9` |

Only the already-approved FFDec 26.3.0 tool was used. Exports and decompiled AS2 scripts are kept in `C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection`, **not** in this repository.

The Prep `AvatarRoom` `frame_1/DoAction.as` owns the `Talent_mc` component (imported/placed sprite **2323**). Its dynamic/native bindings are not yet narrowed down to the **six top category captions**. The steel-warrior Chinese literal in the same movie at UPK offset **2,606,857** is actually part of a longer descriptive line about earning growth points *in Steel Warrior mode*, and is **not** proof of a tab label setter. Do not patch this unrelated tooltip. The third resource contains static `Pet Awakening` / `Tower Defense` text controls, but those are not yet proven to be the exact six screenshot tabs. Strings also occur in other movies and compiled UnrealScript; global replacement is unsafe.

## Friends window: source code and cause identified

The exact active window is the `GeneralPlayerList` root `frame_1/DoAction.as`. Its Friends popup is sprite **866**, with `FriendSystemMC` as sprite **750**. `DefineSprite_750` contains these **actual footer button instances**:

| Instance | X, Y in local sprite pixels | Existing `labelID` | Short candidate |
| --- | --- | --- | --- |
| `addFriendBtn` depth 52 | (-1, 389.1) | ` Add Friend ` | `Friend +` |
| `AddGroupBtn` depth 56 | (116, 389.1) | ` Add group  ` | `Group +` |
| `PlayedFriendBtn` depth 64 | (234, 389.1) | `附近玩家` | `Nearby` |
| `setData` depth 60 | (348, 389.1) | `设置` | `Options` or `Setup` |

The Friends resource contains a **76.2-pixel-wide, 18-pixel-font, `autoSize=false` text field** (character 864) whose initial caption is ` Add Friend `; this directly supports the observed clipping. Only exact named buttons/fields should be changed and fit-tested.

The Friends header is sprite **866**. Its original placement coordinates and the *root* Active Friends-list runtime dimensions are:

| Header | Original local X | Runtime width | Assigned label |
| --- | ---: | ---: | --- |
| `RankHeader` | -23 | 50 | ` Rank ` |
| `NameHeader` | 27 | 100 | `Player Name ` via `labelID` |
| `StateHeader` | 173 | 50 | ` Mark ` |
| `InteractionHeader` | 221.5 | 80 | `Status ` |
| `UnderStandHeader` | 317 | 115 | `默契` (rapport / bond) |
| `OperationHeader` | 380 | hidden in the shown view | control hidden |

The active Friends-list code explicitly sets **`PlayedFriend.StateHeader._x = 195`** while setting width **50**. Its range therefore becomes **195–245**; `InteractionHeader` starts at **221.5**, with width **80**. **The header areas overlap by 23.5px** before any translation/font effects, matching the `Ma...Status` screenshot. `Player Name` is too long for a header explicitly sized to 100px; the `Rank` header begins at negative X, and the rightmost affinity/bond header extends toward/outside the popup edge. The column labels and underlying list renderer positions require joint inspection to avoid misaligning headers, status icons, or action buttons.

The separate row renderer `__Packages/FriendTreeViewItemRendererSkinned.as` sets `this.RecruitBtn.label = "Review"` at line 281; the row button is clipped in the screenshot. Do not confuse its text width with the header button width or change its event behavior.

Possible compact Friends header labels: `Lv.`, `Name`, `Mk.`, `State`, `Bond`. This is a candidate for design/testing, **not** a completed patch. A label-only change may improve apparent collisions but cannot guarantee a sound header/body grid, given the confirmed 23.5px overlap. Need actual control bounds, renderer alignment and a client visual test.

## Release and safety gates

1. **Continue read-only tracing** of the exact six Prep tab setters in `AvatarRoom` / imported Talent control, including any native-supplied values. Check all six corresponding text-field widths and current body skill-label fit.
2. For Friends, source-test a compact label and geometry fix on a **local clone**, separately from the Prep patch. Keep button event IDs, the friend-data table, group functions, nearby players and settings actions unchanged.
3. If an eventual GFX edit is warranted, require complete **active v130 UPK SHA**, exact target embedded GFX hash, preservation of all unrelated GFX/UPK bytes, FFDec parse/decompile validation, a closed-game guard, separate v132 backup, rollback and client screenshots. Never apply a risky overwrite while `TGame.exe` is running.
4. **Do not touch v131 rebirth rank names**, v130 Rank Chart, v127 rank catalog or v122 item catalog in this v132 scope.

**Decision:** UI-specific source audit established; no binary patch or installer released yet. No private game binaries, user screenshots or decompiled proprietary scripts committed.


## Local-only v132 Friends label prototype (not installed)

Created `tools/v132/nzqq_friends_compact_labels_offline_prototype_v132.py` to replace **only** specific pinned AVM1 text strings in the Friends `GeneralPlayerList` GFX at exact expected byte lengths, preserving every other byte in that resource:

- Footer clip captions in sprite 750: `Friend +`, `Group +`, `Nearby`, `Setup` (padded with spaces to retain original byte lengths).
- Sprite 866 header clip captions: `Name`, `Bond`, `Lv.`.
- Root `GeneralPlayerList` assigned header values: `Lv.`, `Mk.`, `State`, `Bond`, `Action`.
- Sprite 943 row renderer's `Review` action caption becomes `View`, leaving click handlers and object names intact.

This is a **caption-only prototype**. Padding spaces are not guaranteed invisible in the Scaleform renderer and may still clip or shift centered text, so this is not yet an approved UI fix. The underlying runtime `PlayedFriend.StateHeader._x = 195` **remains unchanged**: the **23.5px header area overlap still exists**. No modal bounds, data-grid column widths, row positions, or main Prep tabs have been changed.

| Candidate verification | Result |
| --- | --- |
| Exact original source GFX | 385,448 bytes; SHA `1c05f4a5493e97826007050d2e1767ad36d6d2ad618f316c70c30080e2b11177` |
| Candidate local-only GFX | **385,448 bytes**; SHA `274708d69e8239de80434d6e9b08066bdfb8bbec8c29835f483a48150f27d8d0` |
| Binary changed bytes | **101**, all in specifically selected AVM1 action-record payloads |
| FFDec XML nodes before and after | **18,081 each** |
| XML differences | **11** `actionBytes` only: 1 root `DoActionTag`, 9 clip `CLIPACTIONRECORD`, 1 renderer `DoInitActionTag` |
| Other XML attributes, graphics and sprite placements | Byte-identical / unchanged |
| AS2 exports | 787 before, 787 after; **11** source texts changed as expected |
| Independent verifier | `tools/v132/nzqq_verify_friends_offline_prototype_v132.py`; PASS |
| Installed game files touched | **None** |
| UI live screenshot test | **Not performed for this prototype** |

Local-only output: `C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection\FriendsPanel_v132_COMPACT_LABELS_OFFLINE_CANDIDATE.gfx`. It is not embedded in a staged UPK and no installer or rollback script is prepared for v132. The running game is still at the installed v130 UI hash.

**Decision:** retain offline prototype for test discussion, *do not apply as a completed Friends layout fix*. Confirm compact strings render cleanly and then fix the header/row alignment using the same narrowly traced source rather than patching global `Friends` strings. Prep six tabs require an independently proved binding; pet/tower names in unrelated screens must not be substituted.


## v132 continuation: exact Prep navigation setter and a width-only Friends variant

### Prep category tabs: exact renderer source located

The active `AvatarRoom` root has a **`RightTag`** instance of exported sprite **2157**. Its frame-1 ActionScript `UpdateMainMenuName()` loops over `MainMenuNameArray` and writes `this.Menu1..MenuN.label = MainMenuNameArray[i]`. `AvatarRoom` calls this update through `RightTag.UpdateMainMenuName()`, and also calls the external `AvatarRoom:AS_NotifyLoaded` callback during initialization.

`RightTag.Menu1`–`Menu7` are all control sprite **1742**, with local X positions **-6, 70, 146, 222, 298, 374, 450** (76px pitch). Its edit-text state rectangles span X=-40..1579 or 1580 twips, approximately **81px wide**. This matches the narrow top-button presentation in the Prep screenshot. The built-in default array is *Armory-style English*: `Weapon`, `Role`, `Items`, `Crates`, `Favs`, `Gifts`, `Skin`; type IDs start `[1,2,3,15,11,5,18]`. The screenshot instead displays six **Chinese mode** labels, so its actual display values are **not** the static defaults. Runtime updates or a different mode configuration must replace these values; the precise native assignment and type-ID set are not yet recorded. It would be incorrect to hardcode `Menu1..Menu6` to Hunt/Tower/Steel/Skills/Mutant/Pet Awakening globally: that would also incorrectly rename unrelated Armory menus. A future fix should guard the *exact runtime source category values* or exact proved type configuration and preserve all navigation event handlers.

The RightTag's constants disclose relevant mode bindings, including `TalentBindType=8`, `ATDBindType=9`, `MechaSkillBindType=11`, `SkillBindType=3`, `MutationSkillBindType=13`, `PetAwakeBindType=18`. These are **binding identifiers**, not confirmation of the *actual screenshot array contents/order*. Source context gives a strong lead but no permission for a speculative type-index patch.

### Friends: narrow hitbox without moving row alignment

The exact friend-row `FriendTreeViewItemRendererSkinned` sprite positions its **`MarkIcon` at x=216.6** and status indicator at about x=277 (both in the renderer's own local coordinates; do not assume those are absolute overlay coordinates). This clarifies why the header's runtime X override of 195 might exist and why moving the Mark header left wholesale would risk misalignment. The first offline label-only candidate retained the 23.5px Mark/Status header *area* overlap.

A second **local-only** prototype changes only two guarded root AVM1 `int32(50)` constants—the `StateHeader._width != 50` check and `StateHeader.setSize(50,23)` call—to `26`. It preserves `StateHeader._x=195`, `InteractionHeader` geometry and every other GFX byte from the first prototype:

- Candidate: `FriendsPanel_v132_COMPACT_AND_HEADER_WIDTH_OFFLINE_CANDIDATE.gfx`, length **385,448 bytes** (unchanged).
- SHA-256 **`b592a41b460e15bbb5b93f740ed12836ad3cef79f84b417c14d4325423042f35`**.
- Exactly two additional changed binary bytes at GFX-relative offsets **115,237** and **115,258** compared with the label-only candidate.
- The header *bounding-box* intervals would be `Mark 195..221` and `Status 221.5..301.5`, eliminating the previous **23.5px overlap** while preserving their original X positions.
- FFDec successfully parsed and decompiled the second local GFX clone. No installed UPK, scripts, rank data or live game file was modified.

**Caveat:** A 26px button width may clip its internal `Mk.` caption, and internal header text fields have their own bounds. MarkIcon lives in a *separate row sprite coordinate system*, so visual alignment cannot be asserted solely from local X numbers. The geometry variant is **not an approved installer**. Runtime screenshot testing and independent structural checks remain the gate.

**Result:** exact Prep renderer found; source of *runtime* Chinese values unresolved. Two bounded Friends local prototypes exist; nothing installed. Protect the working v130 UI and the intentionally postponed v131 Rebirth branch.


## v132 continuation: complete six-caption native source in UTGame.u — offline staging complete

The subsequent read-only search across **160 installed Unreal `.u` packages (788 MiB)** resolved the sixth-tab uncertainty. The **full, screenshot-identical six-label array** is in `TGame/CookedPC/UTGame.u` (installed size **103,963,014 bytes**, SHA-256 `424caea554fee4683241da9229addea9ab93b796df065f29e4dddee5be601c9e`). It is a single serialized array with an exact **six-item count and 72-byte payload**:

| Native FString text offset | Original | Native signed length | Compact candidate | Equal-size ANSI length |
| ---: | --- | ---: | --- | ---: |
| 14,862,905 | 猎场 | -3 | `Hunt` | +6 bytes |
| 14,862,915 | 塔防 | -3 | `Tower` | +6 bytes |
| 14,862,925 | 钢铁战士 | -5 | `Steel` | +10 bytes |
| 14,862,939 | 技能 | -3 | `Skill` | +6 bytes |
| 14,862,949 | 变异 | -3 | `Mut.` | +6 bytes |
| 14,862,959 | 宠物觉醒 | -5 | `Pet Awk.` | +10 bytes |

`UTGame.u` groups these six labels in exactly the screenshot order, unlike an **older five-label menu table** in `TGameGfxUI_New.u`. That older table contains binding IDs 8/9/11/3/13, but **should not be modified**; doing so could affect an unrelated menu or duplicate the translations. The six-entry `UTGame.u` array is the strongest source candidate. **Static source matching still does not prove the runtime will consume the patched strings**, so an actual game test is required.

### Native copy: 61-byte change, same package length

The source-guarded script `tools/v132/nzqq_prep_six_tabs_native_offline_prototype_v132.py` builds a **separate local-only** copy of `UTGame.u`. It converts only six serialized UTF-16 `FString` values (negative signed count) to padded, ASCII-only `FString` values (positive signed count) **without changing the serialized byte length of any field**. This is the standard count-sign convention of Unreal's serialized strings; padding is included *inside* the same-size value and may affect text centering. The sequence count remains **6** and serialized array payload remains **72 bytes**. The original English names shown above are the display value after stripping the padding.

- **Original `UTGame.u`:** 103,963,014 bytes, SHA-256 `424caea554fee4683241da9229addea9ab93b796df065f29e4dddee5be601c9e`.
- **Local-only native candidate:** 103,963,014 bytes, SHA-256 `9ec4dcdf75e45bb4efeb4f0838ae9ff7fa6c2bef6a0a3759d2780e7f0401cb5a`.
- **Exactly 61 binary bytes change**, all inside the six-string serialized array (source offsets 14,862,897–14,862,968); the entire preceding and following package bytes are identical.
- Independent tool `tools/v132/nzqq_verify_prep_six_tabs_native_v132.py` **passed**. It separately decodes all six source UTF-16 fields and all six candidate ASCII fields, confirms six-item count/72-byte payload and full package size/hash, and checks that the installed v130 UI UPK and v127 rank catalog hashes remain unchanged.
- The candidate is stored **outside the game** at `C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection\UTGame_v132_SIX_PREP_TABS_OFFLINE_CANDIDATE.u`. **No native game file is installed or changed.**

The earlier five-label offline `TGameGfxUI_New.u` experiment is not the intended installation artifact; the complete `UTGame.u` six-label candidate supersedes it. Changing a native Unreal package must be regarded as higher risk than modifying an embedded Flash caption. A valid offline `FString` parser/byte-diff test does **not** guarantee the Unreal package loader accepts the ANSI conversion or that the UI renders every padded label correctly.

### Friends full UI package safely staged, with v130 tabs unchanged

A separate script `tools/v132/nzqq_stage_friends_full_upk_offline_v132.py` performed `--scan` (passed without writes), then `--stage` outside the installation. It replaced **only** the 385,448-byte Friends `GeneralPlayerList` GFX at absolute `TGUI_Movies_NewUI.upk` offset **9,858,862**, using the independently parsed/decompiled label + width variant (103 changed bytes); all other bytes were preserved, including the entire pre-existing v130 Rank Chart GFX.

| Full UI package | Bytes | SHA-256 |
| --- | ---: | --- |
| Installed v130 source | 203,473,453 | `6e47ff68253e54c3758619f7c2e7167f9b53acf03a7392dce09002720a457159` |
| Local-only v132 Friends candidate | **203,473,453** | `69b1657dcf1e3db43608669b2555133826d675a9d417d12126b347ba3819dca5` |

Local-only staged location: `C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection\TGUI_Movies_NewUI_v132_FRIENDS_OFFLINE_CANDIDATE.upk`. No binaries added to GitHub.

The new independent `tools/v132/nzqq_verify_friends_header_width_v132.py` also **passed**, confirming 18,081 unchanged XML nodes, exactly 11 modified ActionScript records, 103 changed bytes, and `StateHeader` width **26** with the existing x=195 and `Status` x=221.5 retained. **It remains untested whether the compact `Mk.` caption fits the 26px control**; the column geometry issue cannot be considered visually resolved yet.

### Closed-game backup/install/restore prepared — **never invoked**

`tools/v132/nzqq_v132_install_restore_guarded.py` has mutually exclusive `--preflight`, `--install`, and `--restore` modes. **Only `--preflight` was run**, passing for both source/candidate package hashes, exact target-range-only binary differences, v130 Rank Chart preservation, and v127 rank catalog stability. The guarded `--install` mode requires Ni Zhan and WeGame to be closed, performs separate SHA-verified backups in `Downloads/NZQQ_v132_Backups`, and uses temporary files plus per-file atomic replacements; it attempts recovery if the two-file installation is interrupted. An independent SHA-guarded `--restore` mode is provided.

**The two-file switch cannot be globally atomic**; during partial failure the tool attempts recovery, and unknown states require manual inspection rather than overwriting unrecognized files. Neither installation nor restore has been used yet, and **no v132 backup or installer manifest has been created** by the preflight. A real installation would require a later explicit user-approved, closed-game test with a verified backup followed immediately by client smoke and screenshot QA.

**Current release gate:** full six-label Prep source found; native and Friends candidates fully staged and byte-verified; **live runtime behavior and small-font fit remain unverified**. v131 Rebirth translation continues to be deferred.


## v132 live-machine closed-game installation — installed, pending screenshot QA (2026-10-28)

The user explicitly confirmed **“closed”** after v132's offline test and rollback plan. Connected PC `DESKTOP-BTFD6M9` was verified to have **no Ni Zhan or WeGame processes**. The guarded v132 **`--preflight` passed** against both exact installed source SHA-256 digests, both full staged candidate SHA-256 digests, both change ranges and the unaffected v127 rank catalog. The **`--install`** mode was then executed once. It independently rechecked closed-game status, verified each original backup before applying any file changes, installed both SHA-guarded candidates and wrote a state manifest. The installer returned **`V132_INSTALLED_TWO_FILES_VERIFIED; GAME_WAS_CLOSED`**.

An **independent read-only post-install check** verified all five installed/backup hashes:

| Artifact | Bytes | Verified SHA-256 |
| --- | ---: | --- |
| Installed Prep `CookedPC/UTGame.u` | 103,963,014 | `9ec4dcdf75e45bb4efeb4f0838ae9ff7fa6c2bef6a0a3759d2780e7f0401cb5a` |
| Original Prep backup `Downloads/NZQQ_v132_Backups/UTGame_pre_v132.u` | 103,963,014 | `424caea554fee4683241da9229addea9ab93b796df065f29e4dddee5be601c9e` |
| Installed Friends `CookedPC/UI/TGUI_Movies_NewUI.upk` | 203,473,453 | `69b1657dcf1e3db43608669b2555133826d675a9d417d12126b347ba3819dca5` |
| Original Friends backup `Downloads/NZQQ_v132_Backups/TGUI_Movies_NewUI_pre_v132.upk` | 203,473,453 | `6e47ff68253e54c3758619f7c2e7167f9b53acf03a7392dce09002720a457159` |
| Unmodified `Config/DefaultRankData.ini` (v127 rank names) | 3,108 | `4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa` |

- **Install manifest:** `C:\Users\Admin\Downloads\NZQQ_v132_Backups\v132_install_manifest.json`, `state=installed_pre_visual_QA`, with entries `ui` and `prep`.
- **Only installed game files modified:** `CookedPC/UTGame.u` (six Prep tab labels) and `CookedPC/UI/TGUI_Movies_NewUI.upk` (Friends popup captions and narrowed Mark header).
- **Read-only legacy v128 scan after installation:** `[INSTALLED] v122 matching installed catalog hash`, `[INSTALLED] v127 rank names, 100 translated RankName fields. No changes.` Earlier v130 Rank Chart GFX is unchanged inside the v132 UI candidate. The v131 Rebirth rank-name translation was **not** installed, as requested by the user.
- **Game status after installation:** `TGame.exe` and WeGame process scan returned empty. The installer did **not** start the game.
- **Rollback available but not performed:** `python tools/v132/nzqq_v132_install_restore_guarded.py --restore`, using local executable script in `Downloads/NZQQ_v132_Prep_Friends_Inspection`, requires the game closed and exact v132 installed/backup hashes. Restores both previous packages atomically per file; the two-file restore as a whole is not atomic. Do not attempt restore on a running client.
- **Next gate:** User opens Ni Zhan and checks the six Prep category labels, navigation, all affected Friends footer buttons and column headers, friend row `View` action, and whether `Mk.` text fits its reduced 26-pixel control. Check that v130 Rank Chart still works and Skills/rank names remain intact. A **client screenshot is required** before calling v132 visually approved. If any native loading failure, missing UI, or serious Friends regression, close the game and run the guarded restore after verifying current hashes.

**Current release status: installed and checksum-verified, not visually QA-approved. Keep PR #35 Draft and unmerged until runtime verification.**


## 2026-10-28 user screenshot QA: Friends partially PASS, Prep FAIL

Two screenshots taken after the guarded v132 install confirm the game launches normally and shows the new **Friends** captions. Results:

| Feature | Visual observation | Result |
| --- | --- | --- |
| Friends footer `Friend +` / `Group +` / `Nearby` / `Setup` | All four readable; no clipping in screenshot | **PASS** |
| Friends row `View` button | Text readable, row button present | **PASS** |
| Friends headers `Lv.`, `Name`, `State`, `Bond` | Text readable with no prior Mark/State collision | **PASS** |
| Friends Mark header | Only `M` is visible; intended abbreviation `Mk.` is cropped by the 26px field | **PARTIAL / FAIL** |
| Friends row level and nickname | User row renders visually as `100negros` without adequate separation | **FAIL** |
| Friends row action dropdown | Remains `操作` in Chinese | **FAIL** |
| Prep six top category tabs | Still `猎场`, `塔防`, `钢铁战士`, `技能`, `变异`, `宠物觉醒` | **FAIL** |
| Prep skill-card names | Several still visibly truncate (e.g., `Indestruc...`) | Deferred separate clipping scope |

A separate read-only device verification confirms that **the installed v132 UI and native file hashes are exactly the intended candidate hashes** and `TGame.exe` was running after the user's screenshot. This is a **runtime-source mismatch**, not a failed file installation. The six-entry `UTGame.u` serialized array changed by v132 is evidently **not what drives the pictured Prep tab captions in this configuration**, or its values are overwritten by another runtime provider. Do not repeat that native edit or claim the six tabs translated.

### New pinpointed row action and native-source findings

- The still-Chinese row dropdown is `MoreBtn`, located in `GeneralPlayerList` sprite **648**, depth **22**. Its own `CLIPACTIONRECORD` stores `labelID = 操作` in an exact 484-byte AVM1 payload beginning at **GFX-relative offset 85,413**; the UTF-8 token is at relative **85,547**. This control was not included in the first v132 Friends patch. The other `操作` occurrences at GFX offsets 90,662 (a distinct right-click explanatory field) and 100,776 (root action string) must **not** be blindly replaced.
- The row renderer `FriendTreeViewItemRendererSkinned.as` positions the nickname textField at `_x = 69` for populated friends, while level text is set from `this.data.level`. The screenshot shows a three-digit level touching the nickname. A safe correction must consider the row's field bounds and icon positions, not insert a space into actual usernames.
- A post-install read-only UTF-16 FString scan of the current `UTGame.u` proves the six strings patched at **14,862,905..14,862,959** are no longer Chinese, yet the same original texts still render on screen. Several other FString occurrences remain in `UTGame.u`; a separate five-entry table in `TGameGfxUI_New.u` holds first-five mode labels and bind IDs **8/9/11/3/13**, unchanged by v132. That five-entry table is now a **candidate source to verify**, not proof that it controls the six tabs. The sixth Pet Awakening caption may be supplied separately; avoid speculative package edits.

**Release decision:** v132 is **installed and partially successful, not QA-approved**. Keep PR Draft and unmerged. Preserve functioning Friends improvements; isolate additional v133 fixes in offline copies. Do not mutate the running game. v131 Rebirth remains deferred.
