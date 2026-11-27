# v136 — Friends Settings localization joined to the pending Prep, Gifts and Friends bundle

**Status: source-only, SHA-verified offline stage; not installed or visually QA-approved.** Based on v135 [PR #40](https://github.com/armangido/Ni-Zhan-Translations/pull/40), which is also not installed. Current installed UI baseline remains v132.

## New user screenshot: Friends → Setup

The user supplied an in-game screenshot of the **Friends** popup with the **Setup** panel open. It contains mixed Chinese and English, plus an already-English friend-request label clipped at the right. The new source-owned translations:

| Original UI caption | v136 English caption | Note |
| --- | --- | --- |
| `好友系统设置` | **Friend Settings** | Main heading |
| `信息接收` | **Messages** | Notification heading |
| `身份验证` | **Requests** | Friend-request verification heading |
| `接收陌生人发送的密语信息` | **Receive stranger DMs** | Checkbox |
| `接收其他好友的上线提示信息提醒` | **Friend online alerts** | Checkbox |
| `接收战队成员的上线提示信息提醒` | **Teammate online alerts** | Hidden control, translated consistently |
| `能通过QQ号码找到我` | **Find me by QQ** | Checkbox |
| `禁止陌生人邀请` | **Block invites** | Checkbox |
| `允许好友追踪自己的位置` | **Allow friend tracking** | Checkbox |
| `不允许任何人加我为好友` | **No friend requests** | Radio choice |
| `加我为好友需要进行身份验证` | **Verify friend requests** | Radio choice |
| `Anyone can add me as a friend` | **Anyone may add me** | Existing English caption shortened to prevent right-side clipping |

The existing `Privacy` heading, `Strangers can track your location`, `OK`, and `Cancel` were already English and are left unchanged. Privacy checkbox/radio names, selected states, data values and click handlers remain unchanged.

### Exact source ownership and duplicate-setter handling

The Settings UI is **`GeneralPlayerList` GFX → sprite `530`, `setDataPanel`**. The three headings are independent static `DefineEditTextTag` text fields (character IDs **528**, **526**, **527**). The checkbox and radio captions are `labelID` strings inside the **specific child clip-construct `CLIPACTIONRECORD`** entries. The three radio captions are additionally reassigned by `FriendSetData.InitRadioButtons()` in class sprite **952**. Both source locations were patched, so opening/reinitializing the panel does not immediately revert the radio captions to Chinese or the old overflowing English text. The script class's `ConfirmSetDataPanel()` still calls `GeneralPlayerList:SavePrivateSettings`; all checkbox/radio selection and event handlers remain intact.

This is **not** a global replacement. Every changed literal was sourced to one of these exact 13 UI records and validated at an expected GFX offset and embedded action length. It also avoids accidentally modifying `身份验证` as a substring inside the two longer radio captions.

### Size-preserving caption edit and independent QA

`tools/v136/nzqq_friends_settings_compact_offline_v136.py` starts with the SHA-pinned **v133 Friends GFX** that already contains the proposed `Mk` header, `Act.` MoreBtn and nickname position fix. It changes **15 specifically validated caption occurrences** at exactly equal UTF-8 byte lengths using compact ASCII captions and **trailing spaces** as fixed-length padding. This leaves every binary offset and action record size unchanged. Long trailing padding is a possible text-rendering/focus-layout risk and is not silently considered proven visually.

| Property | v133 Friends candidate | v136 Friends Settings + row candidate |
| --- | --- | --- |
| Bytes | 385,448 | **385,448** |
| SHA-256 | `1aa9cbf8a2bfab714ee62efcdd732963d383eca0e6c7abaae99d3f5a55cf1159` | `10447ce43060f05fe57b10ba38fa953801a4f8f80e4e8ecf1dd06548069f1d59` |
| Changed bytes | — | **414** additional bytes |
| FFDec XML nodes | 18,081 | **18,081**, same structure |
| Changed XML records | — | Exactly **13**: 3 `DefineEditTextTag.initialText`, 9 `CLIPACTIONRECORD.actionBytes`, 1 `DoInitActionTag.actionBytes` |
| Decompiled scripts and control logic | Original | FFDec parse/export passed; event/data/save callbacks retained |

Independent `tools/v136/nzqq_verify_friends_settings_v136.py` **passed** this check, verified the 3 updated radio captions in `FriendSetData.as`, and ensured the privacy-save callback and checkbox/radio event handlers remain present. The subsequent local v136 GFX preserves all already-verified v132 Friends footer/View captions and the new v133 row fixes; there is no installed change.

## Complete v136 package (replaces the uninstalled v135 package)

A single UI UPK now includes:

1. **Prep main six tabs:** Hunt / Tower / Steel / Skill / Mut. / Pet Awk., using v135's exact-size `AvatarRoom` GFX.
2. **Armory → Gifts:** Received / Sent, also in that v135 `AvatarRoom` GFX.
3. **Friends main panel:** v133 `Mk`, `Act.`, nickname spacing, plus the working v132 footer/View captions.
4. **Friends → Setup:** the twelve compact labels above, with the settings controller's duplicate radio caption assignments changed consistently.

| Property | Current installed v132 UI | v136 staged candidate |
| --- | --- | --- |
| Full UPK bytes | 203,473,453 | **203,473,453** |
| Full UPK SHA-256 | `69b1657dcf1e3db43608669b2555133826d675a9d417d12126b347ba3819dca5` | **`1d3daa39540a772c3141bc6799ea4d9fdfb8324fa0594e7be33f6b53eea7fa39`** |
| `AvatarRoom` | offset **2,079,164**, 889,253 bytes | SHA `163681cdcb809cfb7778c570e013740e0b6cfb4bc84c69408228d49d1685f630` (unchanged from v135) |
| `GeneralPlayerList` | offset **9,858,862**, 385,448 bytes | SHA `10447ce43060f05fe57b10ba38fa953801a4f8f80e4e8ecf1dd06548069f1d59` |

The **independent full-UPK verifier** `tools/v136/nzqq_verify_bundle_v136.py` passed: only these two embedded movies differ; every other UPK byte is identical, including the existing v130 Rank Chart movie. The separate v132 `UTGame.u` remains untouched (SHA `9ec4dcdf75e45bb4efeb4f0838ae9ff7fa6c2bef6a0a3759d2780e7f0401cb5a`) and the v127 rank catalog remains SHA `4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa`.

**Local-only staged package:** `C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection\TGUI_Movies_NewUI_v136_PREP_GIFTS_FRIENDS_SETTINGS_OFFLINE_CANDIDATE.upk`. The `--scan`, `--stage`, independent GFX/UPK verification, and the installer **read-only `--preflight` all passed**.

## Installation gate and test checklist

`tools/v136/nzqq_v136_install_restore_guarded.py` is prepared to install this **one** UI UPK only after explicit user approval and verification that **TGame and WeGame are closed**. It requires the positive `--install --user-approved-install` flags and makes a **new isolated backup in `C:\Users\Admin\Downloads\NZQQ_v136_Backups`**, with SHA-pinned restore support. **Do not execute `--install` during a safety/negative test**; earlier v133 testing demonstrated that closed-game checks alone were insufficient. This v136 release has **not been installed**, no v136 backup/manifest has been created, and user can keep TGame open during audit.

After approved install and client launch, request screenshots/tests for **Friends → Setup** (all captions, no cropped radio text, checkboxes/radios operate and save), **Friends main panel** (`Mk`, `Act.`, level/name gap, footer/View), **Armory Gifts** (`Received/Sent` tab labels and navigation), **Prep** (all six English category tabs and navigation), then regression checks for **v130 Rank Chart**, **v127 English ranks** and **v122 Skills**. Any serious regression requires game close and v136 SHA-verified restore to the v132 UI. The v131 Rebirth ranks remain explicitly deferred.

**Release status: offline structural QA passed; visual QA pending. No new installed game modifications.**
