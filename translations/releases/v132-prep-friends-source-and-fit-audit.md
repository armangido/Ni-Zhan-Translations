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
