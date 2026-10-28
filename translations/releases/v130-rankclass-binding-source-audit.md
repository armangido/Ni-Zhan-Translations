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

## Required proof before a v130 installer

1. Extract `AllRank_New.swf` into **local-only** GFX inspection storage and disassemble the specific `PageBtnOne`...`PageBtnSix` label-assignment methods. Identify whether each label reads an array index, object property, native callback argument, or test-data fallback. Never commit extracted proprietary GFX or UPK binaries.
2. Follow the calling path for `RankClass` to its actual source and prove the first caption/remaining five `undefined` values. Inspect legacy `TGUI_Movies.upk` only if active code path requires it.
3. Address captions with bounded, six-value defaults only at the verified binding point. Confirm page indices, rank cards, icons, rebirth medal behavior and the existing OK button remain identical.
4. For modal title and subtitle, identify the exact live control hierarchy and geometry rather than changing the v108 `Military Ranks` or v119 `Rank Info` literals blindly.
5. For any eventual binary edit, require the **complete exact currently installed UPK hash**, resource-boundary checks, reversible backups, read-only scan, synthetic apply/restore tests, explicit game-closed guard, and separate in-game screenshots.

**Decision: source finding only.** No `undefined` replacement, `RankClass` patch, game patch, restoration, or executable delivered. Preserve installed v108/v111/v112/v119/v120/v122/v127 and v128 backup chain.
