# v135 — Armory Gifts subtab translation added before v134 installation

**Status:** offline-only and SHA-verified; **not installed**. Branches from v134 `translation/v134-prep-displaytime-friends-bundle` ([PR #39](https://github.com/armangido/Ni-Zhan-Translations/pull/39)), which is also **not installed**. The currently installed baseline remains v132.

## User screenshot and exact text

Screenshot in **Armory → Gifts** shows two Chinese subcategory buttons:

| Visible Chinese | New compact English display | Reason |
| --- | --- | --- |
| `收到的礼物` | **Received** | Fits narrow received-gift tab |
| `发送的礼物` | **Sent** | Fits narrow sent-gift tab |

Other screenshot elements (e.g. the separately localized player-rank graphic `新兵` and promotions) are not part of this two-button change; don't globally replace Chinese strings.

## Proven source: AvatarRoom RightTag Gift submenu

In `AvatarRoom` GFX sprite **2157**, `RightTag.UpdateSubButtons(_MainName)` sets `_bGiftTab = true` when the live BindType equals `GiftBindType`. That branch explicitly sets the two tab controls to **123×31 pixels**, then executes:

`_SubMenBtn.label = SubMenuNameArray[CurMainIndex][i]`

The user-visible Chinese captions come from the runtime-populated submenu array, just like v132's Prep main tab captions. The patch adds **two guarded comparisons immediately after the original label assignment** in the existing Gift/non-weapon branch:

- If the displayed caption is `收到的礼物`, assign `Received`.
- If the displayed caption is `发送的礼物`, assign `Sent`.

Other submenu names, `SubMenuTypeArray`, selected states, and button behaviors remain untouched. The outer Gift branch remains intact; no native `.u` packages are modified.

## P-code compilation and exact-size budget

The existing v134 P-code already supplies the six Prep main-tab translations. Two additional Gift-subtab matches were introduced with `tools/v135/nzqq_make_armory_gifts_pcode_v135.py`; FFDec AVM1 P-code compilation succeeded but initially enlarged the 889,253-byte embedded GFX by **118 bytes**.

`tools/v135/nzqq_make_exact_size_gifts_pcode_v135.py` reclaims exactly those 118 bytes by shortening two existing, independently verified `_root.log` debug prefixes:

- `[JensenJH-Zhao]::CorrectSelectMenu case CollectionBindType _Index = ` → `Collect: ` (59 bytes reclaimed).
- `[JensenJH-Zhao]::CorrectSelectMenu case MutationSkillBindType _Index = ` → `MutationBind` (59 bytes reclaimed).

These log messages are not UI captions or menu navigation data. Their logging calls remain unchanged. Combined with v134's five previously shortened debug prefixes (307 bytes reclaimed), this returns the final GFX to **exact original length** without truncating controls or overwriting adjacent UPK resources. Exact P-code sources and the bounded generator are preserved in the GitHub branch; no proprietary extracted full P-code or binaries are committed.

## Independently verified embedded movie

| Property | Installed v132 AvatarRoom GFX | Offline v135 candidate |
| --- | --- | --- |
| Bytes | 889,253 | **889,253** |
| SHA-256 | `896fe58f8b09950709c8cd067bbd186c0054f3414685a95e7ae5bb635e5fb272` | `163681cdcb809cfb7778c570e013740e0b6cfb4bc84c69408228d49d1685f630` |
| XML tree nodes | 55,929 | **55,929** |
| AVM1 actions changed | — | **exactly 1**, 20,833 bytes before/after |
| Differing binary bytes | — | **15,281**, all inside that sole action record |
| Main-tab source checks | — | All **six** v134 comparisons retained |
| Gift-subtab source checks | — | Both **Received/Sent** comparisons present |

FFDec 26.3 successfully parsed XML and exported readable ActionScript source. The decompiled script shows both new Gift matches after the original label setter, with the existing `SubMenuTypeArray` selection logic preserved. The independent verifier `tools/v135/nzqq_verify_prep_gifts_gfx_v135.py` passed. This remains a **source and structural proof**, not an in-game rendering guarantee.

## Combined v135 full UI stage

v135 supersedes the *uninstalled* v134 stage with a **single** v135 candidate combining all pending fixes:

1. **Prep** — six main category tab translations from v134.
2. **Armory → Gifts** — two newly translated subtabs `Received` / `Sent`.
3. **Friends** — v133 row corrections: `操作` MoreBtn → `Act.`, nickname x=69→90 to separate level 100, and `Mk` header text for the 26px control.

| Property | Current installed v132 UPK | v135 local-only candidate |
| --- | --- | --- |
| File size | 203,473,453 bytes | **203,473,453 bytes** |
| SHA-256 | `69b1657dcf1e3db43608669b2555133826d675a9d417d12126b347ba3819dca5` | **`a9132c992b110621bf61e0bda53d3f211aec3f72509607c81206855ec6450492`** |

The only modified embedded movies are `AvatarRoom` at absolute UPK offset **2,079,164** (889,253 bytes) and `GeneralPlayerList` at offset **9,858,862** (385,448 bytes). The latter matches the previously verified v133 Friends GFX SHA `1aa9cbf8a2bfab714ee62efcdd732963d383eca0e6c7abaae99d3f5a55cf1159` and changes **11 bytes** relative to installed v132 Friends. The earlier v130 Rank Chart GFX is byte-identical.

**Local-only staged package:** `C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection\TGUI_Movies_NewUI_v135_PREP_GIFTS_AND_FRIENDS_OFFLINE_CANDIDATE.upk`

`tools/v135/nzqq_stage_prep_gifts_friends_upk_v135.py` passed both read-only `--scan` and local-only `--stage`. `tools/v135/nzqq_verify_full_bundle_v135.py` independently confirmed every byte **outside those two GFX movies** is unchanged, the v127 rank catalog remains identical, native v132 `UTGame.u` is unmodified, and v130 Rank Chart GFX is preserved.

## Guarded installer prepared — **not executed**

`tools/v135/nzqq_v135_install_restore_guarded.py` passed syntax and **read-only `--preflight`**. Its optional installation requires the user to authorize the v135 test *and* TGame/WeGame to be closed, plus both `--install --user-approved-install` flags. It stages a separate original backup in `C:\Users\Admin\Downloads\NZQQ_v135_Backups`, verifies exact hashes before and after the one-file replacement and provides a closed-game `--restore` path.

**No `--install` negative test was run** (the earlier v133 safety-test incident demonstrated that such a test can unintentionally install when the game happens to be closed). No v135 backup or manifest has been created. No v135 installed game files have changed.

### Required live QA after a user-authorized closed-game install

1. **Armory → Gifts:** `Received` / `Sent` fit without clipping, and both subtabs open the correct gift lists.
2. **Prep:** all six main tabs show compact English and remain selectable.
3. **Friends:** `Mk`, `Act.`, level-100/player-name separation work; existing `Friend +`, `Group +`, `Nearby`, `Setup` and `View` remain functional.
4. **Regression spot checks:** v130 Rank Chart six tabs, v127 English rank names and v122 Skills.
5. If the UI fails, close the game and use the exact SHA-pinned v135 restore to return the installed UI package to v132.

**Current release status: READY FOR CLOSED-GAME TEST WHEN USER APPROVES, NOT INSTALLED OR VISUALLY APPROVED.** v131 Rebirth medal translations remain deferred.
