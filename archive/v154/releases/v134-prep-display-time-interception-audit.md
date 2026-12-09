# v134 — Prep display-time caption interception: source-only guarded experiment

**Status:** exact consumer established, safe source transformation and independent self-test passed; **Flash binary import is not verified and no v134 package is installed**.

## What the v132 live screenshots proved

After v132, the game launched and showed all six Prep tabs **still Chinese**, despite the installed `UTGame.u` file containing the translated six-entry array. The v132 Friends improvements rendered, with three residual issues already addressed by a separate offline-only v133 candidate. The v130 Rank Chart, v127 ranks 1–100 and v122 Skills must remain protected, while the user has deferred v131 Rebirth names.

## Actual rendering consumer

The active `AvatarRoom` Scaleform GFX is **889,253 bytes**, SHA-256 `896fe58f8b09950709c8cd067bbd186c0054f3414685a95e7ae5bb635e5fb272`. Its `RightTag` sprite (ID **2157**) contains a single root-frame **20,833-byte** `DoAction`, SHA-256 `d7237866d16188a92efe09aefe611821d61c330cfeb303bb4f2eb92b47e65b54`, with 277 original AVM1 constant-pool entries.

The decompiled `RightTag.UpdateMainMenuName()` loops over `MainMenuNameArray`, which is dynamically populated, and sets:

```actionscript
_CurMenu.label = MainMenuNameArray[i];
_CurMenu.addEventListener("click", this, "changeTab");
if (MainMenuTypeArray[i] == _root.AvatarRoom.BindType + 1) { /* selection logic */ }
```

Only the `RightTag` script refers to `MainMenuNameArray` in this GFX export. Its built-in array defaults are English **Weapon, Role, Items, Crates, Favs, Gifts, Skin**, so the six Chinese mode titles seen at runtime originate outside the movie's original default literals. Native symbol scans show `MainMenuNameArray` references in `UTGame.u` and a *separate* five-title table in `TGameGfxUI_New.u` with bind IDs 8, 9, 11, 3, 13. Neither alone is verified as the **actual** active runtime producer; the sixth Pet Awakening value is still ambiguous. Avoid another blind native replacement.

## Source-only solution candidate

The narrowest proven interception point is the **caption assignment**, not the native data producer or menu selection handler. The v134 source tool `tools/v134/nzqq_prep_caption_displaytime_source_v134.py` produces an offline copy of the one decompiled `RightTag` `.as` script, changing only its exact setter to:

```actionscript
var _displayName = MainMenuNameArray[i];
if (_displayName == "猎场") _displayName = "Hunt";
else if (_displayName == "塔防") _displayName = "Tower";
else if (_displayName == "钢铁战士") _displayName = "Steel";
else if (_displayName == "技能") _displayName = "Skill";
else if (_displayName == "变异") _displayName = "Mut.";
else if (_displayName == "宠物觉醒") _displayName = "Pet Awk.";
_CurMenu.label = _displayName;
```

This is *not yet compiled* into a releasable GFX. It intentionally does not change `MainMenuNameArray`, `MainMenuTypeArray`, bind types, click listeners, navigation, other Armory labels or unknown labels. Exact-value translation avoids mapping an unrelated type/index to the wrong category. Existing menu captions that are already English pass through unchanged.

The tool accepts a **previously decompiled** `--input-as` and a separate `--output-as`, refuses direct output to the game tree, refuses overwriting differing output, and has no install or executable/binary write mode. Its `--self-test` ran **successfully on the separate NiZhanTest Linux device**, verifying all six source→English mappings, pass-through of unknown names and seven English Armory defaults, preservation of type navigation statements and rejection of an unexpected setter.

## Flash-import experiment and current blocker

An offline FFDec 26.3.0 `-importScript` experiment was started against the **local-only** original `PrepTabs_Resource.gfx`, with a new output path under:

`C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection\v134_Prep_DISPLAYTIME_EXPERIMENT.gfx`

After starting that import, the connected Windows desktop service stopped responding to further commands. **The import result, its output file, parseability, length and UI function are all unverified.** No retries were issued to avoid duplicate jobs. The experiment only targeted a file under Downloads, not the installed game directory. The separate Linux test device remains available but has neither the specific GFX export nor FFDec installed.

**Release gate before any v134 game change:**
1. Restore verified Windows device responsiveness; check the import process/output without restarting an unknown in-progress import.
2. If the imported GFX exists, independently validate its full SHA, size, FFDec XML structure and decompiled `RightTag` setter; confirm unknown Armory captions still pass through and all events/navigation remain.
3. The target embedded GFX currently has a fixed **889,253-byte** resource budget within the installed v132 UPK. If the recompile enlarges it, **do not splice it into the UPK**; develop a proven exact-size AVM1 alternative instead.
4. Require a new closed-game, SHA-guarded backup/install/restore process and explicit user approval before any live test.
5. Verify all six tabs and switching behavior by screenshot. Preserve current installed v132 files and their verified rollback backups.

**No v134 native, GFX, UPK or game file has been installed.** Source-only proposal; do not merge as a completed translation fix.
