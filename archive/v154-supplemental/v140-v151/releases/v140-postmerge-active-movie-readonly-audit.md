# v140 — Post-merge integrity and active Prep/Gifts movie source audit

**Status: READ-ONLY source audit. No install, restore, backup or game-file mutation. Runtime-selected menu asset not proven.**

## Post-merge verification

On 2026-10-29, rechecked the user's connected Windows game installation and the GitHub repository:

- Repository `armangido/Ni-Zhan-Translations` default branch is **main**. The previously outstanding 12 PRs — #5, #33, #34, #35 and #37–#44 — are merged, with no open PRs immediately before creating this v140 draft.
- The independent, read-only `v139_verify_post_install_independent.py` completed successfully: 8/8 pinned file SHA-256 and size checks passed, including installed v139 BattlePass UPK/config, both original v139 backups, preserved v138 main NewUI UPK/config, user-custom `UTGame.u`, and v127 rank catalog. `NZQQ_v139_Backups/v139_install_manifest.json` is version 139, state `installed_pre_visual_QA`; TGame/WeGame were closed during the check.
- These are **file-integrity checks, not live rendering, workflow or transaction tests**. The user has yet to provide a v139 Pass screenshot after installation. Previously supplied v138 screenshots confirmed Friends Setup **Setup** and **Alerts**, Members and Friends row improvements, but the six Prep tabs and Gifts subtabs still appeared in Chinese.

## New lead: an independent AvatarRoom in NewUI_Two

A read-only scan across the installed UI packages found **another complete menu controller**, not the GFX altered by the earlier v134–v138 experimental attempts.

| Artifact | Exact original installed file SHA-256 | GFX location (absolute offset, size) | GFX SHA-256 |
| --- | --- | --- | --- |
| `TGUI_Movies_NewUI_Two.upk`, 105,570,169 bytes | `60844e6b097d4fae676a03a123fbb670f6224e8e7a8588673630cee406af87f8` | 795,421 / 935,647 bytes | `f10e5b021b2426765d774aa2f9258f3557827b55d2956449d54dd1b386608172` |
| Installed v138 `TGUI_Movies_NewUI.upk`, 203,473,453 bytes | `c80c70a60f6db8bf3390ab01e61f758aa5f5897b63c4e77cd02494c2af133b96` | 2,079,164 / 889,253 bytes | `163681cdcb809cfb7778c570e013740e0b6cfb4bc84c69408228d49d1685f630` |

Both copies have `MainMenuNameArray`, `SubMenuNameArray`, `UpdateMainMenuName`, `GiftBindType`, and `ResearchRoom`, and both GFX have correct same-length `GFX\x09` header lengths and independently verified SHA. FFDec parsed each copy and extracted ActionScript to local **Downloads** for inspection, without modifying installed files:

- **NewUI_Two**: 40,294 XML items; 2,257 ActionScript records. `DefineSprite_2232/frame_1/DoAction.as` and `DefineSprite_2675/frame_1/DoAction.as` have `UpdateMainMenuName()` setting `_CurMenu.label = MainMenuNameArray[i]` without the special translation conditions previously inserted in the other package.
- **Previously patched NewUI**: 38,933 XML items; 2,144 ActionScript records. `DefineSprite_2157/frame_1/DoAction.as` contains the added source-comparison conditions for `猎场`, `塔防`, `钢铁战士`, `宠物觉醒` from the earlier offline/installed experimental translations.
- Native `TGameGfxUI.u` includes references to paths under `../TGUI_Movies_NewUI_Two/...`; previous verified v53/v55 Armory/Background translations were also installed against the `NewUI_Two` family. **This makes it a strong active-movie candidate but is not definitive proof of which AvatarRoom copy the current Prep/Gifts screen instantiates.** Recent local log file scans did not contain usable plaintext package load names.
- Other **independent sources** exist: `TGUI_Movies_NewUI_Two.upk` GFX at 3,133,370 (190,821 bytes) and 9,840,739 (363,206 bytes) contain Pet Awakening display text; the separate `TGUI_Movies_NewUI_PetAwakeOutSide.upk` at offset 59,229 (171,753 bytes) also contains Pet Awakening. Do not assume the sixth tab or Gifts text is in the same implementation.
- Importantly, **the Chinese Gifts Received/Sent captions are NOT literal UTF-8 strings inside the main `NewUI_Two` 935,647-byte menu GFX**, although the movie has `GiftBindType` and dynamic submenu array binding. In contrast, the previously patched NewUI GFX contains literal Chinese Gifts strings in its added code. Because `DefaultUI.ini` already contains English `Received/Sent` but the screenshot remains Chinese, inspect native/runtime overrides before changing the Gifts submenu.

## Safe next steps

1. Use a **read-only runtime asset-binding trace** to establish whether the actual Prep view uses `TGUI_Movies_NewUI_Two` `AvatarRoom` or another movie. Static duplicate-content scans alone cannot prove the active UI.
2. Inspect the exact `UpdateMainMenuName` and `SubMenuNameArrayStr` setters in both NewUI_Two Sprite 2232/2675 and the native `TGUI_MenuHelp.InitMenuData`/UISystemType route. Separate Prep category labels from Gifts subtabs and Pet Awakening; do not perform global Chinese string replacements.
3. Only after source confirmation, prepare a **new** fixed-length, exact-hash, offline candidate for `NewUI_Two`. Preserve the source UPK and its v53/v55 working labels and provide a separate SHA-verified backup/restore. Do not apply while TGame is running or before the user's explicit approval.
4. Request actual **v139 Pass screenshot QA** before claiming the dedicated Pass translations worked. Keep current v139 files installed and backups intact.

## Reproduction

Run the source-only read-only `tools/v140/nzqq_v140_prep_gifts_movie_selection_preflight.py` on the previously SHA-verified Windows client. Its original-file hash checks verify both complete UPKs and both specific GFX and report exact literal counts. This script writes no game or backup files; no proprietary extracted assets or logs are committed.

**Verdict:** v139 is installed, backup/integrity checked and visually unverified; Friends verified; Prep and Gifts remain unresolved. The NewUI_Two duplicate is a strong new trace target, not a confirmed live fix.
