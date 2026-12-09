# v130 — Rank Chart Scaleform RankClass binding source audit

**Status: read-only source trace. No installer or game-file modification.** Conducted 2026-10-28 on the installed Windows client following the merged v129 screenshot QA. TGame was not stopped, patched, relaunched, or interacted with.

## Exact active-source candidate

The installed `TGame/CookedPC/UI/TGUI_Movies_NewUI.upk` is 203,473,453 bytes with SHA-256 `d595c4e43cb4737bf380d861ea397813c638f4e1c348616f2439fd5ce618f347`.

Its embedded `TGUI_Movies_NewUI\\AllRank_New.swf` resource has the validated `GFX\x09` header at **absolute byte offset 1,691,492**, declared length **111,058 bytes**, end **1,802,550** (exclusive), and resource SHA-256 `8b246ea41e82793e116b05a8dc83c33db844ebf70ddaf7cf547b58134980ab40`. The name is stored in the resource header's preceding package metadata. This is the highest-confidence movie candidate for the active Military Ranks chart because the installed v119 `Rank Info` substring belongs to this resource and was visibly updated after v119.

The resource's script/constant area near absolute offset 1,726,369 contains these symbols together, in sequence: `InitTestData`, `PageBtnOne`, `label`, `RankClass`, `PageBtnTwo` through `PageBtnSix`, `ShowRankList`, `RankList`, `dataProvider`, `PageNum`, `RankListDatas`, `slice`. This strongly associates the six tab labels with a `RankClass` binding, but **constant-pool proximity does not reveal exact bytecode operations or establish which external caller passes the value**.

Within the exact 111,058-byte resource, plain UTF-8 literal occurrences are:

| String | Hits |
| --- | ---: |
| `RankClass` | 1 |
| `PageBtnOne` | 4 |
| `PageBtnSix` | 4 |
| `RankListDatas` | 2 |
| `undefined` | **0** |
| `New recruit` | **0** |
| `Rank Info` | 1 |

The resource includes Chinese category names **新兵 / 士官 / 尉官 / 校官 / 将官 / 高阶元帅** in its bytecode/string data. These are *not* proof that six live tab fields are populated from those exact embedded values; their proximity to `InitTestData` makes test/default data a plausible role. The first observed `New recruit, no...` and five observed `undefined` labels are not literal UTF-8 strings inside this specific embedded resource. They may be runtime values, dynamically formatted values, or values from another source; **the exact failure mechanism remains unproven**.

The older `TGUI_Movies.upk` also contains `AllRank_New.swf` / `RankClass` signatures. Do not patch both packages speculatively. In-game screenshot evidence establishes that the v119-updated NewUI text rendered; it does not establish every tab setter's actual execution path.

## Separate data catalog

The *installed* F4-encrypted `TGame/Config/DefaultRankData.ini` is 3,108 bytes with SHA-256 `4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa`; decoding in memory confirms 201 `RankDatas` entries and the installed v127 English `RankName` strings. The rank records contain `Level`, `RankName`, `ExpValue`, `Node`, `Skill`, `CommodityIDList`, and `ItemIDList` — not `RankClass`. **Do not modify the 100 `RankName` mappings to fix category tabs.**

The installed `CookedPC/TGameGfxUI.u` (15,396,332 bytes, SHA-256 `03574ac45065f6e33e539ec62c9f5c0a69168881b08945f0c531ae1fa6170e78`) had zero plain UTF-8 hits for `RankClass`, `PageBtnOne`, `ShowRankList`, `AllRank_New`, or `RankListDatas`. This **does not** rule out compiled UnrealScript/native callers, hashed names, encoded strings, or other packages.

## Known live UI findings carried forward from v129

