# v114 — Character Information PvP and PvE live screenshot follow-up

**Date:** 2026-10-28. **Status:** screenshot-confirmed residual UI issues, read-only source audit only; no installed game files modified.

Two live screenshots were supplied *after* the user's combined v108 + v112 installation, with TGame still running. They show the Character Information PvP and PvE tabs in the same game session. Proprietary screenshots and game assets are not committed.

## Translations confirmed working

- Header `Char. Info` and corrected subtitle `ROLEINFORMATION`.
- Left buttons `Rank Chart` and `Profile Card`.
- PvP headings `Competitive Stats`, `Mode Stats`, and labels `Melee Kills`, `Teamkills`, `DC Rate`, plus `Iron Guard`.
- PvE categories `Tower Defense`, `Fun Defense`, `Endless Defense`, `Survival`, `Base Defense`, `Extermination`, and the statistics table labels.
- Do not replace already readable English strings or change the player's numeric statistics.

## Remaining Chinese text

| On-screen Chinese | Proposed English | Context / status |
| --- | --- | --- |
| 成就 | Achievements | Left button; exact v72 glossary mapping confirmed in part 02, but UI source has many duplicate occurrences |
| 显示天梯赛等级 | Show Ranked Level | Upper checkbox; candidate compact `Rank Display` fits better |
| 胜率 | Win Rate | PvP mode-stats table's right-hand column; compact `Win %` |
| 纷争 | *Terminology unresolved* | Third difficulty column under PvE `Weeping Castl`; `Strife` or `Conflict` are provisional, not game-verified |
| 大统帅 | *Rank title unresolved* | Current rank name on progress bar; verify named rank tier against actual rank catalog |
| 黑铁大元帅 | *Rank title unresolved* | Orange upcoming-rank title; avoid inventing official tier names |

## Existing English that still clips or wraps

| Visible / source | Suggested next action |
| --- | --- |
| `Hide Clan Na...` (source: Hide Clan Name) | Try `Hide Clan` or widen its checkbox text field |
| `Show Match Priva...` (source: Show Match Privacy) | Try `Match Privacy` or widen the field |
| `Versus Mod` | Use `Versus` in the narrow tab, or widen tab |
| `Ranked Stat` | Use `Ranked` in the narrow tab, or widen tab |
| `New Ranked` | Crowded, test `New Rank` if the next tab obscures it |
| `Weeping Castl` | Widen to fit `Weeping Castle`; preserve the full mode name where room permits |
| Vertical `Classic` / `Zombie PvE` / `All` | Currently one letter per row due to narrow sidebar; shorten only after validating category meaning and actual active GFX field width, or modify layout |

Other UI positions remain crowded due to the static movie layout; more bytes of English text cannot safely be inserted without verifying Scaleform field geometry.

## Source verification

A read-only exact-string search was run against installed `TGUI_Movies_NewUI.upk`, `TGUI_Movies_NewUI_Two.upk`, `TGUI_Movies.upk`, `TGUI_NewMovies.upk`, `TGameGfxUI.u` and `TGameGfxUI_New.u` (no game files changed). The running client's v108 file is the active candidate baseline:

- `显示天梯赛等级`: in `TGUI_Movies_NewUI.upk` at byte offsets **37,145,049** and **37,433,030**. The latter has an adjacent `labelID` marker, but which export is active still needs verification.
- `胜率`: same movie at **37,171,437**, **37,207,247**, **37,224,954**, **37,417,771**, and **37,417,803**. Do not globally replace all copies.
- `纷争`: same movie at **36,089,957** and **37,189,957**, with additional UTF-16LE mentions in cooked UnrealScript packages. This is not sufficient to establish official English difficulty terminology.
- `成就` appears repeatedly in UI resources, making a broad find/replace unsafe. The existing v72 dictionary confirms the precise text `成就` → `Achievements` but not which active button instance consumes it.
- Rank titles `大统帅` and `黑铁大元帅` were not confirmed as isolated static UI strings in the focused source scan; they may come from rank data or another resource.

Read-only scanner: `tools/legacy-installers/v114/nzqq_character_info_residual_scan_v114.py`; structured findings: `translations/ui-character-info-residual-candidates-v114.json`.

## Next steps

Keep the game open for the **same-session Mutation, Imprint and rank-chart screenshots**; do not install further patches mid-session. Once the remaining screenshots are collected, resolve the duplicated source targets and build **one later guarded patch** for the confirmed labels and text-field widths. Do not repatch v108 on the current client until compatible source hashes are checked; retain existing v108/v111/v112 backup manifests.

**No v114 installer, runtime test, UPK change or proprietary asset was created in this audit.**
