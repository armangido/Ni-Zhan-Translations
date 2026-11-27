# v118 — In-game Armory tooltip verification after v111

**Date:** 2026-10-28. **Status: partial success; one visible defect; read-only diagnostics only. NO new installer and NO changes to the running game.**

The user supplied a live screenshot of **Armory → Arms → hovered weapon `Infernal Twin Scorpions`** after installing v108, v111 and v112. Screenshot not committed. The tooltip displays readable weapon name, yellow item description, 80/160 ammo, and six blue progress bars.

## v111 short stat labels: 5 working, 1 broken

| Original Chinese stat | Intended compact label | Actual visible label | Outcome |
| --- | --- | --- | --- |
| 威力 | PW | PW | Pass |
| 射速 | FR | **射R** | **Fail: mixed Chinese and Latin** |
| 精准 | AC | AC | Pass |
| 便携 | MB | MB | Pass |
| 稳定 | ST | ST | Pass |
| 载弹 | AM | AM | Pass |

The speed label visually includes the Chinese **射** followed by a Latin **R**; do not mark v111 as fully verified. All other stat caption widths look acceptable. Preserve all stat values and the English item description.

## What the live read-only inspection established

With `TGame.exe` **still running**, the v111 script reported `[INSTALLED] v111 source patch matches recorded hash` on the installed 15,396,332-byte `CookedPC/TGameGfxUI.u`. The installed SHA-256 is **`03574ac45065f6e33e539ec62c9f5c0a69168881b08945f0c531ae1fa6170e78`**; the original backup has SHA-256 **`aa5e1f157dfefd33e07981abee9695061bebe5025963b898ff21c884f61bbcfd`**.

A byte-for-byte comparison found **48 differing bytes across 12 intended 4-byte UTF-16LE replacements**, exactly consistent with the v111 short-label installer. At both originally audited weapon SpeedLabel constructor positions, **3,784,801** and **4,190,289**, the original literal was **攻速** and the installed literal is **FR**. The visible string **射R** was *not* found as one contiguous UTF-16LE string in this cooked script package.

**Conclusion:** The visible wrong text does not map directly to an unpatched `射R` literal at either v111 speed source position. The original on-screen word `射速` differs from the `攻速` used in those candidate constructors. Possible explanations include a different active text binding, character/glyph-rendering behavior, or another runtime source. These are hypotheses, not confirmed causes. **Do not patch unrelated `射速` strings or reapply v111** on this evidence.

Reproduce the read-only check on the authorized computer:

~~~powershell
python 'C:\Users\Admin\Downloads\nzqq_v118_speed_provenance_readonly.py'
~~~

The script prints exact positions and compares the current game package with the original v111 backup, producing `NZQQ_v118_ArmorySpeed_ReadOnly.json` in Downloads. The full binary assets stay on the user's own PC and are not published.

## Other Armory problems visible in the same screenshot

| Current display | Proposed later fix |
| --- | --- |
| `背包 6`, `背包 4`, `背包 5` on inventory cards | Scoped `Loadout 6/4/5`, not a global `背包` replacement |
| Vertically stacked `Hide` button | Fix text orientation / field geometry or replace with an appropriately labeled toggle |
| `Boos`, `Grow`, `Cmp.` and other clipped equipped-item buttons | Verify button purpose, use context-safe short aliases or resize the fields |
| `Epic Item Shards(25Items)`, `Premium Shards(264Items)` | Improve count/spacing, e.g. `Epic Item Shards (25)` if game display binding allows it |
| Left equipped `Beast God –` name | Check weapon variant and field length; do not invent the omitted suffix |

No changes are proposed to the working weapon stats' bar lengths, ammo value, title or description.

## Next patch conditions

1. Identify which active text control renders **射R**, with a font/glyph diagnostic or runtime field trace. Before attempting a compact `SR`/`FR` workaround, confirm the intended font can render all chosen letters.
2. Resolve Scoped Loadout badges and clip-prone Armory buttons separately. Their source may be in UI movie assets or dynamically formatted names, rather than the v111 `.u` file.
3. Prepare **one combined, reversible** post-v108/post-v111 game patch only for proven targets, with backup preservation, exact source hashes, process-stop precondition and validation screenshots. Respect v111 restore dependency; do not modify the v111 file while its backup manifest still expects another hash without explicitly chained restoration.
4. Existing v114 (Character Info), v115 (Mutation), v116 (Imprint) and v117 (Military Ranks) screenshot audits should inform that consolidated work. No extra test logins needed merely to collect the screenshots already present.

**Outcome:** Live v111 verification exposes a precise one-field defect; **no file changes, no installer, and no restart** in v118.
