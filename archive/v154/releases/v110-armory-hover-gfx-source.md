# v110 — Armory hover tooltip GFX movie/source investigation

**Source investigation only. No installed game files were modified and no weapon-tooltip translation patch is claimed.**

## What changed since v109

The earlier v109 scan found no standalone UTF-8/GBK/UTF-16LE copies of the six Chinese weapon-stat captions in nine likely UI packages or the native executable/DLLs. v110 instead locates embedded **Scaleform GFX movie resources** and their ActionScript class names. These are specific asset candidates for the shared Armory weapon-hover panel, not yet proof of the active movie.

### Three locally verified movie resources

| Game package | Embedded GFX movie | Offset | Length (bytes) |
| --- | --- | ---: | ---: |
| `CookedPC/UI/TGUI_Movies_NewUI.upk` | `NewLibrary.swf` | 34,624,193 | 272,244 |
| `CookedPC/UI/Library_New.upk` | `Library_Panel.swf` | 20,721,813 | 145,729 |
| `CookedPC/UI/Library_New.upk` | `NewLibrary.swf` | 20,910,358 | 277,718 |

These exact resources were located using the `GFX\x09` signature and the stored GFX byte-length, associated with SWF filename hints and embedded object names. Their package/source hashes and resource hashes are recorded in [v110 target data](../ui-armory-tooltip-gfx-targets-v110.json). No proprietary GFX, UPK, screenshot or other game asset is committed.

**Strong ActionScript evidence:** `TGUI_Movies_NewUI.upk` / `NewLibrary.swf` embeds `__Packages.general.basecontrols.ItemTip_Library`, `weaponProperity` (the source really spells it this way), `ShowItemTip_ProgressBar`, `ItemTip_WeaponName` and the six names `Item_0` through `Item_5`. `Library_New.upk` / `Library_Panel.swf` has a closely related `__Packages.Library_Panel.PropItemTip_Library` with the same property-bar and six-item constructs. These are better targets than unrelated `射速` occurrences inside weapon descriptions.

## Scaleform decompiler inspection on the user's local PC

Inspected the three extracted resources in a **separate Downloads-only inspection folder**. A hash-checked, portable JPEXS FFDec 26.3.0 release (not installed globally) successfully parsed the first two relevant GFX movies into XML and exported their text objects:

- `Library_Panel_From_Library_New.gfx`: 64 text objects exported.
- `NewLibrary_From_NewUI.gfx`: 159 text objects exported.
- The movies contain some English placeholder/copy text such as **Power** and **Ammo**, but the *six Chinese stat-caption strings* from the screenshot were not found as standalone text in these assets.
- The movies import `$simhei` / `$simhei_bold` from `gfxfontlib.swf`. The decompiler reports unresolved font IDs in certain `DefineText` objects, so missing reconstructed text cannot be assumed to be absent from the actual rendering.

The presence of six item rows strongly matches the tooltip layout, but it remains uncertain which GFX is active when hovering over the pictured weapon. Do **not** change a placeholder `Power` text in these movies and claim this translates `威力` on screen.

### Candidate six-caption English labels (not installed)

| Chinese | Full English | Compact option if text field is narrow |
| --- | --- | --- |
| 威力 | Power | DMG |
| 射速 | Fire Rate | RPM |
| 精准 | Accuracy | ACC |
| 便携 | Mobility | MOB |
| 稳定 | Stability | STB |
| 载弹 | Ammo | Ammo |

The short forms are **context-specific suggestions**. The exact GFX field widths, font mappings and runtime assignment must be inspected before using them.

## Reproduce safely (no client writes)

1. Run the [read-only GFX mapper](../../tools/legacy-installers/v110/nzqq_armory_tooltip_gfx_map_v110.py) against the installed client.
2. Optionally run the [GFX extractor](../../tools/legacy-installers/v110/nzqq_export_tooltip_gfx_v110.py) to copy *only those three* source movies to a private local folder **outside TGame** for inspection. Never publish extracted assets.
3. Open those local `.gfx` copies with a GFX-aware tool, e.g. [JPEXS FFDec](https://github.com/jindrapetrik/jpexs-decompiler) and inspect the item-tooltip scripts/text.

~~~powershell
python .\tools\legacy-installers\v110\nzqq_armory_tooltip_gfx_map_v110.py `
  --game-dir 'D:\WeGame\逆战(30)\TGame' `
  --output 'C:\Users\Admin\Downloads\NZQQ_v110_TooltipMovieMap.json'

python .\tools\legacy-installers\v110\nzqq_export_tooltip_gfx_v110.py `
  --game-dir 'D:\WeGame\逆战(30)\TGame' `
  --report 'C:\Users\Admin\Downloads\NZQQ_v110_TooltipMovieMap.json' `
  --output-dir 'C:\Users\Admin\Downloads\NZQQ_Tooltip_v110_GFX_Inspection'
~~~

The local machine's FFDec run used a publicly published SHA-256 for the portable v26.3.0 archive and the local game archives remained byte-for-byte untouched. No new non-GitHub program binary is added to this repository.

## Next step before an actual patch

Identify the **active** tooltip clip and its six label fields by correlating item hover call sites (especially `ItemTip_Library.ShowItemTip`, `PropItemTip_Library.ShowItemTip`, and `weaponProperity`) with the rendered widget, including imported font/resource dependencies. Use a GFX-aware edit and a reversible, source-hash-guarded UPK repack only after the active clip and changed byte length handling are established. Test with multiple hovered weapons. Protect the pending v108 source patch and leave all item names/descriptions unchanged.

**Outcome:** v110 narrows the candidate source to named, exact embedded movies and provides safe offline inspection tools. It is **not an installer or in-game fix**.
