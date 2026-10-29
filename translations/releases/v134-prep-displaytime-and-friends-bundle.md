# v134 — Prep runtime caption translation + v133 Friends row fixes

**State: offline staged, source and checksum verified; NOT installed.**  
**Dependency:** based on v133 source branch, which follows v132. The user's two post-v132 screenshots establish that Friends footer/view captions improved but that **all six Prep tabs remained Chinese**. The earlier v132 edit of a six-FString array in `UTGame.u` was ineffective on the visible Prep tabs. Do not blindly repeat native-package string replacement.

## Exact live source and release scope

Current v132-installed `TGame/CookedPC/UI/TGUI_Movies_NewUI.upk` is **203,473,453 bytes**, SHA-256 `69b1657dcf1e3db43608669b2555133826d675a9d417d12126b347ba3819dca5`. `UTGame.u` remains the v132 hash `9ec4dcdf75e45bb4efeb4f0838ae9ff7fa6c2bef6a0a3759d2780e7f0401cb5a`. v127 RankData remains `4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa`. Neither file is changed by v134.

The local-only v134 candidate changes **two fixed-length embedded GFX movies** in that single UI UPK:

| Movie | UPK absolute offset | Bytes (unchanged) | Installed v132 GFX SHA-256 | v134 candidate SHA-256 |
| --- | ---: | ---: | --- | --- |
| `AvatarRoom` — Prep category captions | 2,079,164 | 889,253 | `896fe58f8b09950709c8cd067bbd186c0054f3414685a95e7ae5bb635e5fb272` | `6bc0bc2631a2d133f938bc524c9a9f523d47545dab21d0cc3698a8b836d799d8` |
| `GeneralPlayerList` — Friends row follow-up | 9,858,862 | 385,448 | `b592a41b460e15bbb5b93f740ed12836ad3cef79f84b417c14d4325423042f35` | `1aa9cbf8a2bfab714ee62efcdd732963d383eca0e6c7abaae99d3f5a55cf1159` |

**Combined local-only UPK:** `C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection\TGUI_Movies_NewUI_v134_PREP_AND_FRIENDS_OFFLINE_CANDIDATE.upk` — **203,473,453 bytes** (same), SHA-256 **`05035133f963e3b35350033269da022555043ff4f437a5fd85d6db50b42af7d5`**. The v130 Rank Chart embedded movie is unchanged (SHA `b2dbe6a353e6040624b119a52657acbd54b1810bf266d1c227deb5caa6c4d198`). Every other byte in the UPK outside these two GFX resources is identical.

## Prep: display-time source traced instead of native title catalogs

`AvatarRoom` contains `RightTag` sprite 2157. Its root **20,833-byte** AVM1 `DoAction` has a function `UpdateMainMenuName()` assigning `_CurMenu.label = MainMenuNameArray[i]`, then attaches `changeTab` and references `MainMenuTypeArray[i]`. The runtime overwrites the movie's old English Armory-style default names; the externally populated values are what appear as the six Chinese titles in the screenshot. Therefore v134 translates **only the actual displayed caption value** at the proven setter, leaving unknown names and all index/type/navigation fields untouched.

| Exact Chinese source caption | Display candidate |
| --- | --- |
| 猎场 | Hunt |
| 塔防 | Tower |
| 钢铁战士 | Steel |
| 技能 | Skill |
| 变异 | Mut. |
| 宠物觉醒 | Pet Awk. |

Each conditional checks `_CurMenu.label == <Chinese text>` after the original assignment, and reassigns English only on a match. The existing `_CurMenu.addEventListener("click", this, "changeTab")` follows the six checks. The controls have approximately **81px** text fields at **76px** spacing; short candidates were selected to mitigate clipping, though **runtime fit is not yet proven**.

### Critical compiler and size-guard findings

