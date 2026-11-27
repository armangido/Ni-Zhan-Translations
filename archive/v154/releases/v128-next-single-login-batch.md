# v128 — Optional one-login batch for v122 Skills name + v127 rank names

**Status:** prepared and verified on the currently running client's exact file versions. **Not applied.** This is a later optional install; do not stop the game just for this patch.

## Scope

| Patch | Source file | Change | Status |
| --- | --- | --- | --- |
| v122 | `Config/DefaultItemLibrary.ini` | One scoped item `ItemChineseName`: item ID 101870, `Transform into Female Hero (Standard Edition)` → `Heroine (Std.)` | Prepared, no installed change |
| v127 | `Config/DefaultRankData.ini` | 100 `RankName` English candidate labels at levels 1–100, all ASCII, 6–16 characters | Prepared, no installed change |
| v108/v111/v112/v119/v120 | Existing installations | **Not modified by v128** | Preserved |

The 100 rank names are **not official translations**, and `RankName` is shared, so titles may change in profiles and other UIs. v127 does not fix the rank-chart `undefined` tabs, modal/parent title overlap or `RankInfo` subtitle spacing. v122 does not fix six Chinese Skills category tabs.

## Single command when the game is closed

The following three Python files are already present in `C:\Users\Admin\Downloads` on the authorized Windows computer:

- `nzqq_apply_next_once_v128.py`
- `nzqq_skills_standard_hero_item_v122.py`
- `nzqq_rank_names_optional_v127.py` plus its `nzqq_v127_rank_short_names.json` mapping.

**Do not apply while TGame.exe is running.** After fully exiting the game, use:

~~~powershell
python "C:\Users\Admin\Downloads\nzqq_apply_next_once_v128.py" --apply
~~~

The runner first checks the game is stopped; then runs **both read-only exact-source scans before writing any file**; then invokes v122 and v127 in order. Each installer uses its own full original backup, SHA-256 manifest and atomic replacement. If v127 fails after v122, the batch attempts reverse-order guarded rollback.

Or use the [`Run_NZQQ_Next_v128.cmd`](../../tools/legacy-installers/v128/Run_NZQQ_Next_v128.cmd) menu, option 2. Keep both `NZQQ_v122_Backups` and `NZQQ_v127_Backups` untouched.

Read-only scan while Ni Zhan is open:

~~~powershell
python "C:\Users\Admin\Downloads\nzqq_apply_next_once_v128.py" --scan
python "C:\Users\Admin\Downloads\nzqq_apply_next_once_v128.py" --status
~~~

To undo the two new patches, close TGame.exe, then:

~~~powershell
python "C:\Users\Admin\Downloads\nzqq_apply_next_once_v128.py" --restore
~~~

Restore order is **v127 then v122**. Restore **v122 before v112** if subsequently reversing that older encrypted item-name catalog patch. v127 has its own rank catalogue and does not overlap prior v108/v119 UPKs.

## Tested against real installed sources

- `v122 --scan` returned READY for exactly item ID **101870** on installed post-v112 catalog SHA-256 **`77ce61b735ab9bf40b18839efae8e466fa6dd42567cefd0e781dae3a809366dc`**.
- `v127 --scan` returned READY for exactly **100** RankName fields on installed original rank SHA-256 **`61a2a66f5d62605a78922b94867ce169c6c9bea18ffc07edc24aa9567267d57c`**.
- The expected encrypted rank catalogue output SHA-256 is **`4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa`**.
- All **five batch orchestration tests** passed: both scans, ordered installation, preflight-failure abort, stage-two rollback and running-game/restore-order safeguards. v122 has eight synthetic tests; v127 has nine.
- Deliberate `v128 --apply` with `TGame.exe` still running refused immediately, returned exit code 1, and **did not create a v127 backup manifest**. No installed game assets changed.

## Future one-login test

After successful application, launch Ni Zhan once. Capture **Skills page 3/6** to verify `Heroine (Std.)` and **Military Ranks page 1/6** to check the rank-card names. Keep separate follow-ups for `undefined` tabs, header stacking and remaining UI artwork, all of which are deliberately out of scope.

The batch is safe to stage but **does not certify in-game behavior until tested**. No original game binaries or screenshots are distributed.