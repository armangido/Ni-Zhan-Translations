# v113 — One-session installer for ready UI translations

**Goal:** Close Ni Zhan once, install both currently ready translations, and launch it once for in-game screenshots.

v113 is an orchestrator—not another direct game binary patch. It invokes the existing exact-SHA-256-guarded v108 and v112 installers. It deliberately **does not change v111**, which is already installed on the authorized user's PC.

## What one run includes

| Installer | Scope | Batch behavior |
| --- | --- | --- |
| v108 | 54 static text edits in four UPKs: selected Skills, Character Info, Rank, Mutation and Imprint labels | Verify and apply |
| v111 | 12 experimental Armory stat abbreviations in `TGameGfxUI.u` | Leave the installed version untouched |
| v112 | 19 shared item-name fields covering 17 long Skills names in the F4 `DefaultItemLibrary.ini` catalog | Verify and apply |

**Unfinished work:** six Chinese Skills category tabs, UI field widths and remaining overlapping text, rank-chart `undefined` and asset lettering, some Mutation character/ability labels, illustrated Imprint text, and other documented but unimplemented candidates. The v112 shorter names are shared with inventory, not limited to Skills cards.

## Apply v108 and v112 before starting the game

Three Python files should be present together in `C:\Users\Admin\Downloads`: the new `nzqq_apply_ready_once_v113.py` runner, the existing `nzqq_apply_reviewed_ui_v108.py`, and the existing `nzqq_skills_short_names_v112.py`. The menu file `Run_NZQQ_All_Ready_v113.cmd` is also saved there.

Fully **close TGame.exe** first, then run this single PowerShell command:

~~~powershell
python "C:\Users\Admin\Downloads\nzqq_apply_ready_once_v113.py" --apply
~~~

The runner performs both read-only preflight checks **before changing any game files**. It installs v108, verifies its manifest, then installs v112 and verifies its manifest. If either fails, it attempts guarded reverse-order rollback of its new installations. The underlying scripts keep their separate complete original backups and checksum receipts; preserve both backup folders.

Only after the script reports **SUCCESS**, launch Ni Zhan **once** and take screenshots of Skills page 3, Character Info, Mutation, Imprint and Armory during that same session.

## Scan, status and restore

~~~powershell
python "C:\Users\Admin\Downloads\nzqq_apply_ready_once_v113.py" --scan
python "C:\Users\Admin\Downloads\nzqq_apply_ready_once_v113.py" --status
# Close TGame.exe before restoring:
python "C:\Users\Admin\Downloads\nzqq_apply_ready_once_v113.py" --restore
~~~

Or double-click `Run_NZQQ_All_Ready_v113.cmd` to choose 1 Scan, 2 Apply, 3 Restore, or 4 Status.

Restore covers **v112 followed by v108**. It never touches v111. If v111 later needs rollback, use its own restore script.

## Safety and results

- Runner checks that `TGame.exe` is closed for writes, validates prior manifests, and checks disk space before applying.
- Existing installers enforce exact source SHA-256, expected strings and field counts, encrypted F4 roundtrip, hash-verified originals and atomic file replacement.
- Batch rollback is best effort; if an unrelated program changes patched files or backups, the underlying scripts refuse to overwrite them. Retain backups.
- Real installed-client **read-only** scan passed: four v108 READY UPKs (54 edits) and 19 v112 READY name fields. Zero client files changed.
- A deliberate apply attempt while TGame was running was blocked before any backups were created.
- Five synthetic orchestrator tests passed: install order, preflight failure, reverse rollback after simulated v112 failure, running process refusal, and manual restore order.
- **v113 has not been applied to the running game; in-game rendering remains unverified.**
