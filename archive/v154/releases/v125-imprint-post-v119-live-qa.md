# v125 — Post-v119 Imprint navigation in-game verification

**Date:** 2026-10-28. **Status:** live screenshot QA only; no new installed game changes.

A new live screenshot from the current game session displays the **Imprint → Growth** page after the v121 batch installed v119/v120. All five nav labels and top Help label fit.

| Previous displayed label | Current screenshot | Result |
| --- | --- | --- |
| `Imprint` (intended Imprint XP) | **Growth** | Pass — now distinct and fully visible |
| `Collection` | **Collection** | Pass — unchanged |
| `Epic` | **Epic** | Pass — unchanged |
| `Weapon` (intended Weapon Dye) | **Dye** | Pass — now fully visible |
| `Imprint` (intended Imprint Aura) | **Auras** | Pass — now distinct and fully visible |
| `How to F...` | **Help** | Pass — no clipping |

The Growth screen still visibly renders `Lv.`, `Daily`, `Level Up`, two `Claim` buttons, `Today's`, `Login Streak`, and `Tomorrow's`. All remain in English and within their fields. Blank upper reward details and missing daily numeric amounts might reflect state; **do not declare translation failures from the empty view alone**.

## Still unresolved (previously documented v116)

- Chinese Help-dialog paragraphs about the daily-rewards trial and collection progress remain unpatched by v119. The modal was **not reopened** in the v125 screenshot; its remaining text is grounded in earlier v116 evidence.
- Collection center `敬请期待` requires identification of the **actual collection placeholder** text source. A similarly worded phrase elsewhere in the Mark UPK is a Help footnote, not proof of the placeholder source.
- Epic Gallery orb titles are embedded in illustrated content and require asset-specific analysis, not a generic UTF-8 text replacement.
- Blank Growth reward values are unknown state, not a confirmed localization issue.

## Next QA

All changed Imprint navigation controls are now visually verified; no need for additional Imprint tab screenshots. If the user continues this game session, the remaining v119 visual change to check is the **Military Rank Chart subtitle `Rank Info`** (previously `RANK RANK`). The older v117 chart audit covers its other issues and should not be repeated wholesale.

Preserve the installed v108/v111/v112/v119/v120 backups. Separate v122 Standard Heroine item-catalog correction remains prepared, **not applied**. No gameplay restart required to record this v125 audit. No proprietary screenshots or game resources included.