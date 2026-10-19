# Loading-screen title and mode overlays (v87 investigation)

The v86 map names translated the Create Room dropdown and Config `NickName` values. They do **not** translate the loading-screen title and gameplay-description artwork, which is held separately in map-specific `LoadingWord` texture assets.

Verified from the user's 2026-10-18 Altar loading screenshot and F4-decoded `Config/DefaultGame.ini`:

- **MapId 47**: `HUD_Map_Maya_3.LoadingBG_Maya_3` background and `HUD_Map_Maya_3.LoadingWord_Maya_3` word overlay.
- **MapId 156**: `HUD_Map_City_15.LoadingWord_City_15`.
- **MapId 440**: `HUD_Map_Capital_118.LoadingWord_Capital_118`.
- **MapId 529**: `HUD_Map_Capital_18_PBR.LoadingWord_Capital_18_PBR`.

Screenshot original: **祭坛** (“Altar”) and **生存战：坚守阵地，在敌人疯狂的围攻中生存。** (“Survival: Hold your position and survive relentless enemy attacks.”).

**Not yet translated:** these texture-rendered strings. A text-only replacement in `DefaultEngine.ini`/`DefaultGame.ini` cannot change the pixels in `LoadingWord` assets. The appropriate next phase is a safe, source-verified Texture2D overlay replacement beginning with `CookedPC/UI/Maps/HUD_Map_Maya_3.upk`, preserving package exports, pixel format, dimensions, original backups and runtime bindings, then generalizing to all map IDs. No game assets are redistributed in this repository.

## v87 Altar package audit

The [v87 Altar translation intent](HUD_Map_Maya_3/v87.json) records the English title and mode description separately from the v86 text manifests. **This is not a working texture patch.** The candidate `CookedPC/UI/Maps/HUD_Map_Maya_3.upk` path is not confirmed on the user's installation, and Texture2D export serialization/mip details remain unverified.

The [read-only v87 scanner](../../tools/loading-screens/nzqq_loadingword_audit_v87.py) checks the actual UE3 package name/import/export tables and looks for `LoadingWord_Maya_3` as a `Texture2D` export. Its package reader was tested against a real uncompressed 849/licensee-2 `Engine.u` sample. **The HUD package itself has not been tested.**

With TGame closed, from a Windows terminal in the cloned translation repository:

```powershell
py -3.12 .\tools\loading-screens\nzqq_loadingword_audit_v87.py `
  --game-dir "D:\WeGame\逆战(30)\TGame" `
  --extract-target `
  --output "C:\Users\Admin\Downloads\NZQQ_LoadingWord_v87_Audit.json"
```

This does **not modify game files**. It writes a small JSON audit and, only if a single exact Texture2D export is found, `NZQQ_LoadingWord_Maya_3_v87.export.bin` in the output folder. The export contains asset data and must not be committed to GitHub. Supply the JSON and local export to continue the targeted pixel-format/mip inspection without sharing the whole UPK. If the scanner reports `unsupported`, retain the exact error; it deliberately refuses unknown package layouts.

The scanner uses no installer or automatic dependency installation. Protected Tencent headers require an already-available Python `cryptography` module, and LZO compressed chunks require `lzokay` or an available system `liblzo2`. The scanner does not bypass those requirements. After pixel extraction/format/alpha validation, a separate guarded patcher can replace the artwork in a matching original package with backups, rollback, and in-game confirmation.

## v88–v90 loading-screen follow-up

- [v88](../../tools/loading-screens/nzqq_loadingword_audit_v88.py) adds the
  read-only QuickBMS-derived manual uncompressed wrapper fallback for Tencent
  protection `0x3E27A8FF` / `0x3E27A900`. The original
  `assault_fire_convert_v8.bms` is a technical reference, not redistributed.
- [v89 manifest](HUD_Map_Maya_3/v89.json): initial English Altar overlay.
- [v90 manifest](HUD_Map_Maya_3/v90.json): approved **ALTAR** uppercase art
  with black outlines, shadows and blue flare. The installer includes only
  original English replacement bytes, not the client's original UPK.
- [Font/style handoff](HUD_Map_Maya_3/font-style-handoff.md) describes the
  goal of matching the original style as faithfully as possible.

Installation remains checksum-guarded and unverified visually in-game
for the approved v90 art.

