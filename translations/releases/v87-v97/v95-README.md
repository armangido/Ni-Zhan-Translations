# NZQQ Clan UI — v95 follow-up translation

## Purpose

Translate the **newly observed** untranslated Clan-management controls from the 2026-10-19 screenshot, without removing the earlier v94 translation.

Run in Windows PowerShell with TGame closed; Python 3.12. No package or Python dependency installation required.

```powershell
cd C:\Users\Admin\Downloads
py -3.12 .\nzqq_clan_english_v95.py `
  --game-dir "D:\WeGame\逆战(30)\TGame" `
  --plan
```

This produces `NZQQ_Clan_v95_Plan.json`, plus per-file JSON manifests under `NZQQ_Clan_v95_Manifests/CookedPC/UI/.../v95.json`. Examine the number of proposed operations first. If source occurrences are missing or skipped, upload the plan for a more targeted package analysis.

To apply only source-matched, fixed-length UTF-8 strings inside validated v94 Clan regions:

```powershell
py -3.12 .\nzqq_clan_english_v95.py `
  --game-dir "D:\WeGame\逆战(30)\TGame" `
  --apply
```

To restore only this installer’s changes (the v94 English patch remains installed):

```powershell
py -3.12 .\nzqq_clan_english_v95.py `
  --game-dir "D:\WeGame\逆战(30)\TGame" `
  --restore
```

**Keep `NZQQ_Clan_v95_Recovery.json`.** It contains exact original bytes and source hashes. No multi-hundred-megabyte backup is created. If a game package is modified by some other tool after installation, restoration rejects the changed file rather than guessing.

## Scope and limits

- v95 understands exact package sizes, verified v94 anchor offsets, and the candidate Clan regions from the user's uploaded v94 plan.
- Every English string is ASCII padded to its original UTF-8 byte length.
- The scanner deliberately excludes any occurrence outside a verified Clan region and any substring embedded in a larger Chinese expression; it only records those as observations.
- The scanner can observe selected short strings and reports clipped English diagnostics. It does **not** decode every embedded compressed GFX or F4-protected configuration. A value such as `青铜级` (Bronze), `贫瘠之地` (Barren Land), or a server-supplied label may remain visible until the actual source is identified.
- Generic `Clan` label fragments and the clipped `Clan announcement (up` or `0 [0–49Players]` display are **not** safe to fix by substituting arbitrary bytes. Those require field/layout or client-data source investigation.
- The game has not been tested with v95 yet. Local tests covered simulated original/v94-state package offsets, write/restore, no-op repeated install, and strict byte matching.

## Translation candidates

| Chinese | English |
| --- | --- |
| 设置徽章 | Set Emblem |
| 战队管理 | Clan Mgmt |
| 分组管理 | Group Mgmt |
| 投诉管理 | Complaints |
| 仓库管理 | Storage Mgmt |
| 添加成员 | Add Member |
| 任命职位 | Assign Role |
| 批量删除 | Bulk Remove |
| 批量任命 | Bulk Assign |
| 批量分组 | Bulk Group |
| 青铜级 | Bronze |
| 贫瘠之地 | Barren Land |

The UI text above is directly visible in the supplied screenshot. The location of every unresolved byte string remains a hypothesis until an actual scan finds it.