- The rank cards and page selection work; levels 1–20 were visually verified in English. Earlier v117 screenshots establish pages 1–5 at 20 cards each and page 6 as rebirth medals.
- Five tabs display `undefined` and the first shows clipped `New recruit, no...`. Recommended *display candidates*, **not patch instructions**, are `1–20`, `21–40`, `41–60`, `61–80`, `81–100`, `Rebirth`.
- `Military Ranks` overlaps the parent `Char. Info` title. This needs modal/parent visibility or geometry tracing; string edits alone are not a demonstrated fix.
- The exact `Rank Info` text exists at the guarded v119 patch location, **absolute byte offset 1,732,421**, while the screenshot shows `RankInfo` visually. Do not assume a missing source space. Investigate renderer/font/spacing/text-field geometry.

## Original pre-disassembly checklist (see follow-up results below)

## Required proof before a v130 installer

1. Extract `AllRank_New.swf` into **local-only** GFX inspection storage and disassemble the specific `PageBtnOne`...`PageBtnSix` label-assignment methods. Identify whether each label reads an array index, object property, native callback argument, or test-data fallback. Never commit extracted proprietary GFX or UPK binaries.
2. Follow the calling path for `RankClass` to its actual source and prove the first caption/remaining five `undefined` values. Inspect legacy `TGUI_Movies.upk` only if active code path requires it.
3. Address captions with bounded, six-value defaults only at the verified binding point. Confirm page indices, rank cards, icons, rebirth medal behavior and the existing OK button remain identical.
4. For modal title and subtitle, identify the exact live control hierarchy and geometry rather than changing the v108 `Military Ranks` or v119 `Rank Info` literals blindly.
5. For any eventual binary edit, require the **complete exact currently installed UPK hash**, resource-boundary checks, reversible backups, read-only scan, synthetic apply/restore tests, explicit game-closed guard, and separate in-game screenshots.

**Decision: source finding only.** No `undefined` replacement, `RankClass` patch, game patch, restoration, or executable delivered. Preserve installed v108/v111/v112/v119/v120/v122/v127 and v128 backup chain.

## v130 follow-up: decompiled ActionScript and layout — binding confirmed

**Source of evidence:** the exact pinned 111,058-byte `AllRank_New.swf` was exported to a *local-only* `Downloads/NZQQ_v130_Rank_Inspection` folder after SHA-256 validation, using FFDec 26.3.0 already present on the authorized Windows PC. FFDec produced 109 ActionScript export entries and a local-only XML structure export. Neither the extracted GFX, XML, nor decompiled game source has been pushed to GitHub; only narrow source-derived observations follow. Original installed UPK was opened **read-only**, not re-packed or edited.

### Runtime order and confirmed tab setter

The frame-1 `DoAction` script defines `RankClass = new Array()` and `bIsTest = false`. The `onLoad` handler wires button clicks and calls `OnInitialize()`. That method first makes `flash.external.ExternalInterface.call(MovieName + ":AS_NotifyLoaded")`, where `MovieName = "AllRank_New"`. It conditionally calls `InitTestData()` **only if** `bIsTest` is true, then directly assigns six labels:

~~~actionscript
PageBtnOne.label = RankClass[0];
PageBtnTwo.label = RankClass[1];
// same pattern for indices 2, 3, 4
PageBtnSix.label = RankClass[5];
~~~

There is **no defined-item check, text fallback, or caption refresh** in the identified movie's frame-1 code. The only RankClass assignments within this decompiled frame are inside the *disabled* `InitTestData()` branch, where the six Chinese class names are test data along with synthetic rank lists and awards. **Never turn on `bIsTest`: it would replace real rank/reward display data with test fixtures.**

`OnPageBtnOneClicked` through `OnPageBtnFiveClicked` each use `RankListDatas.slice(...)` with `PageNum = 20`; `OnPageBtnSixClicked` switches to `ShowReBornRankList()` and `ReBornRankListDatas`. The existing six-page controls are functional independently of the tab caption text. The decompiled imported `gfx.controls.Button` label setter stores the assigned value and places it into `textField.text` when initialized; it contains **no undefined/null normalization**. These code paths explain how missing array elements may appear as `undefined` on buttons, though they do **not** establish why the native caller has not furnished all six values.

