# v108 — Experimental guarded installer for v103–v107 UI audits

**This is a partial static-text patch, not a complete or in-game-verified translation release.** Earlier audit PRs only documented candidates; v108 provides an executable installer for some source-confirmed labels.

## Windows installation

Keep both tools/legacy-installers/v108/nzqq_apply_reviewed_ui_v108.py and tools/legacy-installers/v108/Run_NZQQ_v108.cmd in one folder (the user's Windows Downloads folder is fine). Double-click Run_NZQQ_v108.cmd and choose 1=scan, 2=apply, or 3=restore. **Fully exit TGame.exe before choosing apply or restore.** Python 3.10+ is required; no pip installs.

PowerShell alternative:

~~~powershell
python .\nzqq_apply_reviewed_ui_v108.py --scan
# Exit TGame.exe fully before applying:
python .\nzqq_apply_reviewed_ui_v108.py --apply
# To undo later, exit TGame.exe again:
python .\nzqq_apply_reviewed_ui_v108.py --restore
~~~

The default client directory is D:\WeGame\逆战(30)\TGame. To select another, add --game-dir "D:\Other\TGame". Backups go to the NZQQ_v108_Backups folder beside the script; change with --backup-dir, keeping backups outside TGame.

## Files and selected changes

Exactly **54 byte-length-preserving UTF-8 source text edits in four client files** are checked against the installed baseline SHA-256, original byte locations and surrounding binary field markers:

| UPK under TGame/CookedPC/UI | Edits | Screens |
| --- | ---: | --- |
| TGUI_Movies.upk | 2 | Rank chart title; Skills overflow sentence |
| TGUI_Movies_NewUI.upk | 23 | Rank, Skills, Character Information, Mutation |
| TGUI_Movies_NewUI_Two.upk | 7 | Skills, Mutation, duplicate Character Info labels |
| TGUI_Movies_NewUI_Mark.upk | 22 | Imprint tabs, rewards, collection, dye, aura UI |

Examples of compact replacements: 全军衔等级图 → Military Ranks; 天赋装备 → Talent Gear; 异体设置 → Mutant Setup; ROLEINRORMATION → ROLEINFORMATION; 印记成长 → Imprint XP; 图鉴总览 → Collection; 史诗馆藏 → Epic Gallery; 武器染色 → Weapon Dye; 印记光环 → Imprint Aura; 领取 → Claim; 光环属性汇总 → Aura Summary.

The overlong Skills instruction is shortened to: **PvE / Versus only. Stay within your skill-slot limit.** Because the UPK text fields are fixed-length, ASCII replacements are right-padded to the original UTF-8 byte count; this does not alter file size or offsets, but does **not guarantee** correct Flash rendering.

## Source guards and backups

Before changing any game file, the script verifies all four exact original package SHA-256 hashes, sizes and source offsets, rejects conflicting edits, and checks that TGame.exe is stopped. Mismatched/updated client versions are **blocked without modifications**. It then saves full originals (about **450 MB total**) and a hash-verified recovery manifest outside the game directory. It atomically replaces each UPK and checks the post-patch SHA-256. Restore validates backup hashes and refuses to overwrite third-party edits. If an apply fails midway, close TGame and use --restore before other patch tools.

## Still unimplemented

- Skills-grid names overflowing Slots and icon groups; dynamic card-only aliases from v104–v106 are **not wired up**.
- Six Chinese Skills category tabs are **not changed**: active Scaleform copies remain unconfirmed.
- Rank-card Chinese art, undefined tab binding and clipped labels need other GFX/layout work.
- Mutation character-card names and malformed Shot dan ability are not patched; the v72 glossary contains English candidates.
- Imprint's Coming Soon label occurs in a longer sentence in the audited source and cannot safely be patched as a standalone phrase. Some illustrated collection captions are artwork, not text.
- Any v103–v107 JSON candidate manifest with an empty operations array remains audit-only.

## Tests and status

The exact installed client passed read-only --scan: **four READY files, 54 source guards verified, zero game changes**. Python compiled under -Werror. Five isolated synthetic UPK tests passed for scan, apply, restore, safe reapply, rejected SHA mismatch, process-running guard and external modification refusal. **The v108 patch has not been tested inside a relaunched game.** Inspect Rank, Skills, Mutation, Character Information and Imprint after applying, and restore if the UI behaves unexpectedly.
