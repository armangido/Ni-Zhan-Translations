# v126 — Military Rank Chart screenshot QA after v119

**Status:** in-game visual verification, *partial* v119 success. No new game patch or file modification.

The user supplied a screenshot of **Character Information → Rank Chart**, first page containing ranks 1–20, during the game session after v121 installed v119 and v120. The image shows the full 20-card rank grid and all six rank-category tabs. No screenshot binary is included in GitHub.

## What the screenshot proves

| Element | v119 / expected | Actually rendered | Result |
| --- | --- | --- | --- |
| Rank chart subtitle | v119 patched `RANK RANK` → `Rank Info` | **`RankInfo`** (no visible space) | **Partial** — duplicate words gone, spacing still incorrect |
| Chart heading | `Military Ranks` | Overlaps underlying **`Char. Info`** title | **Fail** — modal/parent layer collision |
| Tab 1 | Concise first rank category | `New recruit, no...` truncated | **Fail** — source title or field width |
| Tabs 2–6 | Defined page categories | Five **`undefined`** tabs | **Fail** — likely dynamic tab title/binding, source unproven |
| Rank cards 1–20 | Localized rank names | Chinese rank names remain | **Untranslated** |
| Rank icons and levels | 1–20 with images | Visible in correct 5×4 grid | **Pass** — preserve |
| Modal confirmation | `OK` | `OK` | **Pass** |

The small `RankInfo` might reflect HTML/Scaleform whitespace or field positioning; the screenshot alone does **not** prove its technical cause. The v119 installer source contains the literal `Rank Info` at the previously guarded `<b>...</b>` location. Do not patch it again blindly.

## Existing source evidence (v117)

The earlier [v117 rank chart audit](v117-rank-chart-post-v108-live-audit.md) already covers all **six** pages and reports the 201-record `DefaultRankData.ini` catalogue (GBK text compressed/encrypted with the F4 format). It supplies [candidate English names for ranks 1–100](../ui-rank-levels-1-to-100-candidates-v117.json), but those names are proposed, not officially verified or installed. The source file hash recorded then is `61a2a66f5d62605a78922b94867ce169c6c9bea18ffc07edc24aa9567267d57c`. This is **historical v117 evidence, not a fresh live hash verification in v126**.

Proposed short category headings from the existing six-page screenshot sequence:

| Tab | Rank levels | Candidate |
| ---: | --- | --- |
| 1 | 1–20 | `1–20` |
| 2 | 21–40 | `21–40` |
| 3 | 41–60 | `41–60` |
| 4 | 61–80 | `61–80` |
| 5 | 81–100 | `81–100` |
| 6 | Post-level-100 medals | `Rebirth` |

**Do not globally replace `undefined`.** It occurs in many unrelated game UI locations. Trace the actual tab-title data binding or script first. Likewise, `New recruit, no...` might be a dynamically populated description, not a literal category name.

## Safe next work, no extra login needed

1. Identify the exact title and subtitle text controls in the active Military Ranks Scaleform modal; fix title overlay without changing Character Information labels shared elsewhere.
2. Locate the tab-title logic so all six categories have defined compact labels, preserve actual page-index selection behavior and working rank-card order.
3. Validate `RankInfo` spacing and a shorter subtitle only after identifying the active markup renderer.
4. Review the v117 100-rank English candidate list and rank tier terminology, then create a **reversible shared-rank-catalog patch** only if the intended active render source is confirmed. All non-name fields, icons, and numeric ranks must remain unchanged.
5. Include only source-verified corrections in the next installation batch, along with the separately prepared v122 Skills item-name patch. Keep existing v108/v111/v112/v119/v120 backups.

No new game process or installed-file scan is claimed here. This is a **screenshot audit**, not a completed rank translation or runtime fix.