The external `AllRank_New:AS_NotifyLoaded` callback is the high-priority native data handoff to trace. The script's synchronous notification then immediate indexing also admits a **timing** problem as an alternative to **missing/malformed host data**; either explanation remains hypothetical until a native trace confirms the actual values and time of assignment.

### Exact Scaleform placement (twips / 20 = local pixel coordinates)

| Control | Display/script source | Local x | Local y | Detail |
| --- | --- | ---: | ---: | --- |
| `PageBtnOne` | imported `RadioButtonTab3` | 375 | 175 | depth 271, import from `../Library_New/NewLibrary.swf` |
| `PageBtnTwo` | imported `RadioButtonTab3` | 559 | 175 | depth 276 |
| `PageBtnThree` | imported `RadioButtonTab3` | 743 | 175 | depth 281 |
| `PageBtnFour` | imported `RadioButtonTab3` | 927 | 175 | depth 286 |
| `PageBtnFive` | imported `RadioButtonTab3` | 1111 | 175 | depth 291 |
| `PageBtnSix` | local sprite `Button2222` | 1295 | 175 | depth 15, different control source |
| `Military Ranks` (`TeamName_txt`, character 145) | local `DefineEditText` | 372 | 92 | source literal `Military Ranks    `; approx. 300px text bounds |
| `Rank Info` (character 146) | local `DefineEditText` | 377 | 130 | source contains HTML with `<b>Rank Info</b>`; approx. 200px bounds |

The chart's own title/subtitle are **distinct controls**. This movie does not itself identify the underlying Character Information `Char. Info` title or its modal visibility policy, so a full title-overlap fix requires examining the parent modal/scene hierarchy. `Rank Info` is in source with a space, HTML bold markup, letterSpacing 1.5, and `kerning="0"`; a missing byte is not the demonstrated problem. Tabs 1–5 are instances of externally imported `RadioButtonTab3`; exact text-field width must be checked in the imported asset before planning any geometry changes. The sixth tab is not the same sprite type.

### Revised patch strategy

1. **Now proven:** active movie, frame-1 label setters, lack of null guards and refresh, button event/page slicing, local placements, source of first five imported controls.
2. **Still necessary:** identify the actual native `AS_NotifyLoaded` caller and the populated `RankClass` array length/contents at the first `OnInitialize`. Do not assert that the server is sending five null values from screenshots alone.
3. **A promising scoped design, not yet implemented:** handle all six tab display captions at the verified frame-1 setter with compact deterministic per-tab fallbacks, while preserving the native data, click handlers, rank lists and awards. A source edit must first be proven reproducible on a **local-only cloned** GFX/UPK with exact binary guards and a restore plan. It may not be a safe fixed-size patch.
4. For title overlap, resolve parent Character Information visibility/z-order on opening `AllRank_New`; do not alter shared `Char. Info` text or the already-working `Military Ranks` title blindly.
5. For subtitle and tab widths, test the exact renderer/font and imported `RadioButtonTab3` bounds offline first.

**Result:** Direct ActionScript binding proven; source-only documentation updated, **no live client patch**. All v122/v127 working translations retained.


### Imported tab dimensions verified against installed Library_New package

The cached v110 local-only `NewLibrary_From_Library_New.gfx` resource was compared **byte for byte** with the same 277,718-byte resource at absolute offset **20,910,358** inside the *currently installed* `CookedPC/UI/Library_New.upk` (package size **138,602,760 bytes**). Both resource hashes are SHA-256 `31c52da10f5020dc3f5daca73aff79d10da8f1f95ee958f4aa3aa7e62e5197ff`, confirming the cached exported import is an exact current-source match.

Local FFDec XML identifies exported `RadioButtonTab3` as sprite ID **583** in the imported movie. Across its visible states, the six embedded `textField` variants use `RECT Xmin=-40, Xmax=3560` twips (a **180px text field**), `fontHeight=480` twips (**24px**), and `autoSize=false`. The five instances in the rank chart sit exactly **184px apart**. Their available display width is therefore tight; a direct long English rank-class translation is unsafe.

