# v115 — Live Mutation panel review after v108 installation

**Status:** two live user screenshots and a read-only installed-source scan. No v115 patch, no game files changed. Screenshot files are not included in GitHub.

## Observed improvements

- The red mode restriction is now English: `*Mutation Frenzy talents only.`
- The two subtabs are translated at source: `Talent Gear` and `Mutant Setup`, but their narrow fields visually truncate to `Talent Gea` / `Mutant Set`.
- The Mutant Setup lower list displays `Mutant 1`–`Mutant 10`, `Not Set`, `Reset`, `Save` in English.

## Remaining problems

| Area | Visible issue | Proposed approach |
| --- | --- | --- |
| Talent Gear tabs | `Talent Gea`, `Mutant Set` | Short screen-specific aliases `Talents`, `Mutants`, or enlarge the labels |
| Human talent panel | `人类Can Equip1Passive` | Translate `人类` to `Human` and add spaces/count via dynamic formatter: `Human: 1 passive skill` |
| Talent character carousel | `人类`, `暴怒者`, `捕猎者`, `狂热者` | Translate four displayed names with the game's verified character-name vocabulary; Berserker/Hunter/Zealot are provisional |
| Talent attributes | Grey `Agile Mo`, `Fast Rel`, `Emerger`, `Ammunit`, `Immunity` | Locate exact catalog labels; shorten only after source identity is established, resize text fields if needed |
| Talent panel footer | `英雄体图鉴` | `Hero Form Gallery`, with fit check |
| Mutant Setup ownership | `Not` | The source already contains `Not Owned`; fix truncation/overlay width instead of replacing a nonexistent untranslated key |
| Mutant Setup cards | Mixed names such as `Berse`, `Hunte`, `Reap`, `Ghost`, `Hatch`, `Icho`, `Mirr` | Fit compact names consistently or widen the card-footer fields |
| Mutant Setup abilities | Mixed `Skill:` + Chinese characters and clipped strings | Trace exact ability IDs and dynamic formatting; do not globally replace generic terms |
| Mutant Setup future slots | `Coming` placeholders | May be a valid shortened future-content state; only change to `Coming Soon` if the actual source/width allows |

The second screenshot also shows untranslated named mutant variants. Existing v72 glossary confirms **嗜血玫瑰 → Bloodthirsty Rose, 憎恶屠夫 → Abomination Butcher, 黯星 → Dark Star, 黯液 → Dark Fluid, 镜影 → Mirror Shadow, 孵化者 → Incubator**. Preserve those exact approved glossary mappings when matching actual item IDs. Do not invent an English name from an uncertain truncated portrait.

## Read-only post-v108 source investigation

The local Windows scan covered six relevant installed source packages and script modules while TGame remained open. The two English subtab sources were found at:

| Installed file | `Talent Gear` | `Mutant Setup` |
| --- | ---: | ---: |
| `CookedPC/UI/TGUI_Movies_NewUI.upk` | 2,658,093 | 2,658,317 |
| `CookedPC/UI/TGUI_Movies_NewUI_Two.upk` | 1,412,481 | 1,412,705 |

Other findings: `英雄体图鉴` persists at four readable offsets in `TGUI_Movies_NewUI.upk`; `人类` occurs in multiple UI and cooked-script locations; existing `Not Owned` occurs throughout the UI packages. These are *source matches*, not proof of the active rendered field. Do **not** attempt an unguarded global replacement.

Read-only scanner: [`tools/legacy-installers/v115/nzqq_mutation_post_v108_scan_v115.py`](../../tools/legacy-installers/v115/nzqq_mutation_post_v108_scan_v115.py). Full issue list: [`translations/ui-mutation-live-residual-candidates-v115.json`](../ui-mutation-live-residual-candidates-v115.json).

## Next steps, no extra login

Keep the game running and capture the **post-v108 Imprint screens** (five tabs) and later the Military Rank Chart and the Armory weapon hover. Do not reinstall v108 mid-session. Once the QA snapshots are collected, build one new reversible patch against the *currently installed post-v108 hashes*, not the original hashes; leave v111 and v112 untouched unless their exact package is a patch target.

**No installed game file modifications were made by the v115 audit.**