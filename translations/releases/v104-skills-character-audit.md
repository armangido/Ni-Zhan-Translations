# v104 — Skills and Character Information UI audit (2026-10-28)

**Status:** screenshot-observed translation candidates and **read-only** installed-source verification. No game binary patch or artwork is included.

## Screens examined

1. Skills page 3/6: untranslated category tabs and loadout badge, several long skill names overlapping slot indicators, cut-off Remove button, and green instructional text truncated beyond the panel.
2. Character Information > PvP Mode: untranslated heading, settings, rank and statistics labels, and mixed-language tabs. The displayed subtitle contains a literal English typo.

The screenshots are references only. Do not commit original UPK, GFX, TGA, screenshots, or extracted assets.

## Skills: tab and indicator glossary

| Chinese | Full English | Compact UI candidate | Context |
| --- | --- | --- | --- |
| 猎场 | Hunt / PvE | PvE | Verify terminology against other modes |
| 塔防 | Tower Defense | Defense | Narrow tab |
| 钢铁战士 | Steel Warrior | Steel | Mode name provisional |
| 技能 | Skills | Skills | Already-translated v72 glossary uses singular Skill |
| 变异 | Mutation | Mutation | Narrow tab |
| 宠物觉醒 | Pet Awakening | Pet Awaken | v72 glossary has full Pet Awakening |
| 背包 4 | Loadout 4 | Bag 4 | Narrow yellow badge |
| 精英 | Elite | Elite | May be icon texture rather than label |

## Skills: English overflow and abbreviations

| Current displayed text | Candidate short display text | Problem |
| --- | --- | --- |
| All Evils Return to Their Origin | Evil Returns | Collides with Slots and appears in loadout bar |
| Ghost Princess – Empress of Judgment | Ghost Princess | Collides with slot counter and neighboring card |
| Transform into a Hero | Hero Form | Long card text |
| Female Hero Transformation (Advanced) | Heroine (Adv.) | Overflows card |
| Transform into Female Hero (Standard) | Heroine (Std.) | Overflows card |
| Transforming Heroine Sarah | Heroine Sarah | Overlaps Slots |
| Transforming Heroine Rita | Heroine Rita | Overlaps Slots |
| Remove | Off (provisional) | Button crops after Remo; confirm this is unequip |
| Skills on this page are available only in PvE and Versus modes. Equipped skills cannot exceed your total skill slots. | PvE / Versus only. Stay within your skill-slot limit. | Green one-line help overflows right edge |

Already readable skill names such as Group Heal, Robust Physique and Enhanced Physique should be retained.

**These are context-specific display aliases, not recommended global item-name changes.** The exact full Ghost Princess / Female Hero names are clipped in the screenshot, so those longer forms are provisional rather than source-extracted facts. Four selected movie packages do not contain the exact UTF-8 strings All Evils Return to Their Origin, Ghost Princess, Group Heal or Transform into a Hero. This suggests these names originate from catalog/runtime data, but their exact source remains unverified.


### Catalog routing cross-check

The existing v72 translation mapping confirms 变身女英雄莎拉 → Transforming Heroine Sarah and 变身女英雄丽塔 → Transforming Heroine Rita in English-Translations-v72-part-02.json. That explains two of the observed long skill-card names and provides their exact Chinese lookup keys. It also confirms 强健体魄 → Robust Physique in part 02 and 超强体魄 → Enhanced Physique in part 04; those readable labels should stay as they are. See translations/ui-short-label-candidates-v104.json for context-only display aliases. This does **not** establish which encrypted catalog runtime field is active.

## Character Information glossary

