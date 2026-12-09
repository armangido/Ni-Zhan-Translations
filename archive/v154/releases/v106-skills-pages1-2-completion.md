# v106 — Skills pages 1–2; six-page audit completed (2026-10-28)

**Status:** all six Skills-page screenshots examined; no installed patch, no edited UPKs, and no original screenshots committed. This audit extends [v104 page 3](v104-skills-character-audit.md) and [v105 pages 4–6](v105-skills-pages4-6-audit.md).

## Screenshot findings

**Skills page 1/6:** All ten card names are English: Paratrooper, Heavy Firepower, Weapons Expert, Quick Draw, Pain of Death, Skill Master, Rapid-Fire Action, Bloody Harvest, Light-Fingered Theft and Strong Constitution. Names are generally readable. Light-Fingered Theft and Strong Constitution are close to card boundaries but not clearly clipped in the screenshot; **retain them unless a measured fit test shows otherwise**.

**Skills page 2/6:** All ten card names are English: Fast-Acting Medicine, First Aid, All or Nothing, Adrenaline Shot, Ammunition Master, Death Stimulant, Invisibility Skill, Electronic Hacker, Fast Reload and Overactive. Fast-Acting Medicine starts immediately beside the slot indicators; other labels are readable. The existing short skill names do not need global shortening.

Both pages have exactly the same *six untranslated Chinese tabs* and a green help sentence that renders past the available width:

| Chinese tab | Suggested full English | Compact candidate (not applied) |
| --- | --- | --- |
| 猎场 | Hunting Grounds | Hunt |
| 塔防 | Tower Defense | Defense |
| 钢铁战士 | Steel Warrior | Steel |
| 技能 | Skills | Skills |
| 变异 | Mutation | Mutation |
| 宠物觉醒 | Pet Awakening | Pet Awaken |

The current help is `Skills on this page are available only in PvE and Versus modes. Equipped skills cannot exceed your total skill slots.` A shorter candidate is `PvE / Versus only. Stay within your skill-slot limit.`, but first establish which active movie and text field are used. Do not patch multiple inactive copies blindly.

## Exact existing v72 mappings verified

Thirteen of the twenty visible page 1/2 skill names match existing **whole-value English translations** in the repository's five-part v72 dictionary, with their corresponding Chinese sources:

| Page | Chinese source | Current English | Existing v72 part |
| --- | --- | --- | --- |
| 1 | 空降兵 | Paratrooper | 04 |
| 1 | 重装火力 | Heavy Firepower | 04 |
| 1 | 快枪手 | Quick Draw | 02 |
| 1 | 技能大师 | Skill Master | 03 |
| 1 | 血腥收割 | Bloody Harvest | 04 |
| 1 | 顺手牵羊 | Light-Fingered Theft | 04 |
| 2 | 速效药 | Fast-Acting Medicine | 04 |
| 2 | 急救术 | First Aid | 02 |
| 2 | 强心针 | Adrenaline Shot | 02 |
| 2 | 死亡兴奋剂 | Death Stimulant | 03 |
| 2 | 隐身技 | Invisibility Skill | 04 |
| 2 | 电子黑客 | Electronic Hacker | 03 |
| 2 | 快速换弹 | Fast Reload | 02 |

The remaining seven screenshot strings are **Weapons Expert, Pain of Death, Rapid-Fire Action, Strong Constitution, All or Nothing, Ammunition Master, and Overactive**. None is an exact translated value in `English-Translations-v72-part-01.json` through `part-05.json`. Their source keys may be in another runtime catalog, locale resource or embedded movie; **do not invent their original Chinese values**.

A machine-readable per-card review including page/position, actual English, verified original Chinese (or null) and fit observations is in [ui-skill-pages1-2-audit-v106.json](../ui-skill-pages1-2-audit-v106.json).

## Six-page Skills completion summary

| Pages | Card text | UI / layout status |
| --- | --- | --- |
| 1–2 | 20 English names; mostly readable | Same six untranslated top tabs and green help overflow |
| 3 | Long English skill names and some cramped equip/remove controls | Names overlap Slots indicators and neighboring fields; see v104 |
| 4 | Heroine transformation names and Dragon Princess variant overflow | Exact v72 names and short display candidates recorded in v105 |
| 5 | More Heroine transformation names overflow | Existing short Final Stand, Bullet Time and Brothers in Arms labels should remain |
| 6 | One Bullet Time skill card; rest intentionally empty | No missing translations inferred from blank cards |

**High-priority fixes when full patch work resumes:**

1. Confirm the active `Skills` Scaleform movie and target only the six tab captions using contextual references, not duplicate strings in unrelated UI.
2. Resolve the always-overflowing green help at the original text-field/layout level; a shorter sentence is a candidate, not a confirmed binary-safe edit.
3. Keep readable skill names from pages 1–2. For pages 3–5, add Skills-card-only short aliases keyed to exact original entries or adjust field width/font; keep the full names in detailed views.
4. Test the `Slots:` group, clipping bounds, hover behavior and button text on actual game pages 1–6.
5. Only after closing TGame, back up, checksum-guard and install targeted reversible patches, then visually verify.

**No patch was applied.** The live game and the project's global v72 translations remain unchanged.