- FFDec 26.3.0 **`-importScript` and direct AS2 `-replace` from the exported `.as`** both returned apparent success but reduced this root `DoAction` from **20,833 bytes to one byte**, creating an invalid candidate **20,832 bytes too short**. Those outputs were **rejected** and were never staged or installed.
- FFDec **P-code `-replace` is usable**: a no-op reimport of the exported root P-code returned a GFX **byte-identical** to the original SHA `896fe58f...`.
- Adding the six guarded comparisons via P-code generated a valid GFX **307 bytes larger** than the fixed embedded region. Instead of repacking the UPK or overwriting adjacent assets, v134 reclaims precisely 307 bytes by shortening **five debug-log prefixes only**, which the P-code shows are exclusively used in `_root.log` output. The old message prefixes `[JensenJH-Zhao]::CorrectSelectMenu case {Weapon,Role,Function,Skill,Gift}BindType _Index = ` become `W=`, `R=`, `F=`, `S=`, and `G=`, respectively. These are **additional log-output text changes**, not visible UI edits, and are explicitly disclosed; corresponding `CallMethod` logging actions remain in place.
- Final Prep GFX returns to **889,253 bytes** exactly. FFDec parsed its XML and decompiled AS2. The decompiled script visibly contains the six Chinese comparisons and English outputs immediately after the original caption assignment.
- **Independent binary/XML audit passed:** 55,929 XML nodes before and after, **exactly one changed `DoActionTag.actionBytes`**, its action length still **20,833 bytes** at GFX byte offset 418,672. The binary differs by 4,510 bytes **all within that one action record** (P-code assembly changes constant pool and jump offsets); *every byte outside it is identical*. No other Flash objects, graphics, or control handlers changed.

This is a *strong structural source validation*, not proof that the game's runtime renders the values correctly. Conditional matching of UTF-8 Chinese strings, font spacing, and tab navigation must be checked **in TGame** after a guarded install.

## Friends: only 11 additional bytes beyond working v132 UI

The v133 candidate carried forward unchanged into v134 makes three edits to the exact Friends movie:

1. Row `MoreBtn.labelID` changes from `操作` to compact `Act.`.
2. Populated friend nickname x-coordinate changes **69 → 90** to separate a level-100 label and player name.
3. The cropped header source caption becomes **`Mk`** rather than the padded ` Mk.  ` form; header width remains the v132 **26px**, and its new fit still needs screenshots.

FFDec XML and AS2 checks for this candidate passed: the GFX remains **385,448 bytes**, only **11 binary bytes differ** from installed v132 Friends, and exactly **three ActionScript records** change. The working Friends footer `Friend +`, `Group +`, `Nearby`, `Setup`, and row `View` remain unchanged.

## Staging, preflight and rollback gates

- `tools/v134/nzqq_make_prep_six_caption_pcode_v134.py` — reconstruct guarded P-code changes locally using the exported original script (not committed).
- `tools/v134/nzqq_reclaim_prep_debug_log_bytes_v134.py` — source-exact, bounded 307-byte debug-log-only budget.
- `tools/v134/nzqq_verify_prep_gfx_v134.py` — independent Prep one-record XML/GFX verification.
- `tools/v134/nzqq_stage_prep_friends_upk_v134.py` — read-only `--scan` and outside-game `--stage`, exact source and output SHA guards.
- `tools/v134/nzqq_verify_prep_friends_bundle_v134.py` — independently compares both embedded movies and checks **every other UPK byte** unchanged.
- `tools/v134/nzqq_v134_install_restore_guarded.py` — **prepared only**, single-file `--preflight`, `--install --user-approved-install`, `--restore`. Uses a separate `Downloads/NZQQ_v134_Backups` backup of the existing v132 UPK, closed-game/launcher process guard, atomic per-file replace, full SHA checks, a manifest, and rollback.

The staged bundle **passed** its source scan, full-package independent audit, and the installer's **read-only `--preflight`**, confirming source SHA `69b1657...`, candidate SHA `05035133...`, both bounded embedded resource changes, native v132 and v127 rank data unchanged, and v130 Rank Chart intact. **No v134 `--install` or `--restore` was executed. No v134 backup or install manifest has been created.** An explicit `--user-approved-install` flag is mandatory after user approval and confirmed game closure; unlike v133, v134 was not tested with an actual `--install` call.

The previous v133 unintended install during a closed-game negative test was immediately restored with independent checks; `NZQQ_v133_Backups/v133_install_manifest.json` says `restored`. This is why the new v134 installer refuses `--install` unless the explicit approval flag is present. **Do not run any install negative tests.**

### Live test checklist (pending)

After the user closes **TGame and WeGame** and explicitly authorizes the guarded v134 test, install the one v134 UPK only, then launch and test the Prep **six English tabs and their navigation**, Friends **`Mk` header, `Act.` row control, nickname gap at three-digit level**, previously working Friends footer/View controls, v130 Rank Chart tabs and rank names, and existing v122 Skills. If any serious regression occurs, close game and use the exact SHA-guarded v134 `--restore`.

**Current state: READY FOR USER-CLOSED GAME TEST, NOT INSTALLED AND NOT VISUALLY VERIFIED.** v131 Rebirth translation remains deferred. No proprietary binary, decompiled full P-code, or extracted game art was committed to GitHub.