The compact ASCII design candidates `1-20`, `21-40`, `41-60`, `61-80`, and `81-100` are deliberately only 4–6 characters and should be tested with this font. `Rebirth` is the sixth page's candidate but uses a **different local sprite** (`Button2222`), so it needs independent width validation. Text-field dimensions alone do **not** prove on-screen fit. **No import control, font or shared library asset should be patched** merely to correct undefined captions.

**Final v130 read-only status:** frame-1 setter, imported asset source, source hashes, tab fields and local coordinates confirmed; native value handoff and parent z-order remain unknown. No game file edits or installation were performed.


## Local-only prototype feasibility and no-write recheck

A **source-only prototype** changed exactly six decompiled `DoAction.as` caption assignments to fixed `1-20 / 21-40 / 41-60 / 61-80 / 81-100 / Rebirth` strings in a **separate local file**. It left `OnPageBtn*Clicked`, `RankListDatas`, `ReBornRankListDatas`, and `bIsTest=false` untouched in the edited source. FFDec 26.3.0 experimental AS1/2 `-replace` *did* generate a new local candidate GFX, but the result **is not safe for direct package installation**:

| Offline file | Bytes | SHA-256 |
| --- | ---: | --- |
| Exact installed-source GFX clone | 111,058 | `8b246ea41e82793e116b05a8dc83c33db844ebf70ddaf7cf547b58134980ab40` |
| Experimental rebuilt candidate (local only) | **111,973** | `bca8f4277e67e9587ac3e912c202127c8e98e1820894d426ef4c4a746f22243c` |

The experimental candidate is **915 bytes larger** and differs at many positions in the existing byte range. Because the embedded GFX is a fixed-bounded resource inside a structured UPK, *do not overwrite the package resource at its original offset with this output*. No patch package, installer, game file, script/asset binary, or executable was committed.

Separately, FFDec exported the original **AVM1 P-code** for `frame_1/DoAction`; this independently corroborates the `OnInitialize` sequence: external `AS_NotifyLoaded` call, conditional test-data branch, then six `GetVariable(RankClass)` + indexed `GetMember` + button `SetMember(label)` operations. There are no fallback checks in that sequence. This supports the decompiled AS1/2 conclusion but does not prove the native caller's values.

Read-only post-prototype v128 scan on 2026-10-28: `[INSTALLED] v122 matching installed catalog hash` and `[INSTALLED] v127 rank names, 100 translated RankName fields`; both report **no changes**. `TGame.exe` was still running. This is **not** an in-game v130 fix test.

### Release gate

**Blocked:** no v130 installer until a bounded, structurally valid patch path is demonstrated on a local clone; exact installed UPK hash, original GFX length, unchanged unrelated actions/graphics, dry-run/rollback, and game-closed application must all pass. The native `RankClass` callback and parent `Char. Info` z-order remain follow-ups. Keep this PR draft; do not merge a speculative installer. The successful v122/v127 translations are confirmed unaffected.


## v130 continuation: fixed-length AVM1 patch and guarded offline staging — **validated offline**

This section supersedes the earlier *oversized FFDec rebuild* blocker for **binary size only**. It does **not** clear the live-install or screenshot-QA gate.

### Mechanism

Using the original ActionScript/P-code evidence, a custom Python prototype operates **only** on the exact SHA-pinned `AllRank_New.swf` byte range in `TGUI_Movies_NewUI.upk`:

- The root frame's `DoAction` is exactly **5,487 bytes** at relative GFX offset **34,786** (the full GFX is at UPK absolute offset **1,691,492**). All bytes outside this one ActionScript region are preserved.
- Its first `ActionConstantPool` occupies the exact original **1,513-byte** payload with **132 entries**. Six previously unused *in normal gameplay* Chinese test-class strings (indices 22–27) are replaced by compact English page labels. The reclaimed ten bytes accommodate one unreferenced dummy string at the **end** of the pool; the count becomes **133** without shifting existing indices, changing any script/tag lengths, or resizing the GFX.
- Exactly six `OnInitialize` setter sequences are recognized using full opcode-and-index guards. Their RHS gets the relevant constant-pool English label; obsolete `RankClass[index]` lookup instructions are replaced in-place by **AVM1 ToString** operations (which preserve the value when it is already a string) with the same instruction-byte count. `PageBtnOne...Six` and their `SetMember(label)` instructions remain. The external `AS_NotifyLoaded` call is retained, as are page slicing, rebirth selection, and all rank/award data arrays.
- The Chinese `InitTestData` mock class labels now contain those English category strings if someone **manually enables the disabled test mode**. The script never enables `bIsTest` and never changes the installed rank catalog.
- The candidate labels are **`1-20`, `21-40`, `41-60`, `61-80`, `81-100`, `Rebirth`**. The change is confined to their display assignments; exact visual fit remains untested in game.

