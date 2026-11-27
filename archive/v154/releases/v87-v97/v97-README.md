# NZQQ UI v97 — Clan, Store, Armory audit and guarded text installer

Scope: user's 10 screenshots from 2026-10-19. Works with Python 3.12, without installing dependencies.

**First run a plan; do not assume v97 fixes every issue shown.**

```powershell
cd C:\Users\Admin\Downloads
py -3.12 .\nzqq_clan_store_armory_v97.py `
  --game-dir "D:\WeGame\逆战(30)\TGame" `
  --plan
```

Read `NZQQ_UI_v97_Plan.json`. Its `files[].operations` lists exactly which UI text locations were found. Its `layout_targets` lists the issues this script cannot fix. Manifests are written under `NZQQ_UI_v97_Manifests/CookedPC/UI/<package>/v97.json`.

With **TGame closed**, apply only the located verified raw-string edits:

```powershell
py -3.12 .\nzqq_clan_store_armory_v97.py `
  --game-dir "D:\WeGame\逆战(30)\TGame" `
  --apply
```

Undo only v97 changes using the recovery receipt (keep the receipt):

```powershell
py -3.12 .\nzqq_clan_store_armory_v97.py `
  --game-dir "D:\WeGame\逆战(30)\TGame" `
  --restore
```

It is safe to keep previous v94–v96 patches installed. The script does not blindly reset previous changes, and it refuses altered anchor bytes. It creates a small recovery receipt instead of a second full UPK copy. Avoid game updates and other patchers between applying and restoring.

## Coverage and limitations

- **Clan:** additional candidates for Rankings, Clan Card, Management, event headers, and compact labels, only inside known, checksum-referenced Clan regions.
- **Store:** Chinese badges/headers and selected short English tabs, but only if **three distinct Store-specific labels cluster** in one UPK region.
- **Shards:** carries forward v96 safe, source-matched UI translations where not already installed.
- **Armory:** only its top navigation is visible in the supplied screenshots. There is no directly captured Armory control screen to verify equip/renew/socket button placement.
- **Not fixed by static text patch:** Flash/GFX font sizes, text-field width and padding, item-name clipping, overlapping category tabs, long event headings, and dynamically supplied values. These require the actual GFX movie/source or runtime catalog field inspection. The planner records candidates without pretending to have patched them.
- Package sources were **not** available in this session. Testing was done with synthetic already-translated Clan and Store package layouts, including plan, apply, repeat detection and restore.

Consult `NZQQ_UI_v97_Screenshot_Audit.md` for the entire screenshot-by-screenshot list of untranslated and overflowing text.
