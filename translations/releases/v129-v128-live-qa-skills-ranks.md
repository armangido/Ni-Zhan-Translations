# v129 — v128 live test: Skills and Rank Chart

**Status: both newly installed translations visually verified on the screens tested.** Two user screenshots show Prep → Skills page 3/6 and Character Information → Military Ranks page 1/6, after v128 installed v122 and v127. No game files were changed in this audit.

## Confirmed working

| Feature | Before | After | Finding |
| --- | --- | --- | --- |
| Skills hero card | `Transform into Female Hero (Standard...)` overlaps `Slots:` | **`Heroine (Std.)`** fully visible | **PASS v122** |
| Rank Chart page 1 (levels 1–20) | Chinese rank-card names | All 20 card titles in English | **PASS v127 on page 1** |
| Icons, badge numbers, layout, footer | Rank icons 1–20, OK | Unchanged, legible | Pass |

Examples of rendered rank names: `Recruit`, `Pvt. 2nd I`, `Pvt. 1st I`, `Sr. Soldier I`, `Jr. SgtMaj I`, `Mid. SgtMaj I`, `Sr. SgtMaj IV`, `Cpl. I`. All these fit the available purple title strips. These are provisional compact names, **not official rank terminology**. Screenshot only proves levels 1–20; source-hash checks verify that v127 has installed 100 names but do not prove in-game appearance on pages 2–5.

The live read-only v128 check reported `[INSTALLED]` for both v122's item catalog and v127's rank catalog while `TGame.exe` was running. This confirms the current installed binaries match the respective patch receipts. No changes were made by this scan.

## Rank Chart problems unchanged

1. **Five category tabs display `undefined`**; tab 1 reads `New recruit, no...` and is clipped. These should be addressed by tracing the active tab title binding rather than globally changing `undefined`.
2. The `Military Ranks` title still visually intersects the underlying `Char. Info` title — requires modal/parent header layering correction.
3. The small subtitle still appears `RankInfo` without a visible space, even though v119's source patch contains `Rank Info`; verify exact markup and whitespace treatment.
4. Six Skills category tabs remain Chinese; outside the v122 scope.

Earlier v117 and v126 audits map all six rank-chart pages and identify rank-category and RankName data. Do not request the same 100 rank screenshots again just to rediscover known localization sources. Before any direct UI binary patch, identify the actual live text control and require complete post-v119 UI package hash/offset guards.

**Next work:** source trace for rank-chart tab population and title overlap. Preserve v108/v111/v112/v119/v120/v122/v127 backups. Do not reapply successful patches to the running game. Screenshots and game resources are not committed.