### Independent offline validation

| Check | Source | Candidate | Result |
| --- | --- | --- | --- |
| Embedded GFX bytes | 111,058 | **111,058** | No size change |
| Embedded GFX SHA-256 | `8b246ea41e82793e116b05a8dc83c33db844ebf70ddaf7cf547b58134980ab40` | `b2dbe6a353e6040624b119a52657acbd54b1810bf266d1c227deb5caa6c4d198` | Exact expected target |
| Full UPK bytes | 203,473,453 | **203,473,453** | No size change |
| Full UPK SHA-256 | `d595c4e43cb4737bf380d861ea397813c638f4e1c348616f2439fd5ce618f347` | `6e47ff68253e54c3758619f7c2e7167f9b53acf03a7392dce09002720a457159` | Exact expected staged output |
| Parsed XML nodes | 7,508 | 7,508 | Only one `DoActionTag.actionBytes` differs |
| FFDec 26.3.0 AS2 export | 109 scripts | 109 scripts | All underlying non-frame-1 XML/script bytecode unchanged |

FFDec's decompiler did add four *inferred variable declarations* in the displayed `CoreList.as` text on the candidate export, but the separate structural XML comparison verified **no change to `CoreList` action bytes**. This is a display-only difference in decompiled output, not a game-code modification.

A structurally valid **203-MB UPK copy** has been staged only under `C:\Users\Admin\Downloads\NZQQ_v130_Rank_Inspection\TGUI_Movies_NewUI_v130_OFFLINE_CANDIDATE.upk`. An idempotent rerun confirmed it matches the expected hash. Neither this binary nor any extracted proprietary game script/GFX/XML is in the repository.

### Guarded tool committed (no installation mode)

`tools/v130/nzqq_rank_tabs_offline_stage_v130.py` accepts `--source-upk` and **exactly one** of `--scan` or `--stage-output`. It enforces the original *full package* SHA-256, exact embedded GFX SHA-256/size/header, exact 132-entry constant pool and 6 original setter opcodes, exact 111,058-byte output and candidate resource hash, no other UPK changes, and an offline-only output destination. It **has no --apply or game-writing mode**. If Python is run with `-O`, it refuses to start because optimized Python disables assertions. A negative test confirmed stage output **inside TGame** is rejected with **no file created**; another confirmed the `-O` rejection.

**The live game remained running and the installed UPK was not changed.** The previous v122/v127 successful translation guards still apply. Use this source-only tool for audit and offline staging only; do not copy the staged package into `TGame` while the game is running.

### Remaining release gate

1. Confirm the native `RankClass` handoff/initialization timing if possible; the static caption override will hide bad values but does not fix the native data source.
2. Run an **offline runtime test** of the fixed-length patched GFX with a compatible Scaleform/AVM1 harness if available. FFDec parse success is *not* equivalent to a running client rendering.
3. Test in the game **only after it is closed**, with an independent guarded installer/backups/restore plan and explicit user approval for an actual game mutation. Confirm all six labels, rank pages 1–100, rebirth, title layering, subtitle and the unaffected v122/v127 translations by screenshots.
4. Treat parent modal `Char. Info` overlap and the `Rank Info` spacing/geometry as separate outstanding issues.

**Status:** fixed-size binary patch verified offline and scan/stage tool source pushed; **no live installation, not merged, draft PR remains open**.


