# v133 — Residual Friends row layout and actual Prep runtime source

**Status: source-only audit and verified offline candidate; not installed.** This follow-up branches from [v132 PR #35](https://github.com/armangido/Ni-Zhan-Translations/pull/35). The user provided two post-install screenshots on 2026-10-28, proving v132 Friends was **partially successful**, but all six Prep tabs remained Chinese despite the installed native patch. The game is currently running; no installed binary was changed during this v133 work.

## Screenshot QA baseline

| Screen / control | Screenshot evidence | v132 result |
| --- | --- | --- |
| Friends footer | `Friend +`, `Group +`, `Nearby`, `Setup` readable | PASS |
| Friends row button | `View` readable | PASS |
| Friends headers | `Lv.`, `Name`, `State`, `Bond` readable without previous collision | PASS |
| Friends Mark header | Only `M` visible instead of `Mk.` | FAIL / clipped |
| Friends row level / nickname | `100negros`, no clear gap | FAIL |
| Friends row `MoreBtn` | `操作` remains | FAIL |
| Prep top tabs | `猎场 / 塔防 / 钢铁战士 / 技能 / 变异 / 宠物觉醒` all still Chinese | FAIL |
| Prep talent card names | Several long names remain clipped | Existing separate fit issue |

Installed SHA-256 hashes independently rechecked with the game running:

- `TGame/CookedPC/UI/TGUI_Movies_NewUI.upk`: **203,473,453 bytes**, SHA `69b1657dcf1e3db43608669b2555133826d675a9d417d12126b347ba3819dca5`.
- `TGame/CookedPC/UTGame.u`: **103,963,014 bytes**, SHA `9ec4dcdf75e45bb4efeb4f0838ae9ff7fa6c2bef6a0a3759d2780e7f0401cb5a`.
- `TGame/Config/DefaultRankData.ini`: **3,108 bytes**, SHA `4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa`.

## v133 Friends: source of all three residual failures

The embedded `GeneralPlayerList` GFX is 385,448 bytes at absolute UPK offset **9,858,862**, and the source is the installed v132 modified GFX (SHA `b592a41b460e15bbb5b93f740ed12836ad3cef79f84b417c14d4325423042f35`).

The still-Chinese row dropdown is **not** a root-header string: `MoreBtn` is a separate action in sprite **648**, depth **22**. Its exact `CLIPACTIONRECORD` is GFX-relative offset **85,413** (484 bytes); `labelID = 操作` occupies UTF-8 bytes at GFX offset **85,547**. A distinct Chinese `操作` in a right-click explanatory text field (offset 90,662) is deliberately preserved.

The row class `FriendTreeViewItemRendererSkinned` uses `this.textField._x = 69` when `this.data.level > -1`. The single AVM1 int32 push for this placement is at its `DoInitAction` offset 10,585, GFX absolute-relative offset **331,058**. In the screenshot, a three-digit rank has no visible gap before the username.

Finally, the existing 26px Mark header shows only `M` because the current padded `" Mk.  "` label is too wide. The v133 prototype removes leading padding and changes the source label to `"Mk    "` while keeping the header width 26px and position unchanged. **This is a fit hypothesis pending a screenshot**.

## Verified standalone offline v133 prototype

`tools/v133/nzqq_friends_row_labels_and_spacing_offline_v133.py` applies only three known AVM1 data edits to an exact SHA-pinned local v132 GFX clone:

1. `MoreBtn.labelID = "操作"` → ASCII `"Act.  "` (6 bytes, padded to the original byte length).
2. Nickname x-position constant `69` → `90`, leaving the level, icon and click-handlers unchanged.
3. Mark header padded `" Mk.  "` → `"Mk    "`, no geometry changed.

**Checks passed** with `tools/v133/nzqq_verify_friends_row_followup_v133.py`:

| Property | v132 installed source GFX | v133 offline candidate GFX |
| --- | --- | --- |
| Bytes | 385,448 | **385,448** |
| SHA-256 | `b592a41b460e15bbb5b93f740ed12836ad3cef79f84b417c14d4325423042f35` | `1aa9cbf8a2bfab714ee62efcdd732963d383eca0e6c7abaae99d3f5a55cf1159` |
| Changed bytes | — | **11**, precisely guarded |
| FFDec parsed XML elements | 18,081 | **18,081**, same structure |
| Changed XML action attributes | — | **3**: 1 `CLIPACTIONRECORD`, 1 `DoActionTag`, 1 `DoInitActionTag` |
| Decompiled row position | `this.textField._x = 69` | `this.textField._x = 90` |
| Click and list actions | Existing | Preserved |

The patched GFX passed FFDec XML parsing and ActionScript export. It is **not** an in-game proof that the gaps and label actually fit.

`tools/v133/nzqq_stage_friends_upk_offline_v133.py` safely stages the exact GFX into a full copy of the current v132 UI UPK, preserving all bytes outside the same GFX region and preserving the previously working v130 Rank Chart GFX:

- Original installed v132 UI UPK SHA `69b1657dcf1e3db43608669b2555133826d675a9d417d12126b347ba3819dca5`.
- Local **v133 Friends-only UPK SHA `7f40e4a3290aad4fc6a294beb8de9bf10cbb41b36ca42798b2ea1411a0ea2e29`**, full size **203,473,453 bytes** (unchanged).
- Local-only file: `C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection\TGUI_Movies_NewUI_v133_FRIENDS_ONLY_OFFLINE_CANDIDATE.upk`.
- Both `--scan` and `--stage` succeeded. There is **no v133 install/restore command or installed client change** yet.

## Prep still unresolved: old six-string array was not active

The exact six strings in the v132-installed `UTGame.u` candidate are English when decoded after installation, but the user's screenshot visibly retains all six Chinese captions. This disproves the hypothesis that replacing that `UTGame.u` serialized array alone corrects the on-screen Prep tabs.

A **different native package**, `TGameGfxUI_New.u` (SHA `cc054bc64d9d693ae29a8fec8ee71c20eb6199d1a8cc92b9d68416a4dae94a9f`), contains separate five-entry mode-title records with exact ID mappings **8 Hunt / 9 Tower / 11 Steel Warrior / 3 Skill / 13 Mutation**. These entries have a common serialized structure and remain Chinese in the running installation. This is a **high-priority candidate**, not an established runtime setter. The sixth `Pet Awakening` title remains in several `UTGame.u` native strings and has no unique verified bind-to-caption location. **Do not install a speculative five-label patch** or replace every `宠物觉醒` occurrence.

The static Flash movie's `RightTag.UpdateMainMenuName` displays `MainMenuNameArray` (set at runtime); the correct host population source, per-mode mapping and last Pet title must be traced. A read-only survey of installed native FString values has been recorded locally for that purpose.

## Release gate

**v132 PR #35 remains Draft and partially QA-passed; v133 remains source-only.** To test v133 later: first ensure the user closes Ni Zhan/WeGame and approves, then create separate v133 backup and exact-hash guarded installer/restore for the **one** Friends UI UPK. Do not overwrite `NZQQ_v132_Backups`, or touch the already working v130 rank tabs, v127 rank names, v122 Skills or deferred v131 Rebirth fields. Validate actual Friends `Mk`, `Act.`, level/nickname gap and navigation by screenshots. Keep the unresolved Prep source as a separate investigation until its host mapping is proven.

No extracted or proprietary GFX/native game binary or user screenshot has been committed.


## v133 continued audit — actual caption setter and guarded installer (2026-10-28)

### Prep: renderer proven; input dynamically populated

The `AvatarRoom` GFX has `RightTag` sprite **2157**, and its **20,833-byte** root `DoAction` contains `UpdateMainMenuName()`, which loops over `MainMenuNameArray` and calls **`_CurMenu.label = MainMenuNameArray[i]`**. The same function uses `MainMenuTypeArray[i]` to preserve the selected category and unlock state. The movie's embedded test/default data includes English Armory tabs `Weapon / Role / Items / Crates / Favs / Gifts / Skin`, which are **not** the six categories observed in Prep. There are **no other setters of `MainMenuNameArray` in this movie's 700+ AS2 exports**: the screenshot's Chinese captions are supplied at runtime from outside this GFX, making the display setter the first proven consumer of the active values.

- Active Prep `AvatarRoom` GFX (from original v130/v132 UPK): **889,253 bytes**, SHA `896fe58f8b09950709c8cd067bbd186c0054f3414685a95e7ae5bb635e5fb272`.
- Nested `RightTag` root `DoAction`: **20,833 bytes**, SHA `d7237866d16188a92efe09aefe611821d61c330cfeb303bb4f2eb92b47e65b54`; AVM1 constant pool has **277 entries** and remains unmodified.
- `TGameGfxUI_New.u` still has five default labels / IDs 8, 9, 11, 3, 13; `UTGame.u` contains `MainMenuNameArray` symbols and several other strings. The exact external producer and Pet Awakening branch are still **unproven**. Earlier replacement of a six-label `UTGame.u` array demonstrably failed to change the visible captions.
- **Safe future change proposal:** implement an exact-value translation at the GFX `UpdateMainMenuName()` assignment; translate only recognized Chinese caption values (Hunt / Tower / Steel / Skill / Mut. / Pet Awk.), preserve unknown values and all `MainMenuTypeArray` navigation fields. This is **not yet compiled or installed**. Do not hardcode positions or replace unrelated Armory labels; verify FFDec parsing, no unintended byte changes and screenshot behavior before release.

### Guarded single-file v133 installer: accidental test install and verified immediate restore

The one-file v133 Friends UI installer was prepared in `Downloads/NZQQ_v132_Prep_Friends_Inspection/nzqq_v133_install_restore_guarded.py`, with a separate `NZQQ_v133_Backups` backup of the existing v132 UPK. **During a developer safety test, `--install` was executed expecting a running-game rejection; however, the user had already exited the game before that test. The command therefore installed v133 unintentionally. This was not an authorized v133 installation and is recorded here explicitly.** Immediately afterward, a process scan confirmed the game remained closed; the dedicated `--restore` returned the installed UPK to exact v132 bytes. Independent post-restore file hash checks passed:

| Artifact | Verified state and SHA-256 |
| --- | --- |
| Installed `TGUI_Movies_NewUI.upk` | **v132 restored** `69b1657dcf1e3db43608669b2555133826d675a9d417d12126b347ba3819dca5` |
| Installed `UTGame.u` | **v132 unchanged** `9ec4dcdf75e45bb4efeb4f0838ae9ff7fa6c2bef6a0a3759d2780e7f0401cb5a` |
| Installed `DefaultRankData.ini` | **v127 unchanged** `4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa` |
| New `NZQQ_v133_Backups/TGUI_Movies_NewUI_pre_v133.upk` | Original v132 UPK, **same verified v132 SHA** |
| `NZQQ_v133_Backups/v133_install_manifest.json` | `status=restored` |
| Game / launcher after restore | Processes closed |

The installer was then **hardened**: `--install` now additionally requires the explicit argument `--user-approved-install`; `--install` alone is refused *even if the game is closed*. This new guard was tested while the game was closed and refused the operation **without any changes**. `python -O` also refuses immediately, and read-only `--preflight` still passes exact v132 source and v133 staged candidate SHA checks. The hardened guarded installer source has been committed as `tools/v133/nzqq_v133_install_restore_guarded.py`.

**Current state: v132 fully restored; v133 candidate staged outside the game only. The temporary v133 install/restore incident did not leave v133 installed.** All prior backups retained. No further install tests are authorized absent explicit user approval. The v131 Rebirth translation remains deferred.
