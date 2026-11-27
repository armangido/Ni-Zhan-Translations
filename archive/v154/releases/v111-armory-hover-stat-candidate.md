# v111 — Experimental reversible Armory weapon-hover stat labels

**Status:** source-guarded *candidate*, not visually verified in Ni Zhan. This is **optional**, independent of v108, and does not translate all Armory text.

## What we traced

From the v109 screenshot, the weapon-hover tooltip on **Beast God – Dragon** contains six Chinese stat captions, while the English title/description and numeric ammo value already display correctly. v110 identified embedded `NewLibrary.swf` / `Library_Panel.swf` movies in the local installed UI packages. JPEXS FFDec ActionScript inspection then confirmed the shared tooltip classes populate their six text rows dynamically from an object named `weaponProperity` (misspelled in the original game).

Both `general.basecontrols.ItemTip_Library` and `Library_Panel.PropItemTip_Library`, plus the corresponding comparison panels, assign the following fields to the rendered text:

| Screenshot | ActionScript field | Full English | Experimental two-letter label |
| --- | --- | --- | --- |
| 威力 | `PowerLabel` | Power | **PW** |
| 射速 | `SpeedLabel` | Fire Rate | **FR** |
| 精准 | `AccuracyLabel` | Accuracy | **AC** |
| 便携 | `WeightLabel` | Mobility | **MB** |
| 稳定 | `SteadyLabel` | Stability | **ST** |
| 载弹 | `AmmorLabel` | Ammo | **AM** |

`Item_0..Item_5` and `ShowItemTip_ProgressBar` are also present in these classes. This demonstrates that the labels are assigned through data bindings; editing default text in the GFX movie would be insufficient.

**Important difference:** two closely grouped candidate constructors in `CookedPC/TGameGfxUI.u` contain the corresponding labels but use **攻速** (attack speed) instead of the screenshot's **射速** (fire rate). This may mean the discovered constructors serve another tooltip variant. Hence **in-game effects are unconfirmed** and the abbreviations should be considered a controlled experiment, not a finished translation.

## v111 experimental test script

The guarded script is [nzqq_armory_stat_labels_v111.py](../../tools/legacy-installers/v111/nzqq_armory_stat_labels_v111.py), with a [Windows menu](../../tools/legacy-installers/v111/Run_NZQQ_v111.cmd) and [six synthetic safety tests](../../tools/legacy-installers/v111/test_nzqq_armory_stat_labels_v111.py). These tools do not embed, download, or publish original game files.

Exactly **12 fixed-size UTF-16LE replacements** (six two-character captions in each of two candidate constructor blocks) are proposed in `TGameGfxUI.u`. The script checks the file's original size **15,396,332 bytes**, exact SHA-256 `aa5e1f157dfefd33e07981abee9695061bebe5025963b898ff21c884f61bbcfd`, and all 12 source offsets before modifying anything. English labels are **two ASCII characters** because the Chinese literals occupy four bytes each, and editing a serialized UnrealScript bytecode string to a longer value without rebuilding would be risky.

**No v111 patch has been applied to the actual game.** The read-only `--scan` passed on the installed 2026-10-28 client and reported 12 READY guarded edits. A post-write hash of `03574ac45065f6e33e539ec62c9f5c0a69168881b08945f0c531ae1fa6170e78` is expected if the patch is ever applied to that exact build. The experimental v111 script has not been tested against a launched client.

### How to use when you decide to test

Keep `Run_NZQQ_v111.cmd` and `nzqq_armory_stat_labels_v111.py` together in a folder (both are already present in `C:\Users\Admin\Downloads` on the authorized Windows PC). Double-click the launcher, then select:

1. **Scan** — read-only, can run while TGame is open.
2. **Apply** — fully **exit TGame.exe first**. Refuses unknown package hashes and stores a full original backup plus recovery manifest outside `TGame`.
3. **Restore** — fully **exit TGame.exe first**. Verifies the original backup and current file hashes before restoring; refuses unknown third-party edits.

PowerShell alternative:

~~~powershell
python .\nzqq_armory_stat_labels_v111.py --scan
# Close Ni Zhan / TGame.exe before applying:
python .\nzqq_armory_stat_labels_v111.py --apply
# Close the game again to roll back:
python .\nzqq_armory_stat_labels_v111.py --restore
~~~

Backups are saved to `NZQQ_v111_Backups` next to the script. **Do not delete them until you have verified the game after restarting.** If a partial write fails or the UI malfunctions, fully close TGame before invoking `--restore`.

## Relationship with v108

v108 modifies **four UI UPK packages**; v111 modifies **only `CookedPC/TGameGfxUI.u`**. Both have their own baseline guards, backups and restore procedures. The scripts do not replace one another, and v111 is not included in v108. Prefer testing v108 first as originally planned, then testing the optional v111 candidate separately so any UI regression can be isolated.

## Tests performed (no live game writes)

On the authorized Windows desktop, Python 3 compiled with `-Werror`; `--scan` verified the exact original 15.4 MB client file and all label offsets without modifying it. **Six synthetic-source tests passed**, covering: read-only scan, apply–restore–reapply with unchanged length, refusal on unknown source hash, refusal when the game process is running, protection against a third-party edit during restore, and refusal to restore a corrupted backup.

**Still unresolved:** active runtime constructor selection; whether this changes the hovered weapon panel in the installed game; stat-label font/layout sizing; longer natural-language translations; Chinese `背包` loadout badges and truncated nearby Armory controls. Do not label v111 a verified complete UI fix until an in-game screenshot confirms it.
