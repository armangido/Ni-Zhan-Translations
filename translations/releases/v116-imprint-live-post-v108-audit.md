# v116 — Post-v108 Imprint live-screen audit

**Status:** screenshot and read-only source audit only. The game remains running; no v116 patch was applied.

Five new screenshots cover the Help/Inscription popup, Imprint XP, Collection (2024), and Epic Gallery **twice**. The user previously supplied an Imprint Aura screenshot. **Weapon Dye has not yet been captured after v108**; ask for that fourth tab next.

## Working translations

- Imprint XP: `Lv.`, `Level Up`, `Daily`, both `Claim` buttons, `Today's`, `Login Streak`, `Tomorrow's` render in English. The large reward/progress area is empty; do not assume missing data is untranslated text.
- Collection: 2024, `Progress: 0/20`, `View Details` render in English.
- Epic Gallery: `Progress: 0/20` and `View Details` render in English.
- Aura (previous screenshot): `Slots`, `Aura Slots:99/99`, `All Auras` and the Aura summary caption render in English.
- The Help dialog contains English sections for Mark Growth, Privilege Rewards, Collection, Epic Collection, Weapon Dyeing, with remaining Chinese explanatory paragraphs.

## Remaining issues confirmed by screenshots

| Screen | Screenshot evidence | Proposed follow-up |
| --- | --- | --- |
| Help popup | `每日奖励（灰度版）` followed by Chinese explanation | `Daily Rewards (Trial)` plus English paragraph about selecting a reward, consecutive-login EXP and midnight reset |
| Help popup | Chinese grey-test footnote ending `敬请期待！` | `Note: Daily Rewards are currently in limited testing. Rewards may change in future updates.` |
| Help popup | English Collection instructions end in Chinese `续会有更多年份加入，敬请期待` | `More years will be added in future updates.` |
| Help popup | `Mark Growth:Claim` lacks a separating space; paragraph ends abruptly with `Accumulate` | Verify source text and GFX rich-text formatting/field size |
| Help popup | `Inscription` heading vs `Imprint` system naming | Prefer `Imprint Guide` if confirmed as same system |
| Collection | Large `敬请期待` placeholder remains Chinese | `Coming Soon`, but active field/asset source not located |
| Epic Gallery | Chinese titles rendered inside orbiting orb illustrations | Trace underlying GFX/texture, do **not** pretend ordinary UI string patch replaces artwork |
| Header, all tabs | Visible `Imprint / Collection / Epic / Weapon / Imprint` | On-screen labels clipped. Use compact purpose labels such as `Growth / Collection / Epic / Dye / Auras` after field-width check |
| Header, all tabs | Help caption clipped to `How to F...` | `Help` (if same intended action), or widen text field |
| Imprint XP | Today's / Login Streak / Tomorrow's display no numbers | Distinguish loading/empty-state from translation before changing anything |

The two Epic Gallery screenshots in this upload are duplicate views. Do not count them as two tabs; the Weapon Dye tab is still outstanding.

## Post-v108 installed-source evidence (no writes)

A local read-only Python scan inspected `TGame/CookedPC/UI/TGUI_Movies_NewUI_Mark.upk`, `TGUI_Movies_NewUI_Dye.upk`, and `TGUI_Movies_NewUI_EpicSetSystem.upk` without patching. Full byte offsets and SHA-256 values are in [`ui-imprint-post-v108-residual-candidates-v116.json`](../ui-imprint-post-v108-residual-candidates-v116.json). The Mark UPK presently has SHA-256 `d08fc7150b64e24872ba14a17f180068d5759bc7686638c082b0b4da8cb94187` and length 30,351,504 bytes.

**Important confirmed behavior:** The Mark UPK already contains `Imprint XP` at offset **469841** and `Imprint Aura` at **471236**, while both rendered tabs show **Imprint**. This is an insufficient text-field width / clipping issue, not missing translation. The same package also has `Imprint XP` as part of a longer stat string at **634256**.

The string `敬请期待` appears at offset **767728**, but that byte location belongs to a **long Chinese Help footnote** about the daily rewards test. It is **not proof** of the Collection page's central Coming Soon text location. Replacing this occurrence would change the Help footnote rather than necessarily fixing the central placeholder.

Other Chinese Help-related text includes `每日奖励` at offsets **767620, 767811, 768070**. `玩法说明` also occurs in the separate Epic Set System UI package. A direct static `How to F` source label was not found in the Mark probe. Do not globally replace generic terms across packages.

The user can re-run the read-only source scan with:

~~~powershell
python "C:\Users\Admin\Downloads\nzqq_imprint_readonly_scan_v116.py" --game-dir "D:\WeGame\逆战(30)\TGame"
~~~

## Next single-session QA step

Keep the game open. Capture **Weapon Dye** (fourth Imprint tab) to complete this system, then capture the **Military Rank Chart**. After collecting all screenshots, prepare *one new reversible patch* against the exact installed **post-v108** UI package hashes, respecting v111/v112 mods and existing backups. Keep artwork fixes separate until GFX assets are positively identified.

**No v116 patch or artwork was installed or distributed.**