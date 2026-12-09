# Ni Zhan — Clan + Excellence Pool / Custom Shard Pool English v96

This is a **source-scanning and guarded in-place UTF-8 patcher**, not a complete replacement of the game's Flash UI. It has not been tested on your real TGame client, only on synthetic packages representing the known v94/v95 Clan layout.

## What changed

The script keeps your existing v94/v95 translations and tries to shorten English labels that still overflow. It can also translate newly encountered Chinese UI strings *when it can verify their original bytes in the correct region*. It does not change text-field dimensions or glyph fonts.

### Clan

- `Group Mgmt` -> `Groups`; `Clan Mgmt` -> `Manage`; `Storage Mgr` -> `Storage`; `Add Member` -> `Invite` (when the complete source is found).
- `Reputation List` -> `Rep. List`, and known clipped English variants get shorter replacements.
- Management actions: `移交战队` -> `Hand Over`, `重置安全码` -> `Reset Code`, `战队改名` -> `Rename Clan`, `需要审批` -> `Approval Req`, `更名` -> `Rename`, `新增` -> `Add`.
- Complaints: `投诉管理说明` -> `Complaint Guide`, `辱骂投诉` -> `Abuse`, `外挂投诉` -> `Cheating`, `其他投诉` -> `Other`.
- Clan Armory and card: `仓库容量` -> `Capacity`, `确认提交` -> `Submit`, `保存` -> `Save`, `青铜级` -> `Bronze` and `贫瘠之地` -> `Barren Land` *if the raw strings appear in anchored Clan regions*.

### Excellence Pool and Custom Shard Pool

- `碎片清单` -> `Shard List`, `查看全部奖励` -> `View All Rewards`, `合成一次` -> `Craft Once`, `合成十次` -> `Craft x10`.
- `暂未开放` -> `Coming Soon`, `开始自选` -> `Choose Items`, `本期精品道具` -> `Featured Items`.
- Rules, close, skip and other buttons where the plaintext appears within a cluster of three distinctive Shard Pool strings. Long rule sentences are included as exact-match candidates; if formatting breaks them into fragments they are reported as unresolved rather than blindly rewritten.

## How to run

Save `nzqq_clan_shards_english_v96.py` in `C:\Users\Admin\Downloads`. Close TGame. In PowerShell:

```powershell
cd C:\Users\Admin\Downloads
py -3.12 .\nzqq_clan_shards_english_v96.py `
  --game-dir "D:\WeGame\逆战(30)\TGame" `
  --plan
```

This **does not modify the game**. It creates `NZQQ_Clan_Shards_v96_Plan.json` and separate files under `NZQQ_Clan_Shards_v96_Manifests/CookedPC/UI/<game file>/v96.json`. If the report shows 0 operations for a particular screen, that screen is not fixed by v96; more GFX extraction will be needed.

To install only the source-verified replacements:

```powershell
py -3.12 .\nzqq_clan_shards_english_v96.py `
  --game-dir "D:\WeGame\逆战(30)\TGame" `
  --apply
```

To undo only v96 (v94/v95 remain):

```powershell
py -3.12 .\nzqq_clan_shards_english_v96.py `
  --game-dir "D:\WeGame\逆战(30)\TGame" `
  --restore
```

**Keep `NZQQ_Clan_Shards_v96_Recovery.json`.** This small journal holds the exact original bytes needed to undo edits. No massive copy of each UPK is created. `--apply` detects an existing successful v96 install instead of reinstalling an older payload. Files are checked for unexpected changes before edits/restoration.

## Safety and limitations

1. All proposed replacements preserve the exact UTF-8 byte count by ASCII-space padding. They do not resize package tables or relocate data.
2. Clan patches are limited to known, anchored v94 movie regions. The script accepts original or v94 English values at all key anchors and rejects regions with mismatched anchors.
3. Shard patches require three different, uncommon Shard Pool strings in a roughly 280 KiB source cluster. Missing or compressed strings will not be patched.
4. **This is not a true typography/layout fix**: shortened English strings can make buttons fit, but text-field widths, line wrapping, padding and font sizes are still unmodified.
5. It skips compressed GFX/SWF content, F4-encrypted config files and server-supplied clan data. `青铜级`, `贫瘠之地`, some dropdown options, and Chinese text within scripted animation resources may remain untranslated.
6. It does not address `Failed to retrieve data!` in Complaints — that's a data/protocol problem, not a Chinese localization string.
7. If a file differs from the expected package sizes, or its verified Clan anchor bytes changed, that target is skipped.
8. It is a small journal/receipt-based installer. Avoid game updates or other patch scripts between installing and restoring v96.

## Follow-up evidence

If `--plan` finds no eligible patch for some screenshot labels, share `NZQQ_Clan_Shards_v96_Plan.json` plus a screenshot taken after applying v96. The plan reveals source locations without requiring you to upload large game packages. Do not upload proprietary UPKs to public GitHub.

## Separate translation catalogs

`NZQQ_Clan_v96_Translations.json` and `NZQQ_Shards_v96_Translations.json` contain candidate English wording. They are **not** proof of successful installation. The installer creates *per-game-file*, offset-specific manifests from the client's installed files.
