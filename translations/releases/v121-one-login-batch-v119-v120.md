# v121 — One-run installer for v119 + v120 before a single game login

**Status:** prepared and validated against the already-installed v108/v111/v112 client. **No v119/v120 patch has been applied to the real game yet.**

The user requested minimum logins / no restarts between small patches. This batch invokes both new, separately reversible installers in one terminal command, then the user can open Ni Zhan **once** to verify both:

| Component | Source | Changes |
| --- | --- | --- |
| v119 | Three previously v108-patched UI UPK files | **19 exact guarded text changes** for Mutation tab labels, Character Info labels/Win Rate, Rank Chart subtitle and Imprint tabs |
| v120 | `Localization/CHT/TGATD4Game.cht` | One scoped F4 UTF-16LE property `ChangeToFemaleHeroLowVersionBuffTips` shortened to `Heroine (Std.)` |
| Existing v108/v111/v112 | Other installed sources | **Remain untouched** |

These are source-verified candidates and **not** a complete translation. Outstanding issues including the Armory `射R` speed label, six Chinese Skills tabs, art-based text, rank catalog, Chinese Mutation abilities, residual Imprint Help paragraphs and Scaleform geometry remain to be traced; do not misrepresent them as installed by this batch.

## ONE command, after closing the game

On the authorized Windows computer, the following three Python files are already present together in `C:\Users\Admin\Downloads`: `nzqq_apply_remaining_once_v121.py`, `nzqq_ui_fit_patch_v119.py`, and `nzqq_skill_standard_hero_v120.py`. The interactive menu launcher `Run_NZQQ_All_v121.cmd` is also present.

First **exit Ni Zhan / `TGame.exe` completely**. Then in PowerShell:

~~~powershell
python "C:\Users\Admin\Downloads\nzqq_apply_remaining_once_v121.py" --apply
~~~

The runner checks the game is stopped and that both new patch manifests are not already installed. It runs **both read-only scans before any write**. Only if both pass will it install v119 then v120, verifying each separate manifest state. On unexpected failure it attempts to restore the new patches in reverse order with their own original backups. The backup restore is hash-guarded; don't delete any backup folder.

After it reports `SUCCESS`, launch Ni Zhan just **once**. Test Mutation tabs, Character Info, Imprint tabs, and Skills page 3/6. No password or game login is handled by these scripts.

Read-only preflight is allowed while the game is running:

~~~powershell
python "C:\Users\Admin\Downloads\nzqq_apply_remaining_once_v121.py" --scan
python "C:\Users\Admin\Downloads\nzqq_apply_remaining_once_v121.py" --status
~~~

To roll back just these two new versions, **exit TGame.exe first**, then:

~~~powershell
python "C:\Users\Admin\Downloads\nzqq_apply_remaining_once_v121.py" --restore
~~~

Restore order is **v120 then v119**. If subsequently restoring v108, **restore v119 first** so the original v108 backup manifest's post-install hashes are recognizable. v111 and v112 remain unchanged by v121.

## Verified before committing

- Real installed client, while running, passed `v121 --scan` for all **19 v119 fields** and the **one v120 localized buff-tip field**. Neither new patch is installed yet.
- Real `v121 --apply` while the game was open correctly refused with `Exit TGame.exe completely before applying/restoring` before any file modification.
- Five synthetic orchestrator tests passed: install order, two-stage preflight failure, second-stage failure and reverse rollback, active-game refusal, reverse-order manual restore.
- v119 itself passed six synthetic tests, and v120 passed seven; each has a separate original backup, SHA-256 guard and atomic replacement.
- **No proprietary game binaries or screenshots committed**, and no in-game effects claimed until restarted-game screenshot verification.

## Known limitation

The batch is a *prepared partial pass*, not a fully localized game. It intentionally leaves unverified runtime strings and baked-in artwork to follow-up GFX/CHT investigation. Do not use old `v113` to apply v119/v120; v113 only batches the already-installed v108/v112.
