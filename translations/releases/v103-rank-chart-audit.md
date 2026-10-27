# v103 — Live military-rank chart audit (2026-10-28)

## Scope and verification

On the running Windows TGame client, **Character > military-rank progression** displayed a modal rank chart with a Chinese heading, Chinese medal/rank captions, three repeated Chinese tier-tab captions, a tab rendered literally as `undefined`, and the visibly clipped text `New recruit, no`. The English paragraph and OK button already render in English. Do not misclassify the entire screen as untranslated.

A **read-only installed-file scan** was completed while TGame was still running. It found the exact UTF-8 string `全军衔等级图` once in each of two UI movie packages:

| Target package | Installed size | Source byte offset | Source | Candidate English |
| --- | ---: | ---: | --- | --- |
| `CookedPC/UI/TGUI_Movies.upk` | 110,372,279 | 1,545,363 | 全军衔等级图 | Military Ranks |
| `CookedPC/UI/TGUI_Movies_NewUI.upk` | 203,473,453 | 1,732,206 | 全军衔等级图 | Military Ranks |

The source is 18 UTF-8 bytes. `Military Ranks` is 14 ASCII bytes; a *possible* length-preserving edit would need four padding bytes. Neither this replacement nor the active movie variant has been confirmed in-game, and **no UPK was edited**.

## Medal/card caption glossary

These names are visible on the rank cards and have also been found in `CookedPC/UI/UI_TGAchievement.upk` as UTF-16LE **original .tga file path metadata** (two occurrences of each filename). The metadata must not be mistaken for live UI text. The graphic may contain already rasterized Chinese lettering. Replacing the filename text is **not** a translation method.

| Chinese caption | Candidate English |
| --- | --- |
| 黑铁大元帅 | Black Iron Grand Marshal |
| 钢铁大元帅 | Steel Grand Marshal |
| 青铜大元帅 | Bronze Grand Marshal |
| 白银大元帅 | Silver Grand Marshal |
| 黄金大元帅 | Gold Grand Marshal |
| 白金大元帅 | Platinum Grand Marshal |
| 钻石大元帅 | Diamond Grand Marshal |
| 至尊大元帅 | Supreme Grand Marshal |
| 巅峰大元帅 | Pinnacle Grand Marshal |
| 三军大统帅 | Armed Forces Grand Marshal |

The translation `Armed Forces Grand Marshal` is for **三军大统帅**, not the different phrase `三星大统帅`.

## Unresolved UI problems

- `undefined` appears as a literal tab caption: likely missing runtime/UI binding; cannot fix by translating the word.
- `New recruit, no` is visibly truncated; diagnose the complete bound string and Flash text-field width before editing.
- Repeated Chinese tier tabs (visually resembling `一级页标`) and the selected `一二三四` tab require context about their intended semantics before choosing English labels.
- The medal caption artwork may need a GFX/texture replacement. Do not replace the artist's embedded `.tga` filenames or commit proprietary original UPKs or images to this repository.

## Reproduce the source audit (no game modifications)

From the repository root with Python 3.12:

```powershell
py -3.12 .\tools\legacy-installers\v103\nzqq_rank_chart_audit_v103.py `
  --game-dir "D:\WeGame\逆战(30)\TGame" `
  --output "NZQQ_Rank_v103_Plan.json"
```

The source-only script checks the two title offsets, byte lengths and all ten artwork filenames and writes a JSON audit outside the client. It **has no apply mode**. The live scan reported both title source matches and 10/10 artwork filename matches; `changed_game_files=0`.

## Next safe implementation step

Trace the rank popup to its active Scaleform movie, then develop a strict, reversible and source-hash-guarded title change. Close TGame before any binary edits, preserve a recovery path, and re-open the popup for visual verification. For rank-card graphics, first identify the actual referenced texture and assess how to replace **only the client-local text artwork** without redistributing original game assets. Fix undefined/clipping separately in the UI binding/layout.

This audit deliberately makes **no claim** that the translations were installed or visually verified in English.
