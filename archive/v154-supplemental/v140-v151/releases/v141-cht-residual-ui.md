# v141: Remaining CHT UI labels

Offline English candidates for 25 source lines: nine clan UI strings, nine map callouts, and seven day counters. The manifest pins each installed source SHA-256 and identifies entries by section, line and key so duplicate map keys stay distinct. Stage on a Windows client with the exact source files and the existing Python cryptography dependency:

```powershell
python tools/v141/stage_cht_residual_v141.py --game 'D:\WeGame\逆战(30)' --output "$env:USERPROFILE\Downloads\NZQQ_v141_CHT_Offline_Candidates"
```

The stager refuses to write inside the game root or overwrite existing candidates. On the Windows client it verified exact source codec round trips, the changed-line set, preserved placeholders and HTML, candidate codec round trips, and unchanged original source hashes. No installed files were changed. Visual QA remains pending; check clan invitations and warehouse text, map callout fit, and day labels. This batch does not change Prep, Gifts, BattlePass, or any game executable.
