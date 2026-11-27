# v137 — fix cropped “Members” caption at bottom left

**Status: offline staged and independently verified; NOT installed or visually approved.** This extends v136 [PR #41](https://github.com/armangido/Ni-Zhan-Translations/pull/41), which is also uninstalled. The current installed game UI is still v132.

## User screenshot and isolated source

The user's screenshot shows the bottom-left **Members** button with its final **“s” clipped**, although the dark button area is considerably wider than the label. The adjacent **Friends** button appears fine. This is a localized text/padding issue, not an untranslated term.

The source was verified in the `GeneralPlayerList` GFX already used by v136:

- **Source bottom button:** `frame_1/PlaceObject2_730_ButtonFriend02_14/CLIPACTIONRECORD on(construct).as` has `labelID = "  Members   "`. The unique constructor action is **446 bytes**, with the padded text at **GFX offset 141,754**. The same caption appears within the current installed UI as expected.
- **Separate popup title:** `frame_1/DoAction.as` includes `PlayedFriend.PanelName_txt.text = "  Members   "` at **GFX offset 100,353**. It is intentionally **not changed**, to avoid altering the popup heading or its independent layout.
- **Adjacent Friends button:** `frame_1/PlaceObject2_730_ButtonFriend02_8` has `labelID = "  Friends   "`. It remains **completely unchanged**.
- **Minimal candidate:** bottom-button `labelID` only: `"  Members   "` → `"Members     "`, both **12 bytes**. This removes the two leading spaces causing the baseline's right-shifted caption while preserving text, total string length, geometry, selected state, and click behavior. It is a **visual-fit hypothesis** until a client screenshot.

## Offline structural verification

The guarded script `tools/v137/nzqq_members_button_caption_offline_v137.py` starts with the SHA-pinned v136 Friends GFX and modifies one explicit string range only. The independent verifier `tools/v137/nzqq_verify_members_button_v137.py` passed:

| Check | Original v136 Friends candidate | v137 Members-fit candidate |
| --- | --- | --- |
| Size | 385,448 bytes | **385,448 bytes** |
| SHA-256 | `10447ce43060f05fe57b10ba38fa953801a4f8f80e4e8ecf1dd06548069f1d59` | **`d59d3160156fd8046e98bed3e18ff804da3d6ec0988f81f42de16a116c9bfc40`** |
| XML elements | 18,081 | **18,081** |
| Changed script records | — | **Exactly one `CLIPACTIONRECORD.actionBytes`**, still 446 bytes |
| Changed binary bytes | — | **9**, exactly GFX offsets 141,754–141,762 |
| Existing `Members` popup title | `"  Members   "` | **Unchanged** |
| Existing `Friends` button | `"  Friends   "` | **Unchanged** |

FFDec 26.3 successfully parsed the new GFX XML and exported readable AS2. The exported specific `ButtonFriend02_14` constructor reads `labelID = "Members     "`. No other XML attribute, action, graphic, or file length changed. This proves the isolated edit but does **not** yet guarantee the glyph fits in TGame.

## v137 combined bundle: v136 + Members

The new v137 bundle supersedes the **uninstalled** v136 candidate, retaining all pending functionality for a single future QA installation:

1. Prep — six English category captions.
2. Armory → Gifts — **Received / Sent** tabs.
3. Friends — previously working v132 footer/View, proposed v133 `Mk`, `Act.`, player level/name spacing.
4. Friends → Setup — all v136 heading/checkbox/radio caption translations, including duplicate `FriendSetData.InitRadioButtons` labels.
5. Lobby bottom-left — **Members button caption padding corrected**.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Installed original **v132 UI UPK** | 203,473,453 | `69b1657dcf1e3db43608669b2555133826d675a9d417d12126b347ba3819dca5` |
| **v137 offline UI UPK** | **203,473,453** | **`b4b615b0374d7048675d9767a2f6c24690fabd42208fff6030f2f5197f9b2120`** |

Only the same two embedded GFX movies differ from the current installed v132 UPK: `AvatarRoom` at absolute offset **2,079,164** (889,253 bytes, SHA `163681cdcb809cfb7778c570e013740e0b6cfb4bc84c69408228d49d1685f630`) and `GeneralPlayerList` at offset **9,858,862** (385,448 bytes, SHA `d59d3160156fd8046e98bed3e18ff804da3d6ec0988f81f42de16a116c9bfc40`). **Every byte outside these two movies is identical**, including v130 Rank Chart GFX. The v132 native `UTGame.u` and v127 rank catalog remain untouched.

Local outside-game staging path:
`C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection\TGUI_Movies_NewUI_v137_PREP_GIFTS_FRIENDS_SETTINGS_MEMBERS_OFFLINE_CANDIDATE.upk`

The v137 stage's read-only `--scan`, local-only `--stage`, independent GFX verifier, independent full-UPK verifier, and installer **read-only `--preflight`** all passed. Full package hash matches the pinned candidate above.

## Installation and rollback gate

`tools/v137/nzqq_v137_install_restore_guarded.py` is prepared for a later **explicitly user-approved**, one-file, closed-game test requiring **`--install --user-approved-install`**, creating a separate verified original backup in `C:\Users\Admin\Downloads\NZQQ_v137_Backups` and offering strict closed-game `--restore`. Do **not** use the install command for a safety/negative test; an earlier v133 test incident is why explicit approval is mandatory.

**No v137 installation, restore, backup, or manifest has been executed/created.** Do not modify installed game while TGame runs.

After approved installation, client screenshot QA must confirm **Members** final “s” fully visible, and smoke-test Members click action; check Friends main and Setup captions, Prep six tabs, Armory Gifts, v130 Rank Chart, v127 names, and v122 Skills. If any serious regression occurs, close TGame and perform a verified restore of the v132 UPK.

The v131 Rebirth medal-name translation remains deferred. This PR contains **source code and audit only**, no proprietary UPK/GFX game binaries or screenshot assets.


## Installation record — user-confirmed closed-game v137 test (2026-10-29)

After the user replied **"closed"**, the connected Windows PC `DESKTOP-BTFD6M9` was independently checked for all known Ni Zhan / WeGame game and launcher processes; **zero matching processes** were running. The guarded v137 installer `tools/v137/nzqq_v137_install_restore_guarded.py` was run with the explicit approved `--install --user-approved-install` flags. Its source SHA/range **preflight passed twice** (once directly and once within the installer), confirming that all file changes would be confined to the pre-verified AvatarRoom and GeneralPlayerList UI GFX regions and existing v130 Rank Chart GFX remained unchanged.

The installer returned **`NEW_V137_BACKUP_SAVED_VERIFIED`** and **`V137_PREP_AND_FRIENDS_INSTALLED_AND_SHA_VERIFIED`**, exit code **0**. Both full-size files were subsequently independently read and hashed:

| Result | Bytes | SHA-256 |
| --- | ---: | --- |
| **Installed v137** `TGame/CookedPC/UI/TGUI_Movies_NewUI.upk` | **203,473,453** | `b4b615b0374d7048675d9767a2f6c24690fabd42208fff6030f2f5197f9b2120` |
| **Preserved v132 backup** `C:\Users\Admin\Downloads\NZQQ_v137_Backups\TGUI_Movies_NewUI_pre_v137.upk` | **203,473,453** | `69b1657dcf1e3db43608669b2555133826d675a9d417d12126b347ba3819dca5` |

The installer also independently reverified the unchanged `UTGame.u` native v132 hash `9ec4dcdf75e45bb4efeb4f0838ae9ff7fa6c2bef6a0a3759d2780e7f0401cb5a` and v127 rank catalog hash `4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa` after installing.

**Manifest bookkeeping correction:** the installer inherited a hard-coded `"version": 134` metadata field, though its filenames, target, source SHA, candidate SHA, selected backup and actual installed file were correct for **v137**. After the successful install, the local restore script and committed script source were corrected to `"version": 137`. A one-shot, guarded, **metadata-only** manifest repair confirmed `state=installed_pre_live_QA`, exact pinned source/candidate hashes and selected v137 backup path, then atomically corrected `C:\Users\Admin\Downloads\NZQQ_v137_Backups\v137_install_manifest.json` to `"version": 137` without touching either UPK. The operation completed successfully, and a new read verified the corrected metadata.

**Current status: v137 installed and checksum-verified, but not yet tested visually or functionally in TGame.** Do not mark this PR visually approved or merge it until the user tests the Members final “s”, Prep six tabs, Armory Gifts Received/Sent, Friends row Mk/Act./level spacing, Friends Settings labels/actions, v130 Rank Chart and other previously working translations. If regression occurs, first close TGame/WeGame; the pinned `--restore` mode returns only the UI UPK to the verified v132 backup. Existing v108-v131 assets and backups remain otherwise untouched; v131 Rebirth names remain deferred.


## User live screenshot audit — v137 partial pass (2026-10-29)

The user supplied **five post-v137 in-game screenshots** of Armory Gifts, Prep, Friends and Friends → Setup. This is actual runtime QA after SHA-verified v137 installation, not offline inference.

| Test | Screenshot evidence | Verdict |
| --- | --- | --- |
| Bottom-left Members | Full `Members` visible including final s in every shot | **PASS** |
| Prep six main tabs | `猎场 / 塔防 / 钢铁战士 / 技能 / 变异 / 宠物觉醒` all Chinese | **FAIL** |
| Armory → Gifts | `收到的礼物 / 发送的礼物` both Chinese | **FAIL** |
| Friends row level/name | `100` separated cleanly from username | **PASS** |
| Friends row actions | `Act.` and `View` readable; existing footer remains readable | **PASS** |
| Friends header Mark | Label visibly starts with `M`, but complete `Mk` not rendered | **FAIL / cropped** |
| Friends → Setup checkbox/radio captions | English `Receive stranger DMs`, `Friend online alerts`, `Find me by QQ`, `Block invites`, `Allow friend tracking`, `No friend requests`, `Verify friend requests` | **PASS** |
| Friends → Setup top heading | Only `Friend`, not full `Friend Settings` | **FAIL / clipped** |
| Friends → Setup message heading | Only `Message`, not `Messages` | **FAIL / clipped** |
| Friends → Setup right-side radio | `Anyone may add me` appears readable but close to right edge | **PASS / tight fit** |
| Friends → Setup behavior | No clicked/saved settings demonstrated | **NOT TESTED** |
| Rank Chart, Skills and other ranks | No new screenshots supplied | **NOT TESTED** |

The screenshots confirm a successful **partial** v137 installation, but **not a complete v137 translation release**. Do not merge this PR as fully visually approved.

### Read-only post-screenshot source trace

The active installed `TGUI_Movies_NewUI.upk` includes the translated `AvatarRoom` GFX at absolute offset 2,079,164, exact SHA `163681cdcb809cfb7778c570e013740e0b6cfb4bc84c69408228d49d1685f630`. Other embedded GFX in the **same** NewUI package also reference `MainMenuNameArray` and `SubMenuNameArray`, including a separate **372,924-byte GFX at offset 40,230,539**. A **second** installed `TGUI_Movies.upk` has an older independent `AvatarRoom` GFX at offset **1,860,675**, length **733,975**, SHA `4d4fbac6e526762d97229270456a2b32d2407fd5bee691cbc53fbb847034762b`; it too contains `UpdateMainMenuName` / `MainMenuNameArray` / `SubMenuNameArray`. These are verifiable duplicate menu sources; **the actual runtime-selected movie is not yet proven**. Do not blindly patch both UI packages or repeat the ineffective six-name native FString edit. Inspect callers/movie bindings and confirm active asset first.

The working Members button, main Friends row, Friends Setup checkbox/radio translations and the v130 Rank Chart remain installed. Any follow-up candidate must preserve their verified resources and original v137 backup. Current game may be running; **do not modify installed binaries** during source tracing.

**Result: installed v137 with partial live QA. Further fixes needed for Prep/Gifts runtime menu, Mk heading, and Friend/Message settings headings.**
