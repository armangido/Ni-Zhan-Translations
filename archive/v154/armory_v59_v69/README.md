# Armory translation installers v59–v69

Source-only, reversible Python scripts; no game executable, original game asset or full configuration is redistributed. For 2026 NZQQ client: D:\WeGame\逆战(30)\TGame.

## Version history

| Version | Purpose | Current evidence |
| --- | --- | --- |
| v59 | F4 Armory main tabs and weapon filters | Confirmed in-game |
| v60 | Additional nested menus | Included in v61; do not run both unnecessarily |
| v61 | Weapons, Characters, Items and Gifts category names | Confirmed in-game |
| v62 Fixed | Early Token, Affinity, Prev, chest text, shorter captions | Confirmed for multiple controls; use only the UTF-16-fixed version |
| v63 | Initial Equip/Renew labelID experiment | Superseded; failed to fix visible Equip |
| v64 | Short weapon labels, attempted Equip fix | Weapon-category changes visible; Equip still clipped |
| v65 | Additional Equip ActionScript experiment | Did not fix the visible Equip button |
| v66 | Reskin to Skin, Equip source audit | Skin visible in later screenshot |
| v67 | EquipBtnLabelText and EquipBtnLabel localization keys | Verified offline; Equip result not conclusively isolated |
| v68 | Soul Box, Socket, Resonance, Modify, Ascend short labels | Source checked; visible effect unconfirmed |
| v69 | Enable to On; Show to View | Source checked; visible effect unconfirmed |

## Installing safely

Prerequisites: already applied v53 Armory and v55 Fixed top navigation. Python 3.12; for encrypted F4 changes install the cryptography Python package. Close TGame for --apply or --restore.

Recommended progression on a compatible source state: v59 → v61 (v60 not required) → v62 Fixed → v64 (v63 optional, generally not needed) → v66 → v67 (CHT only) → v68 → v69. Historical v63/v65 experiments are retained for reproducibility, not as mandatory new installs.

Every script checks version-specific source labels, checksums, backups, and/or manifests. Some patches support multiple earlier starting states. Run each script's --scan first; only apply if it reports a compatible state. Never bypass a mismatch, and do not reapply patches already installed.

Example read-only check from repo root:

```powershell
py -3.12 .\translations\armory_v69\nzqq_armory_enable_show_v69.py --game-dir "D:\WeGame\逆战(30)\TGame" --scan
```

Rollback: preserve each installer backup and manifest; restore newer layers before older ones according to the script's instructions. Restoring an older UPK or CHT layer while a newer patch is installed can invalidate checksum checks.

## Remaining issues

Some Chinese item overlays, tooltip statistics and menu captions remain; long item descriptions and narrow table columns require layout work. File-level patch verification does not demonstrate that a particular in-game control reads the edited string. Specifically, v63/v64/v65 failed to fix the visible Equip button.

These scripts are supplied for community preservation; original game assets remain with their rights holders.
