# v123 — In-game verification of Mutation after v119

**Date:** 2026-10-28. **Status:** two live screenshot checks and read-only source audit. **No game files changed; no v123 installer.**

## What v119 fixed

The user sent both **Prep → Mutation → Talents** and **Prep → Mutation → Mutants** screens after applying the v121 batch (which installed v119 and v120). Both v119 subtab changes visibly work:

| Previous | Now visible | Result |
| --- | --- | --- |
| `Talent Gea` | `Talents` | Pass — no clipping |
| `Mutant Set` | `Mutants` | Pass — no clipping |

The red text `Mutation Frenzy talents only.` is still readable. The Mutants screen still shows the earlier English `Mutant 1`–`Mutant 10`, `Not Set`, `Reset`, `Save` controls correctly. No other v119 changes were tested in these screenshots.

## Outstanding Mutation issues

| Location | Actual display | Proposed next investigation |
| --- | --- | --- |
| Talents | `人类Can Equip1Passive` | Trace runtime formatter; `Human: 1 Passive` is a compact candidate, but the numeric passive count is dynamic |
| Talent portraits | `人类`, `暴怒者`, `捕猎者`, `狂热者` | Verify matching character IDs and English names; `Human`, `Berserker`, `Hunter`, `Zealot` are provisional |
| Talent cards | `Agile Mo`, `Fast Rel`, `Emerger`, `Ammunit` (some truncated) | Trace full skill labels, then use compact aliases or widen GFX fields; preserve existing English that fits, such as `Immunity` |
| Bottom navigation | `英雄体图鉴` | `Hero Gallery` could fit, but identify active UI target first |
| Mutant portrait grid | `Berse`, `Hunte`, `Reap`, `Hatch`, `Icho`, `Mirr` | Clipping/overlap due to narrow card strips |
| Mutant abilities | `Skill:` mixed with Chinese; long strings overlap adjacent cards | Trace skill IDs and runtime text bindings, not broad literal replacement |
| Ownership | `Not` overlay | `Not Owned` already in other resources; verify active field/size and possible compact `Locked` |
| Future slots | `Coming` | Treat as potentially intentional shorthand; no demonstrated untranslated text |

## Read-only source verification

A follow-up read-only scan was executed while `TGame.exe` remained running. The script did not patch any files; it records source SHA-256, candidate byte offsets, and nearby bytes for UI movie and cooked game-code resources. Exact offsets are recorded in [the structured audit](../ui-mutation-post-v119-qa-v123.json).

- Post-v119 `TGUI_Movies_NewUI.upk` SHA-256 `d595c4e43cb4737bf380d861ea397813c638f4e1c348616f2439fd5ce618f347`.
- Post-v119 `TGUI_Movies_NewUI_Two.upk` SHA-256 `60844e6b097d4fae676a03a123fbb670f6224e8e7a8588673630cee406af87f8`.
- The `Can Equip` string occurs in the movie near `SkillInfoTxt` / `Passive Talents`, consistent with a dynamically composed UI caption; the exact active formatter is not yet proven.
- `人类` has multiple independent occurrences. Replacing every Chinese `人类` throughout the UI would risk unintended changes.
- The UTF-8 instances of `英雄体图鉴` in the primary UI movie occur as chat/system link or log strings, rather than verified Mutation footer labels. One UTF-16LE occurrence was also found in `TGameGfxUI.u`. None is an approved active footer patch yet.
- `Not Owned` exists in numerous UI resource positions, but the visible overlay is only `Not`; a longer replacement cannot fix a narrow field without geometry or a context-specific alias.

Run the scanner safely while the game is open:

~~~powershell
python "C:\Users\Admin\Downloads\nzqq_mutation_post_v119_scan_v123.py"
~~~

## Next step

Continue **same-session** visual checks of post-v119 Character Information and Imprint tabs. No more Mutation screenshots are necessary yet. After those results, create a later reversible, source-specific patch for confirmed dynamic fields. Leave the v122 Standard Heroine item-name patch unapplied until the next planned install window. Preserve all v108, v111, v112, v119 and v120 backup folders.

**No v123 game changes or in-game fixing claims.**