## v130 live-machine installation (2026-10-28) — **installed, awaiting visual QA**

At the user's request following confirmation that Ni Zhan had been closed, the **guarded** v130 installer ran on connected Windows PC `DESKTOP-BTFD6M9`. The game and WeGame processes were checked closed before backup creation and before the atomic package swap. The exact source hash and staged candidate hash were both verified, and a separate package comparison proved all bytes outside the single pinned GFX range matched. Installation returned **`V130_INSTALLED_VERIFIED`**.

| Artifact or guard | Result |
| --- | --- |
| Game file changed | Only `TGame/CookedPC/UI/TGUI_Movies_NewUI.upk` |
| Installed v130 package SHA-256 | `6e47ff68253e54c3758619f7c2e7167f9b53acf03a7392dce09002720a457159` |
| Source v129/v119 UI package SHA-256 | `d595c4e43cb4737bf380d861ea397813c638f4e1c348616f2439fd5ce618f347` |
| Installed / backed-up package bytes | 203,473,453 / 203,473,453 |
| Verified pre-v130 backup | `C:\Users\Admin\Downloads\NZQQ_v130_Backups\TGUI_Movies_NewUI_pre_v130.upk` (exact original SHA) |
| Install manifest | `C:\Users\Admin\Downloads\NZQQ_v130_Backups\v130_install_manifest.json` (state `installed_pre_live_QA`) |
| Committed install/restore source | `tools/v130/nzqq_v130_install_restore_guarded.py` |
| Older version backups | Preserved; no old backup was overwritten |
| Independent v122 scan | `[INSTALLED] v122 matching installed catalog hash; no changes` |
| Independent v127 scan | `[INSTALLED] v127 rank names, 100 translated RankName fields. No changes.` |
| `DefaultRankData.ini` SHA-256 | `4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa`, unchanged |
| Game launch / live Rank Chart QA | **Not yet performed** |

The installer has mutually exclusive `--preflight`, `--install`, `--restore` modes, checks for running game/launcher processes, requires exact full-file SHA-256 and lengths, refuses unexpected state, creates a verified backup in `Downloads/NZQQ_v130_Backups`, and uses a temporary file in the game directory followed by atomic `os.replace` only while closed. `--restore` is guarded against overwriting a package that is not the exact v130 hash and restores the verified pre-v130 backup. It was not necessary to run a restoration. The staged UPK and prior backup remain available outside the installation.

**Next step for user:** launch Ni Zhan, open Character Info → Military Ranks, and inspect all six captions, rank pages 1–100 and rebirth page; report screenshot or visible text and any issues. Also spot-check `Heroine (Std.)` and translated rank names. The existing `Char. Info` title overlap and `Rank Info` rendering issues are separate and not fixed here.

**Release state:** v130 is **installed and checksum-verified but not live-QA approved**. PR remains **draft/unmerged** until gameplay screens confirm the result. Do not claim the graphical defect is fixed solely from the static check.


## 2026-10-28 live screenshot QA — tab caption goal achieved

The user launched the game after the v130 guarded install and supplied a screenshot of Character Info → Military Ranks with the **Rebirth tab selected**. The screenshot visibly confirms **all six tab captions** (`1-20`, `21-40`, `41-60`, `61-80`, `81-100`, `Rebirth`) with **no `undefined`**, along with a functioning ten-medal Rebirth grid and an OK button. The user independently reports **levels 1–100 are fine**. This establishes **v130 tab-caption visual QA passed**; it does not prove every subpage click was individually re-tested.

**New, separate v131 issue:** ten medal names below the rebirth icons remain Chinese. Read-only F4/GBK source tracing confirms these are 100 `RankDatas` records at levels **101–200** inside `Config/DefaultRankData.ini`, grouped ten per title. They must not be patched again in the active GFX UI or by replacing `undefined`. Separate v131 source-only translation work follows. The old `Char. Info` overlay and tight `Rank Info` spacing are still visually present and remain outside the v130 tab-label scope.

No screenshot binary or proprietary asset has been committed to this PR.
