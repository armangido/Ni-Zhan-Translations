# v107 — Mutation and Imprint system translation audit (2026-10-28)

**Status:** six user-supplied game screenshots reviewed. Translation candidates and exact source locations documented. **No game packages were modified. No installer or graphics assets distributed.**

## Screens reviewed

1. **Prep > 变异 (Mutation) > 天赋装备 (Talent Equipment):** mutation-character carousel, talent restriction text, character ownership overlays and greyed-out skill icons.
2. **印记成长 (Imprint Progression):** level-one emblem, daily rewards and login EXP.
3. **图鉴总览 (Collection Overview):** 2024 collection / progress 0/20 and `敬请期待` (Coming Soon).
4. **史诗馆藏 (Epic Collection):** collection artwork/orbs and a collection progress 0/20.
5. **武器染色 (Weapon Dyeing):** existing `Astral Realm -` weapon title, three plus-sign slots and the dye-generation button.
6. **印记光环 (Imprint Auras):** seven empty equip boxes, aura capacity 99/99, empty aura listing and attribute summary.

The UI appears in a **separate full-screen Imprint interface** (screens 2–6), not in the Mutation panel. Do not collapse these into one movie or mislabel absent inventory as missing translation.

## Mutation — exact names from existing v72 glossary

| Source (on screen) | English | Source |
| --- | --- | --- |
| 孵化者 | Incubator | `English-Translations-v72-part-02.json` |
| 黯液 | Dark Fluid | `English-Translations-v72-part-05.json` |
| 黯星 | Dark Star | `English-Translations-v72-part-05.json` |
| 镜影 | Mirror Shadow | `English-Translations-v72-part-04.json` |

The screenshot's rare-character text is **黯液 / 黯星** (not 霸液 / 霸星). These four are verified as whole-key translations in the existing repository; do not invent alternate character names.

## Mutation — remaining visible UI translations

| Chinese | Proposed English |
| --- | --- |
| 变异 | Mutation |
| 天赋装备 | Talent Equipment |
| 异体设置 | Mutant Setup |
| 未持有 | Not Owned |
| 天赋仅在变异狂潮模式下生效 | Talents only work in Mutation Frenzy mode. |
| 英雄体图鉴 | Hero Form Gallery |

**Mixed language / layout defects:** The selected character's line renders like `黯星Can Equip1Passive`; use a context-aware string such as `Dark Star — 1 Passive Slot` only after verifying the actual dynamic concatenation and limit. The ability-label text `Shot dan` appears malformed; the other grey labels `Strong` and `Machine` lack enough context to choose a definitive skill translation. The orange restriction sentence may extend outside its text field. The top six category tabs are untranslated, as already documented in the v104–v106 Skills audit.

## Imprint — five full-screen tabs

| Chinese | Proposed English |
| --- | --- |
| 印记成长 | Imprint Progression |
| 图鉴总览 | Collection Overview |
| 史诗馆藏 | Epic Collection |
| 武器染色 | Weapon Dyeing |
| 印记光环 | Imprint Auras |
| 玩法说明 | How It Works |

## Imprint — labels by screen

| Chinese | English | Screen |
| --- | --- | --- |
| 提升等级 | Level Up | Imprint Progression |
| 领取 | Claim | Daily/level rewards |
| 每日奖励 | Daily Rewards | Imprint Progression |
| 今日印记经验 | Today's Imprint EXP | Imprint Progression |
| 连续登陆天数 | Consecutive Login Days | Imprint Progression |
| 明日印记经验 | Tomorrow's Imprint EXP | Imprint Progression |
| 查看详情 | View Details | Collection Overview / Epic Collection |
| 敬请期待 | Coming Soon | Collection Overview |
| 收集进度 | Collection Progress | Epic Collection |
| 2024年 | 2024 | Collection Overview |
| 生成染色 | Generate Dye | Weapon Dyeing; **verify whether the button generates or applies a randomized result** |
| 装备栏 | Equipment Slots | Imprint Auras |
| 光环容量 | Aura Capacity | Imprint Auras |
| 全部光环 | All Auras | Imprint Auras |
| 光环属性汇总 | Aura Stat Summary | Imprint Auras |

The screen has already-English elements `Lv.`, `EXP`, `Progress`, `Astral Realm`, `99/99` and `0/20`; do not needlessly replace them. The 2024 collection's `Coming Soon` area and the empty aura listing should be treated as legitimate placeholders until data loading is verified.

**Artwork:** the large Epic Collection orbs include embedded-looking Chinese decorative titles. Translating the surrounding tabs will not necessarily change the lettering baked into their texture/GFX artwork. Record texture export IDs and develop text-only art overlays later without adding copyrighted game assets to this source repository.

## Verified live source audit

Ran `tools/legacy-installers/v107/nzqq_mutation_imprint_audit_v107.py` against the installed TGame directory while the game was running, **read-only**. Eight possible UI packages were scanned; no game files were changed.

| Installed UPK | Mutation Chinese terms | Imprint terms |
| --- | ---: | ---: |
| TGUI_Movies.upk | 3 | 7 |
| TGUI_Movies_NewUI.upk | 7 | 6 |
| TGUI_Movies_NewUI_Two.upk | 5 | 2 |
| TGUI_NewMovies.upk | 1 | 2 |
| TGUI_Movies_NewUI_Mark.upk | 1 | **21** |
| TGUI_Movies_NewUI_Dye.upk | 0 | 1 |
| TGUI_Movies_NewUI_EpicSetSystem.upk | 0 | 1 |
| TGUI_Movies_NewUI_Armor.upk | 0 | 2 |

**Strongest Imprint source:** `CookedPC/UI/TGUI_Movies_NewUI_Mark.upk` includes all **21** audited Imprint terms in readable embedded text, including the five tabs and all aura labels. Five tab string first byte offsets in the installed file are **469841**, **470189**, **470538**, **470887** and **471236** (respectively). A complete candidate manifest is `translations/patches/CookedPC/UI/TGUI_Movies_NewUI_Mark.upk/v107.json`.

**Mutation source:** The `TGUI_Movies_NewUI.upk` and `TGUI_Movies_NewUI_Two.upk` files contain the tab labels and the exact Mutation Frenzy warning. `黯星` is at offset **2281878** in `TGUI_Movies_NewUI.upk`. The other character names are verified in the v72 dictionary but were not located as exact static UI strings among the eight scanned UPKs. They may come from catalog/config data or texture labels. No active movie routing is yet proved.

The source scanner writes `NZQQ_UI_v107_Plan.json` outside TGame, scanning UTF-8 and UTF-16LE exact terms. It has **no apply mode**.

~~~powershell
py -3.12 .\tools\legacy-installers\v107\nzqq_mutation_imprint_audit_v107.py `
  --game-dir "D:\WeGame\逆战(30)\TGame" `
  --output "NZQQ_UI_v107_Plan.json"
~~~

The collected UI source offsets are **evidence**, not a safe fixed-offset patch. Many English translations are longer in bytes than the Chinese source, so a same-byte-length substitution may not fit the movie's serialized data. The first actual patch must verify the live movie, distinguish strings from runtime bindings and use a reversible GFX-aware rewrite if necessary.

## Terminology and later implementation

The existing v72 item descriptions variously use `Emblem Album` and `Mark Collection` for 印记图鉴. Proposed labels here consistently use **Imprint**. Resolve naming against the complete game glossary before the final release; do not globally rewrite unrelated catalog entries.

When patching later, close TGame, preserve checksums/backups and recovery receipts, and test all six screenshots again. Do not claim a successful in-game translation based solely on source scanning.

**No installed translation or UI geometry change is asserted by this audit.**