| Chinese | Proposed English | Context |
| --- | --- | --- |
| 角色信息 | Character Info | Header |
| 军衔总览 | Rank Overview | Left menu |
| 设置名片 | Profile Card | Left menu |
| 成就 | Achievements | Left menu |
| 不显示战队名 | Hide Clan Name | Checkbox |
| 显示天梯赛等级 | Show Ranked Tier | Checkbox |
| 显示战绩隐私信息 | Show Match Privacy Info | Checkbox, meaning requires testing |
| 准将一级 | Brigadier General I | Rank |
| 准将二级 | Brigadier General II | Rank |
| 印记值 | Imprint Points | Provisional |
| 经典射击 | Classic Shooting | Mode |
| 僵尸射击 | Zombie Shooting | Mode |
| 通用 | General | Mode |
| 天梯赛战绩 | Ranked Match Stats | Tab |
| 新排位赛 | New Ranked Mode | Tab |
| 竞技模式战绩统计 | Competitive Stats | Heading |
| 近战武器杀敌 | Melee Kills | Stat |
| 误杀次数 | Friendly-Fire Kills | Stat |
| 断线率 | Disconnect Rate | Stat |
| 铁甲护卫 | Armored Escort | Mode |
| 模式统计 | Mode Stats | Heading |
| 胜率 | Win Rate | Column |

**Separate UI problems:** installed TGUI_Movies_NewUI.upk contains literal ROLEINRORMATION (typo) next to the Character Info title. ROLEINFORMATION has identical byte length (15 ASCII bytes) but has not been applied. The Versus Mod tab truncates; English and Chinese stats coexist. Ignore in one value cell may be a binding/data issue, not a display label.

## Source verification

A broad read-only scan checked 816 installed UI/config/localization files. A reusable focused scan checked four UI packages:

| UI package | Chinese Skills terms | Chinese Character Info terms | English static terms |
| --- | ---: | ---: | ---: |
| TGUI_Movies.upk | 7 | 16 | 2 |
| TGUI_Movies_NewUI.upk | 8 | 19 | 3 |
| TGUI_Movies_NewUI_Two.upk | 8 | 4 | 2 |
| TGUI_NewMovies.upk | 6 | 4 | 0 |

Installed-source offsets for the exact Skills help sentence: TGUI_Movies.upk: 2,066,203; TGUI_Movies_NewUI.upk: 2,329,383; TGUI_Movies_NewUI_Two.upk: 1,055,618. The exact ROLEINRORMATION appears at TGUI_Movies_NewUI.upk offset 37,399,743, adjacent to the Chinese title 角色信息 at offset 37,399,568.

**Source matches do not establish which movie is active.** For example, 宠物觉醒 in TGUI_Movies_NewUI_Two.upk appears in a TaskSystem submenu, which is not necessarily the displayed Skills tab.

### Read-only audit command

Run from the repository root in PowerShell using Python 3.12:

~~~powershell
py -3.12 .\tools\legacy-installers\v104\nzqq_skills_character_audit_v104.py `
  --game-dir "D:\WeGame\逆战(30)\TGame" `
  --output "NZQQ_UI_v104_Plan.json"
~~~

The script only reads four package files and writes a JSON report outside the game directory. It has no apply mode. **Changed game files: 0**.

## Implementation deferred until the full patch

- Identify the exact active Scaleform movie for the visible UI before replacing any duplicated text across UPKs.
- Keep TGame closed while patching; preserve hash guards and recovery manifests.
- Prefer a focused same-length text edit for the literal ROLEINRORMATION typo only after checking its movie activation.
- Fix Skills instruction overflow by a shortened string and/or GFX text-field width/size; SWF repacking may be needed.
- Locate dynamic Skills-card names in catalog data and implement local short display aliases or font sizing, not global renames.
- Verify each page after a clean game launch; no English rendering changes are claimed in this audit.

## v105 pages 4–6 addendum

The user provided pages 4/6, 5/6 and 6/6. They confirm more overflowing transformation names and that page 6 only contains one Bullet Time card. Exact existing v72 Chinese mapping keys were identified for 16 distinct visible skill names. See [the v105 follow-up](v105-skills-pages4-6-audit.md) and [card-only short-label proposals](../ui-short-label-candidates-v105.json). No game files were modified.

## v106 page 1–2 completion

Pages 1/6 and 2/6 were supplied and reviewed, completing all six Skills-grid pages. All 20 visible card names on these two pages are English, and 13 exact Chinese-to-English v72 dictionary keys were found. Seven keys are unresolved and must not be invented. See [v106 completion report](v106-skills-pages1-2-completion.md) and [source/key matrix](../ui-skill-pages1-2-audit-v106.json). No installed game file was edited.
