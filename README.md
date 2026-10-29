# Ni Zhan / NZQQ — English Translations

Community-maintained **Chinese → English** translation project for Ni Zhan (逆战 / NZQQ).

This is the **client translation repository**, separate from [Ni-Zhan-Server-Emulator](https://github.com/armangido/Ni-Zhan-Server-Emulator). It stores reviewed translation data, original-to-English phrase mappings and optional source-only installers. It does **not** redistribute original executables, UPKs, GFXs, or entire game configuration files.

## Completed translation releases

| Release | Contents | Status |
| --- | --- | --- |
| **v72 cumulative** | Weapon/Armory/character names and descriptions; equipment, items, pets, skills, mall catalog and client settings | 42,017 tracked catalog display-field occurrences translated |
| **v39 DefaultUI** | Store and Armory menu categories, character tabs, guide and season menus, window titles | 109 source occurrences / 72 distinct phrases |
| **v53 Armory** | Verified `AvatarRoom` translation in `TGUI_Movies_NewUI_Two.upk` | Confirmed in-game: Craft, Hide Equipped, paging and other controls |
| **v55 Top navigation (fixed)** | `Background` movie labels in the same UPK | Confirmed in-game: Epic Sets, Codex, Market, Prep |
| **v59–v69 Armory** | F4 menu translations and targeted Scaleform button-caption fixes | Many menus confirmed; latest v67–v69 visual results are not fully confirmed |
| **v72 item name glossary** | Native-to-English item labels used next to icons in the emulator admin website | 18,694 entries |
| v31 legacy | Earlier machine-assisted translations and manually reviewed UI overrides | Archived (source content unchanged) |

**Catalog coverage does not mean every in-game button is English.** v53/v55 and later v59–v69 patches localized many Armory controls. For the latest installer and visual-verification status, see the [v59–v69 patch history](translations/armory_v59_v69/README.md).

## JSON translations by game file

The main translation format is now **multiple JSON files grouped by the exact game file to patch**. Browse [the patch index](translations/patches/index.json) or the [layout guide](translations/patches/README.md). Each JSON identifies `target_file`, original/replacement strings, contextual selectors or binary offsets, and patch version.

The earlier Python installers are preserved as **optional tools**, not translation data, at [tools/legacy-installers](tools/legacy-installers). The complete catalog mappings are still divided across five v72 JSON parts, with [per-file routing metadata](translations/patches/catalog-targets.json).

**JSON records do not patch your local game automatically.** Applying changes still requires a compatible tool that understands the UPK/GFX or encrypted F4 structure.

## Translation data

Use the **v72 JSON translation files** for the latest English mappings. The v31 files are historical drafts in `translations/archive/v31/`, not required for v72 or v39 installation. The v72 installer embeds its own mappings and does not depend on these JSON files.

- `translations/English-Translations-v72-part-01.json` through `English-Translations-v72-part-05.json`: **21,083 distinct Chinese → English exact-phrase mappings**, extracted from the cumulative v72 installer (SEED + REVIEWED dictionaries). These are the finished translation data, **not temporary caches**. The five files are split only for convenient source control and review.
- `translations/item-name-glossary-v72.json`: **18,694 item display names** (JSON object with `version` and `names` keys). The server emulator retains its compressed runtime copy separately.
- `translations/armory-store-menu-v39.json`: reviewed `menu_labels` and `web_window_titles` from v39.
- `translations/catalog_v72/NZQQ_v72_final_translations.csv`: only the *final newly reviewed corrections*, not the entire full cache.
- `translations/archive/v31/cache-v31-part-*.json`: original v31 translation drafts, moved into the historical archive without changing their contents.
- `translations/ui-reviewed-overrides.json` and `translations/armory-reviewed-v24.json`: earlier manual overrides retained at their original paths for reference.

Exact phrase matching matters: retain spaces, punctuation, markup, variables and escaped sequences. Later reviewed translations take priority over earlier drafts.

Example: read the full v72 mappings in Python (does not alter game files):

```python
import json
from pathlib import Path

mapping = {}
for path in sorted(Path("translations").glob("English-Translations-v72-part-*.json")):
    mapping.update(json.loads(path.read_text(encoding="utf-8")))
print(mapping.get("取消", "取消"))
```

## Optional client installers

**Close TGame first. Keep all original backups and recovery manifests.** These scripts perform source-checked changes on a user's *local* client files. They are not the translation data format and are not game assets.

- `tools/legacy-installers/v72/nzqq_chatgpt_catalog_translation_v72.py` — cumulative installer for the six F4-encrypted client INI catalogs. Requires Python 3.12, `cryptography`, and the **original verified v29 recovery/install state** (and any existing subsequent recovery states). Do not use on an arbitrary client version.
- `tools/legacy-installers/v39/nzqq_defaultui_english_menus_v39.py` — independent, checksum-guarded installer for v39 Store/Armory/character menus in `Config/DefaultUI.ini`. Only works with the exact original source file it was built for.
- `tools/legacy-installers/v53/nzqq_armory_newui_two_v53.py` — **confirmed in-game**, localized `AvatarRoom` controls in `TGUI_Movies_NewUI_Two.upk`; backs up and verifies the full local UPK.
- `tools/legacy-installers/v55/nzqq_topnav_background_v55_fixed.py` — **confirmed in-game**, fixed installer for four `Background` main-menu labels in the v53-installed package. Use this **fixed** version; the initial v55 script incorrectly rejected the Background GFX name.
- `tools/legacy-installers/v42/nzqq_armory_buttons_v42.py` — **experimental follow-up** for the Armory screenshot. Translates the same verified v39 menu configurations if still original, or skips them if v39 was already installed. Also targets four exact `labelID` strings (`工程` and three instances of `尾页`) in the verified `AvatarRoom.swf` inside `TGUI_Movies_NewUI.upk`, using fixed-length byte edits and its own checksum-verified backups. `--scan`, `--apply`, `--restore`; requires TGame closed. Actual screen results have **not yet been confirmed**.

Example commands from repository root in PowerShell:

```powershell
py -3.12 .\translations\catalog_v72\nzqq_chatgpt_catalog_translation_v72.py --game-dir "D:\WeGame\逆战(30)\TGame" --scan
py -3.12 .\translations\catalog_v72\nzqq_chatgpt_catalog_translation_v72.py --game-dir "D:\WeGame\逆战(30)\TGame" --apply

py -3.12 .\translations\defaultui_v39\nzqq_defaultui_english_menus_v39.py --game-dir "D:\WeGame\逆战(30)\TGame" --scan
py -3.12 .\translations\defaultui_v39\nzqq_defaultui_english_menus_v39.py --game-dir "D:\WeGame\逆战(30)\TGame" --apply
```

Both installers support verified restoration and refuse unrecognized source versions. **Do not reapply** if the corresponding translation is already installed.

## v42 Armory control patch (experimental)

From the same game directory, first run the read-only scan:

```powershell
py -3.12 .\translations\armory_v42\nzqq_armory_buttons_v42.py --game-dir "D:\WeGame\逆战(30)\TGame" --scan
```

If the verified source checks pass, close TGame and run `--apply`; to revert, run `--restore` with the same `--game-dir` and `--backup-dir` (if specified). Existing v39 labels are never blindly re-translated. **The script deliberately does not modify the still-unlocated Favorites, Skins, Hide Equipped, First, Previous, or Next labels.** An exact source mismatch must be investigated rather than bypassed. For screen review, capture the Armory screen after a fresh game launch.

## v45 Armory legacy-movie A/B test

The read-only v44 extraction found three original `尾页` (`Last Page`) `labelID` entries inside `AvatarRoom.swf` of **`TGUI_Movies.upk`**, a separate package from the `TGUI_Movies_NewUI.upk` modified in v42. The live screenshot after v42 remained Chinese even though the v43 report confirmed both the active config files and v42 package were patched.

`tools/legacy-installers/v45/nzqq_armory_legacy_labels_v45.py` is a **limited, experimental test**: it modifies exactly those three `尾页` label values to `Last`, preserving the UPK byte count and every other string. It checks the entire source package SHA-256 against the v44 capture, backs up the original, rejects unexpected versions, and supports exact rollback. It does **not** claim to fix the other Armory tabs, filters or the engineering menu.

Close TGame, then from the repository root run:

```powershell
py -3.12 .\translations\armory_v45\nzqq_armory_legacy_labels_v45.py --game-dir "D:\WeGame\逆战(30)\TGame" --scan
py -3.12 .\translations\armory_v45\nzqq_armory_legacy_labels_v45.py --game-dir "D:\WeGame\逆战(30)\TGame" --apply
```

Reopen the Armory once and see whether the bottom-right `尾页` pagination button changes to `Last`. If yes, the legacy package is implicated. If not, don't repeat the install: we need to trace the text source at runtime. To revert, close the game and run `--restore` with the same `--game-dir` and `--backup-dir` (if one was supplied). This patch was checked offline against the extracted v44 movie but has **not yet been verified on screen**.

## Verified v53/v55 Armory and top navigation (October 2026)

The original v42/v45 experiments targeted older `AvatarRoom` copies and **did not affect the visible buttons**. The v52 runtime capture identified a different, active `AvatarRoom` GFX in `TGUI_Movies_NewUI_Two.upk`. v53 patched that resource; a user screenshot verified that `工程` → `Craft`, `隐藏已装备` → `Hide Equipped`, and `首页`/`上一页`/`下一页`/`尾页` → `First`/`Previous`/`Next`/`Last` appear in-game.

The v54 report identified four `MainMenuGroup` `labelID` fields in the **Background** movie of the same package. The corrected v55 installer subsequently produced a second screenshot showing `史诗套` → `Epic Sets` (visually clipped in the navigation bar), `图鉴` → `Codex`, `交易行` → `Market`, and `备战` → `Prep`.

**Installation order matters:** v53 requires its exact verified source state; v55 requires the checked **v53-installed** package. If already installed successfully, do not reapply. Run each script's read-only `--scan` before any update. Close TGame before `--apply` or `--restore`; preserve the matching backup directories and manifests. Both scripts reject unexpected hashes or source labels. Example from the repository root:

```powershell
py -3.12 .\translations\armory_v53\nzqq_armory_newui_two_v53.py --game-dir "D:\WeGame\逆战(30)\TGame" --scan
py -3.12 .\translations\topnav_v55\nzqq_topnav_background_v55_fixed.py --game-dir "D:\WeGame\逆战(30)\TGame" --scan
```

These are **source-only installers**, not distributable game assets. Later v59–v69 work translated the main Armory tabs and nested filters and shortened multiple buttons. The [patch history](translations/armory_v59_v69/README.md) identifies which fixes are verified in-game and which remain experiments.

## Development status

Catalog, v53/v55 and the v59–v69 Armory translation scripts are preserved. Next: verify the later button fixes and address remaining untranslated overlays, tooltips and text clipping. Avoid broad replacements in UPKs: previous attempts hit unrelated strings.

This is a fan/community preservation project, **not affiliated with the game's publisher**. Original game materials remain the property of their respective rights holders.

## v87–v97: Altar, nickname, Clan, Shards and Store

The latest consolidated source-only update is documented in the
[v87–v97 release notes](translations/releases/v87-v97/README.md).
It adds per-game-file JSON manifests, guarded Python installers and
screenshot-based UI audits. Clan v94 has 117 *planned* text replacements
from a verified source scan; later screenshots confirm some English Clan
labels, not all labels or layout correctness. v97 has not yet been verified
in the installed game. Some remaining problems need GFX text-field changes,
not merely translated strings.


## v103 — live military-rank chart audit

The [v103 rank-chart audit](translations/releases/v103-rank-chart-audit.md) records newly observed untranslated rank UI, ten English rank-name candidates and verified source locations in the installed UI packages. The associated [read-only probe](tools/legacy-installers/v103/nzqq_rank_chart_audit_v103.py) checks source bytes without changing game files. This is **not an installed translation release**; in-game verification and graphic-text work remain outstanding.

## v107 — Mutation and Imprint UI audit

The [v107 six-screenshot audit](translations/releases/v107-mutation-imprint-screenshot-audit.md) records **31 proposed UI translation entries**, exact source names for four Mutation characters, and missing/overflowing Imprint UI labels. An installed-client **read-only** [v107 scanner](tools/legacy-installers/v107/nzqq_mutation_imprint_audit_v107.py) confirmed **21 Imprint source terms** within `TGUI_Movies_NewUI_Mark.upk` and contextual Mutation terms in two other UI packages. All [English candidate strings](translations/ui-mutation-imprint-candidates-v107.json) remain proposals; **no game files were patched**.

## v104 — Skills and Character Information audit

The [v104 Skills and Character Information audit](translations/releases/v104-skills-character-audit.md) documents visible untranslated menus, stat labels, a literal Character Information subtitle typo, and extensive English skill-name overflow. The [read-only v104 scanner](tools/legacy-installers/v104/nzqq_skills_character_audit_v104.py) located matching strings in installed UI movie packages without changing the running game. **These are proposed per-panel translations and layout work, not an installed game patch.**

### v105 screenshot follow-up — Skills pages 4–6

The [v105 pages 4–6 audit](translations/releases/v105-skills-pages4-6-audit.md) cross-checks 16 distinct visible Skills names with their exact v72 Chinese-to-English entries and proposes 12 card-only abbreviations in [the v105 short-label candidates](translations/ui-short-label-candidates-v105.json). All are documentation/source proposals; **no game patch has been installed**.

### v106 — all six Skills pages audited

The [v106 pages 1–2 completion audit](translations/releases/v106-skills-pages1-2-completion.md) closes the Skills grid screenshot coverage for all six pages. All 20 visible page 1/2 skill names are English; 13 have been matched exactly to v72 Chinese source keys, while seven still need source tracing. Most page 1/2 labels fit; the six Chinese category tabs and shared help-line clipping remain unresolved. The [page 1/2 source review](translations/ui-skill-pages1-2-audit-v106.json) documents the mappings and visual-fit notes. **No game files were changed.**

## v108 — Experimental source-guarded installer

**New:** [v108 Windows apply/restore guide](translations/releases/v108-guarded-installer.md), [guarded Python installer](tools/legacy-installers/v108/nzqq_apply_reviewed_ui_v108.py), and [Windows menu](tools/legacy-installers/v108/Run_NZQQ_v108.cmd). This installer can apply **54 exact static text edits** across four inspected UPKs and maintains SHA-256-checked backups and rollback. It passed an installed-client **read-only** scan and five synthetic tests, but has **not** yet been installed/visually verified in a restarted game. Dynamic Skills-card names, artwork, clip geometry and UI bindings remain outside the supported patch scope. Close TGame.exe before installation or restore.

## v109 — Armory hover tooltip audit

The [v109 Armory hover tooltip audit](translations/releases/v109-armory-hover-tooltip-audit.md) documents six untranslated weapon-stat captions (Power, Fire Rate, Accuracy, Mobility, Stability, Ammo), their compact narrow-panel alternatives, and additional truncated controls. A [read-only package probe](tools/legacy-installers/v109/nzqq_armory_hover_audit_v109.py) did not find a safe standalone source label in nine likely UI packages. See [context-only candidates](translations/ui-armory-hover-tooltip-candidates-v109.json). **Not included in the v108 installer; no game files changed.**

## v110 — Armory hover GFX source mapping

The [v110 GFX investigation](translations/releases/v110-armory-hover-gfx-source.md) identifies exact `NewLibrary.swf` and `Library_Panel.swf` resource locations in the installed UI packages, and confirms shared `ItemTip_Library` / `PropItemTip_Library` item-stat controls. The [read-only GFX mapper](tools/legacy-installers/v110/nzqq_armory_tooltip_gfx_map_v110.py) and [local-only resource extractor](tools/legacy-installers/v110/nzqq_export_tooltip_gfx_v110.py) support further inspection. **The six Chinese hover captions are still not patched; v108 remains unchanged.**

## v111 — Experimental Armory tooltip stat-label patch

**Optional; no in-game verification yet.** The [v111 release notes](translations/releases/v111-armory-hover-stat-candidate.md) document a guarded, reversible two-character UTF-16LE candidate patch for **12 label constants in `CookedPC/TGameGfxUI.u`**. [Windows apply/restore launcher](tools/legacy-installers/v111/Run_NZQQ_v111.cmd) and [Python installer](tools/legacy-installers/v111/nzqq_armory_stat_labels_v111.py) are included, with [six synthetic safety tests](tools/legacy-installers/v111/test_nzqq_armory_stat_labels_v111.py). It proposes **PW / FR / AC / MB / ST / AM**, not full words, due to byte-length constraints. The two source tables contain **攻速** rather than the on-screen **射速**; the active tooltip source still needs a restarted-game test. The installer was **not applied to the running game**. Close `TGame.exe` before Apply or Restore. v108 remains separate and unchanged.

## v112 — Optional short Skills item names

The [v112 Skills-name installer](tools/legacy-installers/v112/nzqq_skills_short_names_v112.py) provides a **separate, reversible option** for shortening **19 encrypted `DefaultItemLibrary.ini` item-name fields across 17 names** seen overflowing on Skills pages 3–5. The [Windows launcher](tools/legacy-installers/v112/Run_NZQQ_v112.cmd), [seven synthetic tests](tools/legacy-installers/v112/test_nzqq_skills_short_names_v112.py), and [installation/restore guide](translations/releases/v112-skills-short-name-installer.md) are included. This modifies a *shared item-name catalog*, so short names may appear in inventory and other views too. It does **not** fix Chinese Skills tabs or Flash layout. The installed file passed a read-only source scan; **v112 has not been applied to or tested inside a running game**. Close TGame completely before using `--apply` or `--restore`. v108 and v111 remain separate and unchanged.

## v113 — One-session ready UI batch installer

For fewer game restarts, use [v113 single-command runner](tools/legacy-installers/v113/nzqq_apply_ready_once_v113.py) or [Windows launcher](tools/legacy-installers/v113/Run_NZQQ_All_Ready_v113.cmd). It runs **both ready-but-uninstalled patches v108 + v112** after an all-or-nothing read-only preflight, with existing backup/restore guards and best-effort rollback if installation fails. It **leaves installed v111 untouched**. [Usage and limitations](translations/releases/v113-one-session-batch-installer.md). Tested via read-only scans and five synthetic orchestrator tests; **not yet applied in-game**. Outstanding Chinese Skills tabs, graphics and layout fixes remain pending.

## v114 — Character Information PvP/PvE screenshots

The [v114 Character Information follow-up](translations/releases/v114-character-info-pvp-pve-followup.md) verifies that the installed v108 title, subtitle typo fix and many stats render correctly in live PvP/PvE screenshots. It documents six remaining Chinese labels (including Achievements, Ranked Level checkbox, Win Rate and unresolved rank/difficulty terms) and seven English clipping/wrapping issues. An [exact-string read-only scanner](tools/legacy-installers/v114/nzqq_character_info_residual_scan_v114.py) and [structured candidates](translations/ui-character-info-residual-candidates-v114.json) are included. **No new patch was applied; continue collecting screenshots in the same game session.**

## v115 — Live Mutation QA after v108

The [v115 Mutation screenshot audit](translations/releases/v115-mutation-post-v108-live-audit.md) documents live **Talent Gear** and **Mutant Setup** results after v108. The mode restriction translated correctly, while the two tabs (`Talent Gea`, `Mutant Set`), human passive-slot sentence, mutant names/abilities, `Not` ownership overlays and card text are still clipped or mixed-language. [Machine-readable issues](translations/ui-mutation-live-residual-candidates-v115.json) and a [read-only source scanner](tools/legacy-installers/v115/nzqq_mutation_post_v108_scan_v115.py) are included. No v115 game change; collect Imprint screenshots during the same session.

## v116 — Imprint five-tab post-v108 QA

The [v116 live Imprint review](translations/releases/v116-imprint-post-v108-live-audit.md) verifies existing `Claim`, `Level Up`, `View Details`, `Create Dye`, `All Auras` and other translations on five screenshots. It identifies clipped top tabs (`Imprint | Collection | Epic | Weapon | Imprint`), help and progress captions, a remaining Chinese `敬请期待！` placeholder, and Chinese text baked into Epic Collection artwork. [Structured findings](translations/ui-imprint-live-residual-candidates-v116.json) and a [read-only post-v108 source scanner](tools/legacy-installers/v116/nzqq_imprint_post_v108_scan_v116.py) are included. **No additional game changes.** Finish screenshot QA before a single new guarded batch patch.

## v117 — Live Military Rank Chart QA

The [v117 six-screen rank chart audit](translations/releases/v117-rank-chart-post-v108-live-audit.md) verifies v108's `Military Ranks` title but documents unresolved `undefined`/placeholder tier tabs, `RANK RANK`, title overlap, Chinese rank-card and rebirth-medal names, and clipped rebirth instructions. The [read-only rank source scanner](tools/legacy-installers/v117/nzqq_rank_source_and_tabs_v117.py) located **100 matching RankName entries for levels 1–100** in F4-encrypted `Config/DefaultRankData.ini`. A [text-only 100-level English candidate glossary](translations/ui-rank-levels-1-to-100-candidates-v117.json) is provided with compact card label variants. **Translation names are proposals, not officially or in-game verified. No game file was modified.**

## v116 — Imprint live QA after v108

[Imprint v116 screenshot and read-only source audit](translations/releases/v116-imprint-live-post-v108-audit.md) verifies working Imprint XP, Collection, Epic and Aura translations, and documents untranslated **Chinese Help paragraphs**, the Collection `敬请期待` placeholder, Chinese artwork inside Epic orbs and clipped `Imprint XP` / `Imprint Aura` tabs. The [structured findings](translations/ui-imprint-post-v108-residual-candidates-v116.json) and [read-only source scanner](tools/legacy-installers/v116/nzqq_imprint_readonly_scan_v116.py) verify installed source hashes and distinguish Help text matches from the Collection placeholder. **All five tabs now captured, including Weapon Dye; no game files changed.** The Military Rank Chart is separately audited in v117; next live check is the v111 Armory weapon-hover tooltip.

## v118 — Live v111 Armory tooltip QA

The [v118 Armory hover screenshot audit](translations/releases/v118-armory-v111-live-qa.md) confirms **five of six** installed v111 short stat labels render in English (`PW`, `AC`, `MB`, `ST`, `AM`), but **Fire Rate appears incorrectly as `射R` instead of `FR`**. A [read-only installed-v111 vs original-backup comparison](tools/legacy-installers/v118/nzqq_v118_speed_provenance_readonly.py) verifies both patched SpeedLabel sources contain `FR`, so the displayed mixed-language label requires runtime/font tracing, not another blind source replacement. [Structured findings](translations/ui-armory-v111-live-qa-v118.json) also cover Chinese `背包` loadout badges and clipped Armory buttons. **No game files changed; no v118 installer.**

## v119 — Post-v108 verified UI short-label installer

The [v119 reversible UI-fit patch](tools/legacy-installers/v119/nzqq_ui_fit_patch_v119.py) includes **19 exact guarded edits** across three *already-v108-patched* UI UPKs. It prepares shorter Mutation tabs, Character Info labels, the Military Rank Chart subtitle, and Imprint tabs. The [Windows launcher](tools/legacy-installers/v119/Run_NZQQ_v119.cmd), [six synthetic safety tests](tools/legacy-installers/v119/test_nzqq_ui_fit_v119.py) and [full installation/restore notes](translations/releases/v119-post-v108-ui-fit-installer.md) are included. **Read-only scan passed on the real client; v119 was NOT installed while TGame.exe was running.** The script blocks install with the game open. **Restore v119 before restoring v108.** v111 and v112 are untouched; dynamic Skills/Mutation/Rank names, Imprint artwork and `射R` are still unresolved.

## v120 — Specific Skills Standard Heroine text

[v120](translations/releases/v120-skill-standard-heroine-f4-localization.md) isolates the remaining overflowing `Transform into Female Hero (Standard Edition)` Skills label to the encrypted `TGATD4Game.cht` `ChangeToFemaleHeroLowVersionBuffTips` field, **not** the v112 item-name catalog. A separate, reversible [v120 localization script](tools/legacy-installers/v120/nzqq_skill_standard_hero_v120.py) proposes `Heroine (Std.)`. Exact installed source scan and seven synthetic tests passed; game remains unchanged. The field may be reused by other screens. This is intended for the next combined install alongside v119, not a separate restart.

## v121 — One-run install of v119 and v120

Use the [v121 combined launcher](tools/legacy-installers/v121/nzqq_apply_remaining_once_v121.py) or [Windows CMD menu](tools/legacy-installers/v121/Run_NZQQ_All_v121.cmd) to apply **19 post-v108 UI short-label fixes** plus the **one `Heroine (Std.)` v120 CHT localization fix** in one game-closed batch. The [release notes](translations/releases/v121-one-login-batch-v119-v120.md) explain preflight, full backups, rollback and limits. It leaves previously installed v108/v111/v112 intact and does not fix unverified dynamic text or art. **Both source scans and five synthetic batch tests passed; not installed while game is running.**

## v122 — Post-v112 Standard Heroine item-name correction

A new live **Skills page 3/6** screenshot after v121 showed the `Transform into Female Hero (Standard...)` card still overflowing: **v120 localized a buff tip, not its shared item name**. The [v122 source investigation and installation guide](translations/releases/v122-standard-heroine-item-name-followup.md) pinpoints the remaining text to the exact post-v112 `DefaultItemLibrary.ini` `ItemChineseName` for **item ID 101870 / icon 3001511**, which is the source field that successfully fixed other skill cards in v112. The [guarded installer](tools/legacy-installers/v122/nzqq_skills_standard_hero_item_v122.py) changes only this item name to `Heroine (Std.)` and has a [Windows launcher](tools/legacy-installers/v122/Run_NZQQ_v122.cmd) and [eight synthetic tests](tools/legacy-installers/v122/test_nzqq_skills_standard_hero_item_v122.py). The read-only real-client scan passes. **Not yet applied or visually verified; requires TGame.exe closed. Restore v122 before v112.**

## v123 — Mutation post-v119 live QA

The [v123 screenshot audit](translations/releases/v123-mutation-post-v119-live-qa.md) confirms **both v119 Mutation subtabs are visually fixed**: `Talents` and `Mutants` render without clipping. Remaining mixed-language strings, dynamic human passive text, Chinese character/ability labels, narrow mutant-card strips and `Not` overlays are recorded in [structured findings](translations/ui-mutation-post-v119-qa-v123.json). A [read-only source scanner](tools/legacy-installers/v123/nzqq_mutation_post_v119_scan_v123.py) compares the installed package hashes; `Can Equip` is near the Mutation `SkillInfoTxt` script, but active formatter has not been proven. **No v123 game files changed; continue checking Character Info and Imprint in the same login.**

## v124 — Character Information PvP post-v119 live QA

The [v124 PvP screenshot audit](translations/releases/v124-character-info-post-v119-live-qa.md) confirms **all seven targeted v119 Character Information labels** render clearly (`Hide Clan`, `Match Privacy`, `Ranked Lv.`, `Versus`, `Rank Stats`, `New Rank`, `Win %`). [Structured findings](translations/ui-character-info-post-v119-qa-v124.json) track remaining `成就`, Chinese dynamic rank titles and vertically wrapped Classic/Zombie/All navigation. The running-client `v119 --scan` confirms all three patched UI packages are installed. **No new game files changed.** Next check: Imprint Growth/Auras header labels in the same login.

## v125 — Imprint post-v119 navigation QA

The [v125 in-game verification](translations/releases/v125-imprint-post-v119-live-qa.md) confirms all five Imprint tabs now fit as `Growth / Collection / Epic / Dye / Auras`, and the upper-right `Help` label is no longer clipped after v119. The [structured checklist](translations/ui-imprint-post-v119-qa-v125.json) keeps previously documented Chinese Help paragraphs, Collection `敬请期待` and Epic artwork as remaining work. **No game files modified; v122 remains unapplied.**

## v126 — Military Rank Chart post-v119 live QA

The [v126 rank-chart screenshot audit](translations/releases/v126-rank-chart-post-v119-live-qa.md) shows v119's `RANK RANK` replacement now renders as **`RankInfo` without a visible space**, while the modal `Military Ranks` heading still overlaps the underlying `Char. Info` title. The first tab is clipped, **five tabs display `undefined`**, and rank cards 1–20 remain Chinese. The [structured issue list](translations/ui-rank-chart-post-v119-qa-v126.json) reuses the existing v117 six-page rank-data audit and short category candidates (`1–20` … `Rebirth`); no globally unsafe `undefined` patch was made. **Audit only; no game files changed.**

## v127 — Optional 100-rank short English catalog

The [v127 optional rank-name installer](tools/legacy-installers/v127/nzqq_rank_names_optional_v127.py) translates exactly **100 `RankName` values** in the original, F4 encrypted `DefaultRankData.ini` file, with a reviewable [short-name mapping](translations/ui-rank-name-short-mapping-v127.json) (all 6–16 ASCII characters). See the [release and source trace](translations/releases/v127-optional-rank-names.md), [nine synthetic tests](tools/legacy-installers/v127/test_nzqq_rank_names_optional_v127.py), and [Windows launcher](tools/legacy-installers/v127/Run_NZQQ_v127.cmd). The installed rank catalog passed a read-only exact-source scan, **but v127 has not been applied to the game**; terminology and runtime rendering are provisional. Shared rank titles elsewhere may change. The six `undefined` rank-chart tabs and title overlap remain separate UI-binding/layout issues.

## v128 — Optional one-login Skills + rank-name translation batch

The [v128 one-run launcher](tools/legacy-installers/v128/nzqq_apply_next_once_v128.py) stages two **not-yet-installed** translation corrections: v122's remaining Skills `Heroine (Std.)` item name and v127's optional 100 short English rank names. Read the [v128 release notes](translations/releases/v128-next-single-login-batch.md), [batch safety tests](tools/legacy-installers/v128/test_nzqq_apply_next_once_v128.py) and [Windows menu](tools/legacy-installers/v128/Run_NZQQ_Next_v128.cmd). Both real-client `--scan` checks and all five synthetic batch tests pass; real Apply refuses to run while TGame.exe is open. **Provisional rank names may affect other UI; `undefined` rank tabs and layout remain unresolved. No game files were modified by v128.**

## v129 — v128 Skills and rank-name live validation

Two [in-game screenshots](translations/releases/v129-v128-live-qa-skills-ranks.md) confirm that **v122's `Heroine (Std.)` label now fits** on Skills 3/6 and **v127's English rank names render without clipping for levels 1–20**. Both installed patch hashes pass a read-only v128 scan. The [structured audit](translations/ui-post-v128-live-verification-v129.json) tracks the remaining five `undefined` rank tabs, clipped first tab, overlapping modal header, and `RankInfo` spacing. Rank names beyond level 20 and official terminology remain unverified visually. **No new game changes or installer.**

## v130–v139 translation workstream (October 2026)

The [v130–v139 pull requests](https://github.com/armangido/Ni-Zhan-Translations/pulls?q=is%3Apr+is%3Amerged) contain source-only scripts, independent verification and in-game screenshot QA for Rank Chart, Rebirth ranks, Friends, Members, Prep, Gifts and Battle Pass. **Merging source into GitHub does not install or validate a patch on a game client.** These scripts are source-hash guarded and may apply only to precisely matching client files; the later scripts incorporate user-specific installed states. Backups and the user's custom `UTGame.u` must be preserved.

| Workstream | Latest observed state |
| --- | --- |
| **v130 Rank Chart** | Installed and SHA-verified; earlier rank-tab fixes visible, with remaining modal/layout details not fully re-tested |
| **v131 Rebirth names** | Source-only candidate and installer committed; **not installed or visually tested** |
| **v132–v137 Friends / Members** | **Members** fully visible; Friends `Act.`/`View` and name spacing verified by user screenshots; `Mk` heading still clipped |
| **v138 Friends Settings** | **Setup** and **Alerts** confirmed readable in the user's screenshots; privacy caption translations visible |
| **v134–v138 Prep / Gifts** | **Not resolved:** all six Prep category tabs and Gifts Received/Sent remain Chinese in the latest screenshots even after the prior experimental patches; further runtime-source tracing required |
| **v139 Battle Pass** | Dedicated Battle Pass UI package and one encrypted config line installed with verified backups and protected custom native file; **awaiting live screenshot and functional QA**. The separate `Free` reward lane was intentionally left untranslated |

The source audit and QA details are recorded in [v130](translations/releases/v130-rankclass-binding-source-audit.md), [v131](translations/releases/v131-rebirth-rank-names-offline-audit.md), [v137](translations/releases/v137-members-button-padding-and-bundle.md), [v138](translations/releases/v138-menu-config-and-friends-heading-audit.md) and [v139](translations/releases/v139-dedicated-battlepass-offline-audit.md). **Do not reapply** a prior release on a newer installed client merely because its source is merged. Before any new installation or rollback, close the game and launcher, use the exact version-matching preflight, preserve all independent backup directories and test visually.

## Old TGame (Win32) English translation

The older 32-bit TGame client has its **own** source-only translation workstream, separate
from the WeGame/x64 client and its F4 patches. See
[old TGame v1 translation data](translations/old_tgame_32bit/v1.json),
[compatibility and coverage notes](translations/old_tgame_32bit/README.md)
and the [guarded export tool](tools/old-tgame/translate_old_tgame_v1.py).

The first pass provides 112 button labels and 182 localization phrases from four
verified old-client F3 files. The export tool generates translated **plaintext staging**
only; F3 repacking and in-game verification are still pending. Do not install the
new client's patchers against the old TGame.
