# v105 — Skills pages 4–6 screenshot audit (2026-10-28)

This source-only audit extends the [v104 Skills/Character audit](v104-skills-character-audit.md). The user supplied three live screenshots while the game was open. **No original screenshots, game assets or patched files are committed.** No client binary modifications were made.

## Visual findings

- **Page 4/6:** The long skill-card names for Ciri, Dragon Princess - Empress of Judgment, Blasphemous Angel, Longxi, Lingyu, Loving Angel and Fallen Angel collide with the `Slots:` text or exceed card boundaries. Dragon Princess and Zeta Armor are short enough and should remain unchanged.
- **Page 5/6:** Radiant Night Angel, Lingshuang, Wangshu, Liying and Yingxuan overflow into the slot indicators, while Bullet Time, Brothers in Arms and Final Stand are visually readable. Another long `Transform into a Hero` string persists (see v104 proposal).
- **Page 6/6:** Only one Bullet Time card is shown; the rest are empty. **Do not count empty cells as untranslated text**.
- **Shared across pages 4–6:** Six Chinese tab labels remain; the full green Skills-help sentence overflows past the right panel boundary; a voucher reminder popup can cover the tabs in the screenshot.

The current English names are often semantically acceptable but too verbose for the game-card layout. One card showing `Dragon Princess - Empress of Judgm...` on page 4 is the exact existing v72 mapping `龙姬-裁决女帝` → `Dragon Princess - Empress of Judgment`, **not** Ghost Princess.

## Exact existing Chinese → English sources

Compared the five complete English-Translations-v72-part-*.json mappings with the observed English text. Confirmed these exact mappings:

| Page | Existing Chinese key | Current v72 English | Candidate short Skills-card display |
| --- | --- | --- | --- |
| 4 | 龙姬 | Dragon Princess | Keep Dragon Princess |
| 4 | 变身女英雄希里 | Transforming Heroine Ciri | Heroine Ciri |
| 4 | 泽塔装甲 | Zeta Armor | Keep Zeta Armor |
| 4 | 龙姬-裁决女帝 | Dragon Princess - Empress of Judgment | Dragon Empress |
| 4 | 变身女英雄-圣渎天使 | Transforming Heroine - Blasphemous Angel | Blasphemous Angel |
| 4 | 变身女英雄-龙曦 | Transforming Heroine - Longxi | Heroine Longxi |
| 4 | 变身女英雄-绫羽 | Transforming Heroine - Lingyu | Heroine Lingyu |
| 4 | 变身女英雄-慈爱天使 | Transforming Heroine - Loving Angel | Loving Angel |
| 4 | 变身女英雄-堕落天使 | Transforming Heroine - Fallen Angel | Fallen Angel |
| 5 | 变身女英雄-辉夜天使 | Transforming Heroine - Radiant Night Angel | Radiant Night |
| 5 | 变身女英雄-凌霜 | Transforming Heroine - Lingshuang | Heroine Lingshuang |
| 5 | 变身女英雄-望舒 | Transforming Heroine - Wangshu | Heroine Wangshu |
| 5 | 变身女英雄-璃璎 | Transforming Heroine - Liying | Heroine Liying |
| 5 | 变身女英雄-影璇 | Transforming Heroine - Yingxuan | Heroine Yingxuan |
| 5 | 战场兄弟 | Brothers in Arms | Keep Brothers in Arms |
| 5–6 | 子弹时间 | Bullet Time | Keep Bullet Time |

The full key/value record, original v72 part number and per-page display proposal are stored in [ui-short-label-candidates-v105.json](../ui-short-label-candidates-v105.json). No source match establishes that the engine will automatically select these aliases; an actual implementation needs a verified Skills-card-specific rendering or catalog-field route.

## Implementation notes for the later patch

1. Preserve the full v72 translations for inventory, skill details and other windows; shortened names should only appear inside Skills grid cards.
2. Investigate the Slots label and icon group width before choosing the final maximum character count; 12 shorter aliases are **not yet fit-tested**.
3. Fix the repeated green help overflow once at the active movie, not once per page. Check the correct GFX `TextField` location and layout before any UPK edit.
4. Match the six Chinese category tabs to the active movie. Do not blindly replace duplicate labels in unrelated TaskSystem submenus.
5. When applying later, close TGame, use source-checked backups and verify pages 3–6 in game.

**Status: screenshot-audited, v72 glossary keys identified; no installed patch or in-game fit verification.**
